""""Réglages du fond caméra" (camera background settings) window: thickness of the part and X / Y offset correction,
plus correction presets per whole thickness (1 to 20 mm). Choosing a thickness which has a preset loads its
correction; correcting X or Y updates the preset. The "Preset" list jumps from one thickness to another and shows
those already set.
"""
from PyQt6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QLabel, QPushButton,
                            QVBoxLayout)

from laser_studio.i18n import tr
from laser_studio.ui.widgets.spin_boxes import double_spin

PRESET_MM = tuple(range(1, 21))
OFFSET_LIMIT = 100.0


def _offset_spin(value=0.0):
    return double_spin(-OFFSET_LIMIT, OFFSET_LIMIT, value, 2, 0.05, " mm")


def _format(value):
    return f"{value:+.2f}".replace(".", ",") if value else "0"


class CameraBackgroundDialog(QDialog):
    """`presets`: {whole thickness in mm: (x, y)}. `answer()`: (thickness, x, y, presets) or None if cancelled;
    `presets` only keeps the corrected thicknesses (not (0, 0)).
    """

    def __init__(self, tag_height_mm, thickness_mm, offset_mm, presets, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("camera.settings_title"))
        self._syncing = False
        self._presets = {mm: tuple(presets.get(mm, (0.0, 0.0))) for mm in PRESET_MM}

        self.spin_thickness = double_spin(0.0, 200.0, thickness_mm, 2, 0.5, " mm")
        self.spin_x = _offset_spin(offset_mm[0])
        self.spin_y = _offset_spin(offset_mm[1])
        self.combo = QComboBox()
        self.combo.setToolTip(tr("camera.preset.hint"))
        self.combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        form = QFormLayout()
        form.addRow(tr("camera.refresh_thickness").format(tag=f"{tag_height_mm:g}"), self.spin_thickness)
        form.addRow(tr("camera.refresh_offset_x"), self.spin_x)
        form.addRow(tr("camera.refresh_offset_y"), self.spin_y)
        form.addRow(tr("camera.preset.label"), self.combo)

        self.btn_estimate = QPushButton(tr("camera.preset.estimate"))
        self.btn_estimate.setToolTip(tr("camera.preset.estimate_tip"))
        self.btn_estimate.clicked.connect(self.estimate_missing)
        self.btn_clear = QPushButton(tr("camera.preset.clear"))
        self.btn_clear.setToolTip(tr("camera.preset.clear_tip"))
        self.btn_clear.clicked.connect(self.clear_current)
        row_buttons = QHBoxLayout()
        row_buttons.addWidget(self.btn_estimate)
        row_buttons.addWidget(self.btn_clear)
        row_buttons.addStretch(1)

        hint = QLabel(tr("camera.preset.hint"))
        hint.setWordWrap(True)
        hint.setStyleSheet("color: gray;")
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(tr("common.cancel"))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(hint)
        layout.addLayout(row_buttons)
        layout.addWidget(buttons)
        self.setMinimumWidth(640)

        # L'épaisseur affichée prend la correction déjà mémorisée si elle n'a pas encore son préréglage.
        mm = self.current_preset()
        if mm is not None and self._presets[mm] == (0.0, 0.0):
            self._presets[mm] = (offset_mm[0], offset_mm[1])
        self._fill_combo()
        self.spin_thickness.valueChanged.connect(self._thickness_changed)
        self.spin_x.valueChanged.connect(self._offset_changed)
        self.spin_y.valueChanged.connect(self._offset_changed)
        self.combo.activated.connect(self._combo_picked)
        self._refresh_state()

    # ------------------------------------------------------------------

    def current_preset(self):
        """The displayed thickness if it has an entry (whole millimetre from 1 to 20), otherwise None.

        Returns:
            The displayed thickness in mm (int from 1 to 20), or None if it is not one of the presets.
        """
        value = self.spin_thickness.value()
        mm = round(value)
        return int(mm) if mm in PRESET_MM and abs(value - mm) < 1e-9 else None

    def _label(self, mm):
        x, y = self._presets[mm]
        return f"{mm} mm" if (x, y) == (0.0, 0.0) else f"{mm} mm  (X {_format(x)} · Y {_format(y)})"

    def _fill_combo(self):
        """One entry per millimetre, with the correction when there is one; the entry of the displayed thickness is
        selected (none for a thickness between two millimetres).
        """
        self.combo.blockSignals(True)
        self.combo.clear()
        for mm in PRESET_MM:
            self.combo.addItem(self._label(mm), mm)
        current = self.current_preset()
        self.combo.setCurrentIndex(-1 if current is None else PRESET_MM.index(current))
        self.combo.blockSignals(False)

    def _combo_picked(self, index):
        self.spin_thickness.setValue(float(PRESET_MM[index]))

    def _store(self, mm, x, y):
        self._presets[mm] = (x, y)
        self.combo.setItemText(PRESET_MM.index(mm), self._label(mm))

    def _thickness_changed(self, _value):
        mm = self.current_preset()
        if mm is not None:
            self._syncing = True
            try:
                self.spin_x.setValue(self._presets[mm][0])
                self.spin_y.setValue(self._presets[mm][1])
            finally:
                self._syncing = False
            self.combo.setCurrentIndex(PRESET_MM.index(mm))
        else:
            self.combo.setCurrentIndex(-1)
        self._refresh_state()

    def _offset_changed(self, _value):
        if self._syncing:
            return
        mm = self.current_preset()
        if mm is not None:
            self._store(mm, self.spin_x.value(), self.spin_y.value())

    def _refresh_state(self):
        self.btn_estimate.setEnabled(self.spin_thickness.value() > 0.0)
        self.btn_clear.setEnabled(self.current_preset() is not None)

    # ------------------------------------------------------------------

    def estimate_missing(self):
        """Extend the displayed correction to the thicknesses still at (0, 0), proportionally to the thickness."""
        thickness = self.spin_thickness.value()
        if thickness <= 0.0:
            return
        x, y = self.spin_x.value(), self.spin_y.value()
        for mm in PRESET_MM:
            if self._presets[mm] == (0.0, 0.0):
                self._store(mm, round(x * mm / thickness, 2), round(y * mm / thickness, 2))

    def clear_current(self):
        """Reset the preset of the displayed thickness, and the correction with it."""
        mm = self.current_preset()
        if mm is None:
            return
        self.spin_x.setValue(0.0)                  # met le préréglage à jour par _offset_changed
        self.spin_y.setValue(0.0)
        self._store(mm, 0.0, 0.0)

    def presets(self):
        """The presets with a non zero correction.

        Returns:
            Dictionary {thickness in mm: (x, y) offset in mm} of the non zero corrections.
        """
        return {mm: xy for mm, xy in self._presets.items() if xy != (0.0, 0.0)}

    def answer(self):
        """Run the window; (thickness, x, y, presets), or None if cancelled.

        Returns:
            The tuple (thickness in mm, x offset, y offset, presets), or None if cancelled.
        """
        if self.exec() != QDialog.DialogCode.Accepted:
            return None
        return self.spin_thickness.value(), self.spin_x.value(), self.spin_y.value(), self.presets()
