"""Contrôles avant le lancement d'un job, sans Qt : de quoi prévenir l'utilisateur d'un défaut que le G-Code
laisse passer en silence.

    extent = segments_extent(preview.burn_segments)
    overshoot = outside_bed(extent, bed_w, bed_h)            # {"left": 3.2, "top": 1.0} ou {}
    small = small_inner_contours(polygons)                   # indices des petits contours intérieurs

Les fonctions ne lisent que des nombres : le contrôleur du job leur donne les traits gravés du G-Code (aperçu)
et les polygones des calques de découpe, et met les phrases en forme.
"""
BED_TOL_MM = 0.05            # dépassement du plateau toléré (arrondis du G-Code)
SMALL_INNER_MM = 10.0        # un contour intérieur dont la plus grande dimension est inférieure est « petit »
_CLOSE_TOL_MM = 0.01         # un tracé qui revient à son départ à moins de cela est fermé


def segments_extent(segments):
    """Rectangle (xmin, ymin, xmax, ymax) des traits (x1, y1, x2, y2) ; None s'il n'y en a pas."""
    xs, ys = [], []
    for x1, y1, x2, y2 in segments:
        xs += (x1, x2)
        ys += (y1, y2)
    if not xs:
        return None
    return min(xs), min(ys), max(xs), max(ys)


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
    boxes = {i: _box(polygons[i]) for i in closed}
    found = []
    for i in closed:
        x0, y0, x1, y1 = boxes[i]
        if max(x1 - x0, y1 - y0) > max_size:
            continue
        px, py = polygons[i][0]
        for j in closed:
            if j == i:
                continue
            bx0, by0, bx1, by1 = boxes[j]
            if bx0 <= x0 and by0 <= y0 and bx1 >= x1 and by1 >= y1 and (bx1 - bx0 > x1 - x0 or by1 - by0 > y1 - y0) \
                    and _contains_point(polygons[j], px, py):
                found.append(i)
                break
    return found
