"""Placement of an imported drawing in the vector editor (SVG / DXF file, library, generators, Stencil Studio,
vectorization): left margin for overscan, and choice of the user when the editor already holds objects.
Computation on rectangles (xmin, ymin, xmax, ymax) in mm, Y upwards; no dependency on Qt.
"""

# Choices offered when the editor is not empty.
ADD = "add"          # add without touching the existing objects (at the usual place)
REPLACE = "replace"  # delete the existing objects, then add
RIGHT = "right"      # add to the right of the existing objects
ABOVE = "above"      # add above the existing objects
MODES = (ADD, REPLACE, RIGHT, ABOVE)

# Gap between the existing objects and the drawing added to the right or above (mm).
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
