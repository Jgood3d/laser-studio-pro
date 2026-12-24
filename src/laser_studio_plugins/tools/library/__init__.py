"""Bibliothèque : modèles prêts à graver ou découper (trophées, médailles…), importés dans l'éditeur.

Les modèles sont des données, pas du code : un dossier par modèle dans resources/library/ (.svg, info.json,
photo), lus par catalog.py. Ce plugin n'y charge jamais de Python : le dossier est modifiable par l'utilisateur.
Seuls les modèles paramétriques (dimensions réglables dans la fiche) passent par un générateur, qui est du code de
ce plugin (builders.py) : l'info.json d'un modèle ne peut que le nommer.

    catalog.py      catalogue des modèles, sans Qt
    builders.py     modèles paramétriques : le SVG calculé d'après des dimensions, sans Qt
    parametric.py   dimensions bornées et fichier SVG d'un modèle paramétrique, sans Qt
    dialog.py       grille des modèles et fiche d'un modèle, dans la même page
    thumbnails.py   vignettes et aperçus
    build.py        arguments de la page et import du modèle choisi
    texts.py        traductions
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
