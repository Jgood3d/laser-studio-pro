"""Guirlande / prénom à poser."""
from laser_studio.plugin_api import ToolPlugin, font_choice


def _dialog(parent, layers, saved):
    from laser_studio.ui.dialogs.garland import GarlandGeneratorDialog   # à la première ouverture
    return GarlandGeneratorDialog(parent=parent, layers=layers, saved_settings=saved)


PLUGIN = ToolPlugin("garland", "ui.vector_garland_generator", "menu.tools.garland", "insert-text", _dialog,
                    font_choice, order=60)
