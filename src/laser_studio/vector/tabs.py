"""Holding tabs (micro joints) of cuts, without Qt.

A tab is a short section of the contour that the laser does not cut: the part stays attached to the plate until
the end of the job, then comes off with one gesture (a stroke of a cutter or pliers). Without a tab, a detached
part may move, tip or fall into the honeycomb, and the laser passing afterwards burns it or moves it.

Rules:
  * only CLOSED contours are concerned (an open path encloses no part);
  * `count` tabs, spread at equal distance along the contour; the width `width` (mm) is measured along the path;
  * a contour too short to carry its tabs keeps fewer (see `effective_count`), or even none: it is preferable to
    cut a small part completely rather than leave it held by a tab wider than what remains cut;
  * the result is the list of sections TO CUT (tabs are excluded from it);
  * tabs may also be placed with the mouse (Modify › Tab tool): `manual_centres` finds those of a contour,
    `cut_runs_at` cuts between them; they then replace the spread tabs of that contour.
"""
import math

from laser_studio.vector.contour import closed_points, is_closed, lerp

# Longueur minimale de coupe (en nombre de largeurs de pont) entre deux ponts : en dessous, les ponts se
# touchent presque et la pièce n'est plus vraiment découpée.
MIN_CUT_RUN_FACTOR = 2.0


def effective_count(total_length, count, width):
    """Number of tabs actually placed on a contour of length `total_length`.

    Each cut section between two tabs must be at least MIN_CUT_RUN_FACTOR times the width of a tab. Return 0 when
    even a single tab does not respect this rule (small part) or when the settings make no sense (zero number or
    width).

    Args:
        total_length: contour length in mm.
        count: requested tabs.
        width: tab width in mm.

    Returns:
        Number of tabs.
    """
    if count <= 0 or width <= 0 or total_length <= 0:
        return 0
    # N ponts : N tronçons coupés de (total_length / N - width) chacun.
    n = int(count)
    while n >= 1 and total_length / n - width < MIN_CUT_RUN_FACTOR * width:
        n -= 1
    return max(n, 0)


def _slice(pts2, cum2, a, b):
    """Points of the path between curvilinear abscissas a < b ("doubled" path: the contour twice in a row, to be
    able to go through the starting point without special case).

    Args:
        pts2: points of the doubled contour.
        cum2: their abscissas.
        a: start abscissa.
        b: end abscissa.

    Returns:
        The points.
    """
    out = []
    n = len(pts2)
    for i in range(n - 1):
        s0, s1 = cum2[i], cum2[i + 1]
        if s1 <= a or s0 >= b or s1 - s0 <= 1e-12:
            continue
        lo, hi = max(a, s0), min(b, s1)
        p_lo = lerp(pts2[i], pts2[i + 1], (lo - s0) / (s1 - s0))
        p_hi = lerp(pts2[i], pts2[i + 1], (hi - s0) / (s1 - s0))
        if not out:
            out.append(p_lo)
        out.append(p_hi)
    return out


def cut_runs(poly, count, width, offset_fraction=0.5):
    """Sections TO CUT of a closed contour on which `count` tabs of `width` mm are placed.

    Return a list of paths (lists of (x, y) points), in the direction of the contour. If no tab can be placed
    (open path, contour too short, zero settings), returns `[poly]`: the original path, unchanged.

    offset_fraction: places the centre of the first tab at this fraction of the gap between two tabs (0.5: tabs
    centred between the starting point and the next, hence never on the starting point of the path).

    Args:
        poly: contour.
        count: number of tabs.
        width: tab width in mm.
        offset_fraction: position of the first tab.

    Returns:
        The paths to cut.
    """
    if not is_closed(poly):
        return [poly]
    pts = closed_points(poly)
    cum = [0.0]
    for i in range(len(pts) - 1):
        cum.append(cum[-1] + math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]))
    total = cum[-1]
    n = effective_count(total, count, width)
    if n == 0:
        return [poly]

    # Le contour deux fois de suite : un tronçon qui passe par le point de départ n'est plus un cas à part.
    pts2 = pts[:-1] + pts
    cum2 = cum[:-1] + [c + total for c in cum]
    pitch = total / n
    runs = []
    for k in range(n):
        centre = (k + offset_fraction) * pitch
        start = centre + width / 2.0            # fin du pont k
        end = centre + pitch - width / 2.0      # début du pont k + 1
        run = _slice(pts2, cum2, start, end)
        if len(run) >= 2:
            runs.append(run)
    return runs or [poly]


# Un pont posé à la souris appartient au contour qui passe à moins de cela (le kerf déplace un peu le contour).
MANUAL_SNAP_MM = 1.0


def _lengths(poly):
    pts = closed_points(poly)
    cum = [0.0]
    for i in range(len(pts) - 1):
        cum.append(cum[-1] + math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]))
    return pts, cum


def position_on(poly, point):
    """(curvilinear abscissa, distance) of the point of the closed contour `poly` closest to `point`.

    Args:
        poly: closed contour.
        point: (x, y).

    Returns:
        (abscissa, distance).
    """
    pts, cum = _lengths(poly)
    best = (0.0, float("inf"))
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        dx, dy = x1 - x0, y1 - y0
        length2 = dx * dx + dy * dy
        t = 0.0 if length2 < 1e-12 else min(1.0, max(0.0, ((point[0] - x0) * dx + (point[1] - y0) * dy) / length2))
        dist = math.hypot(x0 + dx * t - point[0], y0 + dy * t - point[1])
        if dist < best[1]:
            best = (cum[i] + (cum[i + 1] - cum[i]) * t, dist)
    return best


def manual_centres(poly, points, snap=MANUAL_SNAP_MM):
    """(Sorted) abscissas of the tabs placed with the mouse (`points`, (x, y) in mm) that fall on this closed
    contour.

    Args:
        poly: contour.
        points: (x, y) tabs placed by hand.
        snap: distance in mm.

    Returns:
        Sorted abscissas.
    """
    if not is_closed(poly):
        return []
    found = (position_on(poly, point) for point in points)
    return sorted(s for s, dist in found if dist <= snap)


def cut_runs_at(poly, centres, width):
    """Sections TO CUT of a closed contour whose tabs, `width` mm wide, are centred at abscissas `centres` (sorted);
    `[poly]` if there are none. Two tabs too close merge into one.

    Args:
        poly: closed contour.
        centres: sorted abscissas of the tabs.
        width: tab width in mm.

    Returns:
        The paths to cut.
    """
    if not centres or not is_closed(poly) or width <= 0:
        return [poly]
    pts, cum = _lengths(poly)
    total = cum[-1]
    pts2 = pts[:-1] + pts
    cum2 = cum[:-1] + [c + total for c in cum]
    runs = []
    for k, centre in enumerate(centres):
        following = centres[k + 1] if k + 1 < len(centres) else centres[0] + total
        start, end = centre + width / 2.0, following - width / 2.0
        if end - start > 1e-6:
            run = _slice(pts2, cum2, start, end)
            if len(run) >= 2:
                runs.append(run)
    return runs or [poly]
