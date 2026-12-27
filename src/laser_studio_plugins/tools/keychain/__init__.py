"""Name keychain."""
from laser_studio.plugin_api import ToolPlugin, sheet_choice

from . import build
from .texts import TEXTS


def _dialog(parent, layers, saved, job_offset=None, sheet=None):
    from .dialog import KeychainGeneratorDialog   # Qt: on first opening (the window loads its fonts)
    return KeychainGeneratorDialog(parent=parent, layers=layers, saved_settings=saved, job_offset=job_offset,
                                   sheet=sheet)


def _choice(dialog):
    choice = sheet_choice(dialog)
    choice.result = dialog.preview_result()       # "Importer" (Import) reuses the computed preview, if up to date
    choice.plan = dialog.preview_plan()           # same for the sheet
    return choice


PLUGIN = ToolPlugin("keychain", "ui.vector_keychain_generator", "menu.tools.keychain", "keychain",
                    dialog=_dialog, choice=_choice, request=build.request, build=build.build,
                    order=40, texts=TEXTS, description="keychain.description", help_page="aide/outil-porte-cles/")
