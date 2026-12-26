"""Placement of an imported drawing in the vector editor (SVG / DXF file, library, generators, Stencil Studio,
vectorization): left margin for overscan, and choice of the user when the editor already holds objects.
Computation on rectangles (xmin, ymin, xmax, ymax) in mm, Y upwards; no dependency on Qt.
"""

# Choix proposés quand l'éditeur n'est pas vide.
ADD = "add"          # ajouter sans toucher aux objets présents (à l'emplacement habituel)
REPLACE = "replace"  # supprimer les objets présents, puis ajouter
RIGHT = "right"      # ajouter à droite des objets présents
ABOVE = "above"      # ajouter au-dessus des objets présents
MODES = (ADD, REPLACE, RIGHT, ABOVE)

# Écart entre les objets présents et le dessin ajouté à droite ou au-dessus (mm).
GAP_MM = 5.0


def placement_offset(new_bounds, existing_bounds, mode, margin_x=0.0, margin_y=0.0, gap=GAP_MM):
    """Move (dx, dy) to apply to the imported drawing, of bounding box `new_bounds`.

    ADD and REPLACE: bottom left corner of the drawing at (margin_x, margin_y). RIGHT: to the right of
    `existing_bounds`, at `gap` mm, bottom aligned on that of the present objects. ABOVE: above
    `existing_bounds`, at `gap` mm, left aligned on that of the present objects. Without present objects
    (`existing_bounds` None), RIGHT and ABOVE behave like ADD.

    Args:
        new_bounds: (x0, y0, x1, y1) of the import.
        existing_bounds: that of the present objects, or None.
        mode: one of `MODES`.
        margin_x: left margin.
        margin_y: bottom margin.
        gap: space in mm.

    Returns:
        (dx, dy).

    Raises:
        ValueError: unknown mode.
    """
    if mode not in MODES:
        raise ValueError(f"placement inconnu : {mode}")
    x0, y0 = new_bounds[0], new_bounds[1]
    if existing_bounds is None or mode in (ADD, REPLACE):
        target = (margin_x, margin_y)
    elif mode == RIGHT:
        target = (existing_bounds[2] + gap, existing_bounds[1])
    else:
        target = (existing_bounds[0], existing_bounds[3] + gap)
    return target[0] - x0, target[1] - y0


def overscan_margin(enabled, mode_percent, distance_mm, percent, width_mm):
    """Left margin (mm) leaving room for overscan: 0 if it is disabled, otherwise the fixed distance, or the
    percentage of `width_mm` (width of the drawing) in percentage mode.

    Args:
        enabled: overscan active.
        mode_percent: percentage mode.
        distance_mm: fixed distance.
        percent: percentage of the width.
        width_mm: width of the drawing.

    Returns:
        The margin in mm.
    """
    if not enabled:
        return 0.0
    if mode_percent:
        return max(0.0, width_mm) * percent / 100.0
    return float(distance_mm)
