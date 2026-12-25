"""Dessous de verre."""
from laser_studio.plugin_api import ToolPlugin, sheet_choice

from . import build
from .texts import TEXTS


def _dialog(parent, layers, saved, job_offset=None, sheet=None):
    from .dialog import CoasterGeneratorDialog   # Qt : à la première ouverture
    return CoasterGeneratorDialog(parent=parent, layers=layers, saved_settings=saved, job_offset=job_offset,
                                  sheet=sheet)


def _choice(dialog):
    choice = sheet_choice(dialog)
    choice.sheet = dialog.sheet_size()            # feuille de la série, gardée pour les autres outils à la pose
    return choice


PLUGIN = ToolPlugin("coaster", "ui.vector_coaster_generator", "menu.tools.coaster", "draw-donut",
                    dialog=_dialog, choice=_choice, request=build.request, build=build.build,
                    order=50, texts=TEXTS, description="coaster.description", help_page="aide/outil-dessous-de-verre/")
