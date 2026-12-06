"""Porte-clés prénom."""
from laser_studio.plugin_api import ToolPlugin, sheet_choice

from . import build


def _dialog(parent, layers, saved, job_offset=None):
    # À la première ouverture : la fenêtre charge ses polices.
    from laser_studio.ui.dialogs.keychain import KeychainGeneratorDialog
    return KeychainGeneratorDialog(parent=parent, layers=layers, saved_settings=saved, job_offset=job_offset)


PLUGIN = ToolPlugin("keychain", "ui.vector_keychain_generator", "menu.tools.keychain", "keychain",
                    dialog=_dialog, choice=sheet_choice, request=build.request, build=build.build,
                    order=40)
