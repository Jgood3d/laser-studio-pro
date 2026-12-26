""""Console / G-Code" tab."""

from PyQt6.QtCore import QTimer
from PyQt6.QtGui import QFontDatabase
from PyQt6.QtWidgets import QLabel, QPlainTextEdit, QVBoxLayout, QWidget

from laser_studio.i18n import tr

# Caractères ajoutés à chaque tour de la boucle d'événements quand la console se remplit d'un gros G-Code (environ
# 8 ms par paquet) ; un G-Code plus court que INSTANT_CHARS est affiché d'un coup.
FILL_CHUNK_CHARS = 40_000
INSTANT_CHARS = 200_000


def _as_shown(text):
    """`text` as the console gives it back once displayed: Qt has only one line ending, and no non-breaking space.
    The sent G-Code is thus the same, byte for byte, whether the console had time to fill or not.

    Args:
        text: G-Code.

    Returns:
        The text as Qt gives it back once displayed.
    """
    text = text.replace("\r\n", "\n").replace("\xa0", " ")
    for end_of_line in "\r\u2028\u2029\ufdd0\ufdd1":
        text = text.replace(end_of_line, "\n")
    return text


class ConsoleTab(QWidget):
    """Console: generated (or imported) G-Code, and nothing else.

    `console_edit` is read again by the export and the queue: the messages of the actions go to the status bar
    (log_message). The job statistics are on the right of the 2D preview (JobStatsPanel), and saving the G-Code
    is in the File menu. The tab is hidden at startup (View menu). Full screen is that of the main toolbar.

    A large G-Code fills the console in batches, without freezing the interface, and only when the tab is
    displayed: a photo gives millions of lines, which most of the time nobody reads. Meanwhile it is read only
    and gcode() already returns the full text.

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
        """Displayed G-Code (read again by the export, the queue and the sending to the laser), complete even while
        the console is filling.

        Returns:
            The whole G-Code, even while the console is filling.
        """
        if self._filling is not None:
            return self._filling
        return self.console_edit.toPlainText()

    def set_gcode(self, text):
        """Show a G-Code, in batches if it is large.

        Args:
            text: G-Code to show.
        """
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
        """True while the console is being filled.

        Returns:
            True while batches remain to show.
        """
        return self._filling is not None

    def showEvent(self, event):
        """Resume filling when the tab is shown.

        Args:
            event: Qt show event.
        """
        super().showEvent(event)
        if self._filling is not None:
            self._fill_timer.start()

    def hideEvent(self, event):
        """Stop filling while the tab is hidden.

        Args:
            event: Qt hide event.
        """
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
