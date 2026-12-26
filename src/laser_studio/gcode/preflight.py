"""Checks before starting a job, without Qt: enough to warn the user of a flaw that the G-Code lets through silently.

    extent = segments_extent(preview.burn_segments)
    overshoot = outside_bed(extent, bed_w, bed_h)            # {"left": 3.2, "top": 1.0} or {}
    small = small_inner_contours(polygons)                   # indices of the small inner contours

The functions only read numbers: the job controller gives them the burnt strokes of the G-Code (preview) and the
polygons of the cutting layers, and formats the sentences.
"""
import numpy as np

from laser_common.gcode.framing import burn_extent

BED_TOL_MM = 0.05            # dépassement du plateau toléré (arrondis du G-Code)
SMALL_INNER_MM = 10.0        # un contour intérieur dont la plus grande dimension est inférieure est « petit »
_CLOSE_TOL_MM = 0.01         # un tracé qui revient à son départ à moins de cela est fermé


def segments_extent(segments):
    """Rectangle (xmin, ymin, xmax, ymax) of the strokes (x1, y1, x2, y2); None if there are none.

    Args:
        segments: strokes (x1, y1, x2, y2) in mm.

    Returns:
        (xmin, ymin, xmax, ymax), or None.
    """
    return burn_extent(segments)


def outside_bed(extent, bed_w, bed_h, tol=BED_TOL_MM):
    """Overshoots (mm) of a rectangle (xmin, ymin, xmax, ymax) outside the bed [0, bed_w] x [0, bed_h]: {"left",
    "right", "bottom", "top"} reduced to the sides that stick out by more than `tol`; empty if everything fits.

    Args:
        extent: (xmin, ymin, xmax, ymax) in mm, or None.
        bed_w: bed width in mm.
        bed_h: bed height in mm.
        tol: tolerated overshoot in mm.

    Returns:
        Overshoot in mm by side.
    """
    if extent is None:
        return {}
    xmin, ymin, xmax, ymax = extent
    over = {"left": -xmin, "right": xmax - bed_w, "bottom": -ymin, "top": ymax - bed_h}
    return {side: value for side, value in over.items() if value > tol}


def _closed(poly):
    return len(poly) >= 4 and abs(poly[0][0] - poly[-1][0]) <= _CLOSE_TOL_MM \
        and abs(poly[0][1] - poly[-1][1]) <= _CLOSE_TOL_MM


def _box(poly):
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    return min(xs), min(ys), max(xs), max(ys)


def _contains_point(poly, x, y):
    """Point inside the polygon (even-odd rule)."""
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def small_inner_contours(polygons, max_size=SMALL_INNER_MM):
    """Indices of the closed contours whose largest dimension is at most `max_size` mm and which are inside another
    closed contour (the scrap of a hole: once cut, it falls or moves).

    Args:
        polygons: lists of (x, y) points in mm.
        max_size: largest dimension in mm of a "small" contour.

    Returns:
        Indices into `polygons`.
    """
    closed = [i for i, poly in enumerate(polygons) if _closed(poly)]
    boxes = np.array([_box(polygons[i]) for i in closed]).reshape(-1, 4)
    left, bottom, right, top = boxes.T
    found = []
    for i, (x0, y0, x1, y1) in zip(closed, boxes):
        if max(x1 - x0, y1 - y0) > max_size:
            continue
        px, py = polygons[i][0]
        # Rectangles plus grands qui contiennent le sien : comparés d'un bloc (le dessin peut avoir des milliers
        # de contours, et ce contrôle tourne dans le fil de l'interface).
        around = (left <= x0) & (bottom <= y0) & (right >= x1) & (top >= y1) \
            & ((right - left > x1 - x0) | (top - bottom > y1 - y0))
        if any(_contains_point(polygons[closed[j]], px, py) for j in np.flatnonzero(around)):
            found.append(i)
    return found
