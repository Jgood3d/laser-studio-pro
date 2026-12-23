"""Fenêtre unique des outils de l'éditeur vectoriel (bibliothèque, boîte, puzzle, porte-clés…) et contrat
facultatif de leurs pages (PageState, prêté aux plugins par plugin_ui).

Utilisation :

    from laser_studio.ui.dialogs.generators import GeneratorsDialog, PageEntry

    dialog = GeneratorsDialog(parent, [PageEntry("box", "Boîte", icon, make_box_dialog,
                                                 description="Boîte à encoches", group="Créer"), ...], start="box")
    if dialog.exec():
        kind, page = dialog.chosen, dialog.page(dialog.chosen)
"""

from laser_studio.ui.dialogs.generators.dialog import GeneratorsDialog, PageEntry
from laser_studio.ui.dialogs.generators.page_state import PageState

__all__ = ["GeneratorsDialog", "PageEntry", "PageState"]
