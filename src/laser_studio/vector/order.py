"""Ordre d'exécution sûr des découpes (sans Qt) : graver avant de découper, et couper l'intérieur
avant l'extérieur.

Une pièce découpée peut bouger ou basculer dès que son contour extérieur est coupé : tout ce qui doit
encore être gravé ou découpé À L'INTÉRIEUR (détails, trous) doit donc l'être avant. Deux règles :
  1. les calques de gravure et de marquage passent avant les calques de découpe ;
  2. dans un calque de découpe, un contour contenu dans un autre est coupé avant lui (les plus
     imbriqués d'abord).

Pièce par pièce (split_into_pieces) : chaque pièce est gravée puis découpée avant la suivante ; une
interruption ne perd que la pièce en cours, pas toute la plaque.
"""
import numpy as np

from laser_common.cancel import checkpoint
from laser_studio.models.layer_modes import MODE_CUT as CUT_MODE
from laser_studio.models.layer_modes import MODE_FILL


def polygon_area(poly):
    """Aire absolue (formule du lacet) ; polygone ouvert ou fermé indifféremment."""
    n = len(poly)
    if n < 3:
        return 0.0
    s = 0.0
    for i in range(n):
        x0, y0 = poly[i - 1]
        x1, y1 = poly[i]
        s += x0 * y1 - x1 * y0
    return abs(s) / 2.0


def point_in_polygon(x, y, poly):
    """Lancer de rayon (règle pair-impair)."""
    inside = False
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i - 1]
        x1, y1 = poly[i]
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            inside = not inside
    return inside


def _bbox(poly):
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    return min(xs), min(ys), max(xs), max(ys)


def _samples(poly, count=6):
    """Quelques points répartis sur le contour (plus fiable qu'un seul sommet)."""
    n = len(poly)
    if n <= count:
        return list(poly)
    return [poly[(i * n) // count] for i in range(count)]


def nesting_depths(polygons, eps=1e-9):
    """Pour chaque polygone, le nombre d'AUTRES polygones qui le contiennent.

    Un polygone en contient un autre si son aire est strictement plus grande, si son rectangle englobant
    contient celui de l'autre et si tous les points d'échantillon de l'autre sont à l'intérieur. Les
    tracés de moins de 3 points (simples lignes) ne contiennent rien."""
    n = len(polygons)
    boxes = [_bbox(p) if len(p) >= 1 else (0, 0, 0, 0) for p in polygons]
    areas = [polygon_area(p) for p in polygons]
    samples = [_samples(p) if len(p) >= 1 else [] for p in polygons]
    depths = [0] * n
    for i in range(n):
        checkpoint()
        if not samples[i]:
            continue
        bi = boxes[i]
        for j in range(n):
            if i == j or len(polygons[j]) < 3 or areas[j] <= areas[i] * (1 + eps) + eps:
                continue
            bj = boxes[j]
            if bi[0] < bj[0] - eps or bi[1] < bj[1] - eps or bi[2] > bj[2] + eps or bi[3] > bj[3] + eps:
                continue
            if all(point_in_polygon(x, y, polygons[j]) for x, y in samples[i]):
                depths[i] += 1
    return depths


def order_polygons_inner_first(polygons):
    """Nouvelle liste : les contours les plus imbriqués d'abord. À profondeur égale, l'ordre d'origine."""
    depths = nesting_depths(polygons)
    order = sorted(range(len(polygons)), key=lambda i: (-depths[i], i))
    return [polygons[i] for i in order]


def order_layers_for_cutting(items):
    """items : [(id, données)] où données["layer"]["mode"] est le mode du calque.
    Renvoie les calques de gravure / marquage d'abord, puis les calques de découpe, chaque groupe gardant
    l'ordre choisi par l'utilisateur."""
    non_cut = [it for it in items if it[1]["layer"]["mode"] != CUT_MODE]
    cut = [it for it in items if it[1]["layer"]["mode"] == CUT_MODE]
    return non_cut + cut


def split_into_pieces(layers_data):
    """Pièce par pièce : `layers_data` (gcode.vector : {id: {"layer", "polygons", "polygon_groups"}}) découpé en
    un layers_data par pièce, dans l'ordre de passage. Une pièce est un contour extérieur d'un calque de
    découpe, avec tout ce qui est dedans (trous, gravures, marquages) ; ordre : de bas en haut puis de gauche
    à droite (Y vers le haut : en partant de l'origine). Ce qui n'est dans aucune pièce passe en dernier.
    Moins de deux pièces : [layers_data], inchangé."""
    cut = [p for d in layers_data.values() if d["layer"]["mode"] == CUT_MODE for p in d["polygons"]]
    outers = [p for p, depth in zip(cut, nesting_depths(cut)) if depth == 0 and polygon_area(p) > 0]
    if len(outers) < 2:
        return [layers_data]
    boxes = [_bbox(p) for p in outers]
    areas = [polygon_area(p) for p in outers]
    own = {id(p): k for k, p in enumerate(outers)}
    rest = len(outers)

    def piece_of(polys):
        """Pièce qui contient le centre de `polys` (la plus petite, pour une pièce posée dans le trou d'une
        autre) ; `rest` si aucune."""
        if len(polys) == 1 and id(polys[0]) in own:
            return own[id(polys[0])]
        x0, y0, x1, y1 = _bbox([pt for poly in polys for pt in poly])
        cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        inside = [k for k, (bx0, by0, bx1, by1) in enumerate(boxes)
                  if bx0 <= cx <= bx1 and by0 <= cy <= by1 and point_in_polygon(cx, cy, outers[k])]
        return min(inside, key=areas.__getitem__) if inside else rest

    pieces = [{lid: {**d, "polygons": [], "polygon_groups": []} for lid, d in layers_data.items()}
              for _ in range(rest + 1)]
    for lid, d in layers_data.items():
        groups = d.get("polygon_groups") or [[p] for p in d["polygons"]]
        if d["layer"]["mode"] == MODE_FILL:
            # Remplissage : balayage par objet (polygon_groups) ; ses tracés suivent leur objet.
            where = {}
            for group in groups:
                k = piece_of(group)
                pieces[k][lid]["polygon_groups"].append(group)
                where.update((id(p), k) for p in group)
            for poly in d["polygons"]:
                pieces[where.get(id(poly), rest)][lid]["polygons"].append(poly)
        else:
            # Contours : chaque tracé à sa pièce (un objet peut porter plusieurs contours extérieurs).
            for poly in d["polygons"]:
                pieces[piece_of([poly])][lid]["polygons"].append(poly)
    order = sorted(range(rest), key=lambda k: (round(boxes[k][1], 1), boxes[k][0])) + [rest]
    return [pieces[k] for k in order if any(d["polygons"] for d in pieces[k].values())]


MAX_BATCH_ORDER = 3000      # au-delà, l'ordre se fait par rangées (le plus proche voisin devient trop long)
_PAIR_CHUNK = 2_000_000     # nombre maximal de couples de côtés testés d'un coup (mémoire bornée)


def _edge_array(group):
    """Côtés (fermés) de tous les contours d'un groupe : tableau (N, 4) de x1, y1, x2, y2."""
    edges = []
    for poly in group:
        pts = np.asarray(poly, dtype=np.float64)
        if len(pts) >= 2:
            edges.append(np.hstack([pts, np.roll(pts, -1, axis=0)]))
    return np.vstack(edges) if edges else np.empty((0, 4))


def _edges_cross(a, b):
    """True si un côté de `a` coupe franchement un côté de `b` (contacts exacts non comptés)."""
    if not len(a) or not len(b):
        return False
    step = max(1, _PAIR_CHUNK // len(b))
    bx1, by1, bx2, by2 = (b[:, k] for k in range(4))
    for start in range(0, len(a), step):
        chunk = a[start:start + step]
        ax1, ay1, ax2, ay2 = (chunk[:, k, None] for k in range(4))
        d1 = (bx2 - bx1) * (ay1 - by1) - (by2 - by1) * (ax1 - bx1)      # côtés de a par rapport à la droite de b
        d2 = (bx2 - bx1) * (ay2 - by1) - (by2 - by1) * (ax2 - bx1)
        d3 = (ax2 - ax1) * (by1 - ay1) - (ay2 - ay1) * (bx1 - ax1)      # côtés de b par rapport à la droite de a
        d4 = (ax2 - ax1) * (by2 - ay1) - (ay2 - ay1) * (bx2 - ax1)
        if bool(np.any((d1 * d2 < 0) & (d3 * d4 < 0))):
            return True
    return False


def _inside(edges, x, y):
    """True si le point est dans la matière du groupe (règle pair-impair sur tous ses contours : un trou n'est
    pas de la matière)."""
    x1, y1, x2, y2 = (edges[:, k] for k in range(4))
    straddle = (y1 > y) != (y2 > y)
    with np.errstate(divide="ignore", invalid="ignore"):
        cross_x = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
    return int(np.count_nonzero(straddle & (cross_x > x))) % 2 == 1


def groups_overlap(group_a, group_b):
    """True si les deux groupes de contours se recouvrent vraiment : leurs contours se coupent, ou l'un est dans la
    matière de l'autre. Un objet posé dans le trou d'un anneau ne le recouvre pas, même si la boîte englobante de
    l'anneau le contient."""
    a, b = _edge_array(group_a), _edge_array(group_b)
    if not len(a) or not len(b):
        return False
    return (_edges_cross(a, b) or _inside(b, a[0, 0], a[0, 1]) or _inside(a, b[0, 0], b[0, 1]))


def object_batches(groups):
    """Gravure objet par objet : `groups` (un groupe de contours par objet, voir gcode.vector) -> liste de lots, un
    lot par objet ou par paquet d'objets qui se recouvrent vraiment (voir `groups_overlap` : ils sont balayés
    ensemble, pour que leur recouvrement reste une union et non une double gravure). Un objet dans le trou d'un
    anneau reste un lot à part, même si la boîte de l'anneau l'englobe. Les lots sont dans l'ordre de passage : on
    part du plus bas à gauche, puis chaque fois du lot le plus proche du précédent."""
    boxes = []
    for group in groups:
        pts = [p for poly in group for p in poly]
        if pts:
            boxes.append((_bbox(pts), group))
    if not boxes:
        return []
    parent = list(range(len(boxes)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    by_x = sorted(range(len(boxes)), key=lambda i: boxes[i][0][0])
    active = []                                        # boîtes dont le x_max n'est pas encore dépassé
    for i in by_x:
        x0, y0, _x1, y1 = boxes[i][0]
        active = [j for j in active if boxes[j][0][2] >= x0]
        for j in active:
            if boxes[j][0][1] <= y1 and y0 <= boxes[j][0][3] and find(i) != find(j) \
                    and groups_overlap(boxes[i][1], boxes[j][1]):
                parent[find(i)] = find(j)
        active.append(i)
    clusters = {}
    for i in range(len(boxes)):
        clusters.setdefault(find(i), []).append(i)
    batches = []
    for members in clusters.values():
        members.sort()
        xs0 = [boxes[i][0][0] for i in members]
        ys0 = [boxes[i][0][1] for i in members]
        xs1 = [boxes[i][0][2] for i in members]
        ys1 = [boxes[i][0][3] for i in members]
        batches.append(((min(xs0), min(ys0), max(xs1), max(ys1)), [boxes[i][1] for i in members]))
    if len(batches) > MAX_BATCH_ORDER:
        batches.sort(key=lambda b: (round(b[0][1], 1), b[0][0]))
        return [b[1] for b in batches]
    remaining = sorted(batches, key=lambda b: (round(b[0][1], 1), b[0][0]))
    ordered = [remaining.pop(0)]
    while remaining:
        checkpoint()
        px, py = (ordered[-1][0][0] + ordered[-1][0][2]) / 2.0, (ordered[-1][0][1] + ordered[-1][0][3]) / 2.0
        nearest = min(range(len(remaining)), key=lambda k: (
            ((remaining[k][0][0] + remaining[k][0][2]) / 2.0 - px) ** 2
            + ((remaining[k][0][1] + remaining[k][0][3]) / 2.0 - py) ** 2))
        ordered.append(remaining.pop(nearest))
    return [b[1] for b in ordered]
