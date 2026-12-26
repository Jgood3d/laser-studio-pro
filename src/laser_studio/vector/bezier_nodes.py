"""Nodes of a path, as in Inkscape: each node has its point and, on either side, a curve handle (or none). A segment
between two nodes is a straight line if neither has a handle on its side, otherwise a cubic Bézier curve (an
absent handle is worth the node point).

Type of a node (`kind`): "cusp" (hard, independent handles), "smooth" (soft, aligned handles), "symmetric"
(aligned and of the same length) or "auto" (automatic smoothing: handles recomputed from the neighbours when one
of them moves). It is not saved: `infer_kinds` deduces it from the shape.

Pure computation, without Qt: the conversion from and to a QPainterPath is in vector/path_ops.py. Coordinates in
mm, in the local coordinates of the path.
"""
import math
from dataclasses import dataclass, field, replace

import numpy as np

KINDS = ("cusp", "smooth", "symmetric", "auto")
_EPS = 1e-9


@dataclass
class Node:
    """A node: its point and its two handles."""
    x: float
    y: float
    handle_in: tuple | None = None       # poignée vers le nœud précédent
    handle_out: tuple | None = None      # poignée vers le nœud suivant
    kind: str = "cusp"


@dataclass
class Subpath:
    """A series of nodes, open or closed."""
    nodes: list = field(default_factory=list)
    closed: bool = False

    def segment_count(self):
        """Number of segments, the closing one included.

        Returns:
            The number of segments.
        """
        n = len(self.nodes)
        return n if self.closed and n > 1 else max(n - 1, 0)

    def neighbours(self, i):
        """(previous node, next node) of i, None at the end of an open path.

        Args:
            i: node index.

        Returns:
            (previous, next).
        """
        n = len(self.nodes)
        prev = self.nodes[i - 1] if i > 0 or self.closed else None
        nxt = self.nodes[(i + 1) % n] if i < n - 1 or self.closed else None
        return prev, nxt

    def segment(self, i):
        """(p0, c1, c2, p3) of the segment starting at node i; c1 and c2 are None for a straight line.

        Args:
            i: index of the start node.

        Returns:
            (p0, c1, c2, p3) as (x, y) tuples.
        """
        a, b = self.nodes[i], self.nodes[(i + 1) % len(self.nodes)]
        if a.handle_out is None and b.handle_in is None:
            return (a.x, a.y), None, None, (b.x, b.y)
        return (a.x, a.y), a.handle_out or (a.x, a.y), b.handle_in or (b.x, b.y), (b.x, b.y)


def point_at(segment, t):
    """Point of the segment at parameter `t` (0 at the start, 1 at the end).

    Args:
        segment: (p0, c1, c2, p3), see `Subpath.segment`.
        t: parameter, 0 to 1.

    Returns:
        (x, y).
    """
    p0, c1, c2, p3 = segment
    if c1 is None:
        return p0[0] + (p3[0] - p0[0]) * t, p0[1] + (p3[1] - p0[1]) * t
    u = 1.0 - t
    a, b, c, d = u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t
    return (a * p0[0] + b * c1[0] + c * c2[0] + d * p3[0],
            a * p0[1] + b * c1[1] + c * c2[1] + d * p3[1])


def nearest_t(segment, x, y, samples=32):
    """(t, distance²) of the point of the segment closest to (x, y): exact projection on a straight line, refined
    sampling on a curve.

    Args:
        segment: (p0, c1, c2, p3).
        x: X of the point.
        y: Y of the point.
        samples: sampling of a curve.

    Returns:
        (t, distance²).
    """
    p0, c1, _c2, p3 = segment
    if c1 is None:
        dx, dy = p3[0] - p0[0], p3[1] - p0[1]
        length2 = dx * dx + dy * dy
        t = 0.0 if length2 < 1e-12 else min(1.0, max(0.0, ((x - p0[0]) * dx + (y - p0[1]) * dy) / length2))
    else:
        def dist2(t):
            px, py = point_at(segment, t)
            return (px - x) ** 2 + (py - y) ** 2
        t = min((i / samples for i in range(samples + 1)), key=dist2)
        step = 1.0 / samples
        for _ in range(20):                 # recherche locale autour du meilleur échantillon
            step /= 2.0
            t = min((max(0.0, t - step), t, min(1.0, t + step)), key=dist2)
    px, py = point_at(segment, t)
    return t, (px - x) ** 2 + (py - y) ** 2


def _lerp(p, q, t):
    return p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t


def split_segment(sub, i, t):
    """Add a node at point t of segment i without changing the shape (de Casteljau for a curve). Return the index of
    the new node.

    Args:
        sub: the `Subpath`, modified in place.
        i: index of the segment.
        t: parameter of the cut, 0 to 1.

    Returns:
        Index of the new node.
    """
    p0, c1, c2, p3 = sub.segment(i)
    a, b = sub.nodes[i], sub.nodes[(i + 1) % len(sub.nodes)]
    if c1 is None:
        node = Node(*_lerp(p0, p3, t))
    else:
        q0, q1, q2 = _lerp(p0, c1, t), _lerp(c1, c2, t), _lerp(c2, p3, t)
        r0, r1 = _lerp(q0, q1, t), _lerp(q1, q2, t)
        node = Node(*_lerp(r0, r1, t), handle_in=r0, handle_out=r1, kind="smooth")
        a.handle_out, b.handle_in = q0, q2
    sub.nodes.insert(i + 1, node)
    return i + 1


def sub_curve(segment, t0, t1):
    """(p0, c1, c2, p3) of the t0 -> t1 portion of the `segment` curve (de Casteljau; t0 > t1 travels it backwards).

    Args:
        segment: (p0, c1, c2, p3) of a curve.
        t0: start parameter.
        t1: end parameter.

    Returns:
        (p0, c1, c2, p3) of the portion.
    """
    if t0 > t1:
        p0, c1, c2, p3 = sub_curve(segment, t1, t0)
        return p3, c2, c1, p0
    p0, c1, c2, p3 = segment
    if t1 < 1.0 - _EPS:                     # garde [0, t1]
        q0, q1, q2 = _lerp(p0, c1, t1), _lerp(c1, c2, t1), _lerp(c2, p3, t1)
        r0, r1 = _lerp(q0, q1, t1), _lerp(q1, q2, t1)
        p0, c1, c2, p3 = p0, q0, r0, _lerp(r0, r1, t1)
        t0 = t0 / t1 if t1 > _EPS else 0.0
    if t0 > _EPS:                           # puis [t0, 1] de ce morceau
        q0, q1, q2 = _lerp(p0, c1, t0), _lerp(c1, c2, t0), _lerp(c2, p3, t0)
        r0, r1 = _lerp(q0, q1, t0), _lerp(q1, q2, t0)
        p0, c1, c2 = _lerp(r0, r1, t0), r1, q2
    return p0, c1, c2, p3


def _curve_points(curves, t):
    """Points of the curves (n, 4, 2) at parameters t (n, k): (n, k, 2)."""
    u = 1.0 - t
    weights = np.stack([u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t], axis=2)
    return weights @ curves


def _curves_through(points, curves, tolerance):
    """[{curve: t}]: for each point, the `curves` passing within `tolerance`, and where (nearest_t, for all points
    at once).

    Args:
        points: (x, y) points.
        curves: (p0, c1, c2, p3) curves.
        tolerance: distance in mm.

    Returns:
        One {curve index: t} dictionary per point.
    """
    found = [{} for _ in points]
    points, curves = np.asarray(points, dtype=float).reshape(-1, 2), np.asarray(curves, dtype=float)
    low, high = curves.min(axis=1) - tolerance, curves.max(axis=1) + tolerance
    for first in range(0, len(points), 500):               # par paquets, pour la mémoire
        block = points[first:first + 500]
        i, k = np.nonzero((block[:, :1] >= low[:, 0]) & (block[:, :1] <= high[:, 0]))
        inside = (block[i, 1] >= low[k, 1]) & (block[i, 1] <= high[k, 1])
        i, k = i[inside], k[inside]
        for start in range(0, len(i), 50_000):
            rows, which = i[start:start + 50_000] + first, k[start:start + 50_000]
            near, targets, every = curves[which], points[rows][:, None], np.arange(len(rows))

            def closest(t):
                return t[every, ((_curve_points(near, t) - targets) ** 2).sum(axis=2).argmin(axis=1)]

            step = 1.0 / 32
            t = closest(np.tile(np.arange(33) * step, (len(rows), 1)))
            for _ in range(20):                            # recherche locale autour du meilleur échantillon
                step /= 2.0
                t = closest(np.stack([np.maximum(0.0, t - step), t, np.minimum(1.0, t + step)], axis=1))
            distance2 = ((_curve_points(near, t[:, None]) - targets) ** 2).sum(axis=(1, 2))
            on = distance2 <= tolerance * tolerance
            for row, curve, value in zip(rows[on].tolist(), which[on].tolist(), t[on].tolist()):
                found[row][curve] = value
    return found


def restore_curves(subpaths, curves, tolerance=0.02):
    """Give their curves back to the flattened `subpaths` (result of a Qt boolean operation, in small straight
    lines): a series of nodes lying on a same curve of `curves` [(p0, c1, c2, p3)…], in one direction, is
    replaced by the portion of that curve. `tolerance`: allowed deviation (mm) of a node from the curve (the
    crossing points computed by Qt are on the small straight lines, not exactly on the curve).

    Args:
        subpaths: `Subpath` list, modified in place.
        curves: original curves (p0, c1, c2, p3).
        tolerance: allowed deviation in mm.

    Returns:
        The same `subpaths`.
    """
    if not curves:
        return subpaths
    all_hits = iter(_curves_through([(node.x, node.y) for sub in subpaths for node in sub.nodes], curves, tolerance))
    for sub in subpaths:
        nodes = sub.nodes
        n = len(nodes)
        hits = [next(all_hits) for _ in nodes]
        if n < 2:
            continue
        kept = [Node(nodes[0].x, nodes[0].y, nodes[0].handle_in, nodes[0].handle_out)]
        i, last = 0, n if sub.closed else n - 1          # segments i -> i + 1
        while i < last:
            j = (i + 1) % n
            common = [k for k in hits[i] if k in hits[j] and abs(hits[i][k] - hits[j][k]) > _EPS]
            if not common:
                kept.append(Node(nodes[j].x, nodes[j].y))
                i += 1
                continue
            k = common[0]
            direction = hits[j][k] > hits[i][k]
            end = i + 1                                   # la portion s'étend tant que t avance dans le même sens
            while end < last:
                b = (end + 1) % n
                t_a, t_b = hits[end % n].get(k), hits[b].get(k)
                if t_a is None or t_b is None or (t_b > t_a) != direction or abs(t_b - t_a) <= _EPS:
                    break
                end += 1
            _p0, c1, c2, _p3 = sub_curve(curves[k], hits[i][k], hits[end % n][k])
            kept[-1].handle_out = c1
            target = nodes[end % n]
            kept.append(Node(target.x, target.y, handle_in=c2))
            i = end
        if sub.closed and len(kept) > 1:                  # le dernier nœud ajouté est le premier, refait le tour
            kept[0].handle_in = kept.pop().handle_in
        sub.nodes = kept
    return subpaths


def move_node(sub, i, x, y):
    """Move node i; its handles follow it. It and its neighbours in automatic smoothing are smoothed again.

    Args:
        sub: the `Subpath`, modified in place.
        i: node index.
        x: new X.
        y: new Y.
    """
    node = sub.nodes[i]
    dx, dy = x - node.x, y - node.y
    node.x, node.y = x, y
    if node.handle_in is not None:
        node.handle_in = (node.handle_in[0] + dx, node.handle_in[1] + dy)
    if node.handle_out is not None:
        node.handle_out = (node.handle_out[0] + dx, node.handle_out[1] + dy)
    n = len(sub.nodes)
    for j in {(i - 1) % n, i, (i + 1) % n}:
        if sub.nodes[j].kind == "auto":
            _auto_smooth(sub, j)


def delete_node(sub, i):
    """Remove node i while keeping the shape, like Inkscape: the curve going through it is replaced by a single
    curve fitted as closely as possible (same start and end, same tangents at the two neighbours). A closed path
    with fewer than three nodes opens, and a path with fewer than two nodes has no reason to exist: returns False
    in that case.

    Args:
        sub: the `Subpath`, modified in place.
        i: node index.

    Returns:
        False if fewer than two nodes remain, True otherwise.
    """
    n = len(sub.nodes)
    interior = sub.closed or 0 < i < n - 1
    if interior and n > 2:
        before, after = sub.segment((i - 1) % n), sub.segment(i)
        if before[1] is not None or after[1] is not None:
            points = [point_at(before, k / 12) for k in range(12)] + [point_at(after, k / 12) for k in range(13)]
            prev, nxt = sub.nodes[(i - 1) % n], sub.nodes[(i + 1) % n]
            t1 = _unit(_sub(before[1], before[0]) if before[1] is not None else _sub(before[3], before[0]))
            t2 = _unit(_sub(after[2], after[3]) if after[2] is not None else _sub(after[0], after[3]))
            c1, c2 = fit_cubic(points, t1, t2)
            prev.handle_out, nxt.handle_in = c1, c2
    del sub.nodes[i]
    if sub.closed and len(sub.nodes) < 3:
        sub.closed = False
    return len(sub.nodes) >= 2


def slide_sides(sub, chosen):
    """{node: sides} where each node of `chosen` can slide along the path: "prev" and "next" for a lone node, the
    outer side only for the ends of a series of chosen nodes (a segment thus slides between its two neighbours),
    none for the middle ones.

    Args:
        sub: the `Subpath`.
        chosen: set of chosen node indices.

    Returns:
        {node index: tuple of sides}.
    """
    n = len(sub.nodes)
    sides = {}
    for i in chosen:
        before, after = sub.neighbours(i)
        sides[i] = tuple(side for side, node, j in (("prev", before, (i - 1) % n), ("next", after, (i + 1) % n))
                         if node is not None and j not in chosen)
    return sides


def slide_node(sub, i, side, t):
    """Node i advances by share t (0 to 1) of the segment on its side `side` ("prev" or "next"), on the segment
    itself. A smooth node keeps the shape of the curve as well as possible; a corner moves with its angle. The
    index of the node does not change.

    Args:
        sub: the `Subpath`, modified in place.
        i: node index.
        side: "prev" or "next".
        t: share of the segment, 0 to 1.
    """
    if t <= 0:
        return
    closed, old, n = sub.closed, sub.nodes[i], len(sub.nodes)
    end = not closed and i in (0, n - 1)
    if side == "next":
        new, gone = sub.nodes[split_segment(sub, i, t)], i
    else:
        new, gone = sub.nodes[split_segment(sub, (i - 1) % n, 1.0 - t)], i + 1 if i else 0
    far = "handle_in" if side == "next" else "handle_out"
    if end or old.kind == "cusp":
        handle = None if end else getattr(old, far)
        setattr(new, far, None if handle is None else (handle[0] + new.x - old.x, handle[1] + new.y - old.y))
        new.kind = "cusp"
        del sub.nodes[gone]
    else:
        new.kind = "smooth"
        delete_node(sub, gone)
        sub.closed = closed                       # delete_node ouvre un contour de deux nœuds
    if side == "prev" and i == 0:
        sub.nodes.insert(0, sub.nodes.pop())      # posé sur le dernier segment : il reste le départ


def delete_segments(sub, indices):
    """Subpaths remaining when segments `indices` are removed from `sub` (segment i: from node i to the next one): a
    closed contour opens there, an open path is cut into pieces there. A piece reduced to a single node
    disappears, and the handles turned towards a removed segment too.

    Args:
        sub: the `Subpath`.
        indices: segment indices to remove; out of range ones are ignored.

    Returns:
        The remaining subpaths.
    """
    n = len(sub.nodes)
    removed = {i for i in indices if 0 <= i < sub.segment_count()}
    if not removed:
        return [sub]
    order = list(range(n))
    if sub.closed:          # on part juste après un segment retiré : le contour se lit alors comme un tracé ouvert
        first = min(removed)
        order = [(first + 1 + k) % n for k in range(n)]
    pieces, current = [], []
    for k, i in enumerate(order):
        current.append(i)
        if k == n - 1 or i in removed:
            pieces.append(current)
            current = []
    result = []
    for piece in pieces:
        if len(piece) < 2:
            continue
        nodes = [replace(sub.nodes[i]) for i in piece]
        nodes[0].handle_in = None
        nodes[-1].handle_out = None
        result.append(Subpath(nodes, closed=False))
    return result


def _sub(p, q):
    return p[0] - q[0], p[1] - q[1]


def _unit(v):
    length = math.hypot(*v)
    return (0.0, 0.0) if length < _EPS else (v[0] / length, v[1] / length)


def fit_cubic(points, t1, t2, iterations=10):
    """Handles (c1, c2) of the cubic that leaves points[0] in direction t1, arrives at points[-1] from direction t2
    (unit vector towards the inside of the curve) and passes as close as possible to the other points: least
    squares on the length of both handles (Schneider's method), then readjustment of the parameters. The
    readjustment may drift away when a single curve cannot follow the points: the best one is kept.

    Args:
        points: (x, y) points to follow.
        t1: unit tangent at the start.
        t2: unit tangent at the end, towards the inside.
        iterations: parameter readjustments.

    Returns:
        (c1, c2).
    """
    p0, p3 = points[0], points[-1]
    chord = math.hypot(*_sub(p3, p0))
    lengths = [0.0]
    for a, b in zip(points, points[1:]):
        lengths.append(lengths[-1] + math.hypot(*_sub(b, a)))
    total = lengths[-1] or 1.0
    params = [length / total for length in lengths]

    def handles(a1, a2):
        return (p0[0] + t1[0] * a1, p0[1] + t1[1] * a1), (p3[0] + t2[0] * a2, p3[1] + t2[1] * a2)

    best = handles(chord / 3.0, chord / 3.0)
    best_error = sum(nearest_t((p0, *best, p3), px, py)[1] for px, py in points)
    for _ in range(iterations):
        c11 = c12 = c22 = x1 = x2 = 0.0
        for (px, py), u in zip(points, params):
            b0, b1, b2, b3 = (1 - u) ** 3, 3 * u * (1 - u) ** 2, 3 * u * u * (1 - u), u ** 3
            a_1, a_2 = (t1[0] * b1, t1[1] * b1), (t2[0] * b2, t2[1] * b2)
            rx = px - (b0 + b1) * p0[0] - (b2 + b3) * p3[0]
            ry = py - (b0 + b1) * p0[1] - (b2 + b3) * p3[1]
            c11 += a_1[0] * a_1[0] + a_1[1] * a_1[1]
            c12 += a_1[0] * a_2[0] + a_1[1] * a_2[1]
            c22 += a_2[0] * a_2[0] + a_2[1] * a_2[1]
            x1 += a_1[0] * rx + a_1[1] * ry
            x2 += a_2[0] * rx + a_2[1] * ry
        det = c11 * c22 - c12 * c12
        if abs(det) < _EPS:
            break
        a1, a2 = (x1 * c22 - x2 * c12) / det, (c11 * x2 - c12 * x1) / det
        if a1 <= _EPS or a2 <= _EPS:                     # ajustement dégénéré : on garde la meilleure
            break
        candidate = handles(a1, a2)
        fits = [nearest_t((p0, *candidate, p3), px, py) for px, py in points]
        error = sum(d for _t, d in fits)
        if error < best_error:
            best, best_error = candidate, error
        params = [t for t, _d in fits]
    return best


# -- types de nœud et poignées ------------------------------------------------------------------------------

def _tangents(sub, i):
    """Directions (towards the previous node, towards the next one) at node i: its handle, otherwise the neighbour
    (straight line).

    Args:
        sub: the `Subpath`.
        i: node index.

    Returns:
        (back, ahead) vectors, None at the end of an open path.
    """
    node = sub.nodes[i]
    prev, nxt = sub.neighbours(i)
    back = node.handle_in or ((prev.x, prev.y) if prev else None)
    ahead = node.handle_out or ((nxt.x, nxt.y) if nxt else None)
    return (None if back is None else _sub(back, (node.x, node.y)),
            None if ahead is None else _sub(ahead, (node.x, node.y)))


def infer_kinds(sub, tolerance=1e-3):
    """Type of each node from its shape: smooth if its two tangents are opposite (and it has at least one handle),
    symmetric if in addition its two handles have the same length, hard otherwise.

    Args:
        sub: the `Subpath`, modified in place.
        tolerance: relative tolerance of the alignment.
    """
    for i, node in enumerate(sub.nodes):
        node.kind = "cusp"
        back, ahead = _tangents(sub, i)
        if back is None or ahead is None or (node.handle_in is None and node.handle_out is None):
            continue
        u, v = _unit(back), _unit(ahead)
        if abs(u[0] * v[1] - u[1] * v[0]) < tolerance and u[0] * v[0] + u[1] * v[1] < 0:
            node.kind = "smooth"
            if node.handle_in and node.handle_out and abs(math.hypot(*back) - math.hypot(*ahead)) < tolerance * (
                    1.0 + math.hypot(*back)):
                node.kind = "symmetric"


def set_kind(sub, i, kind):
    """Change the type of node i. Smooth or symmetric: its handles are aligned (average direction, lengths kept, or
    their average in symmetric); an absent handle is created at a third of the segment, which becomes a curve, as
    in Inkscape.

    Args:
        sub: the `Subpath`, modified in place.
        i: node index.
        kind: "cusp", "smooth", "symmetric" or "auto".
    """
    node = sub.nodes[i]
    node.kind = kind
    if kind == "auto":
        _auto_smooth(sub, i)
        return
    if kind == "cusp":
        return
    prev, nxt = sub.neighbours(i)
    here = (node.x, node.y)
    back, ahead = _tangents(sub, i)
    if back is None and ahead is None:
        return
    if back is None or ahead is None:
        direction = _unit(ahead) if back is None else _unit(_sub(here, _add(here, back)))
    else:
        u, v = _unit(back), _unit(ahead)
        direction = _unit((v[0] - u[0], v[1] - u[1]))
    length_in = (math.hypot(*_sub(node.handle_in, here)) if node.handle_in
                 else math.hypot(*_sub((prev.x, prev.y), here)) / 3.0 if prev else 0.0)
    length_out = (math.hypot(*_sub(node.handle_out, here)) if node.handle_out
                  else math.hypot(*_sub((nxt.x, nxt.y), here)) / 3.0 if nxt else 0.0)
    if kind == "symmetric" and prev and nxt:
        length_in = length_out = (length_in + length_out) / 2.0
    if prev:
        node.handle_in = (here[0] - direction[0] * length_in, here[1] - direction[1] * length_in)
    if nxt:
        node.handle_out = (here[0] + direction[0] * length_out, here[1] + direction[1] * length_out)


def _auto_smooth(sub, i):
    """Inkscape's automatic smoothing: handles aligned on the bisector of the directions of the neighbours, each at
    a third of the distance to its neighbour (the current handles are ignored).

    Args:
        sub: the `Subpath`, modified in place.
        i: node index.
    """
    node = sub.nodes[i]
    here = (node.x, node.y)
    prev, nxt = sub.neighbours(i)
    to_prev = _sub((prev.x, prev.y), here) if prev else None
    to_next = _sub((nxt.x, nxt.y), here) if nxt else None
    if to_prev and to_next:
        u, v = _unit(to_prev), _unit(to_next)
        direction = _unit((v[0] - u[0], v[1] - u[1]))
    elif to_prev or to_next:
        direction = _unit(to_next) if to_next else _unit((-to_prev[0], -to_prev[1]))
    else:
        return
    if to_prev:
        length = math.hypot(*to_prev) / 3.0
        node.handle_in = (here[0] - direction[0] * length, here[1] - direction[1] * length)
    if to_next:
        length = math.hypot(*to_next) / 3.0
        node.handle_out = (here[0] + direction[0] * length, here[1] + direction[1] * length)


def _add(p, v):
    return p[0] + v[0], p[1] + v[1]


def move_handle(sub, i, side, x, y):
    """Place handle `side` ("in" or "out") of node i at (x, y). Smooth node: the other handle stays aligned (its
    length kept); symmetric: it is its reflection. Hard: it does not move. A node in automatic smoothing becomes
    smooth.

    Args:
        sub: the `Subpath`, modified in place.
        i: node index.
        side: "in" or "out".
        x: new X of the handle.
        y: new Y of the handle.
    """
    node = sub.nodes[i]
    if node.kind == "auto":
        node.kind = "smooth"                 # tirée à la main, comme dans Inkscape
    setattr(node, f"handle_{side}", (x, y))
    other = "out" if side == "in" else "in"
    if node.kind == "cusp" or getattr(node, f"handle_{other}") is None:
        return
    v = (x - node.x, y - node.y)
    length = math.hypot(*v)
    if length < _EPS:
        return
    if node.kind == "smooth":
        keep = math.hypot(*_sub(getattr(node, f"handle_{other}"), (node.x, node.y)))
        v = (v[0] / length * keep, v[1] / length * keep)
    setattr(node, f"handle_{other}", (node.x - v[0], node.y - v[1]))


def drawn_subpath(points, smooth):
    """Open subpath going through `points` [(x, y)…]: straight lines, or smoothed curve (`smooth`, nodes in
    automatic smoothing) as drawn by the Curve and Stroke tools of the editor.

    Args:
        points: (x, y) points.
        smooth: draw a smoothed curve.

    Returns:
        The `Subpath`.
    """
    sub = Subpath([Node(x, y) for x, y in points])
    for i in range(len(sub.nodes)) if smooth else ():
        set_kind(sub, i, "auto")
    return sub


def can_close(sub):
    """Can the open subpath be closed? It takes 3 nodes, or 2 linked by a curve.

    Args:
        sub: the `Subpath`.

    Returns:
        True if it can be closed.
    """
    n = len(sub.nodes)
    return not sub.closed and (n >= 3 or n == 2 and sub.segment(0)[1] is not None)


def close_subpaths(subpaths):
    """Close the open subpaths (the last node is linked to the first); returns true if one was. A curve closes as a
    curve: its two ends switch to automatic smoothing; a straight path closes with a straight line.

    Args:
        subpaths: `Subpath` list, modified in place.

    Returns:
        True if one was closed.
    """
    closed = False
    for sub in subpaths:
        if not can_close(sub):
            continue
        sub.closed = closed = True
        for i in (0, len(sub.nodes) - 1):
            node = sub.nodes[i]
            if node.handle_in is not None or node.handle_out is not None:
                set_kind(sub, i, "auto")
    return closed


def set_segment(sub, i, curve):
    """The segment starting at node i becomes a straight line (`curve` false: handles removed) or a curve (handles
    at a third of the line, the shape does not change yet).

    Args:
        sub: the `Subpath`, modified in place.
        i: index of the segment.
        curve: True for a curve, False for a straight line.
    """
    a, b = sub.nodes[i], sub.nodes[(i + 1) % len(sub.nodes)]
    if not curve:
        a.handle_out = b.handle_in = None
    elif a.handle_out is None and b.handle_in is None:
        a.handle_out = (a.x + (b.x - a.x) / 3.0, a.y + (b.y - a.y) / 3.0)
        b.handle_in = (b.x - (b.x - a.x) / 3.0, b.y - (b.y - a.y) / 3.0)


# -- sauvegarde (projet JSON) ----------------------------------------------------------------------------

def to_data(subpaths):
    """`[{"closed": bool, "nodes": [[x, y, in, out], …]}, …]`, in and out being `[x, y]` or None.

    Args:
        subpaths: `Subpath` list.

    Returns:
        JSON serializable list.
    """
    def handle(h):
        return None if h is None else [h[0], h[1]]
    return [{"closed": sub.closed, "nodes": [[n.x, n.y, handle(n.handle_in), handle(n.handle_out)]
                                             for n in sub.nodes]} for sub in subpaths]


def from_data(data):
    """Subpaths rebuilt from the saved data.

    Args:
        data: list made by `to_data`.

    Returns:
        The `Subpath` list.
    """
    def handle(h):
        return None if h is None else (float(h[0]), float(h[1]))
    return [Subpath([Node(float(x), float(y), handle(h_in), handle(h_out)) for x, y, h_in, h_out in sub["nodes"]],
                    bool(sub.get("closed")))
            for sub in data]


# -- arcs tangents (outil Trait, touche A) -------------------------------------------------------------------

def tangent_arc(p0, direction, p1):
    """Circular arc leaving `p0` tangent to `direction` and arriving at `p1`: [(c1, c2, end)] as cubic Bézier curves
    (one per quarter turn at most), and the arrival direction. A straight line (no curve) if `p1` is in the
    extension of `direction`.

    Args:
        p0: start (x, y).
        direction: tangent vector at the start.
        p1: end (x, y).

    Returns:
        (curves [(c1, c2, end), …], arrival direction).
    """
    tx, ty = _unit(direction)
    cx, cy = p1[0] - p0[0], p1[1] - p0[1]
    chord = math.hypot(cx, cy)
    phi = math.atan2(tx * cy - ty * cx, tx * cx + ty * cy)       # angle de la tangente à la corde
    if chord < _EPS or abs(math.sin(phi)) < 1e-6 or abs(phi) > math.pi - 1e-3:
        return [], (cx, cy)
    radius = chord / (2 * abs(math.sin(phi)))
    side = 1.0 if phi > 0 else -1.0
    center = (p0[0] - side * ty * radius, p0[1] + side * tx * radius)
    sweep = 2 * phi
    pieces = max(1, math.ceil(abs(sweep) / (math.pi / 2)))
    step = sweep / pieces
    handle = 4.0 / 3.0 * math.tan(abs(step) / 4) * radius
    start = math.atan2(p0[1] - center[1], p0[0] - center[0])
    out = []
    for k in range(pieces):
        a0, a1 = start + k * step, start + (k + 1) * step
        q0 = (center[0] + radius * math.cos(a0), center[1] + radius * math.sin(a0))
        q1 = (center[0] + radius * math.cos(a1), center[1] + radius * math.sin(a1))
        if k == pieces - 1:
            q1 = (p1[0], p1[1])
        t0 = (-math.sin(a0) * side, math.cos(a0) * side)
        t1 = (-math.sin(a1) * side, math.cos(a1) * side)
        out.append(((q0[0] + t0[0] * handle, q0[1] + t0[1] * handle),
                     (q1[0] - t1[0] * handle, q1[1] - t1[1] * handle), q1))
    end_angle = start + sweep
    return out, (-math.sin(end_angle) * side, math.cos(end_angle) * side)


def polyline_with_arcs(points, arcs):
    """Open subpath through `points` [(x, y)…]: straight lines, except the arriving segments at indices `arcs`,
    which are arcs tangent to the previous segment (the first segment stays straight: it has no tangent).

    Args:
        points: (x, y) points.
        arcs: indices of the points reached by an arc.

    Returns:
        The open `Subpath`.
    """
    sub = Subpath([Node(*points[0])] if points else [])
    direction = None
    for i in range(1, len(points)):
        p0, p1 = points[i - 1], points[i]
        pieces, end_direction = tangent_arc(p0, direction, p1) if i in arcs and direction else ([], None)
        if not pieces:
            sub.nodes.append(Node(*p1))
            direction = (p1[0] - p0[0], p1[1] - p0[1])
            continue
        for c1, c2, end in pieces:
            sub.nodes[-1].handle_out = c1
            sub.nodes.append(Node(end[0], end[1], handle_in=c2))
        direction = end_direction
    return sub
