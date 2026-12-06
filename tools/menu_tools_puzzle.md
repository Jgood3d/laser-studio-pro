# Ajouter un outil au menu Outils

Les outils de l'éditeur vectoriel sont des plugins : un dossier par outil dans
`src/laser_studio_plugins/tools/`. Au démarrage, `laser_studio/plugin_loader.py`
parcourt ces dossiers ; l'outil apparaît alors tout seul dans la fenêtre des
générateurs, le menu Outils et la liste des boutons de la barre d'outils. Le
reste de l'application n'est pas modifié.

1. `src/laser_studio_plugins/tools/<clé>/build.py` : les arguments de la
   fenêtre et la fabrication des pièces.

   ```python
   from laser_studio.i18n import tr


   def request(ctx, saved):
       """Arguments de la fenêtre ; `saved` : derniers réglages validés, ou None."""
       return ctx.layers, saved


   def build(ctx, choice):
       """Fabrique les pièces et les pose dans l'éditeur."""
       objects = ...                       # calcul, dans vector/ (sans Qt)
       if ctx.import_objects(objects):
           ctx.dialogs.notify(tr("mon_outil.done"))
   ```

   `ctx` (`ToolContext`, voir `laser_studio/plugin_api.py`) donne les calques,
   le plateau, les messages, la pose des objets, la feuille de matière, la
   position du job et le curseur d'attente. `plugin_api.py` contient aussi les
   helpers communs (`piece_images` pour une image raster liée à chaque pièce,
   `place_at_job_offset`, `font_choice`…).

2. `src/laser_studio_plugins/tools/<clé>/__init__.py` : la déclaration.

   ```python
   from laser_studio.plugin_api import ToolPlugin, font_choice

   from . import build


   def _dialog(parent, layers, saved):
       from laser_studio.ui.dialogs.mon_outil import MonOutilDialog   # à la première ouverture
       return MonOutilDialog(parent=parent, layers=layers, saved_settings=saved)


   PLUGIN = ToolPlugin("mon_outil", "ui.vector_mon_outil", "menu.tools.mon_outil", "draw-cuboid",
                       dialog=_dialog, choice=font_choice, request=build.request, build=build.build,
                       order=70)
   ```

   Les arguments de `_dialog` (après `parent`) sont ceux que renvoie `request`.
   `choice(fenêtre)` doit renvoyer au moins `settings` (gardés pour la
   prochaine ouverture).

3. Ajouter les clés de traduction (`title`, `menu_title` et les messages) dans
   les quatre langues.

Pour retirer un outil : supprimer son dossier.
