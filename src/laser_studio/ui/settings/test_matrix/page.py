""""Test matrix" page, opened from the Tools menu."""

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from laser_studio.i18n import tr
from laser_studio.ui.help import open_test_generator
from laser_studio.ui.settings.test_matrix.image_test_group import HINT_STYLE, ImageTestGroup
from laser_studio.ui.widgets.spin_boxes import double_spin, int_spin

ENGRAVING, CUTTING, RELIEF = 0, 1, 2


class TestMatrixPage(QWidget):
    """Settings of the test matrix: powers, passes, speeds, cells.

    In engraving, it also offers a test from an image: each cell engraves the same area of the image, chosen in a
    preview. In relief, each cell is a staircase of depth (speed x power, `relief_steps` steps). It generates
    nothing and loads no file: its buttons emit signals, and the window passes it the source image:

        page = TestMatrixPage(lines_mm=10.0)
        page.generate_requested.connect(self.generate_test_matrix)
        page.choose_image_requested.connect(matrix_image.choose_image)
        page.set_source_image(gray_image, "photo.png", width_mm=120.0)
        params = page.matrix_params()
    """

    generate_requested = pyqtSignal()
    choose_image_requested = pyqtSignal()
    use_loaded_image_requested = pyqtSignal()
    # Test from an image ticked (True) or unticked.
    image_test_toggled = pyqtSignal(bool)

    def __init__(self, lines_mm, parent=None):
        super().__init__(parent)
        self._form = QFormLayout(self)
        self._build_fields(lines_mm)
        self._image_group = self._build_image_group()
        self._form.addRow(self._image_group)
        self._form.addRow("", self._generate_button())
        self.mode_combo.currentIndexChanged.connect(self._on_mode_changed)
        self._on_mode_changed(ENGRAVING)

    # -- state received from the window / controller

    def set_lines_mm(self, value):
        """Lines/mm of the engraving, taken from the job placement.

        Args:
            value: resolution in lines/mm.
        """
        self.lines_mm_spin.setValue(value)

    @property
    def source_image(self):
        """Source image of the test (PIL, grayscale), or None."""
        return self._image_group.source_image

    @source_image.setter
    def source_image(self, image):
        """Set the source image of the test.

        Args:
            image: grayscale PIL image, or None.
        """
        self._image_group.source_image = image

    def set_source_image(self, gray_image, name, width_mm=None):
        """Image of the test: `gray_image` (PIL, grayscale), its displayed name and, if known, its real width in mm.

        Args:
            gray_image: grayscale PIL image.
            name: name displayed.
            width_mm: real width in mm, None if unknown.
        """
        self._image_group.set_source_image(gray_image, name, width_mm)

    def set_image_test_checked(self, checked):
        """Tick or untick the test from an image.

        Args:
            checked: True to test from an image.
        """
        self._image_group.setChecked(checked)

    # -- values read by the window / controller

    def is_engraving(self):
        """True in engraving mode, false in cutting or relief mode.

        Returns:
            True in engraving mode, False for cutting and relief.
        """
        return self.mode_combo.currentIndex() == ENGRAVING

    def is_relief(self):
        """True in relief mode: each cell is a staircase of depth.

        Returns:
            True in relief mode.
        """
        return self.mode_combo.currentIndex() == RELIEF

    def image_test_enabled(self):
        """True if each cell must engrave an area of the image.

        Returns:
            True if the test from an image is available and ticked.
        """
        group = self._image_group
        return group.isEnabled() and group.isChecked()

    def image_test_invert(self):
        """True if the image test must be engraved in negative (independent from the canvas image).

        Returns:
            True to engrave the image area in negative.
        """
        return self._image_group.invert_enabled()

    def tile_settings(self):
        """Area of image of each cell: (real width of the image in mm, width and height of the area in mm, centre
        chosen in the preview).

        Returns:
            The tuple (image width, area width, area height in mm, centre x, centre y as fractions of the
            image).
        """
        return self._image_group.tile_settings()

    def is_fine_relief(self):
        """True in relief mode with "Refined relief" ticked: grid tightened around one setting, wide cells.

        Returns:
            True in relief mode with "Refined relief" ticked.
        """
        return self.is_relief() and self.fine_check.isChecked()

    def matrix_params(self):
        """Settings of the matrix, in business values (%, mm, mm/min).

        Returns:
            Dictionary of the matrix settings, in %, mm and mm/min.
        """
        params = self._base_matrix_params()
        if self.is_fine_relief():
            params.update(self._fine_relief_params())
        return params

    def _fine_relief_params(self):
        """Ranges and size of the cells of the refined relief: starting speed and power, plus or minus their
        deviation (in %), and wide cells of `relief_steps` bands of `fine_band_spin` mm (cell easier to measure).

        Returns:
            Dictionary of the speed and power ranges and of the cell size in mm that replace the general
            ones.
        """
        speed, power = self.fine_speed_spin.value(), self.fine_power_spin.value()
        speed_span, power_span = self.fine_speed_span_spin.value() / 100.0, self.fine_power_span_spin.value() / 100.0
        return {
            "min_speed": max(100, round(speed * (1 - speed_span))),
            "max_speed": min(20000, round(speed * (1 + speed_span))),
            "min_power": max(1, round(power * (1 - power_span))),
            "max_power": min(100, round(power * (1 + power_span))),
            "single_power": max(1, round(power * (1 - power_span))),
            "cell_w": self.relief_steps_spin.value() * self.fine_band_spin.value(),
            "cell_h": self.square_size_spin.value(),
        }

    def _base_matrix_params(self):
        return {
            "min_power": self.min_power_spin.value(),
            "max_power": self.max_power_spin.value(),
            "steps_power": self.power_steps_spin.value(),
            "single_power": self.min_power_spin.value(),
            "min_passes": self.min_passes_spin.value(),
            "max_passes": self.max_passes_spin.value(),
            "steps_passes": self.passes_steps_spin.value(),
            "min_speed": self.min_speed_spin.value(),
            "max_speed": self.max_speed_spin.value(),
            "steps_speed": self.speed_steps_spin.value(),
            "size_square": self.square_size_spin.value(),
            "gap": self.gap_spin.value(),
            "lines_mm": self.lines_mm_spin.value(),
            "matrix_offset_x": self.offset_x_spin.value(),
            "matrix_offset_y": self.offset_y_spin.value(),
            "laser_cmd": self.laser_cmd_combo.currentText().split()[0],
            "homing": self.homing_check.isChecked(),
            "relief_steps": self.relief_steps_spin.value(),
        }

    # -- construction

    def _build_fields(self, lines_mm):
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(
            [
                tr("ui.material_mode_engraving"),
                tr("ui.material_mode_cutting"),
                tr("relief.matrix_mode"),
            ]
        )
        self.offset_x_spin = double_spin(-1000.0, 1000.0, 0.0)
        self.offset_y_spin = double_spin(-1000.0, 1000.0, 0.0)
        self._min_power_label = QLabel(tr("ui.mat_min_power"))
        self.min_power_spin = int_spin(5, 100, 10)
        self.max_power_spin = int_spin(5, 100, 80)
        self.power_steps_spin = int_spin(2, 20, 5)
        self.min_passes_spin = int_spin(1, 20, 1)
        self.max_passes_spin = int_spin(1, 20, 5)
        self.passes_steps_spin = int_spin(2, 20, 5)
        self.relief_note = QLabel(tr("relief.matrix_note"))
        self.relief_note.setWordWrap(True)
        self.relief_note.setStyleSheet(HINT_STYLE)
        self.relief_steps_spin = int_spin(2, 12, 5)
        self.relief_steps_spin.setToolTip(tr("relief.matrix_steps_tip"))
        # Refined relief: grid tightened around a good setting (found with the first matrix), wide cells.
        self.fine_check = QCheckBox(tr("relief.fine"))
        self.fine_check.setToolTip(tr("relief.fine_tip"))
        self.fine_speed_spin = int_spin(100, 20000, 3000)
        self.fine_power_spin = int_spin(5, 100, 50)
        self.fine_speed_span_spin = int_spin(1, 90, 15)
        self.fine_power_span_spin = int_spin(1, 90, 15)
        self.fine_band_spin = double_spin(1.0, 20.0, 4.0)
        self.fine_band_spin.setToolTip(tr("relief.fine_band_tip"))
        self._fine_fields = (self.fine_speed_spin, self.fine_power_spin, self.fine_speed_span_spin,
                             self.fine_power_span_spin, self.fine_band_spin)
        self.fine_check.toggled.connect(lambda _on: self._on_mode_changed(self.mode_combo.currentIndex()))
        self.min_speed_spin = int_spin(100, 20000, 1000)
        self.max_speed_spin = int_spin(100, 20000, 5000)
        self.speed_steps_spin = int_spin(2, 20, 5)
        self.square_size_spin = double_spin(2.0, 50.0, 10.0)
        self.gap_spin = double_spin(0.5, 20.0, 3.0)
        self.lines_mm_spin = double_spin(1.0, 50.0, lines_mm)
        # Default resolution of images, that of the focal (set_lines_mm): not editable here.
        self.lines_mm_spin.setEnabled(False)
        self.lines_mm_spin.setToolTip(tr("ui.mat_lmm_auto_tooltip"))
        self.laser_cmd_combo = QComboBox()
        self.laser_cmd_combo.addItems([tr("layers.laser_m4"), tr("layers.laser_m3")])   # the text starts with M4 / M3
        self.homing_check = QCheckBox(tr("ui.mat_homing"))
        self.homing_check.setChecked(False)

        form = self._form
        form.addRow(tr("ui.test_mode"), self.mode_combo)
        form.addRow("", self._online_tests())
        form.addRow(tr("ui.mat_offset_x"), self.offset_x_spin)
        form.addRow(tr("ui.mat_offset_y"), self.offset_y_spin)
        form.addRow(self._min_power_label, self.min_power_spin)
        form.addRow(tr("ui.mat_max_power"), self.max_power_spin)
        form.addRow(tr("ui.mat_power_step"), self.power_steps_spin)
        form.addRow(self.relief_note)
        form.addRow(tr("relief.matrix_steps"), self.relief_steps_spin)
        form.addRow(self.fine_check)
        form.addRow(tr("relief.fine_speed"), self.fine_speed_spin)
        form.addRow(tr("relief.fine_power"), self.fine_power_spin)
        form.addRow(tr("relief.fine_speed_span"), self.fine_speed_span_spin)
        form.addRow(tr("relief.fine_power_span"), self.fine_power_span_spin)
        form.addRow(tr("relief.fine_band"), self.fine_band_spin)
        form.addRow(tr("ui.mat_min_passes"), self.min_passes_spin)
        form.addRow(tr("ui.mat_max_passes"), self.max_passes_spin)
        form.addRow(tr("ui.mat_passes_step"), self.passes_steps_spin)
        form.addRow(tr("ui.mat_min_speed"), self.min_speed_spin)
        form.addRow(tr("ui.mat_max_speed"), self.max_speed_spin)
        form.addRow(tr("ui.mat_speed_step"), self.speed_steps_spin)
        form.addRow(tr("ui.mat_square_size"), self.square_size_spin)
        form.addRow(tr("ui.mat_spacing"), self.gap_spin)
        form.addRow(tr("ui.mat_lmm"), self._lines_mm_row())
        form.addRow(tr("ui.mat_laser_cmd"), self.laser_cmd_combo)
        form.addRow("", self.homing_check)

    def _online_tests(self):
        """Buttons opening the online test generator (current version, beta), above the way to bring its file back
        here."""
        self.online_button = QPushButton(tr("matrix.online"))
        self.online_button.setAutoDefault(False)         # Enter in a field must not open the browser
        self.online_button.setToolTip(tr("matrix.online_tip"))
        self.online_button.clicked.connect(lambda: open_test_generator(self))
        self.online_beta_button = QPushButton(tr("matrix.online_beta"))
        self.online_beta_button.setAutoDefault(False)
        self.online_beta_button.setToolTip(tr("matrix.online_beta_tip"))
        self.online_beta_button.clicked.connect(lambda: open_test_generator(self, beta=True))
        note = QLabel(tr("matrix.online_note"))
        note.setWordWrap(True)
        note.setStyleSheet(HINT_STYLE)
        column = QVBoxLayout()
        column.addWidget(self.online_button)
        column.addWidget(self.online_beta_button)
        column.addWidget(note)
        return column

    def _lines_mm_row(self):
        """Lines/mm, followed by their equivalent in DPI."""
        self._lines_mm_row_layout = QHBoxLayout()
        self._dpi_label = QLabel()
        self._dpi_label.setStyleSheet(HINT_STYLE)
        self.lines_mm_spin.valueChanged.connect(self._refresh_dpi)
        self._refresh_dpi(self.lines_mm_spin.value())
        self._lines_mm_row_layout.addWidget(self.lines_mm_spin)
        self._lines_mm_row_layout.addWidget(self._dpi_label)
        return self._lines_mm_row_layout

    def _build_image_group(self):
        """"Test from an image" frame (see ImageTestGroup): its signals are relayed, its fields keep their name
        here.

        Returns:
            The ImageTestGroup, its signals relayed.
        """
        group = ImageTestGroup()
        group.choose_image_requested.connect(self.choose_image_requested)
        group.use_loaded_image_requested.connect(
            self.use_loaded_image_requested
        )
        group.toggled.connect(self._on_image_test_toggled)
        self.image_name_label = group.image_name_label
        self.image_width_spin = group.image_width_spin
        self.tile_width_spin = group.tile_width_spin
        self.tile_height_spin = group.tile_height_spin
        self.tile_picker = group.tile_picker
        self.tile_info_label = group.tile_info_label
        return group

    def _generate_button(self):
        """Orange "Generate the test matrix" button."""
        button = QPushButton(tr("ui.gen_test_matrix"))
        button.setStyleSheet(
            "background-color: #d35400; color: white; "
            "font-weight: bold; padding: 6px;"
        )
        button.clicked.connect(self.generate_requested)
        return button



    # -- internal reactions

    def _refresh_dpi(self, value):
        self._dpi_label.setText(f"≈ {value * 25.4:.0f} DPI")

    def _on_mode_changed(self, index):
        """Engraving and relief: power range (relief adds the number of steps of the staircase). Cutting: one power
        and a range of passes. The test from an image only exists in engraving.

        Args:
            index: ENGRAVING, RELIEF or cutting, position in the mode list.
        """
        scanned = index in (ENGRAVING, RELIEF)          # line scanning: powers and lines/mm
        self._min_power_label.setText(
            tr("ui.mat_min_power") if scanned else tr("ui.mat_unique_power")
        )
        for field in (self.max_power_spin, self.power_steps_spin):
            self._set_row_visible(field, scanned)
        for field in (
            self.min_passes_spin,
            self.max_passes_spin,
            self.passes_steps_spin,
        ):
            self._set_row_visible(field, not scanned)
        self._set_row_visible(self.relief_steps_spin, index == RELIEF)
        self.relief_note.setVisible(index == RELIEF)
        fine = index == RELIEF and self.fine_check.isChecked()
        self.fine_check.setVisible(index == RELIEF)
        for field in self._fine_fields:
            self._set_row_visible(field, fine)
        # Refined relief: the ranges come from the starting setting, not from the min / max fields.
        for field in (self.min_power_spin, self.min_speed_spin, self.max_speed_spin):
            self._set_row_visible(field, not fine)
        self._set_row_visible(self.max_power_spin, scanned and not fine)
        self.lines_mm_spin.setVisible(scanned)
        self._dpi_label.setVisible(scanned)
        self._form.labelForField(self._lines_mm_row_layout).setVisible(
            scanned
        )
        self._update_image_test_state()

    def _set_row_visible(self, field, visible):
        field.setVisible(visible)
        self._form.labelForField(field).setVisible(visible)

    def _on_image_test_toggled(self, checked):
        self.image_test_toggled.emit(checked)
        self._update_image_test_state()

    def _update_image_test_state(self):
        engraving = self.is_engraving()
        self._image_group.setEnabled(engraving)
        use_image = engraving and self._image_group.isChecked()
        # The size of the cells then comes from the image area.
        self.square_size_spin.setEnabled(not use_image)
        self.square_size_spin.setToolTip(
            tr("ui.mat_size_from_image_tip") if use_image else ""
        )
