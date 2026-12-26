"""Settings of a canvas image, in the properties panel of the editor."""

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QKeySequence, QShortcut
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QToolButton,
    QWidget,
)

from laser_studio.i18n import tr
from laser_studio.image.dithering import ALGORITHMS, algorithm_label
from laser_studio.models.image_materials import USER_PREFIX
from laser_studio.ui.binding import bind
from laser_studio.ui.vector_editor.image.material_combo import MaterialComboBox
from laser_studio.ui.vector_editor.image.resolution_box import ResolutionBox
from laser_studio.ui.widgets import SliderWithButtons

# Filters of the "Appliquer un filtre" list.
FILTER_NONE = ""
FILTER_CARTOON = "cartoon"
FILTER_CHARCOAL = "charcoal"


class ImageSettingsPanel(QWidget):
    """Photo, material, dithering and resolution settings of an image.

    It does not process the image: its settings are bound to the ImageSettings model (bind_settings), which the
    properties panel of the editor sends back to the selected image:

        panel = ImageSettingsPanel()
        panel.bind_settings(image_settings)

    The fields remain directly readable (brightness_slider, algorithm_combo, lines_per_mm_spin...). Ctrl+Z /
    Ctrl+Y, inside the panel, emit undo_requested / redo_requested.
    """

    # A dithering setting changed (brightness, contrast, gamma,
    # sharpness, negative, algorithm, lines/mm): the image is to be processed again.
    processing_changed = pyqtSignal()
    # Chosen material: its key ("dark", "light", a supplied material or "user:<name>").
    material_changed = pyqtSignal(str)
    # "+" (save the settings as a material) and "−" (delete the user material) buttons.
    material_save_requested = pyqtSignal()
    material_delete_requested = pyqtSignal()
    # Resolution really used, in lines/mm (see ResolutionBox).
    resolution_changed = pyqtSignal(float)
    configure_focal_requested = pyqtSignal()
    # Filter chosen in the "Appliquer un filtre" list by the user: FILTER_NONE, FILTER_CARTOON or
    # FILTER_CHARCOAL.
    filter_requested = pyqtSignal(str)
    undo_requested = pyqtSignal()
    redo_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QFormLayout(self)
        self._build_photo_fields()
        layout.addRow(tr("img.brightness"), self._brightness_row)
        layout.addRow(tr("img.contrast"), self._contrast_row)
        layout.addRow(tr("img.gamma"), self._gamma_row)
        layout.addRow(tr("img.sharpness"), self._sharpness_row)
        layout.addRow(tr("img.filter"), self._filter_combo())
        layout.addRow(tr("img.material_bg"), self._material_combo())
        layout.addRow("", self.invert_check)
        layout.addRow(tr("img.algorithm"), self._algorithm_combo())
        layout.addRow(self.as_is_check)  # full width of the panel
        layout.addRow(tr("img.resolution"), self._resolution_box())
        self._shortcut(QKeySequence.StandardKey.Undo, self.undo_requested)
        self._shortcut(QKeySequence.StandardKey.Redo, self.redo_requested)

    def bind_settings(self, settings):
        """Bind the dithering fields (sliders, negative, material, algorithm) to the model `settings`
        (ImageSettings). The mirrors are in the bar of the image, at the top of the canvas.

        Args:
            settings: ImageSettings model.
        """
        self.model = settings
        for widget, field in (
            (self.brightness_slider, "brightness"),
            (self.contrast_slider, "contrast"),
            (self.gamma_slider, "gamma"),
            (self.sharpness_slider, "sharpness"),
            (self.invert_check, "invert"),
            (self.as_is_check, "as_is"),
        ):
            bind(widget, settings, field)
        # Filter list: shows "Effet BD" (comic effect) as long as the effect is active (project opened, undo…).
        settings.changed.connect(lambda changes: self.show_filter(settings.cartoon_radius > 0,
                                                                  settings.charcoal_radius > 0)
                                 if "cartoon_radius" in changes or "charcoal_radius" in changes else None)
        self.show_filter(settings.cartoon_radius > 0, settings.charcoal_radius > 0)
        combo = self.material_combo
        bind(combo, settings, "material",
             to_widget=self._material_index,
             from_widget=lambda index: combo.itemData(index) or "")
        # "−": only for a user material (supplied materials cannot be deleted).
        settings.changed.connect(lambda changes: self._refresh_material_buttons()
                                 if "material" in changes else None)
        self._refresh_material_buttons()
        algo = self.algorithm_combo
        bind(algo, settings, "algorithm",
             to_widget=lambda name: algo.findData(name),
             from_widget=lambda index: algo.itemData(index))

    def _refresh_material_buttons(self):
        self.material_delete_button.setEnabled(str(self.model.material).startswith(USER_PREFIX))

    def _build_photo_fields(self):
        self._brightness_row = self._slider_row(-100, 100, 0)
        self._contrast_row = self._slider_row(-100, 100, 0)
        self._gamma_row = self._slider_row(
            10, 300, 100, step=10, formatter=lambda v: f"{v / 100.0:.2f}"
        )
        self._sharpness_row = self._slider_row(0, 100, 0)
        self.brightness_slider = self._brightness_row.slider
        self.contrast_slider = self._contrast_row.slider
        self.gamma_slider = self._gamma_row.slider
        self.sharpness_slider = self._sharpness_row.slider
        self.sharpness_slider.setToolTip(tr("img.sharpness_tip"))
        self.invert_check = QCheckBox(tr("img.invert"))
        self.invert_check.stateChanged.connect(self.processing_changed)
        # Already dithered image: engraved as is (tone settings and dithering are then greyed out).
        self.as_is_check = QCheckBox(tr("img.as_is"))
        self.as_is_check.setToolTip(tr("img.as_is_tip"))
        self.as_is_check.stateChanged.connect(self.processing_changed)
        self.as_is_check.toggled.connect(self._as_is_toggled)

    def _as_is_toggled(self, checked):
        """Settings without effect on an image engraved as is: greyed out."""
        for row in (self._brightness_row, self._contrast_row, self._gamma_row, self._sharpness_row):
            row.setEnabled(not checked)
        self.filter_combo.setEnabled(not checked)
        self.algorithm_combo.setEnabled(not checked)

    def _filter_combo(self):
        self.filter_combo = QComboBox()
        self.filter_combo.addItem(tr("img.filter_none"), FILTER_NONE)
        self.filter_combo.addItem(tr("img.filter_cartoon"), FILTER_CARTOON)
        self.filter_combo.addItem(tr("img.filter_charcoal"), FILTER_CHARCOAL)
        self.filter_combo.setToolTip(tr("img.filter_tip"))
        # activated: user choice, even if it takes the already active filter again (to adjust it).
        self.filter_combo.activated.connect(lambda index: self.filter_requested.emit(self.filter_combo.itemData(index)))
        return self.filter_combo

    def show_filter(self, cartoon_active, charcoal_active=False):
        """Filter shown in the list, without emitting a request.

        Args:
            cartoon_active: True if the cartoon effect is on.
            charcoal_active: True if the charcoal effect is on ; the cartoon one wins if both.
        """
        blocked = self.filter_combo.blockSignals(True)
        name = FILTER_CARTOON if cartoon_active else FILTER_CHARCOAL if charcoal_active else FILTER_NONE
        self.filter_combo.setCurrentIndex(self.filter_combo.findData(name))
        self.filter_combo.blockSignals(blocked)

    def _material_combo(self):
        self.material_combo = MaterialComboBox()
        self.material_combo.material_changed.connect(self.material_changed)
        self.material_save_button = QToolButton()
        self.material_save_button.setText("+")
        self.material_save_button.setToolTip(tr("img.mat_save_tip"))
        self.material_save_button.clicked.connect(self.material_save_requested)
        self.material_delete_button = QToolButton()
        self.material_delete_button.setText("\u2212")
        self.material_delete_button.setToolTip(tr("img.mat_delete_tip"))
        self.material_delete_button.setEnabled(False)       # only for a user material
        self.material_delete_button.clicked.connect(self.material_delete_requested)
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.material_combo, 1)
        layout.addWidget(self.material_save_button)
        layout.addWidget(self.material_delete_button)
        return row

    def set_user_materials(self, names):
        """Materials of the user shown after the supplied ones; the material of the model stays displayed (the
        prompt text if it no longer exists).

        Args:
            names: names of the materials of the user.
        """
        combo = self.material_combo
        combo.set_materials(names)
        model = getattr(self, "model", None)
        if model is not None:
            blocked = combo.blockSignals(True)
            combo.setCurrentIndex(self._material_index(model.material))
            combo.blockSignals(blocked)

    def _material_index(self, key):
        """Index of the material `key` in the list, -1 (prompt text) if none or if it no longer exists."""
        return self.material_combo.findData(key)

    def _algorithm_combo(self):
        self.algorithm_combo = QComboBox()
        # Translated displayed name; the stored identifier (original name) is the item's data.
        for name in ALGORITHMS:
            self.algorithm_combo.addItem(algorithm_label(name), name)
        self.algorithm_combo.currentIndexChanged.connect(
            self.processing_changed
        )
        return self.algorithm_combo

    def _resolution_box(self):
        """Resolution: its signals are relayed by the panel, and its fields keep their names here
        (lines_per_mm_spin, dpi_spin...).

        Returns:
            The new ResolutionBox, its signals relayed by the panel.
        """
        box = ResolutionBox()
        box.resolution_changed.connect(self.resolution_changed)
        box.configure_focal_requested.connect(self.configure_focal_requested)
        self.resolution_box = box
        self.lines_per_mm_spin = box.lines_per_mm_spin
        self.resolution_mode_combo = box.mode_combo
        self.dpi_spin = box.dpi_spin
        self.focal_info_label = box.focal_info_label
        self.resolution_stack = box.stack
        self.resolution_quality_label = box.quality_label
        return box

    def _slider_row(self, minimum, maximum, value, **options):
        """Dithering slider: any change is to be processed again."""
        row = SliderWithButtons(minimum, maximum, value, **options)
        row.value_changed.connect(self.processing_changed)
        return row

    def _shortcut(self, key, signal):
        """Shortcut active when the panel or one of its fields has the focus."""
        shortcut = QShortcut(key, self)
        shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        shortcut.activated.connect(signal)
