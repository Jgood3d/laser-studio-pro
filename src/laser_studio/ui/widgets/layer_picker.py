"""List of the destination layers of a tool (cutting layer, engraving layer), the same for all.

    combo = LayerPicker(layers, "cut", saved.get("cut_layer"))
    combo.layer_id()          # identifier of the chosen layer

Each layer is written "Name  [mode]" (layer_label). Layer shown: the one the tool kept (`saved_id`), otherwise
the last one chosen by hand in any tool for this role (interface preferences), otherwise the first layer of the
right mode, otherwise the first. Only a choice made by hand is remembered: a change by the program ("Reset") does
not replace the memory.
"""
from PyQt6.QtWidgets import QComboBox

from laser_studio.core.preferences import ui_preferences
from laser_studio.models.layers import ENGRAVE_MODE, MODE_CUT, layer_label

# Rôle -> mode du calque proposé d'abord.
ROLE_MODES = {"cut": MODE_CUT, "engrave": ENGRAVE_MODE}
PREF_KEY = "generators/layer/{role}"


class LayerPicker(QComboBox):
    """`layers`: the LaserLayer objects of the document; `role`: "cut" or "engrave"; `saved_id`: layer kept by the
    tool, if it still exists.
    """

    def __init__(self, layers, role, saved_id=None, parent=None):
        super().__init__(parent)
        self._key = PREF_KEY.format(role=role)
        for layer in layers:
            self.addItem(layer_label(layer), layer.id)
        index = self.findData(saved_id) if saved_id else -1
        if index < 0:
            remembered = ui_preferences().get(self._key)
            index = self.findData(remembered) if isinstance(remembered, str) and remembered else -1
        if index < 0:
            index = next((i for i, layer in enumerate(layers) if layer.mode == ROLE_MODES.get(role)), 0)
        if self.count():
            self.setCurrentIndex(index)
        self.activated.connect(self._remember)          # choix à la main seulement

    def layer_id(self):
        """Identifier of the chosen layer (None without layer).

        Returns:
            The identifier of the chosen layer, or None.
        """
        return self.currentData()

    def _remember(self, _index):
        ui_preferences().set(self._key, self.currentData())
