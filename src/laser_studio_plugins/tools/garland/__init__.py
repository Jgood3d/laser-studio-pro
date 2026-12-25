"""Guirlande / prénom à poser."""
from laser_studio.plugin_api import ToolPlugin, font_choice

from . import build
from .texts import TEXTS


def _dialog(parent, layers, saved, bed=None):
    from .dialog import GarlandGeneratorDialog   # Qt : à la première ouverture
    return GarlandGeneratorDialog(parent=parent, layers=layers, saved_settings=saved, bed=bed)


PLUGIN = ToolPlugin("garland", "ui.vector_garland_generator", "menu.tools.garland", "insert-link",
                    dialog=_dialog, choice=font_choice, request=build.request, build=build.build,
                    order=60, texts=TEXTS, description="garland.description", help_page="aide/outil-guirlande/")
