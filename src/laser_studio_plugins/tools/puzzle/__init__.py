"""Puzzle: grid of pieces to cut (classic or wavy knobs), fitted to the image to engrave.

geometry.py   computation of the pieces, without Qt
dialog.py     settings window and preview
build.py      arguments of the window and placement of the pieces in the editor
texts.py      translations
"""
from types import SimpleNamespace

from laser_studio.plugin_api import ToolPlugin

from . import build
from .texts import TEXTS


def _dialog(parent, layers, bed_w, bed_h, saved, target, picture=None):
    from .dialog import PuzzleGeneratorDialog   # on first opening
    return PuzzleGeneratorDialog(parent=parent, layers=layers, bed_w=bed_w, bed_h=bed_h, saved_settings=saved,
                                 target_image_rect=target, image_picture=picture)


def _choice(d):
    # "Importer" (Import) reuses the preview's puzzle if up to date (same seed: it is the same anyway); the
    # photo chosen in the window is placed with the cut.
    return SimpleNamespace(params=d.params(), cut_layer=d.cut_layer_id(), settings=d.settings(),
                           result=d.preview_result(), image_path=d.image_path())


PLUGIN = ToolPlugin("puzzle", "ui.vector_puzzle_generator", "menu.tools.puzzle", "games-config-board",
                    dialog=_dialog, choice=_choice, request=build.request, build=build.build,
                    order=20, texts=TEXTS, description="puzzle.description", help_page="aide/outil-puzzle/")
