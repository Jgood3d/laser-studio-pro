"""Dessous de verre."""
from laser_studio.plugin_api import ToolPlugin, sheet_choice

from . import build


def _dialog(parent, layers, saved, job_offset=None):
    from laser_studio.ui.dialogs.coaster import CoasterGeneratorDialog   # à la première ouverture
    return CoasterGeneratorDialog(parent=parent, layers=layers, saved_settings=saved, job_offset=job_offset)


PLUGIN = ToolPlugin("coaster", "ui.vector_coaster_generator", "menu.tools.coaster", "draw-ellipse",
                    dialog=_dialog, choice=sheet_choice, request=build.request, build=build.build,
                    order=50)
