"""Machine panel under the tabs: sent G-Code, connection, control, job actions."""

from PyQt6.QtGui import QFont, QFontMetrics
from PyQt6.QtWidgets import QHBoxLayout, QProgressBar, QSizePolicy, QVBoxLayout, QWidget

from laser_studio.i18n import tr
from laser_studio.models import machine_state as ms
from laser_studio.ui.machine.connection import ConnectionPanel
from laser_studio.ui.machine.controls import JogControlPanel
from laser_studio.ui.machine.job_actions import JobActionsPanel
from laser_studio.ui.machine.sent_gcode import SentGcodeLog


class MachinePanel(QWidget):
    """Assemble the panels of the machine, under the tabs.

    A row of four frames (sent G-Code, connection, control, job actions), then the engraving progress. The job
    position on the bed is in the "2D G-Code preview" tab. The GRBL state and the direct console are in the
    "Connection" frame, the X / Y / Z position at the bottom of the control.

    It does not drive the machine: each subpanel emits its signals, to which the window (later a controller)
    subscribes directly:

        panel = MachinePanel(ports_model, max_speed=6000)
        panel.connection_panel.connect_requested.connect(engraver.toggle_connection)
        panel.connection_panel.unlock_requested.connect(engraver.unlock)
        panel.jog_panel.jog_requested.connect(engraver.jog)
        panel.set_machine_state(False, connection.can)
        panel.set_status("Idle", 12.5, 30.0, 0.0)
        panel.sent_gcode_log.append_lines(["G21"])

    `ports_model`: model of the list of ports, shared with the materials page.
    """

    def __init__(self, ports_model, max_speed, parent=None):
        super().__init__(parent)
        self.sent_gcode_log = SentGcodeLog()
        self.connection_panel = ConnectionPanel(ports_model)
        self.jog_panel = JogControlPanel(max_speed)
        self.job_actions_panel = JobActionsPanel()
        self.progress_bar = self._progress_bar()
        self.progress_bar.setVisible(False)          # affichée pendant un envoi seulement (JobDisplay)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(self._machine_row())
        layout.addWidget(self.progress_bar)
        # Place libre en bas, pas dans les cadres
        layout.addStretch()

    # -- état reçu de la fenêtre / du contrôleur

    def set_machine_state(self, connected, can):
        """Buttons enabled according to the engraver state: `can(action)` (MachineConnection.can, table of
        models/machine_state.py). The connection button shows "Connect" or "Disconnect" according to `connected`;
        the follow-up of the sent G-Code remains readable.

        Args:
            connected: True if the engraver is connected.
            can: function (machine_state action) returning True if allowed.
        """
        self.connection_panel.set_connected(connected)
        self.connection_panel.connect_button.setEnabled(can(ms.CONNECT) or can(ms.DISCONNECT))
        self.connection_panel.console.set_connected(can(ms.CONSOLE))
        self.jog_panel.set_allowed(can)
        self.job_actions_panel.set_allowed(can)

    def set_status(self, state, x=0.0, y=0.0, z=0.0):
        """GRBL state (Connection frame) and position in mm (below the control).

        `state` None (engraver disconnected): no more known state nor position, dashes are shown.

        Args:
            state: GRBL state name, or None when disconnected.
            x: machine X in mm.
            y: machine Y in mm.
            z: machine Z in mm.
        """
        self.connection_panel.set_state(state)
        self.jog_panel.set_position(None if state is None else x, y, z)

    # -- construction

    def _machine_row(self):
        """Four frames side by side.

        Sent G-Code on the left, then the connection, the control and the job actions. The control and the
        actions keep their natural size (their buttons do not grow); the free space is shared between the sent
        G-Code and the connection (field of the direct console).

        Returns:
            The QHBoxLayout of the four frames.
        """
        # Pas la connexion : toujours plus large que son titre, et sa largeur minimale suit le texte du bouton.
        for box in (self.sent_gcode_log, self.jog_panel, self.job_actions_panel):
            self._fit_box_width(box)
        # Sans facteur d'étirement : fenêtre étroite, la connexion garde d'abord sa taille naturelle (port lisible,
        # bouton entier) et le G-Code envoyé se contente du reste.
        expanding, preferred = QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
        self.sent_gcode_log.setSizePolicy(expanding, preferred)
        self.sent_gcode_log.text_edit.setSizePolicy(QSizePolicy.Policy.Ignored, expanding)
        self.connection_panel.setSizePolicy(expanding, preferred)
        self.jog_panel.setSizePolicy(QSizePolicy.Policy.Maximum, preferred)
        self.job_actions_panel.setSizePolicy(QSizePolicy.Policy.Maximum, preferred)
        machine_row = QHBoxLayout()
        machine_row.addWidget(self.sent_gcode_log)
        machine_row.addWidget(self.connection_panel)
        machine_row.addWidget(self.jog_panel)
        machine_row.addWidget(self.job_actions_panel)
        return machine_row

    @staticmethod
    def _progress_bar():
        """Progress of the current engraving, for instance "Engraving: 42%".

        The window makes it advance as the G-Code lines are acknowledged by the engraver; it remains at 100 %
        once the job is finished.

        Returns:
            The QProgressBar, at 0.
        """
        bar = QProgressBar()
        # %p : pourcentage, remplacé par Qt.
        bar.setFormat(tr("ui.burn_progress").format(pct="%p"))
        bar.setValue(0)
        return bar

    @staticmethod
    def _fit_box_width(box, content_px=0):
        """Minimum width of a frame: its whole title, at least.

        `content_px`: width asked by the content. The theme puts frame titles in bold and shifts them (left
        margin + inner margins), which Qt does not count in the minimum size of the frame: without this width, a
        narrow frame has its title cut on the right.

        Args:
            box: frame whose minimum width is set.
            content_px: width in pixels asked by the content.
        """
        font = QFont(box.font())
        font.setBold(True)
        title_px = QFontMetrics(font).horizontalAdvance(box.title()) + 44
        box.setMinimumWidth(
            max(box.minimumSizeHint().width(), title_px, content_px)
        )
