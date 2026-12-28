"""Tools menu: occasional assistants, outside the main flow of a job."""

from PyQt6.QtWidgets import QMenu

from laser_studio.i18n import tr


class ToolsMenu(QMenu):
    """Tools menu: focusing laser, test matrix, Stencil Studio, side tabs, vector import, then the Generators submenu,
    one entry per tool of the generators window (library included).
    """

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
