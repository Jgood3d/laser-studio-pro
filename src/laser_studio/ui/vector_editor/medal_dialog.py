"""Texts of a medal, at the top and bottom of a closed outline (MedalTextDialog)."""
from PyQt6.QtWidgets import (
    QHBoxLayout, QFormLayout, QComboBox, QCheckBox, QDialog, QDialogButtonBox, QLineEdit,
)
from laser_studio.i18n import tr
from laser_studio.models.layers import LayersModel, layer_label
from laser_studio.ui.widgets.font_combo import FontComboBox
from laser_studio.ui.widgets.spin_boxes import double_spin

# Ancien nom du modèle des calques (models/layers.py).


class MedalTextDialog(QDialog):
    """Medal text: one text at the top and one at the bottom, inside the selected closed outline."""

    def __init__(self, layer_manager: LayersModel, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("vector.medal_title"))
        layout = QFormLayout(self)
        self.edit_top = QLineEdit()
        layout.addRow(tr("vector.medal.top"), self.edit_top)
        self.edit_bottom = QLineEdit()
        layout.addRow(tr("vector.medal.bottom"), self.edit_bottom)
        self.combo_font = FontComboBox()
        layout.addRow(tr("vector.dlg.font"), self.combo_font)
        style_row = QHBoxLayout()
        self.chk_bold = QCheckBox(tr("vector.dlg.bold"))
        self.chk_italic = QCheckBox(tr("vector.dlg.italic"))
        style_row.addWidget(self.chk_bold)
        style_row.addWidget(self.chk_italic)
        layout.addRow(tr("vector.dlg.style"), style_row)
        self.spin_size = double_spin(1.0, 200.0, 6.0, suffix=" mm")
        layout.addRow(tr("vector.dlg.size_height"), self.spin_size)
        self.spin_margin = double_spin(0.0, 50.0, 2.0, decimals=1, suffix=" mm")
        layout.addRow(tr("vector.medal.margin"), self.spin_margin)
        self.combo_layer = QComboBox()
        for layer in layer_manager.layers:
            self.combo_layer.addItem(layer_label(layer), layer.id)
        engrave = layer_manager.engrave_layer()
        idx = self.combo_layer.findData(engrave.id) if engrave is not None else -1
        if idx >= 0:
            self.combo_layer.setCurrentIndex(idx)
        layout.addRow(tr("ui.vector_layer"), self.combo_layer)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._accept_if_text)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def _accept_if_text(self):
        if self.edit_top.text().strip() or self.edit_bottom.text().strip():
            self.accept()

    def values(self):
        """Arguments of VectorCanvasView.make_medal_texts.

        Returns:
            The keyword arguments of `VectorCanvasView.make_medal_texts`.
        """
        return dict(top_text=self.edit_top.text(), bottom_text=self.edit_bottom.text(),
                    font_family=self.combo_font.currentFont().family(), size_mm=self.spin_size.value(),
                    margin_mm=self.spin_margin.value(), layer_id=self.combo_layer.currentData(),
                    bold=self.chk_bold.isChecked(), italic=self.chk_italic.isChecked())
