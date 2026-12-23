"""Contrôles avant le lancement d'un job, sans Qt : de quoi prévenir l'utilisateur d'un défaut que le G-Code
laisse passer en silence.

    extent = segments_extent(preview.burn_segments)
    overshoot = outside_bed(extent, bed_w, bed_h)            # {"left": 3.2, "top": 1.0} ou {}
    small = small_inner_contours(polygons)                   # indices des petits contours intérieurs

Les fonctions ne lisent que des nombres : le contrôleur du job leur donne les traits gravés du G-Code (aperçu)
et les polygones des calques de découpe, et met les phrases en forme.
"""
import numpy as np

from laser_common.gcode.framing import burn_extent

BED_TOL_MM = 0.05            # dépassement du plateau toléré (arrondis du G-Code)
SMALL_INNER_MM = 10.0        # un contour intérieur dont la plus grande dimension est inférieure est « petit »
_CLOSE_TOL_MM = 0.01         # un tracé qui revient à son départ à moins de cela est fermé


def segments_extent(segments):
    """Rectangle (xmin, ymin, xmax, ymax) des traits (x1, y1, x2, y2) ; None s'il n'y en a pas."""
    return burn_extent(segments)


def outside_bed(extent, bed_w, bed_h, tol=BED_TOL_MM):
    """Dépassements (mm) d'un rectangle (xmin, ymin, xmax, ymax) hors du plateau [0, bed_w] x [0, bed_h] :
    {"left", "right", "bottom", "top"} réduit aux côtés qui dépassent de plus de `tol` ; vide si tout tient."""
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
    """Point dans le polygone (règle pair-impair)."""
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
    """Indices des contours fermés dont la plus grande dimension est au plus `max_size` mm et qui sont à
    l'intérieur d'un autre contour fermé (la chute d'un trou : une fois découpée, elle tombe ou bouge)."""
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
