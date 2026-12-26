"""Input field with history, like a terminal."""
from PyQt6.QtWidgets import QLineEdit
from PyQt6.QtCore import Qt


class HistoryLineEdit(QLineEdit):
    """QLineEdit with a history of commands recalled with the Up/Down arrows, like a classic terminal. Used for the
    GRBL manual command field.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self._history = []
        self._history_index = -1

    def add_to_history(self, text):
        """Add a command to the history, unless empty or same as the last one.

        Args:
            text: command entered.
        """
        text = text.strip()
        if not text:
            return
        if not self._history or self._history[-1] != text:
            self._history.append(text)
        self._history_index = len(self._history)

    def keyPressEvent(self, event):
        """Browse the history with the Up and Down arrows.

        Args:
            event: Qt key event.
        """
        if event.key() == Qt.Key.Key_Up:
            if self._history and self._history_index > 0:
                self._history_index -= 1
                self.setText(self._history[self._history_index])
            event.accept()
            return
        if event.key() == Qt.Key.Key_Down:
            # Déjà sur la ligne « nouvelle saisie » : Bas ne doit pas effacer
            # ce que l'utilisateur est en train de taper.
            if self._history and self._history_index < len(self._history):
                if self._history_index < len(self._history) - 1:
                    self._history_index += 1
                    self.setText(self._history[self._history_index])
                else:
                    self._history_index = len(self._history)
                    self.clear()
            event.accept()
            return
        super().keyPressEvent(event)
