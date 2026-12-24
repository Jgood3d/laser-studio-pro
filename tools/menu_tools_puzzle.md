# Ajouter un outil au menu Outils

Les outils de l'éditeur vectoriel sont des plugins : un dossier par outil dans
`src/laser_studio_plugins/tools/`. Au démarrage, `laser_studio/plugin_loader.py`
parcourt ces dossiers ; l'outil apparaît alors tout seul dans la fenêtre des
générateurs, le menu Outils, l'accueil du canevas vide et la liste des boutons
de la barre d'outils. Le reste de l'application n'est pas modifié.

Modèle : `src/laser_studio_plugins/tools/puzzle/`.

```
tools/mon_outil/
    __init__.py   déclaration (PLUGIN = ToolPlugin(...))
    geometry.py   calcul des pièces, sans Qt (testable seul)
    dialog.py     fenêtre de réglages
    build.py      arguments de la fenêtre et pose des pièces dans l'éditeur
    texts.py      traductions (TEXTS), clés commençant par « mon_outil. »
```

## Règle des dépendances

Un plugin n'importe de l'application que deux modules (un test le vérifie) :

- `laser_studio.plugin_api` : `ToolPlugin`, `ToolContext`, `tr`,
  `generator_error_text`, `path_object` / `merge_path_objects` (tracés →
  objets de l'éditeur), `piece_images` (image raster liée à chaque pièce),
  `place_at_job_offset`, `font_choice`, `sheet_choice`… ;
- `laser_studio.plugin_ui` : aides Qt pour la fenêtre (`LayerPicker` pour
  le calque de destination, `layer_label`, `theme_color`, `double_spin`,
  `int_spin`).

La fenêtre de l'outil a une méthode `settings()` : la fenêtre des générateurs
la relève à chaque fermeture et ces réglages reviennent dans `saved`, même
après un redémarrage. L'outil n'enregistre rien lui-même.

S'il manque quelque chose, on l'ajoute à l'un de ces deux modules plutôt que
d'importer le reste de l'application. Les plugins ne s'importent pas entre eux.

## build.py

```python
from laser_studio.plugin_api import GENERATOR_OFFSET_MM, path_object, tr

from . import geometry


def request(ctx, saved):
    """Arguments de la fenêtre ; `saved` : derniers réglages validés, ou None."""
    return ctx.layers, saved


def build(ctx, choice):
    """Fabrique les pièces et les pose dans l'éditeur."""
    result = geometry.build(choice.params)
    objects = [path_object(result.outline, True, "mon_outil:contour", choice.cut_layer,
                           GENERATOR_OFFSET_MM, GENERATOR_OFFSET_MM)]
    if ctx.import_objects(objects):
        ctx.dialogs.notify(tr("mon_outil.done"))
```

`ctx` (`ToolContext`) donne les calques, le plateau, les messages, la pose des
objets, la feuille de matière, la position du job et le curseur d'attente.

## __init__.py

```python
from types import SimpleNamespace

from laser_studio.plugin_api import ToolPlugin

from . import build
from .texts import TEXTS


def _dialog(parent, layers, saved):
    from .dialog import MonOutilDialog   # à la première ouverture
    return MonOutilDialog(parent=parent, layers=layers, saved_settings=saved)


def _choice(d):
    return SimpleNamespace(params=d.params(), cut_layer=d.cut_layer_id(), settings=d.settings())


PLUGIN = ToolPlugin("mon_outil", "mon_outil.title", "mon_outil.menu", "draw-cuboid",
                    dialog=_dialog, choice=_choice, request=build.request, build=build.build,
                    order=70, texts=TEXTS, description="mon_outil.description",
                    help_page="aide/outil-mon-outil/")
```

Les arguments de `_dialog` (après `parent`) sont ceux que renvoie `request`.
`description` : la ligne grise sous le nom dans la fenêtre des générateurs ;
`help_page` : lien relatif de sa page sur le site de la documentation,
`documentation/aide/outil-mon-outil.md` (une par outil, ouverte dans le
navigateur par « ? » et F1 ; voir le skill `plugins`). La fenêtre n'a pas de boutons à elle : elle crée
`self.page_state = PageState(self)` (`plugin_ui`) et y écrit si l'import est
possible, l'état ou l'erreur ; « Réinitialiser » appelle sa méthode
`reset_settings()`. Son aperçu hérite de `ZoomablePreview` et se pose dans un
`PreviewPane` (`plugin_ui`) : légende, zoom, dimensions, comme le puzzle.
`choice(fenêtre)` renvoie au moins `settings` (gardés pour la prochaine
ouverture). Les traductions sont ajoutées à celles de l'application quand le
plugin est découvert ; une clé déjà prise écarte le plugin.

Pour retirer un outil : supprimer son dossier.
