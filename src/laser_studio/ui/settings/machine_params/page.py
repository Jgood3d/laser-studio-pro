""""Engraver settings" page, opened from the Settings menu."""

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from laser_studio.i18n import tr
from laser_studio.ui.binding import bind
from laser_studio.ui.widgets.spin_boxes import double_spin


class MachineParamsPage(QScrollArea):
    """Machine profiles, bed dimensions, laser dot and limits.

    Scrollable page (QScrollArea): the settings window shows it as is, without adding a scroll bar. It does not
    manage the profiles: its buttons and fields emit signals, to which the window (later a controller)
    subscribes:

        page = MachineParamsPage()
        page.new_profile_requested.connect(self._new_machine_profile)
        page.focal_changed.connect(window_controller.machine_focal_changed)

    Simple view: its fields (bed_width_spin, bed_height_spin, focal_spin, max_speed_spin, accel_spin) are bound
    to the MachineConfig model (models/machine.py, see ui/binding.py), which holds the values and their saving in
    the machine profiles.
    """

    profile_selected = pyqtSignal(int)
    new_profile_requested = pyqtSignal()
    # "Depuis le catalogue…" (from the catalogue): new profile from a commercial engraver.
    catalog_requested = pyqtSignal()
    update_profile_requested = pyqtSignal()
    delete_profile_requested = pyqtSignal()
    # Width and depth of the bed, in mm.
    bed_size_changed = pyqtSignal(float, float)
    # Spot size of the laser, in mm.
    focal_changed = pyqtSignal(float)
    # Maximum speed of the engraver, in mm/min.
    max_speed_changed = pyqtSignal(float)

    def __init__(self, parent=None):
        super().__init__(parent)
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.addWidget(self._profiles_box())
        layout.addWidget(self._bed_box())
        layout.addWidget(self._laser_box())
        layout.addWidget(self._limits_box())
        layout.addStretch()
        self.setWidget(content)
        self.setWidgetResizable(True)
        self.setFrameShape(QScrollArea.Shape.NoFrame)

    # -- construction

    def _profiles_box(self):
        """Choice of the machine profile, and new / from the catalogue / update / delete buttons."""
        box = QGroupBox(tr("mach.profiles_box"))
        layout = QVBoxLayout()
        self.profile_combo = QComboBox()
        self.profile_combo.currentIndexChanged.connect(self.profile_selected)
        layout.addWidget(self.profile_combo)
        buttons = QHBoxLayout()
        for key, signal in (
            ("mach.new_machine", self.new_profile_requested),
            ("mach.from_catalog", self.catalog_requested),
            ("mach.update", self.update_profile_requested),
            ("mach.delete", self.delete_profile_requested),
        ):
            button = QPushButton(tr(key))
            button.clicked.connect(signal)
            buttons.addWidget(button)
        layout.addLayout(buttons)
        layout.addWidget(self._info_label("mach.profile_info"))
        box.setLayout(layout)
        return box

    def _bed_box(self):
        """Bed dimensions (physical work area)."""
        box = QGroupBox(tr("mach.bed_box"))
        layout = QFormLayout()
        self.bed_width_spin = self._mm_spin(300.0)
        self.bed_height_spin = self._mm_spin(200.0)
        for spin in (self.bed_width_spin, self.bed_height_spin):
            spin.valueChanged.connect(self._emit_bed_size)
        layout.addRow(tr("mach.bed_w"), self.bed_width_spin)
        layout.addRow(tr("mach.bed_h"), self.bed_height_spin)
        layout.addRow(self._info_label("mach.bed_info"))
        box.setLayout(layout)
        return box

    def _laser_box(self):
        """Size of the laser dot (focal)."""
        box = QGroupBox(tr("mach.laser_box"))
        layout = QFormLayout()
        self.focal_spin = double_spin(0.01, 2.0, 0.10, decimals=3, step=0.01, suffix=" mm")
        self.focal_spin.valueChanged.connect(self.focal_changed)
        layout.addRow(tr("mach.focal_size"), self.focal_spin)
        layout.addRow(self._info_label("mach.focal_help"))
        box.setLayout(layout)
        return box

    def _limits_box(self):
        """Maximum speed and acceleration (for information)."""
        box = QGroupBox(tr("mach.limits_box"))
        layout = QFormLayout()
        self.max_speed_spin = double_spin(1.0, 50000.0, 6000.0, suffix=" mm/min")
        self.max_speed_spin.valueChanged.connect(self.max_speed_changed)
        self.accel_spin = double_spin(1.0, 20000.0, 500.0, suffix=" mm/s²")
        layout.addRow(tr("mach.max_speed"), self.max_speed_spin)
        layout.addRow(tr("mach.accel"), self.accel_spin)
        layout.addRow(self._info_label("mach.limits_info"))
        box.setLayout(layout)
        return box

    @staticmethod
    def _mm_spin(value):
        return double_spin(1.0, 5000.0, value, suffix=" mm")

    @staticmethod
    def _info_label(key):
        label = QLabel(tr(key))
        label.setWordWrap(True)
        return label

    def _emit_bed_size(self):
        self.bed_size_changed.emit(
            self.bed_width_spin.value(), self.bed_height_spin.value()
        )

    def bind_settings(self, machine):
        """Fields bound to the model of the machine settings (MachineConfig), read by the logic.

        Args:
            machine: MachineConfig model to bind the fields to.
        """
        for widget, field in ((self.bed_width_spin, "bed_w"), (self.bed_height_spin, "bed_h"),
                              (self.focal_spin, "focal"), (self.max_speed_spin, "max_speed"),
                              (self.accel_spin, "accel")):
            bind(widget, machine, field)
