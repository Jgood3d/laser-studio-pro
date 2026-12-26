"""Library: models ready to engrave or cut (trophies, medals…), imported into the editor.

The models are data, not code: one folder per model in resources/library/ (.svg, info.json, photo), read by
catalog.py. This plugin never loads Python from there: the folder can be modified by the user.
"""
from types import SimpleNamespace

from laser_studio.plugin_api import ToolPlugin

from . import build
from .texts import TEXTS


def _dialog(parent, categories, icon_size, on_icon_size, saved=None, bed=None):
    from .dialog import LibraryDialog   # à la première ouverture (vignettes)
    dialog = LibraryDialog(parent, categories, icon_size, saved, bed)
    dialog.icon_size_changed.connect(on_icon_size)
    return dialog


def _choice(dialog):
    item, variants, texts = dialog.chosen()
    return SimpleNamespace(item=item, variants=variants, texts=texts, params=dialog.chosen_params(),
                           images=dialog.chosen_images(), settings=dialog.settings())


# Avant les outils (order=0) ; « library » : identifiant de son bouton déjà enregistré dans les barres d'outils.
PLUGIN = ToolPlugin("library", "ui.vector_library", "menu.tools.library", "view-app-grid",
                    dialog=_dialog, choice=_choice, request=build.request, build=build.build, preload=build.preload,
                    order=0, texts=TEXTS, toolbar_key="library", unavailable="library.empty",
                    start="vector.empty_library", tip="ui.vector_library_tip", description="library.description",
                    help_page="aide/outil-bibliotheque/")
