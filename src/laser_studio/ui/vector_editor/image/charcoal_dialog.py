""""Fusain" (charcoal) window of a canvas image: stroke radius, darkness and smudging.

Each move of a slider updates the model (ImageSettings), hence the dithered preview, live. "Cancel" restores the
settings from before opening (and the filter which was active); "OK" keeps the effect.

    dialog = CharcoalFilterDialog(image_settings, window)
    dialog.show()        # not modal: moves alone, without dragging the main window
"""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QDialog, QDialogButtonBox, QFormLayout, QLabel

from laser_studio.i18n import tr
from laser_studio.ui.widgets import SliderWithButtons

# Rayon proposé à l'ouverture quand l'effet n'est pas encore actif (dixièmes de mm : 1 mm).
DEFAULT_RADIUS = 10
RADIUS_MAX = 50          # 5 mm
FIELDS = ("charcoal_radius", "charcoal_black", "charcoal_smudge")


class CharcoalFilterDialog(QDialog):
    """`settings`: ImageSettings (fields charcoal_radius, charcoal_black and charcoal_smudge). `clears`: settings of
    another filter, set to 0 at opening (only one filter at a time) and restored by "Cancel".
    """

    def __init__(self, settings, parent=None, clears=("cartoon_radius",)):
        super().__init__(parent)
        self.setWindowTitle(tr("img.charcoal_title"))
        # Fenêtre indépendante : ni modale (GNOME l'accrocherait à la fenêtre principale), ni gardée après
        # fermeture.
        self.setModal(False)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self._settings = settings
        self._before = {name: getattr(settings, name) for name in (*FIELDS, *clears)}
        self._clears = dict.fromkeys(clears, 0)
        layout = QFormLayout(self)
        intro = QLabel(tr("img.charcoal_intro"))
        intro.setWordWrap(True)
        layout.addRow(intro)
        radius = settings.charcoal_radius or DEFAULT_RADIUS
        self.radius = SliderWithButtons(1, RADIUS_MAX, radius, formatter=lambda v: f"{v / 10.0:.1f} mm")
        self.radius.slider.setToolTip(tr("img.charcoal_radius_tip"))
        self.black = SliderWithButtons(0, 100, settings.charcoal_black, formatter=lambda v: f"{v} %")
        self.black.slider.setToolTip(tr("img.charcoal_black_tip"))
        self.smudge = SliderWithButtons(0, 100, settings.charcoal_smudge, formatter=lambda v: f"{v} %")
        self.smudge.slider.setToolTip(tr("img.charcoal_smudge_tip"))
        layout.addRow(tr("img.charcoal_radius"), self.radius)
        layout.addRow(tr("img.charcoal_black"), self.black)
        layout.addRow(tr("img.charcoal_smudge"), self.smudge)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(tr("common.cancel"))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)
        for slider in (self.radius, self.black, self.smudge):
            slider.value_changed.connect(self._apply)
        self.setMinimumWidth(420)
        self._apply()                        # aperçu avec l'effet dès l'ouverture

    def _apply(self, *_args):
        self._settings.update(charcoal_radius=self.radius.slider.value(), charcoal_black=self.black.slider.value(),
                              charcoal_smudge=self.smudge.slider.value(), **self._clears)

    def reject(self):
        """Cancel: the image goes back to the settings from before opening."""
        self._settings.update(**self._before)
        super().reject()
