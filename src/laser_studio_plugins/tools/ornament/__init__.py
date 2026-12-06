"""Boules de Noël."""
from types import SimpleNamespace

from laser_studio.plugin_api import ToolPlugin


def _dialog(parent, layers, saved, sheet):
    from laser_studio.ui.dialogs.ornament import OrnamentGeneratorDialog   # à la première ouverture
    return OrnamentGeneratorDialog(parent=parent, layers=layers, saved_settings=saved, sheet=sheet)


def _choice(d):
    names = d.names() or [""]
    return SimpleNamespace(balls=[(name, d.params(name)) for name in names], font=d.font_options(),
                           sheet=d.sheet(), cut_layer=d.cut_layer_id(), engrave_layer=d.engrave_layer_id(),
                           settings=d.settings())


PLUGIN = ToolPlugin("ornament", "ui.vector_ornament_generator", "menu.tools.ornament", "draw-ellipse", _dialog,
                    _choice, order=30)
