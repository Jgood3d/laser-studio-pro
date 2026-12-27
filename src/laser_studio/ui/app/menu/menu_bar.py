"""Menu bar of the main window."""

from PyQt6.QtWidgets import QMenuBar

from laser_studio.ui.app.menu.file_menu import FileMenu
from laser_studio.ui.app.menu.help_menu import HelpMenu
from laser_studio.ui.app.menu.job_menu import JobMenu
from laser_studio.ui.app.menu.tools_menu import ToolsMenu


class AppMenuBar(QMenuBar):
    """Menu bar: File (settings included), Job, Tools and Help.

    It only arranges the actions of AppActions, which emits the signals.
    """

    def __init__(self, actions, parent=None):
        super().__init__(parent)
        self.file_menu = FileMenu(actions, self)
        self.job_menu = JobMenu(actions, self)
        self.tools_menu = ToolsMenu(actions, self)
        self.help_menu = HelpMenu(actions, self)
        for menu in (
            self.file_menu,
            self.job_menu,
            self.tools_menu,
            self.help_menu,
        ):
            self.addMenu(menu)

    def fold(self):
        """Small screen: the bar takes no more height, and its menus go to the ☰ button of the header (returned
        here). It stays shown, at zero pixel: the shortcuts of their actions (Ctrl+S, F5…) work as before, and
        Alt + letter too for a title with an underlined letter ("&Fichier").

        Returns:
            The actions of the menus, to put in the ☰ button of the header.
        """
        self.setFixedHeight(0)
        return self.actions()
