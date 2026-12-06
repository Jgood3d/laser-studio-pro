"""Guirlande / prénom à poser."""
from laser_studio.plugin_api import ToolPlugin, font_choice

from . import build


def _dialog(parent, layers, saved):
    from laser_studio.ui.dialogs.garland import GarlandGeneratorDialog   # à la première ouverture
    return GarlandGeneratorDialog(parent=parent, layers=layers, saved_settings=saved)


PLUGIN = ToolPlugin("garland", "ui.vector_garland_generator", "menu.tools.garland", "insert-text",
                    dialog=_dialog, choice=font_choice, request=build.request, build=build.build,
                    order=60)
