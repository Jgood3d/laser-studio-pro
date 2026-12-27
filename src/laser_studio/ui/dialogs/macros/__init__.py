""""Macros" window: list of the macros of the user and their detail.

Usage:

    from laser_studio.ui.dialogs.macros import MacroEditorDialog

    macros = MacroEditorDialog(macros, profiles, read_file, write_file, parent).run()   # list, or None
"""

from laser_studio.ui.dialogs.macros.dialog import MacroEditorDialog

__all__ = ["MacroEditorDialog"]
