"""Fenêtre « Effet BD » d'une image du canevas : rayon du masque et pourcentage de noir.

Chaque mouvement d'un curseur met à jour le modèle (ImageSettings), donc l'aperçu tramé, en direct.
« Annuler » remet les réglages d'avant l'ouverture ; « OK » garde l'effet.

    dialog = CartoonFilterDialog(image_settings, window)
    dialog.show()        # non modale : se déplace seule, sans entraîner la fenêtre principale
"""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QDialog, QDialogButtonBox, QFormLayout, QLabel

from laser_studio.i18n import tr
from laser_studio.ui.widgets import SliderWithButtons

# Rayon proposé à l'ouverture quand l'effet n'est pas encore actif (dixièmes de mm : 1,5 mm).
DEFAULT_RADIUS = 15
RADIUS_MAX = 50          # 5 mm


class CartoonFilterDialog(QDialog):
    """`settings` : ImageSettings (champs cartoon_radius et cartoon_black).
    `clears` : réglages d'un autre filtre, mis à 0 à l'ouverture (un seul filtre à la fois) et remis par « Annuler »."""

    def __init__(self, settings, parent=None, clears=("charcoal_radius",)):
        super().__init__(parent)
        self.setWindowTitle(tr("img.cartoon_title"))
        # Fenêtre indépendante : ni modale (GNOME l'accrocherait à la fenêtre principale), ni gardée après
        # fermeture.
        self.setModal(False)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self._settings = settings
        self._before = {name: getattr(settings, name) for name in ("cartoon_radius", "cartoon_black", *clears)}
        self._clears = dict.fromkeys(clears, 0)
        layout = QFormLayout(self)
        intro = QLabel(tr("img.cartoon_intro"))
        intro.setWordWrap(True)
        layout.addRow(intro)
        radius = settings.cartoon_radius or DEFAULT_RADIUS
        self.radius = SliderWithButtons(1, RADIUS_MAX, radius, formatter=lambda v: f"{v / 10.0:.1f} mm")
        self.radius.slider.setToolTip(tr("img.cartoon_radius_tip"))
        self.black = SliderWithButtons(0, 100, settings.cartoon_black, formatter=lambda v: f"{v} %")
        self.black.slider.setToolTip(tr("img.cartoon_black_tip"))
        layout.addRow(tr("img.cartoon_radius"), self.radius)
        layout.addRow(tr("img.cartoon_black"), self.black)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(tr("common.cancel"))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)
        self.radius.value_changed.connect(self._apply)
        self.black.value_changed.connect(self._apply)
        self.setMinimumWidth(420)
        self._apply()                        # aperçu avec l'effet dès l'ouverture

    def _apply(self, *_args):
        self._settings.update(cartoon_radius=self.radius.slider.value(), cartoon_black=self.black.slider.value(),
                              **self._clears)

    def reject(self):
        """Annuler : l'image revient aux réglages d'avant l'ouverture."""
        self._settings.update(**self._before)
        super().reject()
