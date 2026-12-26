"""Menu Outils : assistants ponctuels, hors du flux principal d'un job."""

from PyQt6.QtWidgets import QMenu

from laser_studio.i18n import tr


class ToolsMenu(QMenu):
    """Menu Outils : matrice de test, Stencil Studio, onglets annexes, import vectoriel, puis le
    sous-menu Générateurs, une entrée par outil de la fenêtre des générateurs (bibliothèque comprise)."""

    def __init__(self, actions, parent=None):
        super().__init__(tr("menu.tools"), parent)
        generators = set(actions.generator_actions.values())
        for action in actions.tool_actions:
            self.addAction(action)
        for action in actions.vector_tool_actions:
            if action not in generators:
                self.addAction(action)
        self.generators_menu = self.addMenu(tr("ui.vector_generators"))
        for action in actions.vector_tool_actions:
            if action in generators:
                self.generators_menu.addAction(action)
