"""Menu Aide : version, recherche d'une action, documentation, premiers pas, journal de diagnostic, puis
« À propos et soutien » (support, communauté, ko-fi)."""

from PyQt6.QtWidgets import QMenu

from laser_studio.i18n import tr


class HelpMenu(QMenu):
    """Menu Aide : version (non cliquable), puis les boîtes de dialogue."""

    def __init__(self, actions, parent=None):
        super().__init__(tr("menu.help"), parent)
        self.addAction(actions.version)
        self.addSeparator()
        self.addAction(actions.search)
        self.addAction(actions.documentation)
        self.addAction(actions.first_steps)
        self.addAction(actions.diagnostic_log)
        self.addSeparator()
        self.addAction(actions.about)
