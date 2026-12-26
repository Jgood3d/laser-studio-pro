"""Settings window of automatic nesting (placement of the parts on the sheet)."""
from PyQt6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QLabel, QScrollArea,
    QVBoxLayout, QWidget,
)

from laser_studio.vector import nesting
from laser_studio.i18n import tr
from laser_studio.ui.widgets.spin_boxes import mm_spin



class NestingDialog(QDialog):
    """Read: `settings()` (values to remember) and `options()` (parameters for nesting.nest)."""

    def __init__(self, parent, bed_w_mm, bed_h_mm, n_selected, n_total, initial=None):
        super().__init__(parent)
        init = initial or {}
        self.setWindowTitle(tr("nest.title"))
        self.setMinimumWidth(460)
        outer = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        form = QFormLayout(content)
        scroll.setWidget(content)
        outer.addWidget(scroll, 1)

        self.combo_scope = QComboBox()
        self.combo_scope.addItem(tr("nest.scope_selection"), "selection")
        self.combo_scope.addItem(tr("nest.scope_all"), "all")
        default_scope = init.get("scope") or ("selection" if n_selected > 0 else "all")
        self.combo_scope.setCurrentIndex(max(0, self.combo_scope.findData(default_scope)))
        self.spin_sheet_w = mm_spin(10, 5000, init.get("sheet_w", float(bed_w_mm)))
        self.spin_sheet_h = mm_spin(10, 5000, init.get("sheet_h", float(bed_h_mm)))
        self.spin_origin_x = mm_spin(0, 5000, init.get("origin_x", 0.0))
        self.spin_origin_y = mm_spin(0, 5000, init.get("origin_y", 0.0))
        self.spin_spacing = mm_spin(0, 50, init.get("spacing", 2.0), decimals=1, step=0.5)
        self.spin_margin = mm_spin(0, 100, init.get("margin", 3.0), decimals=1, step=0.5)
        self.combo_rotations = QComboBox()
        for key, name in (("none", "nest.rot_none"), ("flip", "nest.rot_flip"),
                          ("quarters", "nest.rot_quarters"), ("eighths", "nest.rot_eighths")):
            self.combo_rotations.addItem(tr(name), key)
        self.combo_rotations.setCurrentIndex(max(0, self.combo_rotations.findData(init.get("rotations", "quarters"))))
        self.combo_precision = QComboBox()
        for value, name in ((2.0, "nest.prec_fast"), (1.0, "nest.prec_normal"), (0.5, "nest.prec_precise")):
            self.combo_precision.addItem(tr(name), value)
        self.combo_precision.setCurrentIndex(max(0, self.combo_precision.findData(init.get("cell", 1.0))))
        self.check_voids = QCheckBox(tr("nest.fill_voids"))
        self.check_voids.setChecked(bool(init.get("fill_voids", True)))
        self.check_voids.setToolTip(tr("nest.fill_voids_tip"))
        self.spin_min_void = mm_spin(1, 100, init.get("min_void", nesting.MIN_VOID_MM), decimals=1, step=0.5)
        self.spin_min_void.setToolTip(tr("nest.min_void_tip"))
        self.check_touch = QCheckBox(tr("nest.touch"))
        self.check_touch.setChecked(bool(init.get("touch", False)))
        self.check_touch.setToolTip(tr("nest.touch_tip"))
        self.spin_touch_gap = mm_spin(0, 5, init.get("touch_gap", init.get("kerf_gap", 0.0)), decimals=2, step=0.05)
        self.spin_touch_gap.setToolTip(tr("nest.touch_gap_tip"))
        self.check_merge = QCheckBox(tr("ui.merge_edges"))
        self.check_merge.setChecked(bool(init.get("merge_edges", False)))
        self.check_merge.setToolTip(tr("ui.merge_edges_tip"))
        self.check_voids.toggled.connect(self._sync)
        self.check_touch.toggled.connect(self._sync)

        info = QLabel(tr("nest.count_info").format(selected=n_selected, total=n_total))
        info.setWordWrap(True)
        form.addRow(info)
        form.addRow(tr("nest.scope"), self.combo_scope)
        form.addRow(tr("nest.sheet_w"), self.spin_sheet_w)
        form.addRow(tr("nest.sheet_h"), self.spin_sheet_h)
        form.addRow(tr("nest.origin_x"), self.spin_origin_x)
        form.addRow(tr("nest.origin_y"), self.spin_origin_y)
        form.addRow(tr("nest.spacing"), self.spin_spacing)
        form.addRow(tr("nest.margin"), self.spin_margin)
        form.addRow(tr("nest.rotations"), self.combo_rotations)
        form.addRow(tr("nest.precision"), self.combo_precision)
        form.addRow(self.check_voids)
        form.addRow(tr("nest.min_void"), self.spin_min_void)
        form.addRow(self.check_touch)
        form.addRow(tr("nest.touch_gap"), self.spin_touch_gap)
        form.addRow(self.check_merge)
        hint = QLabel(tr("nest.hint"))
        hint.setWordWrap(True)
        form.addRow(hint)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        outer.addWidget(buttons)
        self.buttons = buttons
        self._sync()

    def _sync(self, *_):
        self.spin_min_void.setEnabled(self.check_voids.isChecked())
        self.spin_touch_gap.setEnabled(self.check_touch.isChecked())

    def scope(self):
        """Parts to nest: "selection" or "all".

        Returns:
            "selection" or "all".
        """
        return self.combo_scope.currentData()

    def options(self):
        """Parameters of nesting.nest (parts apart).

        Returns:
            Keyword arguments of nesting.nest() other than the parts, lengths in mm.
        """
        return {
            "sheet_w": self.spin_sheet_w.value(), "sheet_h": self.spin_sheet_h.value(),
            "origin": (self.spin_origin_x.value(), self.spin_origin_y.value()),
            "spacing": self.spin_spacing.value(), "margin": self.spin_margin.value(),
            "angles": nesting.ANGLE_SETS[self.combo_rotations.currentData()],
            "cell": self.combo_precision.currentData(),
            "fill_voids": self.check_voids.isChecked(), "min_void": self.spin_min_void.value(),
            "touch": self.check_touch.isChecked(), "touch_gap": self.spin_touch_gap.value(),
            "merge_edges": self.check_merge.isChecked(),
        }

    def settings(self):
        """Settings to remember.

        Returns:
            Dictionary of the values to give back at the next opening.
        """
        return {"scope": self.scope(), "sheet_w": self.spin_sheet_w.value(), "sheet_h": self.spin_sheet_h.value(),
                "origin_x": self.spin_origin_x.value(), "origin_y": self.spin_origin_y.value(),
                "spacing": self.spin_spacing.value(), "margin": self.spin_margin.value(),
                "rotations": self.combo_rotations.currentData(), "cell": self.combo_precision.currentData(),
                "fill_voids": self.check_voids.isChecked(), "min_void": self.spin_min_void.value(),
                "touch": self.check_touch.isChecked(), "touch_gap": self.spin_touch_gap.value()}
