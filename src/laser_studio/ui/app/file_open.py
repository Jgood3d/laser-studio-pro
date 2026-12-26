"""Project opened from the system: double click on a .lsp, "Open with", or `laser-studio-pro project.lsp`.

Windows and Linux pass the file as argument; macOS sends it through an event (QFileOpenEvent), at launch as well
as with the application already open. Files arrived before the window is ready wait for `attach`.

    opener = ProjectFileOpener(app)
    ...
    opener.attach(window.project.open_path)
"""
import os

from PyQt6.QtCore import QEvent, QObject

from laser_studio.controllers.project import PROJECT_EXTENSION

# Les anciens projets .json s'ouvrent aussi par la ligne de commande.
PROJECT_SUFFIXES = (PROJECT_EXTENSION, ".json")


def is_project_file(path):
    """True if `path` is an existing project file.

    Args:
        path: path of a file, checked on its suffix and existence.

    Returns:
        True for an existing file with a project suffix.
    """
    return path.lower().endswith(PROJECT_SUFFIXES) and os.path.isfile(path)


class ProjectFileOpener(QObject):
    """Receive the project files opened from the system and open them once the window is ready."""

    def __init__(self, app):
        super().__init__(app)
        self._open = None
        self.pending = [path for path in app.arguments()[1:] if is_project_file(path)]
        app.installEventFilter(self)

    def eventFilter(self, obj, event):
        """Catch the QFileOpenEvent of macOS.

        Args:
            obj: object that receives the event.
            event: Qt event, only `FileOpen` is handled.

        Returns:
            True if the event was a file opening.
        """
        if event.type() == QEvent.Type.FileOpen:
            self.request(event.file())
            return True
        return False

    def request(self, path):
        """Open the project `path`, or keep it pending if the window is not ready.

        Args:
            path: file to open, ignored if it is not a project file.
        """
        if not is_project_file(path):
            return
        if self._open is None:
            self.pending.append(path)
        else:
            self._open(path)

    def attach(self, open_path):
        """The window is ready: open the pending projects, then those to come.

        Args:
            open_path: function that opens a project path, called for the pending ones too.
        """
        self._open = open_path
        pending, self.pending = self.pending, []
        for path in pending:
            open_path(path)
