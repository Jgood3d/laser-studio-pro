"""Contrat (facultatif) entre la fenêtre des générateurs et la page d'un outil, prêté aux plugins par plugin_ui.

Une page qui le suit n'a pas de boutons à elle : elle crée `self.page_state = PageState(self, reset_tip=…)` et y
écrit son état ; la fenêtre le montre dans son pied commun (« Importer » actif ou grisé et son texte, état de
l'aperçu ou erreur au milieu). Elle a aussi, au besoin, `reset_settings()`, appelée par « Réinitialiser ».
« Importer » appelle `accept()` de la page, comme son ancien bouton OK.

Une page sans `page_state` en reçoit un neutre de la fenêtre : « Importer » toujours actif.
"""
from PyQt6.QtCore import QObject, pyqtSignal

LEVELS = ("", "busy", "error")


class PageState(QObject):
    """État d'une page, lu par la fenêtre à chaque `changed` :

    - `ready` : « Importer » actif ;
    - `import_text` : texte du bouton (« Poser 10 porte-clés »), "" pour « Importer » ;
    - `status` : texte du milieu du pied (« Aperçu à jour », le message d'erreur…) ;
    - `level` : "" (information), "busy" (calcul en cours) ou "error" (en rouge, avec Importer grisé par la page) ;
    - `reset_tip` : infobulle de « Réinitialiser » (ce qui est remis, ce qui reste)."""
    changed = pyqtSignal()

    def __init__(self, parent=None, reset_tip=""):
        super().__init__(parent)
        self.ready = True
        self.import_text = ""
        self.status = ""
        self.level = ""
        self.reset_tip = reset_tip

    def update(self, **values):
        """Change les valeurs données (ready=…, status=…) ; `changed` seulement si l'une change vraiment."""
        changed = False
        for name, value in values.items():
            if name not in ("ready", "import_text", "status", "level"):
                raise AttributeError(name)
            if name == "level" and value not in LEVELS:
                raise ValueError(value)
            if getattr(self, name) != value:
                setattr(self, name, value)
                changed = True
        if changed:
            self.changed.emit()
