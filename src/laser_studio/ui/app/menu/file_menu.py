"""File menu: projects (new, open, recent, save), import and saving of the G-Code, export of the vector drawing
(SVG, DXF), engraving history, settings and quit.
"""

import os

from PyQt6.QtWidgets import QMenu

from laser_studio.i18n import tr


class FileMenu(QMenu):
    """File menu, built from the actions of AppActions."""

    def __init__(self, actions, parent=None):
        super().__init__(tr("menu.file"), parent)
        self._actions = actions
        self.addAction(actions.new_project)
        self.addAction(actions.open_project)
        self.recent_projects_menu = self.addMenu(
            actions.recent_projects_icon, tr("menu.file.recent_projects")
        )
        self.set_recent_projects([])
        self.addAction(actions.save_project)
        self.addAction(actions.save_project_as)
        self.addSeparator()
        self.addAction(actions.gcode_import)
        # Une entrée par extension ; le sous-menu reste grisé tant qu'aucun
        # G-Code n'a été généré (AppActions.set_gcode_export_enabled).
        self.gcode_export_menu = self.addMenu(
            actions.gcode_export_icon, tr("menu.file.save_gcode")
        )
        for action in actions.gcode_export_actions.values():
            self.gcode_export_menu.addAction(action)
        self.gcode_export_menu.setEnabled(False)
        actions.gcode_export_enabled_changed.connect(
            self.gcode_export_menu.setEnabled
        )
        # Le dessin de l'éditeur vectoriel en SVG ou DXF, pour un autre logiciel ou pour le partager.
        self.vector_export_menu = self.addMenu(
            actions.vector_export_icon, tr("menu.file.export_vector")
        )
        for action in actions.vector_export_actions.values():
            self.vector_export_menu.addAction(action)
        self.addSeparator()
        self.addAction(actions.history)                      # historique des gravures
        self.addAction(actions.machine_params_window)       # « Paramètres… » : la fenêtre de tous les réglages
        self.addAction(actions.quit)

    def set_recent_projects(self, paths):
        """Fill the submenu of recent projects.

        A click emits AppActions.recent_project_requested(path).

        Args:
            paths: recent project files, most recent first; empty shows a disabled "no recent project"
                entry.
        """
        menu = self.recent_projects_menu
        menu.clear()
        if not paths:
            menu.addAction(tr("project.no_recent")).setEnabled(False)
            return
        for path in paths:
            action = menu.addAction(os.path.basename(path))
            action.setToolTip(path)
            action.triggered.connect(
                lambda _checked=False, p=path: (
                    self._actions.recent_project_requested.emit(p)
                )
            )
