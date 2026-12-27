"""Sheets to print for the camera calibration, at real scale.

Without Qt: this module only places elements in millimetres on pages (origin at the top left, Y downwards); the
printing itself is in ui/dialogs/camera/printing.py.

Elements of a page (tuples):
    ("rect", x, y, w, h)            solid black rectangle
    ("frame", x, y, w, h)           thin dotted frame (cutting mark)
    ("line", x1, y1, x2, y2)        thin line
    ("text", x, y, w, text, pt)     text centred in width w, below y
"""
from __future__ import annotations

from dataclasses import dataclass, field
from collections.abc import Callable, Sequence

from laser_studio.camera.workspace_alignment import (
    AlignmentTarget,
    apriltag_engrave_polygons,
    tag_cut_side_mm,
    tag_quiet_mm,
)

PAGE_MARGIN_MM = 10.0
TAG_LABEL_MM = 12.0         # height of the text under each tag
MAX_SQUARE_MM = 30.0


@dataclass
class Page:
    """One printed page: its list of elements (see the module docstring)."""

    items: list[tuple] = field(default_factory=list)


def chessboard_pages(
    pattern_size: tuple[int, int],
    page_w_mm: float,
    page_h_mm: float,
    caption: Callable[[float], str],
) -> tuple[list[Page], float]:
    """One page: the chessboard (inner corners `pattern_size`), centred, as large as possible (squares of
    MAX_SQUARE_MM at most, rounded down to the half mm). `caption(square_mm)` gives the caption at the bottom of
    the page. Return (pages, side of a square in mm).

    Args:
        pattern_size: inner corners (columns, rows).
        page_w_mm: page width in mm.
        page_h_mm: page height in mm.
        caption: gives the caption from the side of a square in mm.

    Returns:
        The pair (pages, side of a square in mm).

    Raises:
        ValueError: the page is too small for the chessboard.
    """
    cols, rows = pattern_size[0] + 1, pattern_size[1] + 1
    legend_h = 12.0
    avail_w = page_w_mm - 2 * PAGE_MARGIN_MM
    avail_h = page_h_mm - 2 * PAGE_MARGIN_MM - legend_h
    square = min(avail_w / cols, avail_h / rows, MAX_SQUARE_MM)
    if square < 5.0:
        raise ValueError("Page trop petite pour le damier")
    square = int(square * 2) / 2.0
    board_w, board_h = cols * square, rows * square
    x0 = (page_w_mm - board_w) / 2.0
    y0 = (page_h_mm - legend_h - board_h) / 2.0
    page = Page()
    for r in range(rows):
        for c in range(cols):
            if (r + c) % 2 == 0:
                page.items.append(("rect", x0 + c * square, y0 + r * square, square, square))
    page.items.append(("text", x0, y0 + board_h + 3.0, board_w, caption(square), 10))
    return [page], square


def apriltag_pages(
    targets: Sequence[AlignmentTarget],
    page_w_mm: float,
    page_h_mm: float,
    label: Callable[[AlignmentTarget], str],
    footer: Callable[[AlignmentTarget], str],
) -> list[Page]:
    """The AprilTags to cut out then lay on the bed, at their real size (`target.size_mm`), spread in a grid over as
    many pages as needed.

    Each tag has its light area, a cutting frame, marks in the middle of its sides (to centre it on its position)
    and its caption (identifier and position of the centre on the bed, `label(target)`). `footer(tag)`: line at the
    bottom of the page (reminder to print at 100 %).

    Args:
        targets: tags to print, all of the size of the first one.
        page_w_mm: page width in mm.
        page_h_mm: page height in mm.
        label: gives the caption of a tag.
        footer: gives the line at the bottom of the page.

    Returns:
        The pages, empty without targets.

    Raises:
        ValueError: the page is too small for the tag size.
    """
    if not targets:
        return []
    size = targets[0].size_mm
    quiet = tag_quiet_mm(size)
    side = tag_cut_side_mm(size)                  # square to cut out: the tag, black border included
    cell_w = side + 2 * quiet                     # the white paper around is for holding and cutting
    cell_h = side + 2 * quiet + TAG_LABEL_MM
    footer_h = 8.0
    n_cols = int((page_w_mm - 2 * PAGE_MARGIN_MM) // cell_w)
    n_rows = int((page_h_mm - 2 * PAGE_MARGIN_MM - footer_h) // cell_h)
    if n_cols < 1 or n_rows < 1:
        raise ValueError("Page trop petite pour la taille de tag demandée")
    per_page = n_cols * n_rows
    grid_w = n_cols * cell_w
    left = (page_w_mm - grid_w) / 2.0

    pages: list[Page] = []
    for start in range(0, len(targets), per_page):
        page = Page()
        for k, target in enumerate(targets[start:start + per_page]):
            col, row = k % n_cols, k // n_cols
            cx = left + col * cell_w + cell_w / 2.0
            cy_top = PAGE_MARGIN_MM + row * cell_h
            cy = cy_top + quiet + side / 2.0
            _add_tag(page, target, cx, cy, side, label(target))
        page.items.append(("text", PAGE_MARGIN_MM, page_h_mm - PAGE_MARGIN_MM - 4.0,
                           page_w_mm - 2 * PAGE_MARGIN_MM, footer(targets[0]), 9))
        pages.append(page)
    return pages


def _add_tag(page, target, cx, cy, side, text):
    """A tag centred at (cx, cy), its cutting square (of side `side`, dotted on the edge of the tag) and its caption
    below the tag. The paper around stays white.

    Args:
        page: page that receives the items.
        target: tag to draw.
        cx: centre X on the page in mm.
        cy: centre Y on the page in mm, downwards.
        side: side of the cutting square in mm.
        text: caption below the tag.
    """
    local = AlignmentTarget(target.tag_id, 0.0, 0.0, target.size_mm)
    for polygon in apriltag_engrave_polygons(local):
        xs = [p[0] for p in polygon]
        ys = [p[1] for p in polygon]
        # Pattern frame: Y upwards, centered; the page has Y downwards.
        page.items.append(("rect", cx + min(xs), cy - max(ys), max(xs) - min(xs), max(ys) - min(ys)))
    page.items.append(("frame", cx - side / 2.0, cy - side / 2.0, side, side))
    page.items.append(("text", cx - side / 2.0 - 4.0, cy + side / 2.0 + 2.0, side + 8.0, text, 8))
