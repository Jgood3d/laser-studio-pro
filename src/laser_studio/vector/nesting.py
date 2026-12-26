"""Placement automatique (imbrication, « nesting ») de pièces vectorielles sur une feuille — sans Qt.

Chaque pièce est un groupe de contours (polygones en mm, repère Y vers le haut). Les pièces sont
placées l'une après l'autre, les plus grandes d'abord, à la position la plus basse et la plus à gauche
où elles ne gênent aucune pièce déjà placée, en essayant plusieurs rotations. La collision se calcule
sur une grille (cellules de `cell` mm) : forme réelle des pièces (pas seulement leur rectangle), ce qui
permet d'emboîter une petite pièce dans le creux d'une grande.

Garantie : les pièces ne se chevauchent pas et restent à au moins `spacing` mm les unes des autres, et à
`margin` mm du bord de la feuille. La grille est volontairement prudente (jamais trop près) : l'écart
réel peut dépasser légèrement celui demandé, d'environ 2 cellules.

Vides (`fill_voids`) : le creux d'une lettre (le rond d'un O, le ventre d'un D) est un VIDE si c'est un contour
de découpe contenu dans un autre ; les pièces plus petites y sont rangées d'abord, avant d'aller sur la feuille.
Un contour de gravure à l'intérieur d'une pièce n'est jamais un vide (il est sur la matière).

Pièces jointives (`touch`) : une fois le rangement fait, chaque pièce est poussée vers la gauche puis vers le
bas jusqu'à toucher sa voisine (calcul exact sur les contours, pas sur la grille) à `touch_gap` mm près : deux
pièces à bords droits se rejoignent alors le long d'une arête commune, que `vector/merge_edges.py` coupe une
seule fois. `touch_gap` vaut le kerf quand sa compensation est active.
"""
import math
from dataclasses import dataclass, field

import numpy as np
from PIL import Image, ImageDraw

from laser_studio.vector import order as vo
from laser_studio.vector.kerf import compensate_kerf

MIN_VOID_MM = 6.0             # un creux plus étroit que cela (trou d'accroche, œil d'un petit a) reste plein
_GRAZE_EPS = 1e-9
# Jeu laissé à une pièce collée (mm) : sans lui, deux pièces qui se longent se « touchent » à tort.
_SLACK = 1e-4

ANGLE_SETS = {
    "none": (0.0,),
    "flip": (0.0, 90.0),
    "quarters": (0.0, 90.0, 180.0, 270.0),
    "eighths": (0.0, 45.0, 90.0, 135.0, 180.0, 225.0, 270.0, 315.0),
}


@dataclass
class Placement:
    """Position trouvée pour une pièce : sa rotation et son déplacement."""
    index: int                    # position de la pièce dans la liste d'entrée
    angle: float                  # rotation (degrés, sens trigonométrique) autour du centre de la pièce
    pivot: tuple                  # centre du rectangle englobant d'origine (x, y)
    tx: float                     # translation appliquée APRÈS la rotation
    ty: float

    def apply(self, point):
        """Nouvelle position d'un point (x, y) de la pièce."""
        return rotate_point(point, self.angle, self.pivot[0], self.pivot[1], self.tx, self.ty)


@dataclass
class NestResult:
    """Résultat d'une imbrication : les pièces placées, les autres et la feuille."""
    placements: list = field(default_factory=list)
    unplaced: list = field(default_factory=list)       # indices des pièces qui n'ont pas trouvé de place
    sheet: tuple = (0.0, 0.0, 0.0, 0.0)                # x0, y0, largeur, hauteur de la feuille
    extent: tuple = (0.0, 0.0)                         # largeur / hauteur occupées (depuis le coin de la feuille)
    piece_area: float = 0.0                            # aire totale des pièces placées (mm²)

    @property
    def utilization(self):
        """Part de la zone occupée (rectangle englobant des pièces placées) réellement couverte par les pièces."""
        area = self.extent[0] * self.extent[1]
        return self.piece_area / area if area > 0 else 0.0


def rotate_point(p, angle_deg, cx, cy, tx=0.0, ty=0.0):
    """Point `p` tourné autour de (cx, cy), puis décalé de (tx, ty)."""
    a = math.radians(angle_deg)
    c, s = math.cos(a), math.sin(a)
    dx, dy = p[0] - cx, p[1] - cy
    return (cx + dx * c - dy * s + tx, cy + dx * s + dy * c + ty)


def bounds_of(polygons):
    """(x min, y min, x max, y max) des polygones."""
    xs = [p[0] for poly in polygons for p in poly]
    ys = [p[1] for poly in polygons for p in poly]
    return min(xs), min(ys), max(xs), max(ys)


def group_by_containment(shapes):
    """Regroupe les formes imbriquées : un trou ou un détail gravé suit la pièce qui le contient.

    shapes : liste de formes, chacune étant une liste de polygones. Une forme B est dans une forme A si
    A est strictement plus grande, si le rectangle de A contient celui de B et si tous les points
    d'échantillon de B sont à l'intérieur de A (règle pair-impair : un point dans un TROU de A n'est pas
    dans A). Renvoie une liste de groupes d'indices ; le premier indice de chaque groupe est la forme
    extérieure, les autres sont triés."""
    n = len(shapes)
    boxes, areas, samples = [], [], []
    for polys in shapes:
        boxes.append(bounds_of(polys) if polys else (0, 0, 0, 0))
        areas.append(max((vo.polygon_area(p) for p in polys), default=0.0))
        samples.append([pt for poly in polys for pt in vo._samples(poly, 4)][:12])
    parent = [None] * n
    for j in range(n):
        if not samples[j]:
            continue
        best = None
        for i in range(n):
            if i == j or areas[i] <= areas[j] * (1 + 1e-9) + 1e-9:
                continue
            bi, bj = boxes[i], boxes[j]
            if bj[0] < bi[0] - 1e-9 or bj[1] < bi[1] - 1e-9 or bj[2] > bi[2] + 1e-9 or bj[3] > bi[3] + 1e-9:
                continue
            solids = [p for p in shapes[i] if len(p) >= 3]
            if not solids:
                continue
            inside = all(sum(1 for poly in solids if vo.point_in_polygon(x, y, poly)) % 2 == 1 for x, y in samples[j])
            if inside and (best is None or areas[i] < areas[best]):
                best = i
        parent[j] = best
    root = []
    for j in range(n):
        r = j
        while parent[r] is not None:
            r = parent[r]
        root.append(r)
    groups = {}
    for j in range(n):
        groups.setdefault(root[j], []).append(j)
    return [[r] + sorted(m for m in members if m != r) for r, members in sorted(groups.items())]


def _dilate(mask, r):
    """Dilatation carrée de r cellules (séparable)."""
    if r <= 0:
        return mask
    out = mask.copy()
    for k in range(1, r + 1):
        out[:, k:] |= mask[:, :-k]
        out[:, :-k] |= mask[:, k:]
    mid = out.copy()
    for k in range(1, r + 1):
        out[k:, :] |= mid[:-k, :]
        out[:-k, :] |= mid[k:, :]
    return out


class _Piece:
    """Pièce préparée : contours pleins (extérieurs), traits (lignes ouvertes) et, avec `fill_voids`, creux
    (contours de découpe contenus dans un autre) servant au masque.

    cut_flags : un booléen par polygone, vrai pour un contour de découpe (None : tous le sont). Seuls les
    contours de découpe font des creux ; une gravure posée sur la pièce n'en fait jamais."""

    def __init__(self, index, polygons, cut_flags=None, fill_voids=False, min_void=MIN_VOID_MM):
        self.index = index
        self.polygons = polygons
        depths = vo.nesting_depths(polygons)

        def solid(p):
            return len(p) >= 3 and vo.polygon_area(p) > 1e-9
        self.solids = [p for p, d in zip(polygons, depths) if d == 0 and solid(p)]
        self.strokes = [p for p, d in zip(polygons, depths) if d == 0 and not solid(p) and len(p) >= 2]
        self.holes, self.islands = [], []
        if fill_voids:
            self._find_voids(cut_flags, min_void, solid)
        self.area = sum(vo.polygon_area(p) for p in self.solids)
        self.hole_area = (sum(vo.polygon_area(p) for p in self.holes)
                          - sum(vo.polygon_area(p) for p in self.islands))
        self.net_area = max(0.0, self.area - self.hole_area)
        x0, y0, x1, y1 = bounds_of(polygons)
        self.pivot = ((x0 + x1) / 2.0, (y0 + y1) / 2.0)
        self.size = (x1 - x0, y1 - y0)

    def _find_voids(self, cut_flags, min_void, solid):
        """Creux : contours de découpe de profondeur 1 (parmi les contours de découpe) assez larges, et leurs îlots
        (profondeur 2 : le point d'un « ® », l'intérieur d'un A dans un O)."""
        cut = [p for i, p in enumerate(self.polygons)
               if (cut_flags is None or (i < len(cut_flags) and cut_flags[i])) and solid(p)]
        if len(cut) < 2:
            return
        depth = vo.nesting_depths(cut)
        wide = set()
        for n, (poly, d) in enumerate(zip(cut, depth)):
            if d == 1:
                x0, y0, x1, y1 = bounds_of([poly])
                if min(x1 - x0, y1 - y0) >= min_void:
                    wide.add(n)
                    self.holes.append(poly)
        for n, (poly, d) in enumerate(zip(cut, depth)):
            if d == 2 and self._parent_of(n, cut, depth) in wide:
                self.islands.append(poly)

    @staticmethod
    def _parent_of(n, polys, depth):
        """Indice du plus petit contour de profondeur `depth[n] - 1` qui contient `polys[n]`, ou None."""
        probe = vo._samples(polys[n], 3)
        best = None
        for j, other in enumerate(polys):
            if depth[j] != depth[n] - 1 or j == n:
                continue
            if all(vo.point_in_polygon(x, y, other) for x, y in probe) and (
                    best is None or vo.polygon_area(other) < vo.polygon_area(polys[best])):
                best = j
        return best

    def contact(self):
        """Contours qui bloquent un voisin : pièce, creux, îlots et traits."""
        return self.solids + self.holes + self.islands + self.strokes

    def mask(self, angle, cell, r):
        """(masque booléen dilaté de r cellules, coin bas-gauche du corps après rotation en mm, corps non dilaté,
        creux ou None). Le creux est le masque des cellules strictement à l'intérieur des creux de la pièce."""
        cx, cy = self.pivot

        def turned(polys):
            return [[rotate_point(p, angle, cx, cy) for p in poly] for poly in polys]
        solids, strokes = turned(self.solids), turned(self.strokes)
        holes, islands = turned(self.holes), turned(self.islands)
        x0, y0, x1, y1 = bounds_of(solids + strokes)
        w = int(math.ceil((x1 - x0) / cell)) + 1 + 2 * r
        h = int(math.ceil((y1 - y0) / cell)) + 1 + 2 * r

        def pixels(poly):
            return [((x - x0) / cell + r, (y - y0) / cell + r) for x, y in poly]
        img = Image.new("1", (w, h), 0)
        draw = ImageDraw.Draw(img)
        for poly in solids:
            pts = pixels(poly)
            draw.polygon(pts, fill=1)
            draw.line(pts + [pts[0]], fill=1, width=1)
        for poly, fill in [(q, 0) for q in holes] + [(q, 1) for q in islands]:
            pts = pixels(poly)
            draw.polygon(pts, fill=fill)
            draw.line(pts + [pts[0]], fill=1, width=1)          # la paroi reste de la matière
        for poly in strokes:
            draw.line(pixels(poly), fill=1, width=1)
        core = np.array(img, dtype=bool)
        void = None
        if holes:
            vimg = Image.new("1", (w, h), 0)
            vdraw = ImageDraw.Draw(vimg)
            for poly in holes:
                vdraw.polygon(pixels(poly), fill=1)
            for poly in holes + islands:
                pts = pixels(poly)
                vdraw.line(pts + [pts[0]], fill=0, width=1)
            for poly in islands:
                vdraw.polygon(pixels(poly), fill=0)
            void = np.array(vimg, dtype=bool)
        return _dilate(core, r), (x0, y0), core, void


def _obstacle_mask(obstacles, base_x, base_y, cell, r, W, H):
    """Masque (H x W) des contours déjà présents sur la feuille, dilaté de r cellules comme celui d'une pièce.
    Tous les contours sont remplis (un trou dans un obstacle reste donc interdit) ; les traits ouverts sont tracés."""
    img = Image.new("1", (W, H), 0)
    draw = ImageDraw.Draw(img)
    for poly in obstacles:
        if len(poly) < 2:
            continue
        pts = [((x - base_x) / cell + r, (y - base_y) / cell + r) for x, y in poly]
        if len(pts) >= 3:
            draw.polygon(pts, fill=1)
        draw.line(pts + [pts[0]], fill=1, width=1)
    return _dilate(np.array(img, dtype=bool), r)


def nest(pieces, sheet_w, sheet_h, spacing=2.0, margin=0.0, angles=ANGLE_SETS["quarters"], cell=1.0,
         origin=(0.0, 0.0), progress=None, obstacles=None, fill_voids=False, cut_flags=None,
         min_void=MIN_VOID_MM, touch=False, touch_gap=0.0):
    """Place `pieces` (liste de listes de polygones en mm) sur une feuille sheet_w x sheet_h dont le coin
    bas-gauche est `origin`. Renvoie un NestResult ; pour chaque Placement, p' = pivot + R(angle)(p - pivot) + (tx, ty).

    progress(done, total) est appelée après chaque pièce si fournie (renvoyer False l'interrompt).
    obstacles : contours (liste de polygones en mm) déjà présents sur la feuille et à ne pas recouvrir ; ils
    respectent le même espacement que les pièces entre elles.

    fill_voids : les creux des pièces (rond d'un O…) reçoivent les pièces plus petites. cut_flags[i][k] dit si le
    polygone k de la pièce i est un contour de découpe (seuls ceux-là font des creux) ; None : tous. min_void :
    largeur minimale d'un creux, en mm.
    touch : après le rangement, pousse les pièces les unes contre les autres (à `touch_gap` mm) pour qu'elles
    partagent des arêtes ; les pièces rangées dans un creux et celles qui en contiennent ne bougent pas."""
    cell = float(cell)
    if cell <= 0:
        raise ValueError("cell")
    result = NestResult(sheet=(origin[0], origin[1], sheet_w, sheet_h))
    prepared = [_Piece(i, polys, cut_flags[i] if cut_flags and i < len(cut_flags) else None, fill_voids, min_void)
                for i, polys in enumerate(pieces) if polys]
    result.unplaced = [i for i, polys in enumerate(pieces) if not polys]
    usable_w, usable_h = sheet_w - 2 * margin, sheet_h - 2 * margin
    if usable_w <= 0 or usable_h <= 0:
        result.unplaced += [p.index for p in prepared]
        return result
    # Rayon de dilatation : moitié de l'écart voulu, plus 1 cellule pour couvrir les arrondis de la grille.
    r = int(math.ceil(spacing / (2.0 * cell))) + 1
    W = int(math.ceil(usable_w / cell)) + 2 * r
    H = int(math.ceil(usable_h / cell)) + 2 * r
    occ = np.zeros((H, W), dtype=bool)
    void_occ = np.zeros((H, W), dtype=bool)          # cellules à l'intérieur d'un creux d'une pièce déjà rangée
    have_voids = False
    base_x, base_y = origin[0] + margin, origin[1] + margin
    if obstacles:
        occ |= _obstacle_mask(obstacles, base_x, base_y, cell, r, W, H)

    order = sorted(prepared, key=lambda p: (-p.area, -(p.size[0] * p.size[1]), p.index))
    masks = {p.index: [(a,) + p.mask(a, cell, r) for a in angles] for p in order}
    hmax = max((m[1].shape[0] for ms in masks.values() for m in ms), default=1)
    wmax = max((m[1].shape[1] for ms in masks.values() for m in ms), default=1)

    def padded(n):
        return ((n + 15) // 16) * 16

    top_used = 0
    if obstacles:
        # La recherche ne regarde que les rangées jusqu'à `top_used` + la plus haute pièce : avec des obstacles,
        # elle doit d'emblée aller au-dessus du plus haut d'entre eux, sinon une pièce ne trouverait pas la place libre.
        filled_rows = np.nonzero(occ.any(axis=1))[0]
        if filled_rows.size:
            top_used = int(filled_rows.max()) + 1
    placed_boxes = []
    in_void = set()
    for done, piece in enumerate(order, 1):
        rows = min(H, top_used + hmax + 1)
        shape = (padded(rows + hmax - 1), padded(W + wmax - 1))
        fa = np.fft.rfft2(occ[:rows].astype(np.float64), s=shape)
        fv = None
        if have_voids:
            fv = np.fft.rfft2(np.logical_not(void_occ[:rows]).astype(np.float64), s=shape)
        best = None
        for angle, mask, (bx, by), core, void in masks[piece.index]:
            h, w = mask.shape
            if h > rows or w > W:
                continue
            fb = np.fft.rfft2(mask[::-1, ::-1].astype(np.float64), s=shape)
            corr = np.fft.irfft2(fa * fb, s=shape)[h - 1:rows, w - 1:W]
            free = corr < 0.5
            tier = 1
            if fv is not None:
                # Le corps de la pièce doit tenir ENTIÈREMENT dans des creux : aucune cellule hors creux.
                fc = np.fft.rfft2(core[::-1, ::-1].astype(np.float64), s=shape)
                outside = np.fft.irfft2(fv * fc, s=shape)[h - 1:rows, w - 1:W]
                inside = free & (outside < 0.5)
                if inside.any():
                    free, tier = inside, 0
            ys, xs = np.nonzero(free)
            if ys.size == 0:
                continue
            score = (ys + h).astype(np.int64) * (W + 1) + xs
            k = int(np.argmin(score))
            cand = (tier, int(score[k]), angle, int(ys[k]), int(xs[k]), mask, bx, by, void)
            if best is None or cand[:2] < best[:2]:
                best = cand
        if best is not None:
            tier, _, angle, y, x, mask, bx, by, void = best
            h, w = mask.shape
            occ[y:y + h, x:x + w] |= mask
            if void is not None:
                void_occ[y:y + h, x:x + w] |= void
                have_voids = True
            if tier == 0:
                in_void.add(piece.index)
            top_used = max(top_used, y + h)
            target_x = base_x + x * cell
            target_y = base_y + y * cell
            result.placements.append(Placement(piece.index, angle, piece.pivot, target_x - bx, target_y - by))
            result.piece_area += piece.net_area
            placed_boxes.append((target_x, target_y, target_x + (w - 2 * r) * cell, target_y + (h - 2 * r) * cell))
        else:
            result.unplaced.append(piece.index)
        if progress is not None and progress(done, len(order)) is False:
            result.unplaced += [p.index for p in order[done:]]
            break
    result.placements.sort(key=lambda pl: pl.index)
    result.unplaced.sort()
    if placed_boxes:
        result.extent = (max(b[2] for b in placed_boxes) - base_x, max(b[3] for b in placed_boxes) - base_y)
    if touch and result.placements:
        _compact(result, {p.index: p for p in prepared}, touch_gap, (base_x, base_y), obstacles or [])
    return result


# ---- pièces jointives : on pousse chaque pièce contre ses voisines, calcul exact sur les contours ----------

def _segments(polys):
    """Tableau (n, 4) des côtés (x0, y0, x1, y1) de contours ; un contour fermé est refermé."""
    rows = []
    for poly in polys:
        n = len(poly)
        if n < 2:
            continue
        closed = n >= 3 and poly[0] != poly[-1]
        for k in range(n - 1):
            rows.append((poly[k][0], poly[k][1], poly[k + 1][0], poly[k + 1][1]))
        if closed:
            rows.append((poly[-1][0], poly[-1][1], poly[0][0], poly[0][1]))
    return np.array(rows, dtype=np.float64).reshape(-1, 4)


def _first_hit(vertices, segs, dx, dy, limit):
    """Plus petite distance t >= 0 (au plus `limit`) à laquelle un rayon parti de l'un des `vertices` dans la
    direction (dx, dy), unitaire, rencontre l'un des côtés `segs`."""
    if len(vertices) == 0 or len(segs) == 0:
        return limit
    ax, ay = segs[:, 0], segs[:, 1]
    ex, ey = segs[:, 2] - ax, segs[:, 3] - ay
    denom = dx * ey - dy * ex
    usable = np.abs(denom) > 1e-12
    if not usable.any():
        return limit
    ax, ay, ex, ey, denom = ax[usable], ay[usable], ex[usable], ey[usable], denom[usable]
    best = limit
    step = max(1, 2_000_000 // max(1, len(ax)))
    for start in range(0, len(vertices), step):
        v = vertices[start:start + step]
        wx = ax[None, :] - v[:, 0][:, None]
        wy = ay[None, :] - v[:, 1][:, None]
        t = (wx * ey[None, :] - wy * ex[None, :]) / denom[None, :]
        u = (wx * dy - wy * dx) / denom[None, :]
        ok = (u >= -_GRAZE_EPS) & (u <= 1.0 + _GRAZE_EPS) & (t >= -_GRAZE_EPS)
        if ok.any():
            best = min(best, max(0.0, float(t[ok].min())))
    return best


def _slide_distance(moving, fixed, dx, dy, limit):
    """De combien `moving` peut glisser dans la direction (dx, dy) avant de toucher `fixed` : listes de contours.
    Au plus `limit`. Rayons des sommets de l'un contre les côtés de l'autre, et inversement.

    La pièce est arrêtée `_SLACK` avant le contact (voir _compact) : une pièce qui longe ensuite une voisine
    ne la touche plus exactement, et ses coins ne tombent plus pile sur les extrémités des côtés voisins."""
    if not moving or not fixed:
        return limit
    norm = math.hypot(dx, dy)
    dx, dy = dx / norm, dy / norm
    m_segs, f_segs = _segments(moving), _segments(fixed)
    m_pts = np.array([p for poly in moving for p in poly], dtype=np.float64).reshape(-1, 2)
    f_pts = np.array([p for poly in fixed for p in poly], dtype=np.float64).reshape(-1, 2)
    best = _first_hit(m_pts, f_segs, dx, dy, limit)
    return _first_hit(f_pts, m_segs, -dx, -dy, best)


def _box(polys):
    return bounds_of([poly for poly in polys if poly])


def _compact(result, preps, gap, corner, obstacles):
    """Pousse les pièces vers la gauche puis vers le bas jusqu'à `gap` mm de leurs voisines (deux passages).
    Modifie les Placement (tx, ty) et l'emprise du résultat."""
    placements = {pl.index: pl for pl in result.placements}
    shapes = {i: [[placements[i].apply(p) for p in poly] for poly in preps[i].contact()] for i in placements}
    frozen = _hosts_and_guests(shapes, preps, placements)

    def grown(polys):
        if gap <= 0:
            return polys
        return compensate_kerf(polys, 2.0 * gap)[0]
    offset = {i: grown(polys) for i, polys in shapes.items()}
    wall = grown([list(p) for p in obstacles]) if obstacles else []
    order = sorted(placements, key=lambda i: (_box(shapes[i])[1], _box(shapes[i])[0]))
    for _ in range(2):
        moved = False
        for i in order:
            if i in frozen:
                continue
            for dx, dy in ((-1.0, 0.0), (0.0, -1.0)):
                x0, y0, x1, y1 = _box(shapes[i])
                limit = (x0 - corner[0]) if dx < -0.5 else (y0 - corner[1])
                if limit <= 1e-9:
                    continue
                # Voisines dont la boîte (élargie de gap) recouvre celle de la pièce dans l'autre axe.
                near = list(wall)
                for j, other in offset.items():
                    if j == i:
                        continue
                    ox0, oy0, ox1, oy1 = _box(other)
                    if dx < -0.5 and (oy1 < y0 or oy0 > y1):
                        continue
                    if dy < -0.5 and (ox1 < x0 or ox0 > x1):
                        continue
                    near.extend(other)
                d = _slide_distance(shapes[i], near, dx, dy, limit)
                if d >= limit - 1e-12:
                    d = limit                      # rien ne gêne : jusqu'au bord de la zone utile
                else:
                    d -= _SLACK                    # collée, mais pas pile : voir _SLACK
                if d <= 1e-9:
                    continue
                mx, my = (-d, 0.0) if dx < -0.5 else (0.0, -d)       # la dérive ne sert qu'au calcul
                shapes[i] = [[(x + mx, y + my) for x, y in poly] for poly in shapes[i]]
                offset[i] = [[(x + mx, y + my) for x, y in poly] for poly in offset[i]]
                placements[i].tx += mx
                placements[i].ty += my
                moved = True
        if not moved:
            break
    boxes = [_box(polys) for polys in shapes.values()]
    result.extent = (max(b[2] for b in boxes) - corner[0], max(b[3] for b in boxes) - corner[1])


def _hosts_and_guests(shapes, preps, placements):
    """Indices des pièces qui ne doivent pas bouger : celles rangées dans le creux d'une autre (invitées) et
    celles qui en reçoivent une (hôtes). Une invitée suit son hôte, elles restent donc toutes deux en place."""
    frozen = set()
    solids = {i: [[placements[i].apply(p) for p in poly] for poly in preps[i].solids] for i in placements}
    boxes = {i: _box(shapes[i]) for i in shapes}
    for guest in shapes:
        gx0, gy0, gx1, gy1 = boxes[guest]
        probe = [pt for poly in shapes[guest][:1] for pt in vo._samples(poly, 3)]
        for host in shapes:
            if host == guest:
                continue
            hx0, hy0, hx1, hy1 = boxes[host]
            if gx0 < hx0 or gy0 < hy0 or gx1 > hx1 or gy1 > hy1:
                continue
            if probe and all(sum(1 for poly in solids[host] if vo.point_in_polygon(x, y, poly)) % 2 == 1
                             for x, y in probe) and preps[host].holes:
                frozen.update((guest, host))
    return frozen
