"""Retouches de tracés à la façon de Fusion (« Modifier ») : ajuster un morceau entre deux croisements, prolonger
une extrémité jusqu'au contour suivant, arrondir (congé) ou couper (chanfrein) un coin, couper au ciseau.

Calcul pur, sans Qt, sur les sous-tracés de vector/bezier_nodes.py en coordonnées monde (mm). Une position le
long d'un sous-tracé s'écrit u = i + t : segment i, paramètre t dans [0, 1]. Les courbes restent des courbes :
un morceau coupé l'est par de Casteljau (bezier_nodes.sub_curve).

    cuts = crossings(sub, polylines)             # les u où le sous-tracé croise les autres contours
    trim(sub, u, cuts)                           # ce qui reste une fois le morceau autour de u retiré
    break_at(sub, u)                             # coupe en u : deux ouverts, ou un ouvert si fermé
    break_mark(sub, u)                            # trait d'aperçu perpendiculaire au point de coupe
    fillet(sub, i, 2.0)                          # coin du nœud i arrondi au rayon 2 mm
    bevel(sub, [i], 2.0, segments=4)             # coin coupé en 4 droites (touche B de l'édition des nœuds)
"""
import math

import numpy as np

from laser_studio.vector.bezier_nodes import Node, Subpath, point_at, sub_curve

CURVE_SAMPLES = 24     # morceaux droits par courbe pour chercher les croisements
_EPS = 1e-9
_PAIRS_AT_ONCE = 2_000_000     # paires de segments calculées ensemble (mémoire)
_SAME_U = 1e-6         # deux croisements plus proches que cela (en u) n'en font qu'un
MAX_EXTEND_MM = 2000.0


def _sub(p, q):
    return p[0] - q[0], p[1] - q[1]


def _unit(v):
    norm = math.hypot(*v)
    return (v[0] / norm, v[1] / norm) if norm > _EPS else None


def _segments(points):
    """Segments (x0, y0, x1, y1), un par ligne, d'une suite de points."""
    points = np.asarray(points, dtype=float).reshape(-1, 2)
    return np.hstack([points[:-1], points[1:]])


def _close_pairs(a, b):
    """Indices (i, j) des segments de `a` et de `b` dont les rectangles se touchent, par paquets. `b` est trié en x :
    chaque segment de `a` n'est comparé qu'à ses voisins. Les segments larges de `b` (une ligne qui traverse le
    plateau) sont traités à part : ils élargiraient ce voisinage pour tous les autres."""
    ax0, ax1 = np.minimum(a[:, 0], a[:, 2]) - _EPS, np.maximum(a[:, 0], a[:, 2]) + _EPS
    ay0, ay1 = np.minimum(a[:, 1], a[:, 3]) - _EPS, np.maximum(a[:, 1], a[:, 3]) + _EPS
    bx0, bx1 = np.minimum(b[:, 0], b[:, 2]), np.maximum(b[:, 0], b[:, 2])
    by0, by1 = np.minimum(b[:, 1], b[:, 3]), np.maximum(b[:, 1], b[:, 3])
    widths = bx1 - bx0
    wide = widths > 8 * widths.mean()
    for group in (np.flatnonzero(~wide), np.flatnonzero(wide)):
        if not len(group):
            continue
        group = group[np.argsort(bx0[group])]
        starts = bx0[group]
        low = np.searchsorted(starts, ax0 - widths[group].max())
        counts = np.searchsorted(starts, ax1, "right") - low
        total = np.concatenate([[0], np.cumsum(counts)])
        first = 0
        while first < len(a):
            last = max(first + 1, int(np.searchsorted(total, total[first] + _PAIRS_AT_ONCE, "right")) - 1)
            n = counts[first:last]
            i = np.repeat(np.arange(first, last), n)
            rank = np.arange(len(i)) - np.repeat(total[first:last] - total[first], n)
            j = group[np.repeat(low[first:last], n) + rank]
            near = (bx1[j] >= ax0[i]) & (by1[j] >= ay0[i]) & (by0[j] <= ay1[i])
            yield i[near], j[near]
            first = last


def _crossed(a, b):
    """(i, j, t, s) des croisements des segments de `a` et de `b` : _cross_params pour toutes les paires proches."""
    found = []
    for i, j in _close_pairs(a, b):
        p, q = a[i], b[j]
        d1, d2, w = p[:, 2:] - p[:, :2], q[:, 2:] - q[:, :2], q[:, :2] - p[:, :2]
        den = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]
        crossing = np.abs(den) >= 1e-12
        den = np.where(crossing, den, 1.0)
        t = (w[:, 0] * d2[:, 1] - w[:, 1] * d2[:, 0]) / den
        s = (w[:, 0] * d1[:, 1] - w[:, 1] * d1[:, 0]) / den
        crossing &= (t >= -_EPS) & (t <= 1 + _EPS) & (s >= -_EPS) & (s <= 1 + _EPS)
        found.append((i[crossing], j[crossing], t[crossing], s[crossing]))
    return [np.concatenate(column) for column in zip(*found)] if found else [np.zeros(0, int)] * 2 + [np.zeros(0)] * 2


def _cross_params(p1, p2, p3, p4):
    """(t, s) du croisement des segments [p1 p2] et [p3 p4] (t le long du premier), ou None."""
    d1, d2 = _sub(p2, p1), _sub(p4, p3)
    den = d1[0] * d2[1] - d1[1] * d2[0]
    if abs(den) < 1e-12:
        return None
    w = _sub(p3, p1)
    t = (w[0] * d2[1] - w[1] * d2[0]) / den
    s = (w[0] * d1[1] - w[1] * d1[0]) / den
    if -_EPS <= t <= 1 + _EPS and -_EPS <= s <= 1 + _EPS:
        return t, s
    return None


def pieces(sub):
    """Le sous-tracé en petits segments droits : [(u0, p0, u1, p1)], une droite d'un morceau, une courbe de
    CURVE_SAMPLES."""
    out = []
    for i in range(sub.segment_count()):
        segment = sub.segment(i)
        steps = 1 if segment[1] is None else CURVE_SAMPLES
        prev = segment[0]
        for k in range(1, steps + 1):
            point = point_at(segment, k / steps)
            out.append((i + (k - 1) / steps, prev, i + k / steps, point))
            prev = point
    return out


def polyline(sub):
    """Points du sous-tracé aplati (le premier répété à la fin s'il est fermé)."""
    parts = pieces(sub)
    return [parts[0][1]] + [p[3] for p in parts] if parts else []


def crossings(sub, polylines):
    """Positions u (triées) où `sub` croise l'une des `polylines` (listes de points) ou se recoupe lui-même.
    Les extrémités d'un tracé ouvert n'en sont pas."""
    parts = pieces(sub)
    if not parts:
        return []
    starts = np.array([part[0] for part in parts])
    steps = np.array([part[2] for part in parts]) - starts
    own = np.array([(*part[1], *part[3]) for part in parts], dtype=float)
    found = []
    others = [_segments(line) for line in polylines if len(line) > 1]
    if others:
        i, _j, t, _s = _crossed(own, np.concatenate(others))
        found += (starts[i] + steps[i] * t).tolist()
    i, j, t, s = _crossed(own, own)                     # le sous-tracé se recoupe : morceaux non voisins
    apart = j >= i + 2
    if sub.closed:
        apart &= ~((i == 0) & (j == len(parts) - 1))
    i, j, t, s = i[apart], j[apart], t[apart], s[apart]
    found += (starts[i] + steps[i] * t).tolist() + (starts[j] + steps[j] * s).tolist()
    end = sub.segment_count()
    if not sub.closed:
        found = [u for u in found if _SAME_U < u < end - _SAME_U]
    else:
        found = [u % end for u in found]
    unique = []
    for u in sorted(found):
        if not unique or u - unique[-1] > _SAME_U:
            unique.append(u)
    if sub.closed and len(unique) > 1 and unique[0] + end - unique[-1] <= _SAME_U:
        unique.pop()
    return unique


def piece(sub, u0, u1):
    """Sous-tracé ouvert de u0 à u1 (u1 > u0 ; au-delà de la fin, un tracé fermé repart du début)."""
    count = sub.segment_count()
    nodes = []
    u = u0
    while u < u1 - _EPS:
        i = int(math.floor(u + _EPS)) % count if sub.closed else min(int(math.floor(u + _EPS)), count - 1)
        base = math.floor(u + _EPS) if sub.closed else i
        t0 = u - base
        stop = min(u1, base + 1)
        t1 = stop - base
        segment = sub.segment(i)
        if segment[1] is None:
            p0, p3 = point_at(segment, t0), point_at(segment, t1)
            if not nodes:
                nodes.append(Node(*p0))
            nodes.append(Node(*p3))
        else:
            p0, c1, c2, p3 = sub_curve(segment, t0, t1)
            if not nodes:
                nodes.append(Node(*p0))
            nodes[-1].handle_out = c1
            nodes.append(Node(*p3, handle_in=c2))
        u = stop
    return Subpath(nodes) if len(nodes) >= 2 else None


def trim_bounds(sub, u, cuts):
    """(début, fin) du morceau de `sub` autour de u, entre les croisements `cuts` qui l'encadrent ; pour un
    tracé fermé, la fin peut dépasser segment_count (le morceau passe par le départ). None : tout le sous-tracé
    (pas assez de croisements)."""
    end = sub.segment_count()
    if sub.closed:
        if len(cuts) < 2:
            return None
        before = [c for c in cuts if c <= u]
        after = [c for c in cuts if c > u]
        start = before[-1] if before else cuts[-1] - end
        stop = after[0] if after else cuts[0] + end
        return start, stop
    before = [c for c in cuts if c < u]
    after = [c for c in cuts if c > u]
    return (before[-1] if before else 0.0), (after[0] if after else float(end))


def trim(sub, u, cuts):
    """Ce qui reste de `sub` une fois retiré le morceau autour de u (entre deux croisements `cuts`) : une liste
    de sous-tracés ouverts, vide si tout le sous-tracé part."""
    bounds = trim_bounds(sub, u, cuts)
    if bounds is None:
        return []
    start, stop = bounds
    end = sub.segment_count()
    if sub.closed:
        rest = piece(sub, stop, start + end)
        return [rest] if rest is not None else []
    return [p for p in (piece(sub, 0.0, start) if start > _EPS else None,
                        piece(sub, stop, end) if stop < end - _EPS else None) if p is not None]


def removed_piece(sub, u, cuts):
    """Le morceau que trim() retire (pour l'aperçu), ou le sous-tracé entier."""
    bounds = trim_bounds(sub, u, cuts)
    if bounds is None:
        return sub
    return piece(sub, *bounds)


CUT_GAP_MM = 0.02      # fente laissée par les ciseaux dans un contour fermé (voir break_at)


def break_at(sub, u):
    """Coupe le sous-tracé au paramètre u (ciseaux).

    - tracé ouvert : deux sous-tracés ouverts (gauche et droite de u), ou une liste d'un seul élément
      égal à `sub` si u est trop près d'une extrémité (aucun changement) ;
    - tracé fermé : un seul sous-tracé ouvert, qui part de u et y revient avec une fente de CUT_GAP_MM : un tracé
      dont le dernier point retombe sur le premier est relu comme fermé (bezier_path.path_to_subpaths).

    Les courbes restent des courbes (piece / de Casteljau). Liste vide si le sous-tracé est trop court.
    """
    try:
        end = sub.segment_count()
        if end < 1 or len(sub.nodes) < 2:
            return []
        u = float(u)
        if not sub.closed:
            if u <= _SAME_U or u >= end - _SAME_U:
                return [sub]
            left = piece(sub, 0.0, u)
            right = piece(sub, u, float(end))
            parts = [p for p in (left, right) if p is not None and len(p.nodes) >= 2]
            return parts or [sub]
        i = int(math.floor(u + _EPS)) % end
        a, b = point_at(sub.segment(i), 0.0), point_at(sub.segment(i), 1.0)
        du = min(0.25, CUT_GAP_MM / 2 / max(math.hypot(b[0] - a[0], b[1] - a[1]), _EPS))
        opened = piece(sub, u + du, u + end - du)
        if opened is None or len(opened.nodes) < 2:
            return []
        opened.closed = False
        return [opened]
    except Exception:  # sous-tracé dégénéré (segment nul…) : pas de coupe, le clic des Ciseaux ne fait rien
        return []


def break_mark(sub, u, length_mm=1.5):
    """Petit trait perpendiculaire au sous-tracé en u (aperçu du point de coupe), ou None."""
    try:
        end = sub.segment_count()
        if end < 1:
            return None
        u = min(max(float(u), 0.0), float(end) - 1e-9)
        i = min(int(math.floor(u + _EPS)), end - 1)
        t = u - i
        segment = sub.segment(i)
        point = point_at(segment, t)
        # Tangente approximée sur le segment (droite ou courbe)
        a = point_at(segment, max(0.0, t - 0.02))
        b = point_at(segment, min(1.0, t + 0.02))
        tx, ty = b[0] - a[0], b[1] - a[1]
        norm = math.hypot(tx, ty)
        if norm < _EPS:
            tx, ty = 1.0, 0.0
            norm = 1.0
        nx, ny = -ty / norm, tx / norm
        half = length_mm / 2.0
        p0 = (point[0] - nx * half, point[1] - ny * half)
        p1 = (point[0] + nx * half, point[1] + ny * half)
        return Subpath([Node(*p0), Node(*p1)], closed=False)
    except Exception:  # aperçu seulement : sans repère sur un sous-tracé dégénéré, rien n'est coupé
        return None


def nearest_position(sub, x, y):
    """(u, distance) du point de `sub` le plus proche de (x, y), sur le sous-tracé aplati."""
    best = (0.0, float("inf"))
    for u0, a, u1, b in pieces(sub):
        d = _sub(b, a)
        length2 = d[0] * d[0] + d[1] * d[1]
        t = 0.0 if length2 < 1e-12 else min(1.0, max(0.0, ((x - a[0]) * d[0] + (y - a[1]) * d[1]) / length2))
        dist = math.hypot(a[0] + d[0] * t - x, a[1] + d[1] * t - y)
        if dist < best[1]:
            best = (u0 + (u1 - u0) * t, dist)
    return best


def _ray_hit(origin, direction, polylines):
    """Distance au premier croisement du rayon partant de `origin` avec les `polylines`, ou None."""
    far = (origin[0] + direction[0] * MAX_EXTEND_MM, origin[1] + direction[1] * MAX_EXTEND_MM)
    best = None
    for line in polylines:
        for c, d in zip(line, line[1:]):
            hit = _cross_params(origin, far, c, d)
            if hit is not None and hit[0] * MAX_EXTEND_MM > 1e-4 and (best is None or hit[0] < best):
                best = hit[0]
    return None if best is None else best * MAX_EXTEND_MM


def extend(sub, at_end, polylines):
    """`sub` (ouvert) prolongé, par son bout de fin (`at_end`) ou de départ, dans la direction de son dernier
    segment jusqu'au premier contour des `polylines` rencontré. Une droite est allongée, une courbe reçoit une
    droite à la suite. None : tracé fermé, ou aucun contour dans cette direction."""
    if sub.closed or len(sub.nodes) < 2:
        return None
    nodes = [Node(n.x, n.y, n.handle_in, n.handle_out, n.kind) for n in sub.nodes]
    if not at_end:
        nodes = [Node(n.x, n.y, n.handle_out, n.handle_in, n.kind) for n in reversed(nodes)]
    last, before = nodes[-1], nodes[-2]
    toward = last.handle_in or before.handle_out or (before.x, before.y)
    direction = _unit(_sub((last.x, last.y), toward)) or _unit(_sub((last.x, last.y), (before.x, before.y)))
    if direction is None:
        return None
    distance = _ray_hit((last.x, last.y), direction, polylines)
    if distance is None:
        return None
    tip = (last.x + direction[0] * distance, last.y + direction[1] * distance)
    if last.handle_in is None and before.handle_out is None:
        last.x, last.y = tip                              # une droite : son bout avance
    else:
        nodes.append(Node(*tip))
    if not at_end:
        nodes = [Node(n.x, n.y, n.handle_out, n.handle_in, n.kind) for n in reversed(nodes)]
    return Subpath(nodes)


def corner(sub, i):
    """(nœud précédent, nœud, nœud suivant) si le nœud i est un coin entre deux droites, sinon None."""
    prev, nxt = sub.neighbours(i)
    node = sub.nodes[i]
    if prev is None or nxt is None:
        return None
    if node.handle_in or node.handle_out or prev.handle_out or nxt.handle_in:
        return None
    return prev, node, nxt


def _corner_points(sub, i, distance_of):
    """Points T1, T2 à `distance_of(angle)` du coin i sur ses deux droites, et leurs directions u, v (du coin
    vers les voisins), ou None (pas un coin, droites alignées, ou distance plus longue qu'une des droites)."""
    found = corner(sub, i)
    if found is None:
        return None
    prev, node, nxt = found
    b = (node.x, node.y)
    to_prev, to_next = _sub((prev.x, prev.y), b), _sub((nxt.x, nxt.y), b)
    u, v = _unit(to_prev), _unit(to_next)
    if u is None or v is None:
        return None
    angle = math.acos(max(-1.0, min(1.0, u[0] * v[0] + u[1] * v[1])))
    if angle < 1e-3 or angle > math.pi - 1e-3:
        return None
    d = distance_of(angle)
    if d <= _EPS or d >= min(math.hypot(*to_prev), math.hypot(*to_next)) - 1e-6:
        return None
    return (b[0] + u[0] * d, b[1] + u[1] * d), (b[0] + v[0] * d, b[1] + v[1] * d), u, v, angle


def _replace_node(sub, i, new_nodes):
    nodes = sub.nodes[:i] + new_nodes + sub.nodes[i + 1:]
    return Subpath([Node(n.x, n.y, n.handle_in, n.handle_out, n.kind) for n in nodes], sub.closed)


def fillet(sub, i, radius):
    """`sub` avec le coin du nœud i arrondi d'un arc de rayon `radius` tangent aux deux droites (une courbe de
    Bézier), ou None si ce n'est pas possible (pas un coin entre deux droites, rayon trop grand)."""
    found = _corner_points(sub, i, lambda angle: radius / math.tan(angle / 2))
    if found is None:
        return None
    t1, t2, u, v, angle = found
    k = 4.0 / 3.0 * math.tan((math.pi - angle) / 4) * radius      # poignées d'un arc de cercle
    first = Node(*t1, handle_out=(t1[0] - u[0] * k, t1[1] - u[1] * k), kind="smooth")
    second = Node(*t2, handle_in=(t2[0] - v[0] * k, t2[1] - v[1] * k), kind="smooth")
    return _replace_node(sub, i, [first, second])


def chamfer(sub, i, distance):
    """`sub` avec le coin du nœud i coupé à `distance` mm de part et d'autre, ou None (comme fillet)."""
    found = _corner_points(sub, i, lambda _angle: distance)
    if found is None:
        return None
    return _replace_node(sub, i, [Node(*found[0]), Node(*found[1])])


def bevel_corners(sub, indices):
    """Ceux des nœuds `indices` que bevel() peut couper : un coin entre deux droites."""
    return [i for i in sorted(indices) if _corner_points(sub, i, lambda _angle: 1e-3) is not None]


def bevel(sub, corners, distance, segments=1):
    """Biseau à la façon de Blender : chaque coin de `corners` (voir bevel_corners) est coupé à `distance` mm de
    part et d'autre, par `segments` droites posées sur l'arc tangent (1 : un chanfrein). Une distance trop longue
    est ramenée à la plus grande possible, la même pour tous. Renvoie (sous-tracé, indices des nœuds posés)."""
    chosen, n = set(corners), len(sub.nodes)
    for i in chosen:
        for j in ((i - 1) % n, (i + 1) % n):
            length = math.hypot(sub.nodes[j].x - sub.nodes[i].x, sub.nodes[j].y - sub.nodes[i].y)
            distance = min(distance, 0.999 * (length / 2 if j in chosen else length))     # côté partagé par deux coins
    if not chosen or distance <= 1e-5:
        return sub, sorted(chosen)
    nodes, added = [], []
    for i, node in enumerate(sub.nodes):
        if i not in chosen:
            nodes.append(node)
            continue
        t1, t2, u, v, angle = _corner_points(sub, i, lambda _angle: distance)
        bisector, reach = _unit((u[0] + v[0], u[1] + v[1])), distance / math.cos(angle / 2)
        center = (node.x + bisector[0] * reach, node.y + bisector[1] * reach)
        a, b, sweep = _sub(t1, center), _sub(t2, center), math.pi - angle
        for k in range(segments + 1):
            p, q = (math.sin(sweep * part) / math.sin(sweep) for part in (1 - k / segments, k / segments))
            added.append(len(nodes))
            nodes.append(Node(center[0] + a[0] * p + b[0] * q, center[1] + a[1] * p + b[1] * q))
    return Subpath(nodes, sub.closed), added


def same_shape(sub, other, tolerance=1e-3):
    """Les deux sous-tracés passent-ils par les mêmes nœuds (à `tolerance` mm) ?"""
    return sub.closed == other.closed and len(sub.nodes) == len(other.nodes) and all(
        abs(a.x - b.x) <= tolerance and abs(a.y - b.y) <= tolerance for a, b in zip(sub.nodes, other.nodes))


def family(lines, k):
    """Indices des contours `lines` (polylignes) qui forment une même figure avec le contour k : ceux qui
    l'entourent, ses trous, et de proche en proche les leurs. k en fait partie."""
    def inside(point, line):
        hit = False
        for (x0, y0), (x1, y1) in zip(line, line[1:] + line[:1]):
            if (y0 > point[1]) != (y1 > point[1]) and point[0] < x0 + (point[1] - y0) * (x1 - x0) / (y1 - y0):
                hit = not hit
        return hit

    found, todo = {k}, [k]
    while todo:
        here = lines[todo.pop()]
        for j, line in enumerate(lines):
            if j not in found and here and line and (inside(line[0], here) or inside(here[0], line)):
                found.add(j)
                todo.append(j)
    return found


def corners_applied(sub, operation, value):
    """`sub` avec `operation` (fillet ou chamfer) appliquée à tous ses coins possibles ; None si aucun."""
    result, changed = sub, False
    for i in reversed(range(len(sub.nodes))):
        new = operation(result, i, value)
        if new is not None:
            result, changed = new, True
    return result if changed else None
