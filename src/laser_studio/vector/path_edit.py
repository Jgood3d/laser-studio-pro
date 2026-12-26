"""Path editing the Fusion way ("Modify"): trim a piece between two crossings, extend an end up to the next contour,
round (fillet) or cut (chamfer) a corner, cut with scissors.

Pure computation, without Qt, on the subpaths of vector/bezier_nodes.py in world coordinates (mm). A position
along a subpath is written u = i + t: segment i, parameter t in [0, 1]. Curves remain curves: a cut piece is cut
with de Casteljau (bezier_nodes.sub_curve).

    cuts = crossings(sub, polylines)             # the u where the subpath crosses the other contours
    trim(sub, u, cuts)                           # what remains once the piece around u is removed
    break_at(sub, u)                             # cuts at u: two open ones, or one open if closed
    break_mark(sub, u)                            # preview stroke perpendicular to the cut point
    fillet(sub, i, 2.0)                          # corner of node i rounded with a 2 mm radius
    bevel(sub, [i], 2.0, segments=4)             # corner cut into 4 straight lines (B key of node editing)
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
    """Segments (x0, y0, x1, y1), one per row, of a series of points."""
    points = np.asarray(points, dtype=float).reshape(-1, 2)
    return np.hstack([points[:-1], points[1:]])


def _close_pairs(a, b):
    """Indices (i, j) of the segments of `a` and of `b` whose rectangles touch, in batches. `b` is sorted on x: each
    segment of `a` is only compared with its neighbours. Wide segments of `b` (a line crossing the bed) are
    handled separately: they would widen that neighbourhood for all the others.

    Args:
        a: segments (n, 4).
        b: segments (m, 4), sorted on x.

    Yields:
        Pairs of index arrays (i, j).
    """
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
    """(i, j, t, s) of the crossings of the segments of `a` and of `b`: _cross_params for all close pairs."""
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
    """(t, s) of the crossing of segments [p1 p2] and [p3 p4] (t along the first), or None."""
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
    """The subpath in small straight segments: [(u0, p0, u1, p1)], a straight line in one piece, a curve in
    CURVE_SAMPLES.

    Args:
        sub: the `Subpath`.

    Returns:
        [(u0, p0, u1, p1), …].
    """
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
    """Points of the flattened subpath (the first repeated at the end if it is closed).

    Args:
        sub: the `Subpath`.

    Returns:
        The points.
    """
    parts = pieces(sub)
    return [parts[0][1]] + [p[3] for p in parts] if parts else []


def crossings(sub, polylines):
    """(Sorted) u positions where `sub` crosses one of the `polylines` (lists of points) or crosses itself. The ends
    of an open path are not included.

    Args:
        sub: the `Subpath`.
        polylines: lists of points.

    Returns:
        Sorted u positions.
    """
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
    """Open subpath from u0 to u1 (u1 > u0; beyond the end, a closed path starts again from the beginning).

    Args:
        sub: the `Subpath`.
        u0: start position.
        u1: end position.

    Returns:
        The open `Subpath`, or None.
    """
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
    """(start, end) of the piece of `sub` around u, between the crossings `cuts` that surround it; for a closed
    path, the end may exceed segment_count (the piece goes through the start). None: the whole subpath (not
    enough crossings).

    Args:
        sub: the `Subpath`.
        u: position.
        cuts: sorted crossings.

    Returns:
        (start, end), or None.
    """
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
    """What remains of `sub` once the piece around u (between two crossings `cuts`) is removed: a list of open
    subpaths, empty if the whole subpath goes.

    Args:
        sub: the `Subpath`.
        u: position of the piece to remove.
        cuts: sorted crossings.

    Returns:
        The remaining subpaths.
    """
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
    """The piece trim() removes (for the preview), or the whole subpath.

    Args:
        sub: the `Subpath`.
        u: position.
        cuts: sorted crossings.

    Returns:
        The removed `Subpath`.
    """
    bounds = trim_bounds(sub, u, cuts)
    if bounds is None:
        return sub
    return piece(sub, *bounds)


CUT_GAP_MM = 0.02      # fente laissée par les ciseaux dans un contour fermé (voir break_at)


def break_at(sub, u):
    """Cut the subpath at parameter u (scissors).

    - open path: two open subpaths (left and right of u), or a single item list equal to `sub` if u is too close
      to an end (no change);
    - closed path: a single open subpath, leaving from u and coming back to it with a slit of CUT_GAP_MM: a path
      whose last point falls back on the first is read back as closed (bezier_path.path_to_subpaths).

    Curves remain curves (piece / de Casteljau). Empty list if the subpath is too short.

    Args:
        sub: the `Subpath`.
        u: position of the cut.

    Returns:
        The resulting subpaths.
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
    """Short stroke perpendicular to the subpath at u (preview of the cut point), or None.

    Args:
        sub: the `Subpath`.
        u: position.
        length_mm: length of the mark.

    Returns:
        The mark `Subpath`, or None.
    """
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
    """(u, distance) of the point of `sub` closest to (x, y), on the flattened subpath.

    Args:
        sub: the `Subpath`.
        x: X in mm.
        y: Y in mm.

    Returns:
        (u, distance).
    """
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
    """Distance to the first crossing of the ray leaving `origin` with the `polylines`, or None."""
    far = (origin[0] + direction[0] * MAX_EXTEND_MM, origin[1] + direction[1] * MAX_EXTEND_MM)
    best = None
    for line in polylines:
        for c, d in zip(line, line[1:]):
            hit = _cross_params(origin, far, c, d)
            if hit is not None and hit[0] * MAX_EXTEND_MM > 1e-4 and (best is None or hit[0] < best):
                best = hit[0]
    return None if best is None else best * MAX_EXTEND_MM


def extend(sub, at_end, polylines):
    """`sub` (open) extended, by its last (`at_end`) or first end, in the direction of its last segment up to the
    first contour of the `polylines` met. A straight line is lengthened, a curve gets a straight line after it.
    None: closed path, or no contour in that direction.

    Args:
        sub: open `Subpath`.
        at_end: extend the last end.
        polylines: contours that stop it.

    Returns:
        A new `Subpath`, or None.
    """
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
    """(previous node, node, next node) if node i is a corner between two straight lines, otherwise None.

    Args:
        sub: the `Subpath`.
        i: node index.

    Returns:
        (previous, node, next), or None.
    """
    prev, nxt = sub.neighbours(i)
    node = sub.nodes[i]
    if prev is None or nxt is None:
        return None
    if node.handle_in or node.handle_out or prev.handle_out or nxt.handle_in:
        return None
    return prev, node, nxt


def _corner_points(sub, i, distance_of):
    """Points T1, T2 at `distance_of(angle)` from corner i on its two straight lines, and their directions u, v
    (from the corner towards the neighbours), or None (not a corner, aligned lines, or distance longer than one
    of the lines).

    Args:
        sub: the `Subpath`.
        i: node index.
        distance_of: distance from the corner according to its angle.

    Returns:
        (T1, T2, u, v, angle), or None.
    """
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
    """`sub` with the corner of node i rounded by an arc of radius `radius` tangent to both straight lines (a Bézier
    curve), or None if not possible (not a corner between two straight lines, radius too large).

    Args:
        sub: the `Subpath`.
        i: node index.
        radius: radius in mm.

    Returns:
        A new `Subpath`, or None.
    """
    found = _corner_points(sub, i, lambda angle: radius / math.tan(angle / 2))
    if found is None:
        return None
    t1, t2, u, v, angle = found
    k = 4.0 / 3.0 * math.tan((math.pi - angle) / 4) * radius      # poignées d'un arc de cercle
    first = Node(*t1, handle_out=(t1[0] - u[0] * k, t1[1] - u[1] * k), kind="smooth")
    second = Node(*t2, handle_in=(t2[0] - v[0] * k, t2[1] - v[1] * k), kind="smooth")
    return _replace_node(sub, i, [first, second])


def chamfer(sub, i, distance):
    """`sub` with the corner of node i cut at `distance` mm on each side, or None (like fillet).

    Args:
        sub: the `Subpath`.
        i: node index.
        distance: distance in mm.

    Returns:
        A new `Subpath`, or None.
    """
    found = _corner_points(sub, i, lambda _angle: distance)
    if found is None:
        return None
    return _replace_node(sub, i, [Node(*found[0]), Node(*found[1])])


def bevel_corners(sub, indices):
    """Those of the nodes `indices` that bevel() can cut: a corner between two straight lines.

    Args:
        sub: the `Subpath`.
        indices: node indices.

    Returns:
        The indices that can be cut.
    """
    return [i for i in sorted(indices) if _corner_points(sub, i, lambda _angle: 1e-3) is not None]


def bevel(sub, corners, distance, segments=1):
    """Blender style bevel: each corner of `corners` (see bevel_corners) is cut at `distance` mm on each side, by
    `segments` straight lines laid on the tangent arc (1: a chamfer). A distance too long is brought back to the
    largest possible, the same for all. Return (subpath, indices of the placed nodes).

    Args:
        sub: the `Subpath`.
        corners: node indices.
        distance: distance in mm.
        segments: lines per corner.

    Returns:
        (subpath, indices of the new nodes).
    """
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
    """Do the two subpaths go through the same nodes (within `tolerance` mm)?

    Args:
        sub: a `Subpath`.
        other: another one.
        tolerance: distance in mm.

    Returns:
        True if they match.
    """
    return sub.closed == other.closed and len(sub.nodes) == len(other.nodes) and all(
        abs(a.x - b.x) <= tolerance and abs(a.y - b.y) <= tolerance for a, b in zip(sub.nodes, other.nodes))


def family(lines, k):
    """Indices of the contours `lines` (polylines) that form a same figure with contour k: those surrounding it, its
    holes, and step by step theirs. k is part of it.

    Args:
        lines: closed polylines.
        k: index of the contour.

    Returns:
        Set of indices.
    """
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
    """`sub` with `operation` (fillet or chamfer) applied to all its possible corners; None if none.

    Args:
        sub: the `Subpath`.
        operation: `fillet` or `chamfer`.
        value: radius or distance in mm.

    Returns:
        A new `Subpath`, or None.
    """
    result, changed = sub, False
    for i in reversed(range(len(sub.nodes))):
        new = operation(result, i, value)
        if new is not None:
            result, changed = new, True
    return result if changed else None
