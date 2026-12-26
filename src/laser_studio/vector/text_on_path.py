"""Text along any path: position and rotation of each letter (without Qt).

Coordinates: mathematical, Y upwards, in mm. The path is a series of points (polyline); the caller obtains it by
flattening the contour of an existing object (circle, ellipse, curve, rectangle...).

The text reads in the direction of the path, the baseline on it, the top of the letters to the LEFT of the
direction of travel. For a closed contour oriented clockwise (see `orient_path`), it is therefore text outside,
read clockwise. Reversing the direction (`reverse`) puts the text on the other side of the stroke.
"""
import math

CLOSE_TOL_MM = 0.02


def is_closed(points, tol=CLOSE_TOL_MM):
    """True if the first and last points coincide (closed contour).

    Args:
        points: (x, y) points.
        tol: distance in mm.

    Returns:
        True if closed.
    """
    return len(points) > 2 and math.hypot(points[0][0] - points[-1][0], points[0][1] - points[-1][1]) <= tol


def signed_area(points):
    """Signed area (shoelace formula): > 0 for a counterclockwise contour with Y upwards.

    Args:
        points: (x, y) points.

    Returns:
        The area.
    """
    area = 0.0
    n = len(points)
    for i in range(n):
        x1, y1 = points[i]
        x2, y2 = points[(i + 1) % n]
        area += x1 * y2 - x2 * y1
    return area / 2.0


def _cumulative(points):
    cum = [0.0]
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        cum.append(cum[-1] + math.hypot(x2 - x1, y2 - y1))
    return cum


def path_length(points):
    """Length of a broken line, 0 with fewer than two points.

    Args:
        points: (x, y) points.

    Returns:
        The length.
    """
    return _cumulative(points)[-1] if len(points) > 1 else 0.0


def orient_path(points):
    """Natural reading direction: a closed contour is set clockwise, an open path goes from left to right (at equal
    width, from bottom to top). Return a new list.

    Args:
        points: (x, y) points.

    Returns:
        A new list.
    """
    pts = [tuple(p) for p in points]
    if len(pts) < 2:
        return pts
    if is_closed(pts):
        return pts[::-1] if signed_area(pts[:-1]) > 0 else pts
    (x0, y0), (x1, y1) = pts[0], pts[-1]
    if x1 < x0 - 1e-9 or (abs(x1 - x0) <= 1e-9 and y1 < y0):
        return pts[::-1]
    return pts


SIDES = ("top", "bottom", "left", "right")
_SIDE_TOL_MM = 0.01


def side_center_fraction(points, side):
    """Fraction (0 to 1) of the length of the path at its highest / lowest / leftmost / rightmost point (`side`:
    "top", "bottom", "left", "right"). Several vertices tied (flat side): the middle of the series. Used to place
    the text "at the top", "at the bottom"... of a contour.

    Args:
        points: (x, y) points.
        side: "top", "bottom", "left" or "right".

    Returns:
        The fraction.

    Raises:
        ValueError: unknown side.
    """
    if side not in SIDES:
        raise ValueError(side)
    pts = [tuple(p) for p in points]
    if len(pts) < 2:
        return 0.5
    closed = is_closed(pts)
    cum = _cumulative(pts)
    total = cum[-1]
    if total <= 0:
        return 0.5
    n = len(pts) - 1 if closed else len(pts)
    axis = 1 if side in ("top", "bottom") else 0
    pick = max if side in ("top", "right") else min
    best = pick(p[axis] for p in pts[:n])
    spots = [cum[i] for i in range(n) if abs(pts[i][axis] - best) <= _SIDE_TOL_MM]
    if closed:
        # Série à cheval sur le départ du contour : on ramène les positions de la fin avant 0.
        if min(spots) < total / 4 and max(spots) > 3 * total / 4:
            spots = [x - total if x > total / 2 else x for x in spots]
        return ((min(spots) + max(spots)) / 2.0 / total) % 1.0
    return min(1.0, max(0.0, (min(spots) + max(spots)) / 2.0 / total))


def place_for_fraction(points, fraction, tol=0.002):
    """Name of the side ("top"...) whose fraction matches `fraction` (within `tol`, circular if closed), otherwise
    None: this is the "free position" choice.

    Args:
        points: (x, y) points.
        fraction: position, 0 to 1.
        tol: tolerance.

    Returns:
        The side name, or None.
    """
    closed = is_closed([tuple(p) for p in points])
    for side in SIDES:
        d = abs(side_center_fraction(points, side) - fraction)
        if closed:
            d = min(d, 1.0 - d)
        if d <= tol:
            return side
    return None


def default_center_fraction(points, inside=False):
    """Fraction (0 to 1) of the length where to centre the text by default: the highest point of a closed contour
    (top legend of a medal), the middle of an open path.

    `inside` (text on the other side of the stroke): the LOWEST point of a closed contour. The top of the letters
    is then turned towards the centre, so the text is only the right way up at the bottom (bottom legend of a
    medal); at the top it would be upside down.

    Args:
        points: (x, y) points.
        inside: text on the inner side.

    Returns:
        The fraction.
    """
    if len(points) < 2 or not is_closed(points):
        return 0.5
    return side_center_fraction(points, "bottom" if inside else "top")


def _locate(points, cum, closed, s):
    """Point of the path at curvilinear abscissa `s`: (x, y). A closed path loops; an open path is extended in a
    straight line beyond its ends.

    Args:
        points: (x, y) points.
        cum: cumulated lengths.
        closed: closed path.
        s: abscissa in mm.

    Returns:
        (x, y).
    """
    total = cum[-1]
    if closed:
        s %= total
    n = len(points)
    if s <= 0:
        i = 0
    elif s >= total:
        i = n - 2
    else:
        lo, hi = 0, n - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if cum[mid] <= s:
                lo = mid
            else:
                hi = mid
        i = lo
    (x1, y1), (x2, y2) = points[i], points[i + 1]
    seg = cum[i + 1] - cum[i]
    if seg <= 1e-12:
        return x1, y1
    t = (s - cum[i]) / seg      # < 0 ou > 1 hors du tracé ouvert : prolongement
    return x1 + (x2 - x1) * t, y1 + (y2 - y1) * t


def path_placements(advances_mm, points, center_fraction=None, spacing_mm=0.0, reverse=False, gap_mm=0.0):
    """For each letter: (x, y, rotation_deg), like `text_on_arc.arc_placements`.

    (x, y) is the middle of the baseline of the letter, placed on the path; rotation_deg the rotation to apply to
    the letter (drawn left to right, baseline on the X axis, centred on its origin). The whole text is centred on
    `center_fraction` of the length of the path (`default_center_fraction` if None). `reverse` reads the path
    backwards; `gap_mm` offsets the letters from the path, towards the top of the letters if positive.

    Args:
        advances_mm: width of each letter.
        points: path points.
        center_fraction: position of the middle, or None.
        spacing_mm: spacing between letters.
        reverse: read the path backwards.
        gap_mm: distance from the path.

    Returns:
        [(x, y, rotation_deg), …].

    Raises:
        ValueError: unusable path.
    """
    pts = [tuple(p) for p in points]
    if len(pts) < 2:
        raise ValueError("path")
    closed = is_closed(pts)
    if center_fraction is None:
        center_fraction = default_center_fraction(pts)
    if reverse:
        pts.reverse()
        center_fraction = 1.0 - center_fraction
    cum = _cumulative(pts)
    total = cum[-1]
    if total <= 1e-9:
        raise ValueError("path")

    text_len = (float(sum(advances_mm)) + spacing_mm * (len(advances_mm) - 1)) if advances_mm else 0.0
    placements = []
    cursor = 0.0
    for adv in advances_mm:
        s = center_fraction * total + cursor + adv / 2.0 - text_len / 2.0
        half = max(adv / 2.0, 1e-3)
        # Direction : corde sous la largeur de la lettre, plus stable qu'une tangente sur un tracé aplati.
        xa, ya = _locate(pts, cum, closed, s - half)
        xb, yb = _locate(pts, cum, closed, s + half)
        x, y = _locate(pts, cum, closed, s)
        angle = math.atan2(yb - ya, xb - xa)
        if gap_mm:
            x += -math.sin(angle) * gap_mm
            y += math.cos(angle) * gap_mm
        placements.append((x, y, math.degrees(angle)))
        cursor += adv + spacing_mm
    return placements


def relative_points(points, origin):
    """Points offset from `origin` (x, y): the path is stored relative to the text object.

    Args:
        points: (x, y) points.
        origin: (x, y).

    Returns:
        The shifted points.
    """
    ox, oy = origin
    return [(x - ox, y - oy) for x, y in points]


def scaled_points(points, factor_x, factor_y):
    """Points scaled in X and Y from the origin.

    Args:
        points: (x, y) points.
        factor_x: horizontal factor.
        factor_y: vertical factor.

    Returns:
        The scaled points.
    """
    return [(x * factor_x, y * factor_y) for x, y in points]


def point_at_fraction(points, fraction):
    """Point (x, y) of the path at `fraction` (0 to 1) of its length, as the text sees it.

    Args:
        points: path points.
        fraction: 0 to 1.

    Returns:
        (x, y).
    """
    pts = [tuple(p) for p in points]
    cum = _cumulative(pts)
    return _locate(pts, cum, is_closed(pts), fraction * cum[-1])


def project_fraction(points, point):
    """Fraction (0 to 1) of the length of the path at the point of the path closest to `point` (x, y): used to slide
    the text with the mouse along its contour.

    Args:
        points: path points.
        point: (x, y).

    Returns:
        The fraction.
    """
    pts = [tuple(p) for p in points]
    cum = _cumulative(pts)
    total = cum[-1]
    if len(pts) < 2 or total <= 0:
        return 0.5
    px, py = point
    best_d2, best_s = None, 0.0
    for i in range(len(pts) - 1):
        (x1, y1), (x2, y2) = pts[i], pts[i + 1]
        dx, dy = x2 - x1, y2 - y1
        seg2 = dx * dx + dy * dy
        t = 0.0 if seg2 <= 1e-18 else max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / seg2))
        d2 = (px - (x1 + dx * t)) ** 2 + (py - (y1 + dy * t)) ** 2
        if best_d2 is None or d2 < best_d2:
            best_d2, best_s = d2, cum[i] + t * (cum[i + 1] - cum[i])
    return min(1.0, max(0.0, best_s / total))


def spacing_to_span(advances_mm, span_mm, wrap=False):
    """Spacing between letters so that the text covers `span_mm` of path. `wrap`: the text goes around a closed
    contour, so there is also a space between the last letter and the first.

    Args:
        advances_mm: width of each letter.
        span_mm: length to cover.
        wrap: closed contour.

    Returns:
        The spacing in mm.
    """
    n = len(advances_mm)
    if n == 0:
        return 0.0
    extra = float(span_mm) - float(sum(advances_mm))
    if wrap:
        return extra / n
    return extra / (n - 1) if n > 1 else 0.0


# Position du texte par rapport au trait : décalage de la ligne de base, en fraction de la hauteur des
# capitales, le long du haut des lettres (positif = vers le haut des lettres).
ANCHORS = ("above", "center", "below")
_ANCHOR_FACTOR = {"above": 0.0, "center": -0.5, "below": -1.0}


def anchor_offset_mm(anchor, cap_height_mm):
    """Offset of the baseline: "above" places it on the stroke (letters above), "center" centres the letters on the
    stroke, "below" hangs them under the stroke (text inside a closed contour, the right way up at the top).

    Args:
        anchor: "above", "center" or "below".
        cap_height_mm: height of the capitals.

    Returns:
        The offset in mm.
    """
    return _ANCHOR_FACTOR.get(anchor, 0.0) * cap_height_mm

