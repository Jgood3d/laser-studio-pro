"""Liste des calques de destination d'un outil (calque de découpe, calque de gravure), la même pour tous.

    combo = LayerPicker(layers, "cut", saved.get("cut_layer"))
    combo.layer_id()          # identifiant du calque choisi

Chaque calque s'écrit « Nom  [mode] » (layer_label). Calque montré : celui que l'outil a gardé (`saved_id`),
sinon le dernier choisi à la main dans n'importe quel outil pour ce rôle (préférences de l'interface), sinon le
premier calque du bon mode, sinon le premier. Seul un choix fait à la main est retenu : un changement par le
programme (« Réinitialiser ») ne remplace pas la mémoire.
"""
from PyQt6.QtWidgets import QComboBox

from laser_studio.core.preferences import ui_preferences
from laser_studio.models.layers import ENGRAVE_MODE, MODE_CUT, layer_label

# Rôle -> mode du calque proposé d'abord.
ROLE_MODES = {"cut": MODE_CUT, "engrave": ENGRAVE_MODE}
PREF_KEY = "generators/layer/{role}"


class LayerPicker(QComboBox):
    """`layers` : les LaserLayer du document ; `role` : « cut » ou « engrave » ; `saved_id` : calque gardé par
    l'outil, s'il existe encore."""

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
        """Identifiant du calque choisi (None sans calque)."""
        return self.currentData()

    def _remember(self, _index):
        ui_preferences().set(self._key, self.currentData())
