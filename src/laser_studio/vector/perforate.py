"""Perforation (dashed cut), without Qt.

A layer in Perforation mode cuts its path by strokes separated by gaps: the strokes of `dash` mm, the gaps of
`gap` mm. The material stays held by the gaps: fold line, tear line, part that must stay attached.

The pattern is fitted to the length of the path to end exactly:
  * closed path: a whole number of periods (stroke + gap), so the last gap joins the first stroke without a
    stroke cut in two or a doubled gap;
  * open path: it starts and ends with a stroke, with a whole number of strokes.
The requested lengths are scaled (by at most half a period) so that the pattern fits; their stroke / gap ratio is
preserved. A path shorter than a stroke is cut entirely.
"""
import math

from laser_studio.vector.contour import closed_points, is_closed

_EPS = 1e-9


def _cumulative(pts):
    cum = [0.0]
    for i in range(len(pts) - 1):
        cum.append(cum[-1] + math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]))
    return cum


def _slice(pts, cum, a, b):
    """Points of the path between curvilinear abscissas a < b."""
    out = []
    for i in range(len(pts) - 1):
        s0, s1 = cum[i], cum[i + 1]
        if s1 <= a or s0 >= b or s1 - s0 <= _EPS:
            continue
        lo, hi = max(a, s0), min(b, s1)
        t_lo, t_hi = (lo - s0) / (s1 - s0), (hi - s0) / (s1 - s0)
        p_lo = (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t_lo, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t_lo)
        p_hi = (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t_hi, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t_hi)
        if not out:
            out.append(p_lo)
        out.append(p_hi)
    return out


def pattern(length, dash, gap, closed):
    """(number of strokes, fitted stroke, fitted gap) of a path of `length` mm; (1, length, 0.0) when the path fits
    in a single stroke (or if the settings make no sense).

    Args:
        length: path length in mm.
        dash: cut stroke in mm.
        gap: space in mm.
        closed: closed path.

    Returns:
        (number, stroke, gap).
    """
    if length <= 0 or dash <= 0 or gap <= 0:
        return 1, length, 0.0
    if closed:
        n = max(1, int(length / (dash + gap) + 0.5))
        scale = length / (n * (dash + gap))
    else:
        if length <= dash:
            return 1, length, 0.0
        n = max(1, int((length + gap) / (dash + gap) + 0.5))
        if n == 1:
            return 1, length, 0.0
        scale = length / (n * dash + (n - 1) * gap)
    return n, dash * scale, gap * scale


def dashes(poly, dash, gap):
    """Strokes to cut from a perforated path: list of paths (lists of points), in the direction of the path. A path
    fitting in a single stroke, or zero settings, give `[poly]` unchanged.

    Args:
        poly: (x, y) points.
        dash: cut stroke in mm.
        gap: space in mm.

    Returns:
        The list of strokes.
    """
    if len(poly) < 2 or dash <= 0 or gap <= 0:
        return [poly]
    closed = is_closed(poly)
    pts = closed_points(poly) if closed else [tuple(p) for p in poly]
    cum = _cumulative(pts)
    length = cum[-1]
    n, d, g = pattern(length, dash, gap, closed)
    if n == 1 and g == 0.0 and not closed:
        return [poly]
    out = []
    for k in range(n):
        start = k * (d + g)
        run = _slice(pts, cum, start, min(start + d, length))
        if len(run) >= 2:
            out.append(run)
    return out or [poly]


def perforate(polygons, dash, gap):
    """All the paths of `polygons` dashed: (new paths, number of strokes).

    Args:
        polygons: lists of points.
        dash: cut stroke in mm.
        gap: space in mm.

    Returns:
        (paths, number of strokes).
    """
    result = []
    for poly in polygons:
        result.extend(dashes(poly, dash, gap))
    return result, len(result)
