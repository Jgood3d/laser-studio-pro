"""Barre de menus de la fenêtre principale."""

from PyQt6.QtWidgets import QMenuBar

from laser_studio.ui.app.menu.file_menu import FileMenu
from laser_studio.ui.app.menu.help_menu import HelpMenu
from laser_studio.ui.app.menu.job_menu import JobMenu
from laser_studio.ui.app.menu.tools_menu import ToolsMenu


class AppMenuBar(QMenuBar):
    """Barre de menus : Fichier (paramètres compris), Job, Outils et Aide.

    Elle ne fait que ranger les actions de AppActions, qui émet les signaux.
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
        """Petit écran : la barre ne prend plus de hauteur, et ses menus passent au bouton ☰ de l'en-tête (renvoyés
        ici). Elle reste affichée, à zéro pixel : les raccourcis de leurs actions (Ctrl+S, F5…) marchent comme
        avant, et Alt + lettre aussi pour un titre à lettre soulignée (« &Fichier »)."""
        self.setFixedHeight(0)
        return self.actions()
