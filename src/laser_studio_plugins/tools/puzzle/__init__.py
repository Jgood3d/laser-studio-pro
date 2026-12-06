"""Puzzle."""
from types import SimpleNamespace

from laser_studio.plugin_api import ToolPlugin

from . import build


def _dialog(parent, layers, bed_w, bed_h, saved, target):
    from laser_studio.ui.dialogs.puzzle import PuzzleGeneratorDialog   # à la première ouverture
    return PuzzleGeneratorDialog(parent=parent, layers=layers, bed_w=bed_w, bed_h=bed_h, saved_settings=saved,
                                 target_image_rect=target)


def _choice(d):
    return SimpleNamespace(params=d.params(), cut_layer=d.cut_layer_id(), settings=d.settings())


PLUGIN = ToolPlugin("puzzle", "ui.vector_puzzle_generator", "menu.tools.puzzle", "games-config-board",
                    dialog=_dialog, choice=_choice, request=build.request, build=build.build,
                    order=20)
