""""Effet BD" (comic book effect) window of a canvas image: mask radius and percentage of black.

Each move of a slider updates the model (ImageSettings), hence the dithered preview, live. "Cancel" restores the
settings from before opening; "OK" keeps the effect.

    dialog = CartoonFilterDialog(image_settings, window)
    dialog.show()        # not modal: moves alone, without dragging the main window
"""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QDialog, QDialogButtonBox, QFormLayout, QLabel

from laser_studio.i18n import tr
from laser_studio.ui.widgets import SliderWithButtons

# Rayon proposé à l'ouverture quand l'effet n'est pas encore actif (dixièmes de mm : 1,5 mm).
DEFAULT_RADIUS = 15
RADIUS_MAX = 50          # 5 mm


class CartoonFilterDialog(QDialog):
    """`settings`: ImageSettings (fields cartoon_radius and cartoon_black). `clears`: settings of another filter,
    set to 0 at opening (only one filter at a time) and restored by "Cancel".
    """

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
        """Cancel: the image goes back to the settings from before opening."""
        self._settings.update(**self._before)
        super().reject()
