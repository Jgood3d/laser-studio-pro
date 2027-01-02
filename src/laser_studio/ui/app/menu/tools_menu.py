"""Tools menu: occasional assistants, outside the main flow of a job."""

from PyQt6.QtWidgets import QMenu

from laser_studio.i18n import tr


class ToolsMenu(QMenu):
    """Tools menu: focusing laser, test matrix, Stencil Studio, side tabs, then the Generators submenu, one entry per
    tool of the generators window (library included). The import of drawings and images is in the File menu.
    """

    def __init__(self, actions, parent=None):
        super().__init__(tr("menu.tools"), parent)
        for action in actions.tool_actions:
            self.addAction(action)
        self.generators_menu = self.addMenu(tr("ui.vector_generators"))
        for action in actions.vector_tool_actions:
            self.generators_menu.addAction(action)
