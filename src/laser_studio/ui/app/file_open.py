"""Projet ouvert depuis le système : double-clic sur un .lsp, « Ouvrir avec », ou `laser-studio-pro projet.lsp`.

Windows et Linux passent le fichier en argument ; macOS l'envoie par un événement (QFileOpenEvent), au lancement
comme application déjà ouverte. Les fichiers arrivés avant que la fenêtre soit prête attendent `attach`.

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
    return path.lower().endswith(PROJECT_SUFFIXES) and os.path.isfile(path)


class ProjectFileOpener(QObject):
    def __init__(self, app):
        super().__init__(app)
        self._open = None
        self.pending = [path for path in app.arguments()[1:] if is_project_file(path)]
        app.installEventFilter(self)

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.FileOpen:
            self.request(event.file())
            return True
        return False

    def request(self, path):
        if not is_project_file(path):
            return
        if self._open is None:
            self.pending.append(path)
        else:
            self._open(path)

    def attach(self, open_path):
        """La fenêtre est prête : ouvre les projets en attente, puis ceux qui arriveront."""
        self._open = open_path
        pending, self.pending = self.pending, []
        for path in pending:
            open_path(path)
