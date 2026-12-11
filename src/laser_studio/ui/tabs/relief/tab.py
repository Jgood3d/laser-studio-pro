"""Onglet « Gravure en relief » : le gros bouton « Charger une image » en haut, l'image source et la carte du
relief côte à côte, puis à droite les réglages (taille, couches, laser, courbe de profondeur)."""
from PyQt6.QtCore import QPointF, Qt, pyqtSignal
from PyQt6.QtGui import QImage, QPen, QPolygonF
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from laser_studio.i18n import tr
from laser_studio.ui.binding import bind
from laser_studio.ui.machine.job_position import JobPositionBox
from laser_studio.ui.utils import import_button, painted_icon
from laser_studio.ui.widgets import StartHint, ZoomableGraphicsView
from laser_studio.ui.widgets.spin_boxes import double_spin, int_spin
from laser_studio.image.relief import GAMMA_RANGE, LEVELS_RANGE
from laser_studio.gcode.relief import (
    CUT_ELLIPSE, CUT_MARGIN_RANGE, CUT_RECT, CUT_SILHOUETTE, HATCH_CROSS, HATCH_REVERSE, HATCH_ROTATE,
    HATCH_SAME, PASSES_PER_LEVEL_RANGE,
)

IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".bmp", ".webp", ".tif", ".tiff")
SETTINGS_WIDTH = 340
# Formes de la découpe autour du relief, dans l'ordre de la liste, et leur clé de traduction.
CUT_SHAPE_CHOICES = ((CUT_RECT, "relief.cut_shape_rect"), (CUT_ELLIPSE, "relief.cut_shape_ellipse"),
                     (CUT_SILHOUETTE, "relief.cut_shape_silhouette"))
# Sens des lignes de chaque passe (gcode.relief.HATCH_MODES) et clé de traduction.
HATCH_CHOICES = ((HATCH_REVERSE, "relief.hatch_reverse"), (HATCH_SAME, "relief.hatch_same"),
                 (HATCH_CROSS, "relief.hatch_cross"), (HATCH_ROTATE, "relief.hatch_rotate"))


class ReliefTab(QWidget):
    """Gros bouton « Charger une image » (émet load_requested) ; à gauche l'image source et la carte du relief,
    à droite les réglages, masqués tant qu'aucune image n'est chargée. Une image déposée sur l'onglet
    émet image_dropped(chemin). Le bouton « Générer » émet generate_requested ; une largeur ou une hauteur
    saisie émet size_changed("w" ou "h", valeur).

        tab = ReliefTab()
        tab.bind_settings(settings)          # ReliefSettings
        relief.source_changed.connect(tab.show_source)
        relief.preview_ready.connect(tab.show_relief)
    """

    load_requested = pyqtSignal()
    image_dropped = pyqtSignal(str)
    generate_requested = pyqtSignal()
    size_changed = pyqtSignal(str, float)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self._has_image = False
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)
        top = QHBoxLayout()
        self.load_button = import_button(tr("img.load"), self._picture_icon())
        self.load_button.clicked.connect(lambda: self.load_requested.emit())
        top.addWidget(self.load_button)
        top.addStretch()
        layout.addLayout(top)
        row = QHBoxLayout()
        row.addWidget(self._previews(), 1)
        # Aucune image : carte d'accueil au centre de la carte du relief, comme dans « Graver une image ».
        self.start_hint = StartHint(self.relief_view, tr("img.empty_title"),
                                    [(None, [("open", tr("img.empty_open"), "document-open")], 40)],
                                    is_empty=lambda: not self._has_image)
        self.start_hint.command.connect(lambda _name: self.load_requested.emit())
        self._build_settings()
        row.addWidget(self._settings_scroll)
        layout.addLayout(row, 1)
        self._settings_scroll.setVisible(False)          # affichés une fois l'image chargée (show_source)

    # -- construction

    @staticmethod
    def _picture_icon_draw(painter, color):
        painter.setPen(QPen(color, 2))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(3, 5, 26, 22, 3, 3)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(color)
        painter.drawEllipse(QPointF(22, 12), 3, 3)
        painter.drawPolygon(QPolygonF([QPointF(5, 25), QPointF(13, 14), QPointF(19, 21), QPointF(22, 18),
                                       QPointF(27, 25)]))

    def _picture_icon(self):
        """Icône « image » : cadre, montagnes et soleil, dans la couleur du texte du thème."""
        return painted_icon(self.palette(), self._picture_icon_draw)

    def _previews(self):
        """Image source et carte du relief, côte à côte dans un séparateur."""
        source_box, self.source_view = self._preview_box(tr("relief.source_box"))
        relief_box, self.relief_view = self._preview_box(tr("relief.preview_box"))
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(source_box)
        splitter.addWidget(relief_box)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 1)
        splitter.setChildrenCollapsible(False)
        self.preview_area = splitter
        return splitter

    @staticmethod
    def _preview_box(title):
        box = QGroupBox(title)
        layout = QVBoxLayout(box)
        layout.setContentsMargins(4, 4, 4, 4)
        view = ZoomableGraphicsView()
        layout.addWidget(view)
        box.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        return box, view

    def _build_settings(self):
        """Panneau de réglages à droite : taille, profondeur, laser, image, puis « Générer »."""
        self.width_spin = double_spin(0.1, 2000.0, 100.0)
        self.width_spin.valueChanged.connect(lambda v: self.size_changed.emit("w", v))
        self.height_spin = double_spin(0.1, 2000.0, 100.0)
        self.height_spin.valueChanged.connect(lambda v: self.size_changed.emit("h", v))
        self.keep_ratio_check = QCheckBox(tr("dim.keep_ratio"))
        self.keep_ratio_check.setChecked(True)
        self.lines_spin = double_spin(0.5, 50.0, 10.0, decimals=1, step=0.5)
        # Comme la matrice de test : repris de « Graver une image » (focale du profil machine, DPI ou lignes/mm),
        # pour que toute la gravure et le relief aient le même écart entre lignes ; pas modifiable ici.
        self.lines_spin.setEnabled(False)
        self.lines_spin.setToolTip(tr("ui.mat_lmm_auto_tooltip"))
        self.levels_spin = int_spin(LEVELS_RANGE[0], LEVELS_RANGE[1], 8)
        self.levels_spin.setToolTip(tr("relief.levels_tip"))
        self.passes_spin = int_spin(PASSES_PER_LEVEL_RANGE[0], PASSES_PER_LEVEL_RANGE[1], 1)
        self.passes_spin.setToolTip(tr("relief.passes_per_level_tip"))
        self.pass_depth_spin = double_spin(0.0, 10.0, 0.0, decimals=3, step=0.01)
        self.pass_depth_spin.setToolTip(tr("relief.pass_depth_tip"))
        self.speed_spin = double_spin(1.0, 100000.0, 3000.0, decimals=0, step=100.0)
        self.speed_spin.setToolTip(tr("relief.laser_tip"))
        self.power_spin = double_spin(0.0, 100.0, 80.0, decimals=0, step=5.0)
        self.power_spin.setToolTip(tr("relief.laser_tip"))
        self.gamma_spin = double_spin(GAMMA_RANGE[0], GAMMA_RANGE[1], 1.0, decimals=2, step=0.1)
        self.gamma_spin.setToolTip(tr("relief.gamma_tip"))
        self.smoothing_spin = double_spin(0.0, 5.0, 0.0, decimals=2, step=0.05)
        self.smoothing_spin.setToolTip(tr("relief.smoothing_tip"))
        self.invert_check = QCheckBox(tr("relief.invert"))
        self.invert_check.setToolTip(tr("relief.invert_tip"))
        self.auto_levels_check = QCheckBox(tr("relief.auto_levels"))
        self.auto_levels_check.setToolTip(tr("relief.auto_levels_tip"))
        self.black_point_spin = int_spin(0, 254, 0)
        self.black_point_spin.setToolTip(tr("relief.points_tip"))
        self.white_point_spin = int_spin(1, 255, 255)
        self.white_point_spin.setToolTip(tr("relief.points_tip"))
        self.ignore_bg_check = QCheckBox(tr("relief.ignore_bg"))
        self.ignore_bg_check.setToolTip(tr("relief.ignore_bg_tip"))
        self.bg_margin_spin = double_spin(-10.0, 20.0, 0.0, decimals=1, step=0.5)
        self.bg_margin_spin.setToolTip(tr("relief.bg_margin_tip"))
        self.auto_levels_check.toggled.connect(self._refresh_image_enabled)
        self.ignore_bg_check.toggled.connect(self._refresh_image_enabled)
        self.cut_check = QCheckBox(tr("relief.cut_enable"))
        self.cut_check.setToolTip(tr("relief.cut_enable_tip"))
        self.cut_shape_combo = QComboBox()
        for code, key in CUT_SHAPE_CHOICES:
            self.cut_shape_combo.addItem(tr(key), code)
        self.cut_margin_spin = double_spin(CUT_MARGIN_RANGE[0], CUT_MARGIN_RANGE[1], 2.0, decimals=1, step=0.5)
        self.cut_margin_spin.setToolTip(tr("relief.cut_margin_tip"))
        self.cut_check.toggled.connect(self._refresh_cut_enabled)
        self.measured_edit = QLineEdit()
        self.measured_edit.setPlaceholderText(tr("relief.measured_placeholder"))
        self.measured_edit.setToolTip(tr("relief.measured_tip"))
        self.measured_label = self._note_label()
        self.hatch_combo = QComboBox()
        for code, key in HATCH_CHOICES:
            self.hatch_combo.addItem(tr(key), code)
        self.hatch_combo.setToolTip(tr("relief.hatch_tip"))
        self.depth_label = self._note_label()
        self.summary_label = self._note_label()
        self.generate_button = QPushButton(tr("relief.generate"))
        self.generate_button.setToolTip(tr("relief.generate_tip"))
        self.generate_button.setProperty("role", "primary")
        self.generate_button.clicked.connect(lambda: self.generate_requested.emit())

        content = QWidget()
        content.setProperty("role", "sidebar")            # panneau latéral (thèmes modernes : plus sombre, à plat)
        column = QVBoxLayout(content)
        size_form = QFormLayout()
        size_form.addRow(tr("dim.width"), self.width_spin)
        size_form.addRow(tr("dim.height"), self.height_spin)
        size_form.addRow(self.keep_ratio_check)
        size_form.addRow(tr("ui.mat_lmm"), self.lines_spin)
        column.addWidget(self._group(tr("relief.size_box"), size_form))
        # Position du relief sur le plateau : la même que celle du job (origine et décalage X / Y du placement).
        self.position_box = JobPositionBox()
        column.addWidget(self.position_box)
        image_form = QFormLayout()
        image_form.addRow(self.auto_levels_check)
        image_form.addRow(tr("relief.black_point"), self.black_point_spin)
        image_form.addRow(tr("relief.white_point"), self.white_point_spin)
        image_form.addRow(self.ignore_bg_check)
        image_form.addRow(tr("relief.bg_margin"), self.bg_margin_spin)
        column.addWidget(self._group(tr("relief.image_box"), image_form))
        depth_form = QFormLayout()
        depth_form.addRow(tr("relief.levels"), self.levels_spin)
        depth_form.addRow(tr("relief.passes_per_level"), self.passes_spin)
        depth_form.addRow(tr("relief.pass_depth"), self.pass_depth_spin)
        depth_form.addRow(self.depth_label)
        depth_form.addRow(tr("relief.gamma"), self.gamma_spin)
        depth_form.addRow(tr("relief.smoothing"), self.smoothing_spin)
        depth_form.addRow(self.invert_check)
        depth_form.addRow(tr("relief.measured"), self.measured_edit)
        depth_form.addRow(self.measured_label)
        column.addWidget(self._group(tr("relief.depth_box"), depth_form))
        laser_form = QFormLayout()
        laser_form.addRow(tr("relief.speed"), self.speed_spin)
        laser_form.addRow(tr("relief.power"), self.power_spin)
        laser_form.addRow(tr("relief.hatch"), self.hatch_combo)
        column.addWidget(self._group(tr("relief.laser_box"), laser_form))
        cut_form = QFormLayout()
        cut_form.addRow(self.cut_check)
        cut_form.addRow(tr("relief.cut_shape"), self.cut_shape_combo)
        cut_form.addRow(tr("relief.cut_margin"), self.cut_margin_spin)
        cut_note = self._note_label()
        cut_note.setText(tr("relief.cut_hint"))
        cut_form.addRow(cut_note)
        column.addWidget(self._group(tr("relief.cut_box"), cut_form))
        column.addWidget(self.summary_label)
        column.addWidget(self.generate_button)
        hint = self._note_label()
        hint.setText(tr("relief.hint"))
        column.addWidget(hint)
        column.addStretch(1)
        self._settings_scroll = QScrollArea()
        self._settings_scroll.setWidget(content)
        self._settings_scroll.setWidgetResizable(True)
        self._settings_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._settings_scroll.setFixedWidth(SETTINGS_WIDTH)

    @staticmethod
    def _group(title, form):
        box = QGroupBox(title)
        box.setLayout(form)
        return box

    @staticmethod
    def _note_label():
        label = QLabel()
        label.setWordWrap(True)
        return label

    def bind_settings(self, settings):
        """Lie les champs au modèle `settings` (ReliefSettings) et tient à jour la profondeur estimée."""
        self.model = settings
        for widget, field in ((self.width_spin, "width_mm"), (self.height_spin, "height_mm"),
                              (self.lines_spin, "lines_mm"), (self.levels_spin, "levels"),
                              (self.passes_spin, "passes_per_level"), (self.pass_depth_spin, "pass_depth_mm"),
                              (self.speed_spin, "speed"), (self.power_spin, "power"),
                              (self.gamma_spin, "gamma"), (self.smoothing_spin, "smoothing_mm"),
                              (self.invert_check, "invert")):
            bind(widget, settings, field)
        bind(self.measured_edit, settings, "measured_depths")
        hatch_codes = [code for code, _key in HATCH_CHOICES]
        bind(self.hatch_combo, settings, "hatch", to_widget=hatch_codes.index, from_widget=hatch_codes.__getitem__)
        bind(self.auto_levels_check, settings, "auto_levels")
        bind(self.black_point_spin, settings, "black_point")
        bind(self.white_point_spin, settings, "white_point")
        bind(self.ignore_bg_check, settings, "ignore_background")
        bind(self.bg_margin_spin, settings, "background_margin_mm")
        bind(self.cut_check, settings, "cut")
        bind(self.cut_margin_spin, settings, "cut_margin_mm")
        codes = [code for code, _key in CUT_SHAPE_CHOICES]
        bind(self.cut_shape_combo, settings, "cut_shape", to_widget=codes.index, from_widget=codes.__getitem__)
        settings.changed.connect(lambda _changes: self._refresh_depth())
        self._refresh_depth()
        self._refresh_cut_enabled()
        self._refresh_image_enabled()

    def _refresh_image_enabled(self, *_args):
        """Points noir et blanc : à la main seulement sans contraste automatique ; marge : si le fond est ignoré."""
        manual = not self.auto_levels_check.isChecked()
        self.black_point_spin.setEnabled(manual)
        self.white_point_spin.setEnabled(manual)
        self.bg_margin_spin.setEnabled(self.ignore_bg_check.isChecked())

    def _refresh_cut_enabled(self, *_args):
        """Forme et marge de la découpe ne se règlent que si la découpe est cochée."""
        on = self.cut_check.isChecked()
        self.cut_shape_combo.setEnabled(on)
        self.cut_margin_spin.setEnabled(on)

    def _refresh_depth(self):
        s = self.model
        measured = s.depth_values
        typed = bool(s.measured_depths.strip())
        for spin in (self.levels_spin, self.passes_spin, self.gamma_spin, self.pass_depth_spin):
            spin.setEnabled(not measured)          # la courbe mesurée donne les couches, les passes et la profondeur
        if measured:
            self.measured_label.setText(tr("relief.measured_ok").format(count=len(measured), depth=measured[-1]))
        elif typed:
            self.measured_label.setText(tr("relief.measured_invalid"))
        else:
            self.measured_label.setText(tr("relief.measured_none"))
        if measured or s.pass_depth_mm > 0:
            self.depth_label.setText(tr("relief.depth_info").format(depth=s.max_depth_mm, passes=s.total_passes))
        else:
            self.depth_label.setText(tr("relief.depth_unknown").format(passes=s.total_passes))

    # -- affichage

    @staticmethod
    def _grayscale_qimage(image):
        """QImage d'une image PIL en niveaux de gris (copie : indépendante des octets de PIL)."""
        data = image.convert("L").tobytes()
        return QImage(data, image.width, image.height, image.width, QImage.Format.Format_Grayscale8).copy()

    def show_source(self, image):
        """Image chargée (PIL, niveaux de gris), ou None : les deux aperçus sont vidés."""
        self._has_image = image is not None
        self._settings_scroll.setVisible(self._has_image)
        self.start_hint.refresh()
        self.source_view.clear_image()
        self.relief_view.clear_image()
        if image is not None:
            self.source_view.set_image(self._grayscale_qimage(image))

    def show_relief(self, image, used, passes, seconds=-1.0):
        """Carte du relief (ReliefController.preview_ready), ce qu'il faudra graver et le temps estimé."""
        self.relief_view.set_image(self._grayscale_qimage(image))
        text = tr("relief.summary").format(used=used, levels=self.model.levels, passes=passes)
        if seconds >= 0:
            minutes = int(round(seconds / 60.0))
            text += " " + tr("relief.estimate").format(duration=f"{minutes // 60} h {minutes % 60:02d} min"
                                                        if minutes >= 60 else f"{max(minutes, 1)} min")
        self.summary_label.setText(text)

    # -- glisser-déposer

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            if path.lower().endswith(IMAGE_EXTENSIONS):
                event.acceptProposedAction()
                self.image_dropped.emit(path)
                return
