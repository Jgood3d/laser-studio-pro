"""Page « Matrice de test », ouverte depuis le menu Outils."""

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QWidget,
)

from laser_studio.i18n import tr
from laser_studio.ui.settings.test_matrix.image_test_group import HINT_STYLE, ImageTestGroup
from laser_studio.ui.widgets.spin_boxes import double_spin, int_spin

ENGRAVING, CUTTING, RELIEF = 0, 1, 2


class TestMatrixPage(QWidget):
    """Réglages de la matrice de test : puissances, passes, vitesses, cases.

    En gravure, elle propose aussi un test à partir d'une image : chaque
    case grave la même zone de l'image, choisie dans un aperçu. En relief, chaque case est un escalier de
    profondeur (vitesse x puissance, `relief_steps` paliers). Elle ne
    génère rien et ne charge aucun fichier : ses boutons émettent des
    signaux, et la fenêtre lui transmet l'image source :

        page = TestMatrixPage(lines_mm=10.0)
        page.generate_requested.connect(self.generate_test_matrix)
        page.choose_image_requested.connect(matrix_image.choose_image)
        page.set_source_image(gray_image, "photo.png", width_mm=120.0)
        params = page.matrix_params()
    """

    generate_requested = pyqtSignal()
    choose_image_requested = pyqtSignal()
    use_loaded_image_requested = pyqtSignal()
    # Test à partir d'une image coché (True) ou décoché.
    image_test_toggled = pyqtSignal(bool)

    def __init__(self, lines_mm, parent=None):
        super().__init__(parent)
        self._form = QFormLayout(self)
        self._build_fields(lines_mm)
        self._image_group = self._build_image_group()
        self._form.addRow(self._image_group)
        self._form.addRow("", self._generate_button())
        self.mode_combo.currentIndexChanged.connect(self._on_mode_changed)
        self._on_mode_changed(ENGRAVING)

    # -- état reçu de la fenêtre / du contrôleur

    def set_lines_mm(self, value):
        """Lignes/mm de la gravure, reprises de « Graver une image »."""
        self.lines_mm_spin.setValue(value)

    @property
    def source_image(self):
        """Image source du test (PIL, niveaux de gris), ou None."""
        return self._image_group.source_image

    @source_image.setter
    def source_image(self, image):
        self._image_group.source_image = image

    def set_source_image(self, gray_image, name, width_mm=None):
        """Image du test : `gray_image` (PIL, niveaux de gris), son nom
        affiché et, si connue, sa largeur réelle en mm."""
        self._image_group.set_source_image(gray_image, name, width_mm)

    def set_image_test_checked(self, checked):
        """Coche ou décoche le test à partir d'une image."""
        self._image_group.setChecked(checked)

    # -- valeurs lues par la fenêtre / le contrôleur

    def is_engraving(self):
        """Vrai en mode gravure, faux en mode découpe ou relief."""
        return self.mode_combo.currentIndex() == ENGRAVING

    def is_relief(self):
        """Vrai en mode relief : chaque case est un escalier de profondeur."""
        return self.mode_combo.currentIndex() == RELIEF

    def image_test_enabled(self):
        """Vrai si chaque case doit graver une zone de l'image."""
        group = self._image_group
        return group.isEnabled() and group.isChecked()

    def image_test_invert(self):
        """Vrai si le test image doit être gravé en négatif (indépendant
        de l'onglet « Graver une image »)."""
        return self._image_group.invert_enabled()

    def tile_settings(self):
        """Zone d'image de chaque case : (largeur réelle de l'image en mm,
        largeur et hauteur de la zone en mm, centre choisi dans l'aperçu)."""
        return self._image_group.tile_settings()

    def is_fine_relief(self):
        """Vrai en mode relief avec « Relief affiné » coché : grille resserrée autour d'un réglage, cases larges."""
        return self.is_relief() and self.fine_check.isChecked()

    def matrix_params(self):
        """Réglages de la matrice, en valeurs métier (%, mm, mm/min)."""
        params = self._base_matrix_params()
        if self.is_fine_relief():
            params.update(self._fine_relief_params())
        return params

    def _fine_relief_params(self):
        """Plages et taille des cases du relief affiné : vitesse et puissance de départ, plus ou moins leur écart
        (en %), et des cases larges de `relief_steps` bandes de `fine_band_spin` mm (cellule plus facile à mesurer)."""
        speed, power = self.fine_speed_spin.value(), self.fine_power_spin.value()
        speed_span, power_span = self.fine_speed_span_spin.value() / 100.0, self.fine_power_span_spin.value() / 100.0
        return {
            "min_speed": max(100, round(speed * (1 - speed_span))),
            "max_speed": min(20000, round(speed * (1 + speed_span))),
            "min_power": max(1, round(power * (1 - power_span))),
            "max_power": min(100, round(power * (1 + power_span))),
            "single_power": max(1, round(power * (1 - power_span))),
            "cell_w": self.relief_steps_spin.value() * self.fine_band_spin.value(),
            "cell_h": self.square_size_spin.value(),
        }

    def _base_matrix_params(self):
        return {
            "min_power": self.min_power_spin.value(),
            "max_power": self.max_power_spin.value(),
            "steps_power": self.power_steps_spin.value(),
            "single_power": self.min_power_spin.value(),
            "min_passes": self.min_passes_spin.value(),
            "max_passes": self.max_passes_spin.value(),
            "steps_passes": self.passes_steps_spin.value(),
            "min_speed": self.min_speed_spin.value(),
            "max_speed": self.max_speed_spin.value(),
            "steps_speed": self.speed_steps_spin.value(),
            "size_square": self.square_size_spin.value(),
            "gap": self.gap_spin.value(),
            "lines_mm": self.lines_mm_spin.value(),
            "matrix_offset_x": self.offset_x_spin.value(),
            "matrix_offset_y": self.offset_y_spin.value(),
            "laser_cmd": self.laser_cmd_combo.currentText().split()[0],
            "homing": self.homing_check.isChecked(),
            "relief_steps": self.relief_steps_spin.value(),
        }

    # -- construction

    def _build_fields(self, lines_mm):
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(
            [
                tr("ui.material_mode_engraving"),
                tr("ui.material_mode_cutting"),
                tr("relief.matrix_mode"),
            ]
        )
        self.offset_x_spin = double_spin(-1000.0, 1000.0, 0.0)
        self.offset_y_spin = double_spin(-1000.0, 1000.0, 0.0)
        self._min_power_label = QLabel(tr("ui.mat_min_power"))
        self.min_power_spin = int_spin(5, 100, 10)
        self.max_power_spin = int_spin(5, 100, 80)
        self.power_steps_spin = int_spin(2, 20, 5)
        self.min_passes_spin = int_spin(1, 20, 1)
        self.max_passes_spin = int_spin(1, 20, 5)
        self.passes_steps_spin = int_spin(2, 20, 5)
        self.relief_note = QLabel(tr("relief.matrix_note"))
        self.relief_note.setWordWrap(True)
        self.relief_note.setStyleSheet(HINT_STYLE)
        self.relief_steps_spin = int_spin(2, 12, 5)
        self.relief_steps_spin.setToolTip(tr("relief.matrix_steps_tip"))
        # Relief affiné : grille resserrée autour d'un bon réglage (trouvé avec la première matrice), cases larges.
        self.fine_check = QCheckBox(tr("relief.fine"))
        self.fine_check.setToolTip(tr("relief.fine_tip"))
        self.fine_speed_spin = int_spin(100, 20000, 3000)
        self.fine_power_spin = int_spin(5, 100, 50)
        self.fine_speed_span_spin = int_spin(1, 90, 15)
        self.fine_power_span_spin = int_spin(1, 90, 15)
        self.fine_band_spin = double_spin(1.0, 20.0, 4.0)
        self.fine_band_spin.setToolTip(tr("relief.fine_band_tip"))
        self._fine_fields = (self.fine_speed_spin, self.fine_power_spin, self.fine_speed_span_spin,
                             self.fine_power_span_spin, self.fine_band_spin)
        self.fine_check.toggled.connect(lambda _on: self._on_mode_changed(self.mode_combo.currentIndex()))
        self.min_speed_spin = int_spin(100, 20000, 1000)
        self.max_speed_spin = int_spin(100, 20000, 5000)
        self.speed_steps_spin = int_spin(2, 20, 5)
        self.square_size_spin = double_spin(2.0, 50.0, 10.0)
        self.gap_spin = double_spin(0.5, 20.0, 3.0)
        self.lines_mm_spin = double_spin(1.0, 50.0, lines_mm)
        # Résolution par défaut des images, celle de la focale (set_lines_mm) : pas modifiable ici.
        self.lines_mm_spin.setEnabled(False)
        self.lines_mm_spin.setToolTip(tr("ui.mat_lmm_auto_tooltip"))
        self.laser_cmd_combo = QComboBox()
        self.laser_cmd_combo.addItems([tr("layers.laser_m4"), tr("layers.laser_m3")])   # le texte commence par M4 / M3
        self.homing_check = QCheckBox(tr("ui.mat_homing"))
        self.homing_check.setChecked(False)

        form = self._form
        form.addRow(tr("ui.test_mode"), self.mode_combo)
        form.addRow(tr("ui.mat_offset_x"), self.offset_x_spin)
        form.addRow(tr("ui.mat_offset_y"), self.offset_y_spin)
        form.addRow(self._min_power_label, self.min_power_spin)
        form.addRow(tr("ui.mat_max_power"), self.max_power_spin)
        form.addRow(tr("ui.mat_power_step"), self.power_steps_spin)
        form.addRow(self.relief_note)
        form.addRow(tr("relief.matrix_steps"), self.relief_steps_spin)
        form.addRow(self.fine_check)
        form.addRow(tr("relief.fine_speed"), self.fine_speed_spin)
        form.addRow(tr("relief.fine_power"), self.fine_power_spin)
        form.addRow(tr("relief.fine_speed_span"), self.fine_speed_span_spin)
        form.addRow(tr("relief.fine_power_span"), self.fine_power_span_spin)
        form.addRow(tr("relief.fine_band"), self.fine_band_spin)
        form.addRow(tr("ui.mat_min_passes"), self.min_passes_spin)
        form.addRow(tr("ui.mat_max_passes"), self.max_passes_spin)
        form.addRow(tr("ui.mat_passes_step"), self.passes_steps_spin)
        form.addRow(tr("ui.mat_min_speed"), self.min_speed_spin)
        form.addRow(tr("ui.mat_max_speed"), self.max_speed_spin)
        form.addRow(tr("ui.mat_speed_step"), self.speed_steps_spin)
        form.addRow(tr("ui.mat_square_size"), self.square_size_spin)
        form.addRow(tr("ui.mat_spacing"), self.gap_spin)
        form.addRow(tr("ui.mat_lmm"), self._lines_mm_row())
        form.addRow(tr("ui.mat_laser_cmd"), self.laser_cmd_combo)
        form.addRow("", self.homing_check)

    def _lines_mm_row(self):
        """Lignes/mm, suivies de leur équivalent en DPI."""
        self._lines_mm_row_layout = QHBoxLayout()
        self._dpi_label = QLabel()
        self._dpi_label.setStyleSheet(HINT_STYLE)
        self.lines_mm_spin.valueChanged.connect(self._refresh_dpi)
        self._refresh_dpi(self.lines_mm_spin.value())
        self._lines_mm_row_layout.addWidget(self.lines_mm_spin)
        self._lines_mm_row_layout.addWidget(self._dpi_label)
        return self._lines_mm_row_layout

    def _build_image_group(self):
        """Cadre « Test à partir d'une image » (voir ImageTestGroup) : ses
        signaux sont relayés, ses champs gardent leur nom ici."""
        group = ImageTestGroup()
        group.choose_image_requested.connect(self.choose_image_requested)
        group.use_loaded_image_requested.connect(
            self.use_loaded_image_requested
        )
        group.toggled.connect(self._on_image_test_toggled)
        self.image_name_label = group.image_name_label
        self.image_width_spin = group.image_width_spin
        self.tile_width_spin = group.tile_width_spin
        self.tile_height_spin = group.tile_height_spin
        self.tile_picker = group.tile_picker
        self.tile_info_label = group.tile_info_label
        return group

    def _generate_button(self):
        """Bouton orange « Générer la matrice de test »."""
        button = QPushButton(tr("ui.gen_test_matrix"))
        button.setStyleSheet(
            "background-color: #d35400; color: white; "
            "font-weight: bold; padding: 6px;"
        )
        button.clicked.connect(self.generate_requested)
        return button



    # -- réactions internes

    def _refresh_dpi(self, value):
        self._dpi_label.setText(f"≈ {value * 25.4:.0f} DPI")

    def _on_mode_changed(self, index):
        """Gravure et relief : plage de puissances (le relief ajoute le nombre de
        paliers de l'escalier). Découpe : une puissance et une plage de
        passes. Le test à partir d'une image n'existe qu'en gravure."""
        scanned = index in (ENGRAVING, RELIEF)          # balayage de lignes : puissances et lignes/mm
        self._min_power_label.setText(
            tr("ui.mat_min_power") if scanned else tr("ui.mat_unique_power")
        )
        for field in (self.max_power_spin, self.power_steps_spin):
            self._set_row_visible(field, scanned)
        for field in (
            self.min_passes_spin,
            self.max_passes_spin,
            self.passes_steps_spin,
        ):
            self._set_row_visible(field, not scanned)
        self._set_row_visible(self.relief_steps_spin, index == RELIEF)
        self.relief_note.setVisible(index == RELIEF)
        fine = index == RELIEF and self.fine_check.isChecked()
        self.fine_check.setVisible(index == RELIEF)
        for field in self._fine_fields:
            self._set_row_visible(field, fine)
        # Relief affiné : les plages viennent du réglage de départ, pas des champs min / max.
        for field in (self.min_power_spin, self.min_speed_spin, self.max_speed_spin):
            self._set_row_visible(field, not fine)
        self._set_row_visible(self.max_power_spin, scanned and not fine)
        self.lines_mm_spin.setVisible(scanned)
        self._dpi_label.setVisible(scanned)
        self._form.labelForField(self._lines_mm_row_layout).setVisible(
            scanned
        )
        self._update_image_test_state()

    def _set_row_visible(self, field, visible):
        field.setVisible(visible)
        self._form.labelForField(field).setVisible(visible)

    def _on_image_test_toggled(self, checked):
        self.image_test_toggled.emit(checked)
        self._update_image_test_state()

    def _update_image_test_state(self):
        engraving = self.is_engraving()
        self._image_group.setEnabled(engraving)
        use_image = engraving and self._image_group.isChecked()
        # La taille des cases vient alors de la zone d'image.
        self.square_size_spin.setEnabled(not use_image)
        self.square_size_spin.setToolTip(
            tr("ui.mat_size_from_image_tip") if use_image else ""
        )
