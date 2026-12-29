""""GRBL configuration" page, opened from the Settings menu."""

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QStackedWidget,
    QTextEdit,
    QWidget,
)

from laser_studio.i18n import tr
from laser_studio.models.grbl import FOCUS_POWER_RANGE, LASER_COMMANDS, ROTARY_AXES, ROTARY_DRIVES
from laser_studio.ui.binding import bind
from laser_studio.ui.settings.grbl_config.settings_box import GrblSettingsBox
from laser_studio.ui.widgets.spin_boxes import double_spin, int_spin


class GrblConfigPage(QWidget):
    """Laser command, overscan, round trip offset, start and end G-Code, full GRBL settings ($$).

    Simple view: its fields are bound to the GrblConfig model (models/grbl.py, see ui/binding.py), which holds
    the values and their saving in the machine profiles. It does not talk to the engraver: its buttons and the
    offset emit signals, to which the window subscribes:

        page = GrblConfigPage()
        page.read_settings_requested.connect(self.read_grbl_settings)
        page.scan_offset_changed.connect(self._schedule_layer_persist)

    The fields remain directly readable (laser_cmd_combo, smax_spin, homing_check, overscan_check,
    safe_cut_order_check, piece_by_piece_check, merge_edges_check, overscan_mode_combo, overscan_dist_spin,
    overscan_pct_spin, scan_offset_spin, start_gcode_edit, end_gcode_edit, grbl_settings_edit, rotary_check,
    rotary_axis_combo, rotary_drive_combo, rotary_object_spin, rotary_roller_spin, rotary_turn_spin). The page
    itself shows the overscan value matching the chosen mode (distance or percentage).
    """

    bidir_test_requested = pyqtSignal()
    # Offset of the return lines, in mm.
    scan_offset_changed = pyqtSignal(float)
    # "Inclure $H" ticked / unticked (by hand, or automatically on connection
    # of an engraver without homing): to store in the machine profile.
    homing_changed = pyqtSignal(bool)
    read_settings_requested = pyqtSignal()
    send_settings_requested = pyqtSignal()
    export_settings_requested = pyqtSignal()
    import_settings_requested = pyqtSignal()
    link_settings_to_profile_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QFormLayout(self)
        self._build_fields()
        self._build_rotary_fields()
        layout.addRow(tr("ui.gcode_laser_cmd"), self.laser_cmd_combo)
        layout.addRow(tr("ui.gcode_smax"), self.smax_spin)
        layout.addRow(tr("ui.frame_power_label"), self._frame_power_spin())
        layout.addRow(tr("ui.focus_power_label"), self._focus_power_spin())
        focus_warning = QLabel(tr("ui.focus_power_warning"))
        focus_warning.setWordWrap(True)
        focus_warning.setProperty("warning", True)
        layout.addRow(focus_warning)
        layout.addRow(tr("ui.countdown_label"), self._countdown_spin())
        layout.addRow("", self.homing_check)
        layout.addRow("", self.overscan_check)
        layout.addRow("", self._safe_cut_order_check())
        layout.addRow("", self._piece_by_piece_check())
        layout.addRow("", self._merge_edges_check())
        layout.addRow(tr("ui.overscan_mode_label"), self.overscan_mode_combo)
        layout.addRow(tr("ui.overscan_value_label"), self._overscan_stack)
        layout.addRow(tr("ui.scan_offset_label"), self._scan_offset_spin())
        layout.addRow("", self._bidir_test_button())
        layout.addRow("", self.rotary_check)
        layout.addRow(tr("ui.rotary_axis_label"), self.rotary_axis_combo)
        layout.addRow(tr("ui.rotary_drive_label"), self.rotary_drive_combo)
        layout.addRow(tr("ui.rotary_object_label"), self.rotary_object_spin)
        layout.addRow(tr("ui.rotary_roller_label"), self.rotary_roller_spin)
        layout.addRow(tr("ui.rotary_turn_label"), self.rotary_turn_spin)
        layout.addRow(tr("ui.gcode_start"), self.start_gcode_edit)
        layout.addRow(tr("ui.gcode_end"), self.end_gcode_edit)
        layout.addRow(self._grbl_settings_box())

    # -- construction

    def _build_fields(self):
        """Fields of the laser command, of the overscan and of the start and end G-Code."""
        self.laser_cmd_combo = QComboBox()
        self.laser_cmd_combo.addItems([tr("layers.laser_m4"), tr("layers.laser_m3")])   # the text starts with M4 / M3
        self.smax_spin = int_spin(1, 10000, 1000)
        self.homing_check = QCheckBox(tr("ui.grbl_homing"))
        # Automatic homing at job start: enabled by default.
        self.homing_check.setChecked(True)
        self.homing_check.toggled.connect(self.homing_changed)
        self.overscan_check = QCheckBox(tr("ui.overscan_enabled"))
        self.overscan_check.setChecked(True)

        self.overscan_mode_combo = QComboBox()
        self.overscan_mode_combo.addItems(
            [tr("ui.overscan_mode_fixed"), tr("ui.overscan_mode_pct")]
        )
        self.overscan_mode_combo.currentIndexChanged.connect(
            self._show_overscan_value
        )
        self.overscan_dist_spin = self._overscan_spin(2.5, " mm")
        self.overscan_pct_spin = self._overscan_spin(2.5, " %")
        self.overscan_pct_spin.setToolTip(tr("ui.overscan_pct_tip"))
        self._overscan_stack = QStackedWidget()
        self._overscan_stack.addWidget(self.overscan_dist_spin)
        self._overscan_stack.addWidget(self.overscan_pct_spin)
        self._overscan_stack.setFixedHeight(28)

        self.start_gcode_edit = self._gcode_edit(
            "G21 ; Unités mm\nG90 ; Absolu"
        )
        self.end_gcode_edit = self._gcode_edit(
            "M5 ; Extinction Laser\nG0 X0 Y0 ; Retour origine"
        )

    def _build_rotary_fields(self):
        """Rotary axis (gcode/rotary.py): activation, axis, drive and dimensions."""
        self.rotary_check = QCheckBox(tr("ui.rotary_enabled"))
        self.rotary_check.setToolTip(tr("ui.rotary_tip"))
        self.rotary_axis_combo = QComboBox()
        self.rotary_axis_combo.addItems([tr("ui.rotary_axis_y"), tr("ui.rotary_axis_a")])
        self.rotary_drive_combo = QComboBox()
        self.rotary_drive_combo.addItems([tr("ui.rotary_drive_chuck"), tr("ui.rotary_drive_roller")])
        self.rotary_object_spin = self._rotary_spin(1.0, 2000.0, 60.0, 1)
        self.rotary_roller_spin = self._rotary_spin(1.0, 500.0, 20.0, 1)
        self.rotary_turn_spin = self._rotary_spin(1.0, 100000.0, 360.0, 2)
        self.rotary_turn_spin.setToolTip(tr("ui.rotary_turn_tip"))
        self.rotary_check.toggled.connect(self._update_rotary_fields)
        self.rotary_axis_combo.currentIndexChanged.connect(self._update_rotary_fields)
        self.rotary_drive_combo.currentIndexChanged.connect(self._update_rotary_fields)
        self._update_rotary_fields()

    @staticmethod
    def _rotary_spin(minimum, maximum, value, decimals):
        """Dimension of the rotary axis, in mm."""
        return double_spin(minimum, maximum, value, decimals=decimals, suffix=" mm")

    def _update_rotary_fields(self, *_args):
        """The rotary settings are only useful if it is activated; the diameter of the rollers only with rollers,
        the travel per turn only on the Y axis (an A axis is in degrees).

        Args:
            _args: ignored arguments of the connected signals.
        """
        on = self.rotary_check.isChecked()
        self.rotary_axis_combo.setEnabled(on)
        self.rotary_drive_combo.setEnabled(on)
        self.rotary_object_spin.setEnabled(on)
        self.rotary_roller_spin.setEnabled(on and self.rotary_drive_combo.currentIndex() == 1)
        self.rotary_turn_spin.setEnabled(on and self.rotary_axis_combo.currentIndex() == 0)

    @staticmethod
    def _overscan_spin(value, suffix):
        """Overscan value: distance (mm) or part of the speed (%)."""
        return double_spin(0.0, 50.0, value, decimals=1, step=0.1, suffix=suffix)

    @staticmethod
    def _gcode_edit(text):
        """Area of G-Code added at the start or at the end of the job."""
        edit = QTextEdit()
        edit.setMaximumHeight(45)
        edit.setPlainText(text)
        return edit

    def _safe_cut_order_check(self):
        self.safe_cut_order_check = QCheckBox(tr("ui.safe_cut_order"))
        self.safe_cut_order_check.setChecked(True)
        self.safe_cut_order_check.setToolTip(tr("ui.safe_cut_order_tip"))
        return self.safe_cut_order_check

    def _piece_by_piece_check(self):
        self.piece_by_piece_check = QCheckBox(tr("ui.piece_by_piece"))
        self.piece_by_piece_check.setToolTip(tr("ui.piece_by_piece_tip"))
        return self.piece_by_piece_check

    def _merge_edges_check(self):
        self.merge_edges_check = QCheckBox(tr("ui.merge_edges"))
        self.merge_edges_check.setToolTip(tr("ui.merge_edges_tip"))
        return self.merge_edges_check

    def _frame_power_spin(self):
        """Laser power during framing (% of the S-Max), specific to the machine (stored in its profile): a diode
        which does not light up at 0.5 % is set higher.

        Returns:
            The spin box, in % of S-Max from 0 to 5.
        """
        self.frame_power_spin = QDoubleSpinBox()
        self.frame_power_spin.setRange(0.0, 5.0)
        self.frame_power_spin.setSingleStep(0.1)
        self.frame_power_spin.setDecimals(1)
        self.frame_power_spin.setSuffix(" %")
        self.frame_power_spin.setToolTip(tr("ui.frame_power_tip"))
        return self.frame_power_spin

    def _focus_power_spin(self):
        """Laser power while focusing (Tools menu), in % of the S-Max, specific to the machine.

        Returns:
            The spin box, limited to FOCUS_POWER_RANGE.
        """
        self.focus_power_spin = double_spin(*FOCUS_POWER_RANGE, 3.0, decimals=1, step=0.1, suffix=" %")
        self.focus_power_spin.setToolTip(tr("ui.focus_power_tip"))
        return self.focus_power_spin

    def _countdown_spin(self):
        """Countdown before engraving (seconds, 0: none), specific to the machine: an enclosed machine, with a
        filtering hood, can do without it.

        Returns:
            The spin box, in seconds from 0 to 15.
        """
        self.countdown_spin = QSpinBox()
        self.countdown_spin.setRange(0, 15)
        self.countdown_spin.setSuffix(" s")
        self.countdown_spin.setToolTip(tr("ui.countdown_tip"))
        return self.countdown_spin

    def _scan_offset_spin(self):
        """Round trip offset: compensates the mechanical play and the laser turn-on delay between the lines engraved
        in one direction and in the other (specific to the machine, stored in its profile).

        Returns:
            The spin box, in mm from -2 to 2.
        """
        self.scan_offset_spin = double_spin(-2.0, 2.0, 0.0, decimals=2, step=0.01, suffix=" mm")
        self.scan_offset_spin.setToolTip(tr("ui.scan_offset_tip"))
        self.scan_offset_spin.valueChanged.connect(self.scan_offset_changed)
        return self.scan_offset_spin

    def _bidir_test_button(self):
        """Button of the test pattern, to find the right offset."""
        button = QPushButton(tr("ui.bidir_test_btn"))
        button.setToolTip(tr("ui.scan_offset_tip"))
        button.clicked.connect(self.bidir_test_requested)
        return button

    def _grbl_settings_box(self):
        """Full GRBL settings: its signals are relayed by the page."""
        box = GrblSettingsBox()
        box.read_requested.connect(self.read_settings_requested)
        box.send_requested.connect(self.send_settings_requested)
        box.export_requested.connect(self.export_settings_requested)
        box.import_requested.connect(self.import_settings_requested)
        box.link_to_profile_requested.connect(
            self.link_settings_to_profile_requested
        )
        self.grbl_settings_edit = box.text_edit
        return box

    # -- display

    def _show_overscan_value(self, mode):
        """Show the distance (fixed mode) or the percentage."""
        self._overscan_stack.setCurrentIndex(mode)

    def bind_settings(self, grbl):
        """Fields bound to the GRBL configuration model (GrblConfig), read by the logic.

        Args:
            grbl: GrblConfig model to bind the fields to.
        """
        bind(self.laser_cmd_combo, grbl, "laser_cmd",
             to_widget=LASER_COMMANDS.index, from_widget=lambda i: LASER_COMMANDS[max(i, 0)])
        for widget, field in ((self.smax_spin, "smax"), (self.homing_check, "homing_enabled"),
                              (self.overscan_check, "overscan_enabled"),
                              (self.safe_cut_order_check, "safe_cut_order"),
                              (self.piece_by_piece_check, "piece_by_piece"),
                              (self.merge_edges_check, "merge_edges"),
                              (self.overscan_mode_combo, "overscan_mode"),
                              (self.overscan_dist_spin, "overscan_dist_mm"),
                              (self.overscan_pct_spin, "overscan_pct"),
                              (self.scan_offset_spin, "scan_offset_mm"),
                              (self.frame_power_spin, "frame_power_pct"),
                              (self.focus_power_spin, "focus_power_pct"),
                              (self.countdown_spin, "countdown_s"),
                              (self.start_gcode_edit, "start_gcode"),
                              (self.end_gcode_edit, "end_gcode"),
                              (self.grbl_settings_edit, "grbl_settings")):
            bind(widget, grbl, field)
        bind(self.rotary_axis_combo, grbl, "rotary_axis",
             to_widget=ROTARY_AXES.index, from_widget=lambda i: ROTARY_AXES[max(i, 0)])
        bind(self.rotary_drive_combo, grbl, "rotary_drive",
             to_widget=ROTARY_DRIVES.index, from_widget=lambda i: ROTARY_DRIVES[max(i, 0)])
        for widget, field in ((self.rotary_check, "rotary_enabled"), (self.rotary_object_spin, "rotary_object_mm"),
                              (self.rotary_roller_spin, "rotary_roller_mm"),
                              (self.rotary_turn_spin, "rotary_mm_per_turn")):
            bind(widget, grbl, field)
        self._update_rotary_fields()
