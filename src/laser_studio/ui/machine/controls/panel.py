"""Control panel of the machine: moves and real time commands."""

from PyQt6.QtCore import QPointF, Qt, pyqtSignal
from PyQt6.QtGui import QIcon, QPolygonF
from PyQt6.QtWidgets import (
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QSlider,
    QStyle,
    QVBoxLayout,
)

from laser_studio.core.constants import (
    JOG_DEFAULT_SPEED,
    JOG_DEFAULT_STEP_MM,
    JOG_SPEED_MIN,
    JOG_STEPS_MM,
)
from laser_studio.i18n import tr
from laser_studio.models import machine_state as ms
from laser_studio.ui.machine.controls.realtime_commands import RealtimeCommands
from laser_studio.ui.machine.status import AxisPositionRow
from laser_studio.ui.utils import painted_icon, themed_icon, tool_button

# Flèches : (ligne, colonne, dx, dy, angle de la flèche en degrés), avec
# 0 degré vers le haut. Le homing occupe le centre (ligne 1, colonne 1).
ARROWS = (
    (0, 0, -1, 1, -45),
    (0, 1, 0, 1, 0),
    (0, 2, 1, 1, 45),
    (1, 0, -1, 0, -90),
    (1, 2, 1, 0, 90),
    (2, 0, -1, -1, -135),
    (2, 1, 0, -1, 180),
    (2, 2, 1, -1, 135),
)


class JogControlPanel(QGroupBox):
    """Manual moves (jog), homing, real time commands and sending.

    The panel does not drive the machine: it emits signals which describe the request of the user, with business
    values (mm, mm/min). The window, and later a controller, subscribes to them:

        panel = JogControlPanel(max_speed=6000)
        panel.jog_requested.connect(engraver.jog)
        panel.home_requested.connect(engraver.home)

    It receives the machine state through set_allowed() (buttons enabled according to models/machine_state.py),
    set_max_speed() and set_position() (X, Y, Z shown under the controls).
    """

    # Déplacement relatif demandé : dx et dy en mm, vitesse en mm/min.
    jog_requested = pyqtSignal(float, float, int)
    home_requested = pyqtSignal()
    pause_requested = pyqtSignal()
    resume_requested = pyqtSignal()
    reset_requested = pyqtSignal()
    emergency_stop_requested = pyqtSignal()
    # Envoi du G-code généré au graveur.
    send_job_requested = pyqtSignal()

    def __init__(self, max_speed, parent=None):
        super().__init__(tr("ui.jog_box"), parent)
        self.step_slider = self._step_slider()
        self.speed_slider = self._speed_slider(max_speed)
        # Position de la machine (X, Y, Z) sous les commandes.
        self.position_row = AxisPositionRow()
        commands = QHBoxLayout()
        commands.addLayout(self._arrows())
        commands.addLayout(
            self._slider_column(
                self.step_slider, "ui.jog_step_label", self._step_text
            )
        )
        commands.addLayout(
            self._slider_column(self.speed_slider, "ui.jog_speed_label", str)
        )
        commands.addSpacing(12)
        commands.addWidget(self._realtime_commands())
        commands.addStretch()
        layout = QVBoxLayout(self)
        layout.addLayout(commands)
        layout.addWidget(self.position_row)

    # -- état reçu de la fenêtre / du contrôleur

    def set_allowed(self, can):
        """`can(action)` (MachineConnection.can): arrows (ms.JOG), homing (ms.HOME), real time commands and sending.
        The step and speed sliders remain adjustable.

        Args:
            can: function (machine_state action) returning True if allowed, such as MachineConnection.can.
        """
        for button in self.jog_buttons:
            button.setEnabled(can(ms.JOG))
        self.home_button.setEnabled(can(ms.HOME))
        self.realtime_commands.set_allowed(can)

    def set_position(self, x, y=0.0, z=0.0):
        """Position of the machine in mm; `x` None: unknown (dashes).

        Args:
            x: machine X in mm, None if unknown.
            y: machine Y in mm.
            z: machine Z in mm.
        """
        self.position_row.set_position(x, y, z)

    def set_max_speed(self, max_speed):
        """Limit the speed slider to the maximum speed of the engraver.

        If the chosen value exceeds it (slower profile), it is brought back to this maximum.

        Args:
            max_speed: maximum speed of the engraver in mm/min.
        """
        self._limit_speed(self.speed_slider, max_speed)

    # -- valeurs choisies

    def step_mm(self):
        """Chosen move step, in mm.

        Returns:
            The move step in mm.
        """
        return JOG_STEPS_MM[self.step_slider.value()]

    def speed(self):
        """Chosen move speed, in mm/min.

        Returns:
            The move speed in mm/min.
        """
        return self.speed_slider.value()

    # -- construction

    def _arrows(self):
        """Cross of the 8 arrows, with homing in the centre."""
        grid = QGridLayout()
        grid.setSpacing(4)
        self.jog_buttons = []
        for row, col, dx, dy, angle in ARROWS:
            button = tool_button(
                self._arrow_icon(angle), self._axes_text(dx, dy)
            )
            button.clicked.connect(
                lambda _checked=False, x=dx, y=dy: self._request_jog(x, y)
            )
            grid.addWidget(button, row, col)
            self.jog_buttons.append(button)
        home = tool_button(
            themed_icon(
                self,
                QIcon.ThemeIcon.GoHome,
                QStyle.StandardPixmap.SP_DirHomeIcon,
            ),
            tr("ui.homing_cmd"),
        )
        home.clicked.connect(self.home_requested)
        grid.addWidget(home, 1, 1)
        self.home_button = home
        return grid

    def _realtime_commands(self):
        """Pause, resume, reset, emergency stop and job sending (see RealtimeCommands): their signals are relayed by
        the panel.

        Returns:
            The RealtimeCommands widget, its signals relayed by the panel.
        """
        commands = RealtimeCommands()
        commands.pause_requested.connect(self.pause_requested)
        commands.resume_requested.connect(self.resume_requested)
        commands.reset_requested.connect(self.reset_requested)
        commands.emergency_stop_requested.connect(
            self.emergency_stop_requested
        )
        commands.send_job_requested.connect(self.send_job_requested)
        self.realtime_commands = commands
        self.send_button = commands.send_button
        return commands

    def _step_slider(self):
        """Vertical slider of the step: one notch per value of JOG_STEPS_MM."""
        slider = QSlider(Qt.Orientation.Vertical)
        slider.setRange(0, len(JOG_STEPS_MM) - 1)
        slider.setPageStep(1)
        slider.setValue(JOG_STEPS_MM.index(JOG_DEFAULT_STEP_MM))
        slider.setTickPosition(QSlider.TickPosition.TicksRight)
        slider.setToolTip(tr("ui.jog_step_label"))
        return slider

    def _speed_slider(self, max_speed):
        """Vertical slider of the speed, bounded by `max_speed`."""
        slider = QSlider(Qt.Orientation.Vertical)
        slider.setSingleStep(100)
        slider.setPageStep(500)
        self._limit_speed(slider, max_speed)
        slider.setValue(min(JOG_DEFAULT_SPEED, slider.maximum()))
        return slider

    @staticmethod
    def _slider_column(slider, title_key, formatter):
        """Slider with its title above and its value below."""
        column = QVBoxLayout()
        title = QLabel(tr(title_key))
        value = QLabel(formatter(slider.value()))
        for label in (title, value):
            label.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        slider.valueChanged.connect(lambda v: value.setText(formatter(v)))
        column.addWidget(title)
        column.addWidget(slider, 1, Qt.AlignmentFlag.AlignHCenter)
        column.addWidget(value)
        return column

    @staticmethod
    def _limit_speed(slider, max_speed):
        """Range of the speed slider: from JOG_SPEED_MIN to `max_speed`."""
        top = max(int(max_speed), JOG_SPEED_MIN)
        slider.setRange(JOG_SPEED_MIN, top)
        slider.setToolTip(
            tr("ui.jog_speed_range").format(min=JOG_SPEED_MIN, max=top)
        )

    # -- signaux

    def _request_jog(self, dx, dy):
        """Emit jog_requested: direction (dx, dy) multiplied by the step."""
        step = self.step_mm()
        self.jog_requested.emit(dx * step, dy * step, self.speed())

    # -- icônes et libellés

    @staticmethod
    def _step_text(index):
        return f"{JOG_STEPS_MM[index]:g} mm"

    @staticmethod
    def _axes_text(dx, dy):
        """Tooltip of an arrow, for instance "X+ Y- "."""
        return " ".join(
            f"{axis}{'+' if d > 0 else '-'}"
            for axis, d in (("X", dx), ("Y", dy))
            if d
        )

    def _arrow_icon(self, angle):
        """Arrow rotated by `angle` degrees (0 = up, clockwise)."""

        def draw(painter, color):
            painter.translate(16, 16)
            painter.rotate(angle)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(color)
            painter.drawPolygon(
                QPolygonF(
                    [
                        QPointF(0, -12),
                        QPointF(10, 0),
                        QPointF(4, 0),
                        QPointF(4, 11),
                        QPointF(-4, 11),
                        QPointF(-4, 0),
                        QPointF(-10, 0),
                    ]
                )
            )

        return painted_icon(self.palette(), draw)
