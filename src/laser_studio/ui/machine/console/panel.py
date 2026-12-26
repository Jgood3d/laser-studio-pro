"""Direct console: sending of a GRBL command typed by hand."""

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QHBoxLayout, QPushButton, QWidget

from laser_studio.i18n import tr
from laser_studio.ui.widgets import HistoryLineEdit


class DirectConsolePanel(QWidget):
    """GRBL command field with history, and "Send" button.

    Without frame: it is placed in the "Connection" panel, under the machine state.

    It sends nothing to the machine: on Enter or on click, it emits command_submitted with the command (without
    surrounding spaces, never empty), adds it to the history (Up / Down arrows) and empties the field.

        panel = DirectConsolePanel()
        panel.command_submitted.connect(engraver.send_console_command)
    """

    command_submitted = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.command_edit = self._command_edit()
        send_button = QPushButton(tr("ui.manual_send"))
        send_button.clicked.connect(self._submit)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.command_edit)
        layout.addWidget(send_button)

    # -- state received from the window / controller

    def set_connected(self, connected):
        """Unlock the console if the engraver is connected.

        Args:
            connected: True to enable the console.
        """
        self.setEnabled(connected)

    # -- construction and signals

    def _command_edit(self):
        edit = HistoryLineEdit()
        edit.setPlaceholderText(tr("ui.manual_grbl_placeholder"))
        edit.returnPressed.connect(self._submit)
        return edit

    def _submit(self):
        """Emit the typed command; an empty input does nothing."""
        command = self.command_edit.text().strip()
        if not command:
            return
        self.command_edit.add_to_history(command)
        self.command_edit.clear()
        self.command_submitted.emit(command)
