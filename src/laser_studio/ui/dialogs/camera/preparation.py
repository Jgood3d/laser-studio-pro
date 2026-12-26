"""Prepare the camera calibration: sheets to print and template.

Actions common to the Camera window and the assistants:

    print_board(parent)                     checkerboard (lens calibration)
    print_tags(parent, targets)             AprilTags at real size

Each sheet can be printed or saved as PDF (`pdf=True`).
"""
from __future__ import annotations

from laser_studio.camera.print_layout import apriltag_pages, chessboard_pages
from laser_studio.i18n import tr
from laser_studio.ui.dialogs.camera.printing import print_sheets, save_sheets_pdf

# Inner corners of the checkerboard (OpenCV standard 9×6), like the optics wizard.
PATTERN_SIZE = (9, 6)


def print_board(parent, pdf=False):
    """Lens calibration checkerboard, landscape sheet, at real scale.

    Args:
        parent: parent widget of the dialogs.
        pdf: True to save a PDF instead of printing.

    Returns:
        True if the sheet was printed or saved.
    """
    def build(width_mm, height_mm):
        pages, _square = chessboard_pages(
            PATTERN_SIZE, width_mm, height_mm,
            caption=lambda square: tr("camera.print.board_caption").format(
                cols=PATTERN_SIZE[0], rows=PATTERN_SIZE[1], square=f"{square:g}"),
        )
        return pages

    title = tr("camera.print.board_title")
    if pdf:
        return save_sheets_pdf(parent, title, build, "damier_calibration.pdf", landscape=True)
    return print_sheets(parent, title, build, landscape=True)


def print_tags(parent, targets, pdf=False):
    """AprilTags to cut out and lay: one per frame, with its number and the position of its centre on the bed.

    Args:
        parent: parent widget of the dialogs.
        targets: AprilTags to print, with their position on the bed.
        pdf: True to save a PDF instead of printing.

    Returns:
        True if the sheets were printed or saved.
    """
    targets = list(targets)

    def build(width_mm, height_mm):
        return apriltag_pages(
            targets, width_mm, height_mm,
            label=lambda t: tr("camera.print.tag_label").format(
                id=t.tag_id, x=f"{t.cx_mm:.1f}", y=f"{t.cy_mm:.1f}"),
            footer=lambda t: tr("camera.print.tags_footer").format(size=f"{t.size_mm:g}"),
        )

    title = tr("camera.print.tags_title")
    if pdf:
        return save_sheets_pdf(parent, title, build, "apriltags_alignement.pdf")
    return print_sheets(parent, title, build)
