"""GRBL state of the machine, and unlocking in alarm."""

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QLabel, QPushButton, QVBoxLayout, QWidget

from laser_studio.i18n import tr

# Not a GRBL state: shown in its place when the engraver stops answering (MachineConnection.unresponsive_changed).
UNRESPONSIVE_STATE = "Unresponsive"

# Colour of the state label according to the GRBL state, grey for an unknown state.
STATE_COLORS = {
    UNRESPONSIVE_STATE: "#f39c12",
    "Idle": "#2ecc71",
    "Run": "#3498db",
    "Hold": "#e67e22",
    "Alarm": "#e74c3c",
    "Home": "#9b59b6",
    "Jog": "#1abc9c",
}
UNKNOWN_STATE_COLOR = "#cccccc"
NO_VALUE = "—"


def state_text(state):
    """GRBL state in the interface language ("Idle" -> "Ready"); an unknown state keeps its GRBL name.

    Args:
        state: GRBL state name, such as "Idle".

    Returns:
        The translated name, or `state` itself if unknown.
    """
    key = f"grbl_state.{state}"
    text = tr(key)
    return state if text == key else text


class MachineStateView(QWidget):
    """Label of the GRBL state ("State: Idle"), coloured according to the state.

    It does not read the machine: the window (later a controller) passes it each received state through
    set_state(). The "Unlock" button only appears in alarm, and emits unlock_requested:

        view = MachineStateView()
        view.unlock_requested.connect(engraver.unlock)
        view.set_state("Alarm")
    """

    unlock_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.state_label = QLabel()
        self.unlock_button = self._unlock_button()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.state_label)
        layout.addWidget(self.unlock_button)
        self.set_state(None)

    def set_state(self, state):
        """Show the GRBL state; None (engraver disconnected): a grey dash.

        Args:
            state: GRBL state name, or None when disconnected.
        """
        self.state_label.setText(
            tr("ui.dro_state").format(value=NO_VALUE if state is None else state_text(state))
        )
        color = STATE_COLORS.get(state, UNKNOWN_STATE_COLOR)
        self.state_label.setStyleSheet(f"color: {color}; font-weight: bold;")
        # The button appears by itself as soon as the Alarm state is detected
        # (e.g. limit switch triggered) and disappears as soon as the state changes:
        # never an automatic unlock without a deliberate action.
        self.unlock_button.setVisible(state == "Alarm")

    def _unlock_button(self):
        """Red "Unlock" button, hidden out of alarm."""
        button = QPushButton(tr("ui.unlock_alarm"))
        button.setStyleSheet(
            "background-color: #c0392b; color: white; "
            "font-weight: bold; padding: 3px 10px;"
        )
        button.clicked.connect(self.unlock_requested)
        button.setVisible(False)
        return button
