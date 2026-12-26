"""Geometry of closed contours, without Qt: closing, points, perimeter and starting point.

Functions common to the processing of cuts: holding tabs (`tabs.py`), kerf (`kerf.py`), lead in and lead out arcs
(`lead.py`), perforation (`perforate.py`) and G-Code of the passes (`gcode/vector.py`). A contour is a list of
(x, y) points in mm; it is closed when its last point comes back to the first.
"""
import math

# Écart (mm) sous lequel le dernier point d'un tracé est confondu avec le premier.
CLOSED_TOLERANCE_MM = 0.01


def is_closed(poly, tolerance=CLOSED_TOLERANCE_MM):
    """True if the path comes back to its starting point (at most `tolerance` mm apart).

    Args:
        poly: (x, y) points.
        tolerance: distance in mm.

    Returns:
        True if closed.
    """
    if len(poly) < 3:
        return False
    return math.hypot(poly[0][0] - poly[-1][0], poly[0][1] - poly[-1][1]) <= tolerance


def closed_points(poly):
    """Points of the closed contour, first point repeated at the end, without consecutive duplicate.

    Args:
        poly: (x, y) points, at least one.

    Returns:
        The closed list of tuples.
    """
    pts = [tuple(poly[0])]
    for p in poly[1:]:
        if math.hypot(p[0] - pts[-1][0], p[1] - pts[-1][1]) > 1e-9:
            pts.append(tuple(p))
    if math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) > 1e-9:
        pts.append(pts[0])
    return pts


def perimeter(poly):
    """Length (mm) of the closed contour `poly`.

    Args:
        poly: (x, y) points.

    Returns:
        The length in mm.
    """
    pts = closed_points(poly)
    return sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))


def lerp(a, b, t):
    """Point located at fraction `t` of the segment going from `a` to `b`.

    Args:
        a: (x, y).
        b: (x, y).
        t: fraction.

    Returns:
        (x, y).
    """
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def _restart_on_edge(pts, i, t):
    """The closed contour `pts` (see `closed_points`) restarted from the point located at fraction `t` of its side
    `i`, in the same direction of travel.

    Args:
        pts: closed contour.
        i: index of the side.
        t: fraction of the side.

    Returns:
        The new closed contour.
    """
    start = lerp(pts[i], pts[i + 1], t)
    body = pts[:-1]                                            # sommets sans le point de fermeture répété
    rotated = [start] + [body[(i + 1 + k) % len(body)] for k in range(len(body))] + [start]
    # Départ confondu avec un sommet (t proche de 0 ou de 1) : pas de point en double.
    cleaned = [rotated[0]]
    for q in rotated[1:]:
        if math.hypot(q[0] - cleaned[-1][0], q[1] - cleaned[-1][1]) > 1e-9:
            cleaned.append(q)
    if math.hypot(cleaned[0][0] - cleaned[-1][0], cleaned[0][1] - cleaned[-1][1]) > 1e-9:
        cleaned.append(cleaned[0])
    return cleaned


def restart_at(poly, fraction, snap_edge_mm=1.0):
    """The same closed contour, restarted from another point: the one located at `fraction` (0 to 1) of the
    perimeter from the original start. The path keeps its direction and shape; only the starting (and arrival)
    point changes, so that successive passes do not always start, and end, at the same place (start and arrival
    are the two points receiving the most energy: the head accelerates there, slows down there, and the closing
    point is hit twice).

    If the point falls on a straight side of at least `snap_edge_mm`, the start is brought back to the middle of
    that side (never in a corner, where the head slows down even more and where a lead in arc has no room). On a
    curve made of small sides, the point is taken as is. An open path, or a zero `fraction`, returns the original
    path unchanged.

    Args:
        poly: (x, y) points.
        fraction: share of the perimeter.
        snap_edge_mm: shortest side on which the start moves to the middle.

    Returns:
        The restarted contour, or `poly`.
    """
    if not is_closed(poly):
        return poly
    frac = fraction % 1.0
    if frac <= 1e-9:
        return poly
    pts = closed_points(poly)
    cum = [0.0]
    for i in range(len(pts) - 1):
        cum.append(cum[-1] + math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]))
    total = cum[-1]
    if total <= 0:
        return poly
    target = frac * total
    i = 0
    while i < len(pts) - 2 and cum[i + 1] < target:
        i += 1
    seg = cum[i + 1] - cum[i]
    if seg <= 1e-12:
        return poly
    t = 0.5 if seg >= snap_edge_mm else (target - cum[i]) / seg
    return _restart_on_edge(pts, i, t)


def restart_mid_longest_edge(pts):
    """The closed contour `pts` (see `closed_points`) restarted from the middle of its longest side: a start in the
    middle of a straight side leaves room for the lead in arc on both sides (at the corner of a hole, it would go
    out of the hole).

    Args:
        pts: closed contour.

    Returns:
        The restarted contour.
    """
    n = len(pts) - 1
    i = max(range(n), key=lambda k: math.hypot(pts[k + 1][0] - pts[k][0], pts[k + 1][1] - pts[k][1]))
    return _restart_on_edge(pts, i, 0.5)
