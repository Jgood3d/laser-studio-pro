"""Boîte à encoches."""
from types import SimpleNamespace

from laser_studio.plugin_api import ToolPlugin

from . import build


def _dialog(parent, layers, bed_w, bed_h, saved):
    from laser_studio.ui.dialogs.box_generator import BoxGeneratorDialog   # à la première ouverture
    return BoxGeneratorDialog(parent, layers, bed_w, bed_h, saved)


def _choice(d):
    return SimpleNamespace(params=d.params(), cut_layer=d.cut_layer_id(), engrave_layer=d.engrave_layer_id(),
                           decors=d.decors(), settings=d.settings())


PLUGIN = ToolPlugin("box", "ui.vector_box_generator", "menu.tools.box", "draw-cuboid",
                    dialog=_dialog, choice=_choice, request=build.request, build=build.build,
                    order=10)
