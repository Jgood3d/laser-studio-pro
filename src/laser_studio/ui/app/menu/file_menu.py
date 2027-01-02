"""File menu: drawing or image (open, add, reload, recent), projects (new, open, recent, save), import and saving of
the G-Code, export of the vector drawing (SVG, DXF), engraving history, settings and quit.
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
        self.addSeparator()
        self.addAction(actions.open_file)
        self.addAction(actions.add_file)
        self.addAction(actions.reload_file)
        self.recent_files_menu = self.addMenu(actions.recent_projects_icon, tr("menu.file.recent_files"))
        self.recent_files_menu.setToolTipsVisible(True)     # two files of the same name: the folder tells them apart
        self.set_recent_files([])
        self.addSeparator()
        self.addAction(actions.open_project)
        self.recent_projects_menu = self.addMenu(
            actions.recent_projects_icon, tr("menu.file.recent_projects")
        )
        self.set_recent_projects([])
        self.addAction(actions.save_project)
        self.addAction(actions.save_project_as)
        self.addSeparator()
        self.addAction(actions.gcode_import)
        # One entry per extension; the submenu stays greyed out as long as no
        # G-Code has been generated (AppActions.set_gcode_export_enabled).
        self.gcode_export_menu = self.addMenu(
            actions.gcode_export_icon, tr("menu.file.save_gcode")
        )
        for action in actions.gcode_export_actions.values():
            self.gcode_export_menu.addAction(action)
        self.gcode_export_menu.setEnabled(False)
        actions.gcode_export_enabled_changed.connect(
            self.gcode_export_menu.setEnabled
        )
        # The vector editor drawing as SVG or DXF, for another software or to share it.
        self.vector_export_menu = self.addMenu(
            actions.vector_export_icon, tr("menu.file.export_vector")
        )
        for action in actions.vector_export_actions.values():
            self.vector_export_menu.addAction(action)
        self.addSeparator()
        self.addAction(actions.history)                      # engraving history
        self.addAction(actions.machine_params_window)       # "Paramètres…": the window of all settings
        self.addAction(actions.quit)

    def set_recent_projects(self, paths):
        """Fill the submenu of recent projects.

        A click emits AppActions.recent_project_requested(path).

        Args:
            paths: recent project files, most recent first; empty shows a disabled "no recent project"
                entry.
        """
        self._fill_recent(self.recent_projects_menu, paths, self._actions.recent_project_requested)

    def set_recent_files(self, paths):
        """Fill the submenu of recently imported drawings and images; "Recharger" (reload) is enabled if there is one.

        A click emits AppActions.recent_file_requested(path).

        Args:
            paths: imported files, most recent first; empty shows a disabled "none" entry.
        """
        self._fill_recent(self.recent_files_menu, paths, self._actions.recent_file_requested)
        self._actions.reload_file.setEnabled(bool(paths))

    @staticmethod
    def _fill_recent(menu, paths, signal):
        """One entry per file of `paths` in `menu`: its name, its path in a tooltip; a click emits signal(path)."""
        menu.clear()
        if not paths:
            menu.addAction(tr("project.no_recent")).setEnabled(False)
            return
        for path in paths:
            action = menu.addAction(os.path.basename(path))
            action.setToolTip(path)
            action.triggered.connect(lambda _checked=False, p=path: signal.emit(p))
