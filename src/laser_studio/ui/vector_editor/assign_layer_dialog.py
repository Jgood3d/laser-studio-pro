"""Layer and size of an imported object (AssignLayerDialog)."""
from PyQt6.QtWidgets import QFormLayout, QComboBox, QCheckBox, QDialog, QDialogButtonBox
from laser_studio.i18n import tr
from laser_studio.models.layers import LayersModel, layer_label
from laser_studio.ui.widgets.spin_boxes import double_spin

# Ancien nom du modèle des calques (models/layers.py).


class AssignLayerDialog(QDialog):
    """Dialog box for an object imported from an SVG: layer, and resizing (width/height in mm, optionally keeping
    the ratio). Its base geometry stays fixed — only its scale, layer, position and rotation can be changed
    (position/rotation through the dedicated panel of the vector editor).
    """

    def __init__(self, layer_manager: LayersModel, svg_obj=None, current_layer_id=None,
                 title="Propriétés de l'élément SVG", parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.svg_obj = svg_obj
        layout = QFormLayout(self)

        self.combo_layer = QComboBox()
        for layer in layer_manager.layers:
            self.combo_layer.addItem(layer_label(layer), layer.id)
        lid = current_layer_id if current_layer_id is not None else (svg_obj.layer_id if svg_obj else None)
        if lid:
            idx = self.combo_layer.findData(lid)
            if idx >= 0:
                self.combo_layer.setCurrentIndex(idx)
        layout.addRow(tr("ui.vector_layer"), self.combo_layer)

        self.spin_w = None
        self.spin_h = None
        self._updating = False
        if svg_obj is not None:
            orig_bbox = svg_obj._local_path_data.boundingRect()
            self._orig_w = max(orig_bbox.width(), 1e-6)
            self._orig_h = max(orig_bbox.height(), 1e-6)
            cur_w = self._orig_w * getattr(svg_obj, "scale_x", 1.0)
            cur_h = self._orig_h * getattr(svg_obj, "scale_y", 1.0)
            self._ratio = cur_w / cur_h if cur_h > 0 else 1.0

            self.chk_keep_ratio = QCheckBox(tr("vector.dlg.keep_ratio"))
            self.chk_keep_ratio.setChecked(True)
            layout.addRow("", self.chk_keep_ratio)

            self.spin_w = double_spin(0.1, 5000.0, cur_w, decimals=2, suffix=" mm")
            self.spin_h = double_spin(0.1, 5000.0, cur_h, decimals=2, suffix=" mm")
            self.spin_w.valueChanged.connect(self._on_w_changed)
            self.spin_h.valueChanged.connect(self._on_h_changed)
            layout.addRow(tr("vector.dlg.width"), self.spin_w)
            layout.addRow(tr("vector.dlg.height"), self.spin_h)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def _on_w_changed(self, val):
        if self._updating or not self.chk_keep_ratio.isChecked():
            return
        self._updating = True
        if self._ratio:
            self.spin_h.setValue(val / self._ratio)
        self._updating = False

    def _on_h_changed(self, val):
        if self._updating or not self.chk_keep_ratio.isChecked():
            return
        self._updating = True
        self.spin_w.setValue(val * self._ratio)
        self._updating = False

    def selected_layer_id(self):
        """Identifier of the chosen layer.

        Returns:
            The identifier of the layer chosen in the list.
        """
        return self.combo_layer.currentData()

    def apply_to(self, svg_obj):
        """Apply the chosen layer and, if applicable, the new size.

        Args:
            svg_obj: object that receives the chosen layer and, if the dialog offers a size, the matching X
                and Y scales.
        """
        svg_obj.layer_id = self.selected_layer_id()
        if self.spin_w is not None:
            svg_obj.scale_x = self.spin_w.value() / self._orig_w
            svg_obj.scale_y = self.spin_h.value() / self._orig_h
