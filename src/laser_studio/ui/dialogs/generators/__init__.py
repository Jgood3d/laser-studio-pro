"""Single window of the tools of the vector editor (library, box, puzzle, keychain…) and optional contract of their
pages (PageState, lent to plugins by plugin_ui).

Usage:

    from laser_studio.ui.dialogs.generators import GeneratorsDialog, PageEntry

    dialog = GeneratorsDialog(parent, [PageEntry("box", "Boîte", icon, make_box_dialog,
                                                 description="Boîte à encoches", group="Créer"), ...],
                                                 start="box")
    if dialog.exec():
        kind, page = dialog.chosen, dialog.page(dialog.chosen)
"""

from laser_studio.ui.dialogs.generators.dialog import GeneratorsDialog, PageEntry
from laser_studio.ui.dialogs.generators.page_state import PageState

__all__ = ["GeneratorsDialog", "PageEntry", "PageState"]
