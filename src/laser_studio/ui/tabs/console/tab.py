"""Onglet « Console / G-Code »."""

from PyQt6.QtCore import QTimer
from PyQt6.QtGui import QFontDatabase
from PyQt6.QtWidgets import QLabel, QPlainTextEdit, QVBoxLayout, QWidget

from laser_studio.i18n import tr

# Caractères ajoutés à chaque tour de la boucle d'événements quand la console se remplit d'un gros G-Code (environ
# 8 ms par paquet) ; un G-Code plus court que INSTANT_CHARS est affiché d'un coup.
FILL_CHUNK_CHARS = 40_000
INSTANT_CHARS = 200_000


def _as_shown(text):
    """`text` tel que la console le rend une fois affiché : Qt n'a qu'une fin de ligne, et pas d'espace insécable.
    Le G-Code envoyé est ainsi le même, octet pour octet, que la console ait eu le temps de se remplir ou non."""
    text = text.replace("\r\n", "\n").replace("\xa0", " ")
    for end_of_line in "\r\u2028\u2029\ufdd0\ufdd1":
        text = text.replace(end_of_line, "\n")
    return text


class ConsoleTab(QWidget):
    """Console : G-Code généré (ou importé), et rien d'autre.

    `console_edit` est relu par l'export et la file d'attente : les messages
    des actions vont dans la barre d'état (log_message). Les statistiques du job
    sont à droite de l'aperçu 2D (JobStatsPanel), et l'enregistrement du
    G-Code dans le menu Fichier. L'onglet est masqué au démarrage
    (menu Affichage). Le plein écran est celui de la barre principale.

    Un gros G-Code remplit la console par paquets, sans figer l'interface, et seulement quand l'onglet est
    affiché : une photo donne des millions de lignes, que personne ne lit le plus souvent. Pendant ce temps elle
    est en lecture seule et gcode() rend déjà le texte complet.

        tab = ConsoleTab()
        tab.set_gcode(gcode)
        tab.gcode()
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.addWidget(QLabel(tr("ui.generated_console_label")))
        self.console_edit = QPlainTextEdit()
        self.console_edit.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        layout.addWidget(self.console_edit)
        self._filling = None              # texte complet, tant qu'il n'est pas tout affiché
        self._filled = 0                  # caractères de ce texte déjà affichés
        self._fill_timer = QTimer(self)
        self._fill_timer.setInterval(0)
        self._fill_timer.timeout.connect(self._fill_next)

    def gcode(self):
        """G-Code affiché (relu par l'export, la file d'attente et l'envoi au laser), complet même pendant
        que la console se remplit."""
        if self._filling is not None:
            return self._filling
        return self.console_edit.toPlainText()

    def set_gcode(self, text):
        self._fill_timer.stop()
        self._filling = None
        if len(text) <= INSTANT_CHARS:
            self.console_edit.setReadOnly(False)
            self.console_edit.setPlainText(text)
            return
        self._filling, self._filled = _as_shown(text), 0
        self.console_edit.setReadOnly(True)
        self.console_edit.clear()
        if self.isVisible():
            self._fill_timer.start()

    def is_filling(self):
        return self._filling is not None

    def showEvent(self, event):
        super().showEvent(event)
        if self._filling is not None:
            self._fill_timer.start()

    def hideEvent(self, event):
        super().hideEvent(event)
        self._fill_timer.stop()           # reprend là où il en est au prochain affichage

    def _fill_next(self):
        text, start = self._filling, self._filled
        end = text.find("\n", start + FILL_CHUNK_CHARS)
        chunk = text[start:] if end < 0 else text[start:end]
        if start == 0:
            self.console_edit.setPlainText(chunk)
        else:
            self.console_edit.appendPlainText(chunk)
        self._filled = end + 1
        if end < 0:
            self._fill_timer.stop()
            self._filling = None
            self.console_edit.setReadOnly(False)
