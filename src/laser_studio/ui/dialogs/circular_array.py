""""Réseau circulaire…" (circular array) window: number of copies, radius, covered arc, copies which rotate or not."""
from PyQt6.QtWidgets import QCheckBox, QDialog, QDialogButtonBox, QFormLayout, QLabel, QSpinBox

from laser_studio.i18n import tr
from laser_studio.ui.widgets.spin_boxes import double_spin
from laser_studio.vector import circular_array as ca

DEFAULTS = {"count": 8, "radius_mm": 25.0, "sweep_deg": 360.0, "rotate_copies": True}


class CircularArrayDialog(QDialog):
    """`saved`: last settings (settings()), taken back on opening; None: DEFAULTS."""

    def __init__(self, parent=None, saved=None):
        super().__init__(parent)
        values = {**DEFAULTS, **(saved or {})}
        self.setWindowTitle(tr("vector.circular_title"))
        layout = QFormLayout(self)
        note = QLabel(tr("vector.circular_note"))
        note.setWordWrap(True)
        layout.addRow(note)

        self.count = QSpinBox()
        self.count.setRange(ca.MIN_COPIES, ca.MAX_COPIES)
        self.count.setValue(ca.clamp_count(values["count"]))
        self.radius = double_spin(0.0, 5000.0, float(values["radius_mm"]), decimals=1, step=1.0, suffix=" mm")
        self.sweep = double_spin(-360.0, 360.0, float(values["sweep_deg"]), decimals=1, step=15.0, suffix=" °")
        self.rotate = QCheckBox(tr("vector.circular_rotate"))
        self.rotate.setChecked(bool(values["rotate_copies"]))
        layout.addRow(tr("vector.circular_count"), self.count)
        layout.addRow(tr("vector.circular_radius"), self.radius)
        layout.addRow(tr("vector.circular_sweep"), self.sweep)
        layout.addRow("", self.rotate)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def settings(self):
        """The chosen settings (keys of DEFAULTS), also for circular_copies.

        Returns:
            Dictionary with "count", "radius_mm", "sweep_deg" (a full turn for an arc under 1°) and
            "rotate_copies".
        """
        sweep = self.sweep.value()
        return {"count": self.count.value(), "radius_mm": self.radius.value(),
                "sweep_deg": sweep if abs(sweep) >= 1.0 else ca.FULL_TURN,       # arc nul : le tour complet
                "rotate_copies": self.rotate.isChecked()}
