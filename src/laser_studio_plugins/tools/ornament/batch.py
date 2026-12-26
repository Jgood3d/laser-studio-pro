"""Series of Christmas baubles: pure logic (without Qt), testable alone.

One row of the list = one bauble. Each bauble is computed separately (`region.cached_parts`), then the baubles
are arranged as a grid on sheets of the size of the material: as many columns and rows as a sheet holds, then the
next sheet, placed on the right of the previous one. The offsets are computed from the real bounding box of each
bauble, hence whatever the origin of its coordinates. It is the only place which computes the grid: the page
(status line) and the placement (build.py) both call it.
"""
from laser_studio.plugin_api import parse_names as parse_lines

MAX_BALLS = 100
GAP_MM = 5.0             # écart entre deux boules
SHEET_MARGIN_MM = 10.0   # marge entre le bord du matériau et les boules (les boules démarrent à 10 mm)
SHEET_GAP_MM = 20.0      # écart entre deux feuilles posées côte à côte sur le canevas


def parse_names(text):
    """One line = one bauble (common rule of the lists of names), 100 baubles at most.

    Args:
        text: names, one per line.

    Returns:
        The list of names, at most `MAX_BALLS`.
    """
    return parse_lines(text)[:MAX_BALLS]


def contours_bounds(contours):
    """(xmin, ymin, xmax, ymax) of a list of contours [(x, y), ...]; None if it is empty.

    Args:
        contours: list of contours of (x, y) points.

    Returns:
        The tuple (xmin, ymin, xmax, ymax), or None.
    """
    points = [pt for contour in contours for pt in contour]
    if not points:
        return None
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return min(xs), min(ys), max(xs), max(ys)


def _fit(room, cell, gap):
    """Cells of `cell` which fit in `room` with `gap` between them: at least 1."""
    if cell <= 0:
        return 1
    return max(1, int((room + gap + 1e-9) // (cell + gap)))


def sheet_grid(n, cell_w, cell_h, sheet_w, sheet_h, gap=GAP_MM, margin=SHEET_MARGIN_MM):
    """(columns, rows, sheets) for `n` baubles of `cell_w` × `cell_h` mm on sheets of `sheet_w` × `sheet_h` mm: a
    sheet holds columns × rows of them. A bauble larger than the sheet takes one for itself (it sticks out:
    `fits` says so).

    Args:
        n: number of baubles.
        cell_w: cell width in mm.
        cell_h: cell height in mm.
        sheet_w: sheet width in mm.
        sheet_h: sheet height in mm.
        gap: space between cells in mm.
        margin: border of the sheet in mm.

    Returns:
        The tuple (columns, rows, sheets), all 0 without bauble.
    """
    if n <= 0:
        return 0, 0, 0
    cols = min(_fit(sheet_w - 2 * margin, cell_w, gap), n)
    rows = min(_fit(sheet_h - 2 * margin, cell_h, gap), (n + cols - 1) // cols)
    per_sheet = cols * rows
    return cols, rows, (n + per_sheet - 1) // per_sheet


def fits(cell_w, cell_h, sheet_w, sheet_h, margin=SHEET_MARGIN_MM):
    """True if a bauble fits on the sheet, margins included.

    Args:
        cell_w: bauble width in mm.
        cell_h: bauble height in mm.
        sheet_w: sheet width in mm.
        sheet_h: sheet height in mm.
        margin: border of the sheet in mm.

    Returns:
        True if it fits.
    """
    return cell_w + 2 * margin <= sheet_w + 1e-9 and cell_h + 2 * margin <= sheet_h + 1e-9


def layout(boxes, sheet_w, sheet_h, gap=GAP_MM, margin=SHEET_MARGIN_MM, sheet_gap=SHEET_GAP_MM):
    """Arrangement of the baubles: (offsets (dx, dy) to apply to each bauble, number of sheets).

    `boxes`: bounding boxes (xmin, ymin, xmax, ymax). All cells have the size of the largest bauble; read from
    left to right, rows upwards, bottom left corner of the first sheet at (0, 0) (without the margin, which the
    generator adds by placing the baubles at 10 mm). Sheet k starts at k × (width + gap).

    Args:
        boxes: (xmin, ymin, xmax, ymax) of each bauble in mm.
        sheet_w: sheet width in mm.
        sheet_h: sheet height in mm.
        gap: space between cells in mm.
        margin: border of the sheet in mm.
        sheet_gap: space between two sheets in mm.

    Returns:
        The pair (list of (dx, dy) offsets in mm, number of sheets).
    """
    if not boxes:
        return [], 0
    cell_w = max(b[2] - b[0] for b in boxes)
    cell_h = max(b[3] - b[1] for b in boxes)
    cols, rows, sheets = sheet_grid(len(boxes), cell_w, cell_h, sheet_w, sheet_h, gap, margin)
    per_sheet = cols * rows
    offsets = []
    for i, b in enumerate(boxes):
        sheet, rest = divmod(i, per_sheet)
        r, c = divmod(rest, cols)
        x = sheet * (sheet_w + sheet_gap) + c * (cell_w + gap)
        y = r * (cell_h + gap)
        offsets.append((x - b[0], y - b[1]))
    return offsets, sheets
