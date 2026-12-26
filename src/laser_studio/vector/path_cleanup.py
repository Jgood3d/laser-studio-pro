"""Cleanup of a path, on its subpaths (vector/bezier_nodes.py): simplify, smooth, reverse the direction, choose the
starting point of a contour, close the gaps between almost joined ends. Pure computation, without Qt; each
function returns new subpaths and does not modify those it receives.
"""
import copy
import math

from laser_studio.vector.bezier_nodes import Node, Subpath, can_close, set_kind
from laser_studio.vector.path_edit import polyline

SIMPLIFY_MM = 0.1          # écart toléré par défaut entre le tracé simplifié et l'original
CLOSE_GAP_MM = 0.5         # bouts plus proches que cela : reliés par « Fermer les trous »
SHARP_CORNER_DEG = 135.0   # sous cet angle, un coin reste un coin quand on simplifie une courbe


def _distance_to_segment(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    length2 = dx * dx + dy * dy
    if length2 == 0:
        return math.hypot(p[0] - a[0], p[1] - a[1])
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / length2))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def _douglas_peucker(points, tolerance):
    """Kept points (Ramer-Douglas-Peucker, without recursion): the first, the last and those deviating by more than
    `tolerance` from the straight line that would replace them.

    Args:
        points: (x, y) points, at least one.
        tolerance: allowed deviation in mm.

    Returns:
        The kept points.
    """
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        first, last = stack.pop()
        worst, index = 0.0, None
        for i in range(first + 1, last):
            d = _distance_to_segment(points[i], points[first], points[last])
            if d > worst:
                worst, index = d, i
        if index is not None and worst > tolerance:
            keep[index] = True
            stack += [(first, index), (index, last)]
    return [p for p, kept in zip(points, keep) if kept]


def _angle_deg(prev, here, nxt):
    u = (prev[0] - here[0], prev[1] - here[1])
    v = (nxt[0] - here[0], nxt[1] - here[1])
    nu, nv = math.hypot(*u), math.hypot(*v)
    if nu == 0 or nv == 0:
        return 180.0
    return math.degrees(math.acos(max(-1.0, min(1.0, (u[0] * v[0] + u[1] * v[1]) / (nu * nv)))))


def simplify(sub, tolerance=SIMPLIFY_MM):
    """Fewer nodes, within `tolerance` mm of the original shape. A path that had curves is smoothed again (sharp
    corners remain corners); a straight path remains made of straight lines.

    Args:
        sub: the `Subpath`.
        tolerance: allowed deviation in mm.

    Returns:
        A new `Subpath`.
    """
    points = polyline(sub)
    if len(points) < 3:
        return copy.deepcopy(sub)
    if sub.closed:
        # Fermé : coupé en deux au point le plus loin du départ, pour que les deux moitiés aient un vrai bout.
        far = max(range(len(points)), key=lambda i: math.hypot(points[i][0] - points[0][0],
                                                               points[i][1] - points[0][1]))
        kept = _douglas_peucker(points[:far + 1], tolerance)[:-1] + _douglas_peucker(points[far:], tolerance)[:-1]
    else:
        kept = _douglas_peucker(points, tolerance)
    result = Subpath([Node(x, y) for x, y in kept], sub.closed)
    if any(sub.segment(i)[1] is not None for i in range(sub.segment_count())):
        n = len(result.nodes)
        for i in range(n):
            prev, nxt = result.neighbours(i)
            if prev is None or nxt is None:
                continue
            node = result.nodes[i]
            if _angle_deg((prev.x, prev.y), (node.x, node.y), (nxt.x, nxt.y)) >= SHARP_CORNER_DEG:
                set_kind(result, i, "auto")
    return result


def smooth(sub):
    """All nodes in automatic smoothing: an angular path (freehand drawing, vectorization) becomes a soft curve
    going through the same nodes.

    Args:
        sub: the `Subpath`.

    Returns:
        A smoothed copy.
    """
    result = copy.deepcopy(sub)
    for i in range(len(result.nodes)):
        set_kind(result, i, "auto")
    return result


def reverse(sub):
    """Same path, travelled in the other direction (the laser follows the direction of the contour).

    Args:
        sub: the `Subpath`.

    Returns:
        A new `Subpath`.
    """
    nodes = [Node(n.x, n.y, n.handle_out, n.handle_in, n.kind) for n in reversed(sub.nodes)]
    if sub.closed and nodes:
        nodes = nodes[-1:] + nodes[:-1]          # le départ reste le même nœud
    return Subpath(nodes, sub.closed)


def set_start(sub, i):
    """Closed contour starting at node i (where the laser enters the material). An open path does not change: it
    necessarily starts at one end.

    Args:
        sub: the `Subpath`.
        i: index of the new first node.

    Returns:
        A new `Subpath`.
    """
    result = copy.deepcopy(sub)
    if sub.closed:
        result.nodes = result.nodes[i:] + result.nodes[:i]
    return result


def _chain(subpaths, a, b):
    """Two open paths touched by their ends a and b: (the one that ends there, the one that leaves from there), or
    None.

    Args:
        subpaths: `Subpath` list.
        a: end (subpath, node).
        b: other end.

    Returns:
        (first, second), or None.
    """
    (pa, ia), (pb, ib) = a, b
    first, second = subpaths[pa], subpaths[pb]
    if first.closed or second.closed or ia not in (0, len(first.nodes) - 1) or ib not in (0, len(second.nodes) - 1):
        return None
    return first if ia else reverse(first), reverse(second) if ib else second


def link_ends(subpaths, a, b):
    """A straight line between ends a and b (subpath, node) of open paths: the path closes, or the two become one.
    Return (subpaths, added (subpath, segment)), or None if not possible.

    Args:
        subpaths: `Subpath` list.
        a: end (subpath, node).
        b: other end.

    Returns:
        (subpaths, (subpath, segment)), or None.
    """
    (pa, ia), (pb, ib) = a, b = sorted((a, b))
    if pa == pb:
        sub = copy.deepcopy(subpaths[pa])
        if (ia, ib) != (0, len(sub.nodes) - 1) or not can_close(sub):
            return None
        sub.nodes[0].handle_in = sub.nodes[-1].handle_out = None
        sub.closed = True
        return [sub if p == pa else s for p, s in enumerate(subpaths)], (pa, ib)
    chain = _chain(subpaths, a, b)
    if chain is None:
        return None
    head, tail = copy.deepcopy(chain)
    head.nodes[-1].handle_out = tail.nodes[0].handle_in = None
    joined = Subpath(head.nodes + tail.nodes)
    return [joined if p == pa else s for p, s in enumerate(subpaths) if p != pb], (pa, len(head.nodes) - 1)


def merge_nodes(subpaths, a, b, point):
    """Nodes a and b (subpath, node) merged into a single one, at `point`: two neighbours, or two ends of open paths
    (the path closes, or the two become one). Return (subpaths, key of the node), or None if these nodes cannot
    be joined.

    Args:
        subpaths: `Subpath` list.
        a: node (subpath, node).
        b: other node.
        point: (x, y) of the merged node.

    Returns:
        (subpaths, node key), or None.
    """
    (pa, ia), (pb, ib) = a, b = sorted((a, b))
    first = subpaths[pa]

    def joined(before, after):
        def follow(node, handle):
            return None if handle is None else (handle[0] + point[0] - node.x, handle[1] + point[1] - node.y)
        return Node(*point, handle_in=follow(before, before.handle_in), handle_out=follow(after, after.handle_out))

    if pa != pb:
        chain = _chain(subpaths, a, b)
        if chain is None:
            return None
        head, tail = chain
        merged = Subpath(head.nodes[:-1] + [joined(head.nodes[-1], tail.nodes[0])] + tail.nodes[1:])
        key = (pa, len(head.nodes) - 1)
        return [merged if p == pa else s for p, s in enumerate(subpaths) if p != pb], key
    n, nodes, closed = len(first.nodes), first.nodes, first.closed
    if n < 3 or ia == ib:
        return None
    if ib == ia + 1:
        nodes, key = nodes[:ia] + [joined(nodes[ia], nodes[ib])] + nodes[ib + 1:], (pa, ia)
    elif (ia, ib) == (0, n - 1):
        nodes, key, closed = [joined(nodes[-1], nodes[0])] + nodes[1:-1], (pa, 0), True
    else:
        return None
    merged = Subpath(nodes, closed)
    if closed and len(nodes) < 3 and all(merged.segment(i)[1] is None for i in range(2)):
        if not first.closed:
            return None                            # deux droites qui se replieraient l'une sur l'autre
        merged.closed = False
    return [merged if p == pa else s for p, s in enumerate(subpaths)], key


def _ends(sub):
    first, last = sub.nodes[0], sub.nodes[-1]
    return (first.x, first.y), (last.x, last.y)


def _gap(p, q):
    return math.hypot(p[0] - q[0], p[1] - q[1])


def close_gaps(subpaths, tolerance=CLOSE_GAP_MM):
    """Join the open paths whose ends are less than `tolerance` mm apart (drawing imported in pieces), and close
    those whose two ends meet. Return (subpaths, number of gaps closed).

    Args:
        subpaths: `Subpath` list.
        tolerance: largest gap in mm.

    Returns:
        (subpaths, number of closed gaps).
    """
    done = [copy.deepcopy(s) for s in subpaths if s.closed or len(s.nodes) < 2]
    pieces = [copy.deepcopy(s) for s in subpaths if not s.closed and len(s.nodes) >= 2]
    # Grille des bouts (cases de `tolerance`) : chaque bout trouve ses voisins sans parcourir tous les morceaux.
    cell = max(tolerance, 1e-6)
    grid = {}

    def key(p):
        return int(math.floor(p[0] / cell)), int(math.floor(p[1] / cell))

    for index, sub in enumerate(pieces):
        for at_end, point in enumerate(_ends(sub)):
            grid.setdefault(key(point), []).append((index, at_end))

    def partner(point, used):
        kx, ky = key(point)
        best = None
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for index, at_end in grid.get((kx + dx, ky + dy), ()):
                    if index in used:
                        continue
                    gap = _gap(point, _ends(pieces[index])[at_end])
                    if gap <= tolerance and (best is None or gap < best[0]):
                        best = (gap, index, at_end)
        return best

    used, fixed = set(), 0
    for start in range(len(pieces)):
        if start in used:
            continue
        used.add(start)
        chain = pieces[start]
        for grow_end in (True, False):            # vers l'avant depuis la fin, puis vers l'arrière depuis le début
            while True:
                found = partner(_ends(chain)[1 if grow_end else 0], used)
                if found is None:
                    break
                _gap_mm, index, at_end = found
                used.add(index)
                other = pieces[index]
                if grow_end:
                    tail = reverse(other) if at_end else other          # son bout touché vient en premier
                    chain.nodes[-1].handle_out = tail.nodes[0].handle_out
                    chain.nodes.extend(tail.nodes[1:])
                else:
                    head = other if at_end else reverse(other)          # son bout touché vient en dernier
                    chain.nodes[0].handle_in = head.nodes[-1].handle_in
                    chain.nodes[:0] = head.nodes[:-1]
                fixed += 1
        start_point, end_point = _ends(chain)
        if len(chain.nodes) >= 4 and _gap(start_point, end_point) <= tolerance:
            last = chain.nodes.pop()               # le dernier nœud rejoint le premier (écart < tolérance)
            chain.nodes[0].handle_in = last.handle_in
            chain.closed = True
            fixed += 1
        done.append(chain)
    return done, fixed
