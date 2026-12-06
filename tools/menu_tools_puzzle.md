# Ajouter un outil au menu Outils

Les outils de l'éditeur vectoriel sont des plugins : un dossier par outil dans
`src/laser_studio_plugins/tools/`. Au démarrage, `laser_studio/plugin_loader.py`
parcourt ces dossiers ; l'outil apparaît alors tout seul dans la fenêtre des
générateurs, le menu Outils et la liste des boutons de la barre d'outils.

1. Créer `src/laser_studio_plugins/tools/<clé>/__init__.py` :

   ```python
   from laser_studio.plugin_api import ToolPlugin, font_choice


   def _dialog(parent, layers, saved):
       from laser_studio.ui.dialogs.mon_outil import MonOutilDialog   # à la première ouverture
       return MonOutilDialog(parent=parent, layers=layers, saved_settings=saved)


   PLUGIN = ToolPlugin("mon_outil", "ui.vector_mon_outil", "menu.tools.mon_outil", "draw-cuboid",
                       _dialog, font_choice, order=70)
   ```

2. Ajouter les deux clés de traduction (`title`, `menu_title`) dans les quatre
   langues.
3. Dans `GeneratorsController.open_generators` : les arguments de la fenêtre
   (`requests["mon_outil"]`) et la fabrication des pièces (`_make_mon_outil`).
   Cette dernière étape disparaîtra quand la fabrication passera dans le plugin.

Pour retirer un outil : supprimer son dossier.
