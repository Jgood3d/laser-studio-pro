"""Porte-clés prénom."""
from laser_studio.plugin_api import ToolPlugin, sheet_choice

from . import build
from .texts import TEXTS


def _dialog(parent, layers, saved, job_offset=None, sheet=None):
    from .dialog import KeychainGeneratorDialog   # Qt : à la première ouverture (la fenêtre charge ses polices)
    return KeychainGeneratorDialog(parent=parent, layers=layers, saved_settings=saved, job_offset=job_offset,
                                   sheet=sheet)


def _choice(dialog):
    choice = sheet_choice(dialog)
    choice.result = dialog.preview_result()       # « Importer » reprend l'aperçu déjà calculé, s'il est à jour
    choice.plan = dialog.preview_plan()           # de même pour la planche
    return choice


PLUGIN = ToolPlugin("keychain", "ui.vector_keychain_generator", "menu.tools.keychain", "keychain",
                    dialog=_dialog, choice=_choice, request=build.request, build=build.build,
                    order=40, texts=TEXTS, description="keychain.description", help_page="aide/outil-porte-cles/")
