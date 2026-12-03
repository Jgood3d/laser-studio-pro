"""Préparer la calibration de la caméra : feuilles à imprimer et gabarit.

Actions communes à la fenêtre Caméra et aux assistants :

    print_board(parent)                     damier (calibration optique)
    print_tags(parent, targets)             AprilTags à taille réelle

Chaque feuille peut être imprimée ou enregistrée en PDF (`pdf=True`).
"""
from __future__ import annotations

from laser_studio.camera.print_layout import apriltag_pages, chessboard_pages
from laser_studio.i18n import tr
from laser_studio.ui.dialogs.camera.printing import print_sheets, save_sheets_pdf

# Coins intérieurs du damier (standard OpenCV 9×6), comme l'assistant d'optique.
PATTERN_SIZE = (9, 6)


def print_board(parent, pdf=False):
    """Damier de calibration optique, feuille paysage, à l'échelle réelle."""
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
    """AprilTags à découper et poser : un par cadre, avec son numéro et la
    position de son centre sur le plateau."""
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
