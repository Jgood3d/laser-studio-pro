""""Colour / glass separation" tab: settings and previews, with the bricks of the tools (Section, with_slider,
ChoiceButtons, Alert, PreviewPane). The logic is in controllers.separation.SeparationController and the settings
in models.separation.SeparationSettings; the tab emits signals when the user acts and shows what the controller
sends it.
"""

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QImage
from PyQt6.QtWidgets import (
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from laser_studio.i18n import tr
from laser_studio.i18n.errors import format_numbers
from laser_studio.models.separation import FRAMING_CROP, FRAMING_STRETCH, SUPPORT_CUSTOM, SUPPORT_FILM, SUPPORT_TRACING
from laser_studio.ui.binding import bind
from laser_studio.ui.widgets.form_controls import Alert, ChoiceButtons, Section, with_slider
from laser_studio.ui.widgets.preview_pane import MUTED, ImagePreview, PreviewPane
from laser_studio.ui.widgets.scroll_fit import fit_scroll_width
from laser_studio.ui.widgets.spin_boxes import double_spin, int_spin

IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".bmp", ".webp", ".tif", ".tiff")
# Aperçus, dans l'ordre des boutons (index de controllers.separation.PREVIEWS).
PREVIEW_KEYS = (
    "sep.tab_original",
    "sep.tab_engraving",
    "sep.tab_print",
    "sep.tab_simulation",
)
PREVIEW_SIMULATION = 3
# Rubriques repliables : clé gardée dans les réglages (collapsed), titre.
SECTIONS = (
    ("plate", "sep.plate_title"),
    ("crop", "sep.crop_title"),
    ("black", "sep.black_layer_title"),
    ("color", "sep.color_layer_title"),
    ("backlight", "sep.backlight_title"),
)
COLUMN_SCREEN_RATIO = 0.35       # colonne de réglages : au plus cette part de l'écran (478 px à 1366 px)


def _muted(key):
    label = QLabel(tr(key))
    label.setWordWrap(True)
    label.setStyleSheet(MUTED)
    return label


class SeparationTab(QWidget):
    """Settings on the left (image, plate, cropping, black layer, colour layer, simulation, in foldable sections),
    previews on the right (PreviewPane, one button per preview), footer "Reset · state · Export". Accepts the
    drag and drop of an image.

    It computes nothing: its fields are bound to the settings (bind_settings) and its buttons emit signals, to
    which the controller is subscribed (builder.py).
    """

    # Page de l'aide en ligne (F1 sur l'onglet).
    HELP_PAGE = "aide/outil-separation/"

    load_requested = pyqtSignal()
    # Chemin d'une image déposée sur l'onglet.
    image_dropped = pyqtSignal(str)
    gain_test_requested = pyqtSignal()
    export_requested = pyqtSignal()
    reset_requested = pyqtSignal()
    # « Ramener au format A4 » de l'alerte du PDF.
    fit_a4_requested = pyqtSignal()
    # Aperçu affiché (index de PREVIEW_KEYS).
    preview_tab_changed = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.settings = None
        self._previews = {}          # dernière image (QImage) de chaque aperçu
        self._has_image = False
        self._busy = False
        self._engrave_dpi = 0
        self.setAcceptDrops(True)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(4, 4, 4, 4)

        body = QHBoxLayout()
        outer.addLayout(body, 1)
        panel = QWidget()
        column = QVBoxLayout(panel)
        column.setContentsMargins(0, 0, 4, 0)
        column.addLayout(self._image_row())
        self.sections = {}
        for key, title in SECTIONS:
            section = Section(tr(title))
            self.sections[key] = section
            column.addWidget(section)
        self._plate_section(self.sections["plate"].form)
        self._crop_section(self.sections["crop"].form)
        self._black_section(self.sections["black"].form)
        self._color_section(self.sections["color"].form)
        self._backlight_section(self.sections["backlight"].form)
        column.addWidget(_muted("sep.tip"))
        column.addStretch(1)

        self.scroll = QScrollArea()
        self.scroll.setWidget(panel)
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        fit_scroll_width(self.scroll, COLUMN_SCREEN_RATIO)
        body.addWidget(self.scroll)
        body.addWidget(self._preview_pane(), 1)
        outer.addLayout(self._footer())

    # -- construction

    def _image_row(self):
        """"Image" row: name and size of the file, "Choose…"."""
        row = QHBoxLayout()
        names = QVBoxLayout()
        names.setSpacing(0)
        self.file_label = QLabel(tr("sep.no_image_loaded"))
        self.file_label.setWordWrap(True)
        font = QFont(self.file_label.font())
        font.setBold(True)
        self.file_label.setFont(font)
        self.size_info = QLabel()
        self.size_info.setStyleSheet(MUTED)
        names.addWidget(self.file_label)
        names.addWidget(self.size_info)
        row.addLayout(names, 1)
        self.load_button = QPushButton(tr("sep.choose_image"))
        self.load_button.setToolTip(tr("sep.choose_image_tip"))
        self.load_button.clicked.connect(self.load_requested)
        row.addWidget(self.load_button, 0, Qt.AlignmentFlag.AlignTop)
        return row

    def _plate_section(self, form):
        """Glass plate: proportions, size, framing, and the warning about a PDF outside A4."""
        self.keep_ratio_check = QCheckBox(tr("sep.keep_ratio"))
        self.plate_width_spin = double_spin(5, 2000, 150, decimals=2)
        self.plate_height_spin = double_spin(5, 2000, 100, decimals=2)
        self.framing_choice = ChoiceButtons()
        self.framing_choice.addItem(tr("sep.crop_fit"), FRAMING_CROP, tr("sep.crop_fit_tip"))
        self.framing_choice.addItem(tr("sep.stretch"), FRAMING_STRETCH, tr("sep.stretch_tip"))
        form.addRow(self.keep_ratio_check)
        form.addRow(tr("sep.width"), self.plate_width_spin)
        form.addRow(tr("sep.height"), self.plate_height_spin)
        form.addRow(tr("sep.framing"), self.framing_choice)
        self.a4_alert = Alert(form)
        form.addRow(_muted("sep.sync_note"))

    def _crop_section(self, form):
        """Cropping, when the plate has free proportions and the "Crop" framing."""
        form.addRow(_muted("sep.crop_hint"))
        self.crop_zoom_spin = int_spin(100, 400, 100)
        self.crop_x_spin = int_spin(0, 100, 50)
        self.crop_y_spin = int_spin(0, 100, 50)
        self.crop_rows = []
        for key, spin in (("sep.crop_zoom", self.crop_zoom_spin), ("sep.crop_x", self.crop_x_spin),
                          ("sep.crop_y", self.crop_y_spin)):
            row = with_slider(spin, 1)
            self.crop_rows.append(row)
            form.addRow(tr(key), row)
        self.crop_reset_button = QPushButton(tr("sep.crop_reset"))
        self.crop_reset_button.clicked.connect(self.reset_crop)
        self.crop_rows.append(self.crop_reset_button)
        form.addRow(self.crop_reset_button)

    def _black_section(self, form):
        """Black layer: dot thickening and its test grid; image settings in "Prepare"."""
        self.gain_spin = int_spin(0, 20, 0)
        self.gain_spin.setToolTip(tr("sep.gain_tip"))
        form.addRow(tr("sep.gain"), with_slider(self.gain_spin, 1))
        gain_test_button = QPushButton(tr("sep.gain_test_btn"))
        gain_test_button.setToolTip(tr("sep.gain_test_tip"))
        gain_test_button.clicked.connect(self.gain_test_requested)
        form.addRow(gain_test_button)
        form.addRow(_muted("sep.black_info"))
        self.engrave_dpi_label = QLabel()
        self.engrave_dpi_label.setWordWrap(True)
        self.engrave_dpi_label.setStyleSheet(MUTED)
        form.addRow(self.engrave_dpi_label)

    def _color_section(self, form):
        """Colour layer: support (presets), saturation, lightness, printing resolution, mirror."""
        self.support_choice = ChoiceButtons(columns=3)
        for key, data in (("sep.transparent_film", SUPPORT_FILM), ("sep.tracing_paper", SUPPORT_TRACING),
                          ("sep.custom", SUPPORT_CUSTOM)):
            self.support_choice.addItem(tr(key), data)
        form.addRow(QLabel(tr("sep.support_medium")))
        form.addRow(self.support_choice)
        self.saturation_spin = int_spin(50, 300, 140)
        self.lightness_spin = int_spin(40, 100, 100)
        form.addRow(tr("sep.saturation"), with_slider(self.saturation_spin, 1))
        form.addRow(tr("sep.lightness"), with_slider(self.lightness_spin, 1))
        self.print_dpi_spin = int_spin(72, 1200, 300)
        form.addRow(tr("sep.print_dpi"), self.print_dpi_spin)
        self.mirror_print_check = QCheckBox(tr("sep.mirror_print"))
        self.mirror_print_check.setToolTip(tr("sep.mirror_print_tip"))
        form.addRow(self.mirror_print_check)

    def _backlight_section(self, form):
        """Simulation of the backlight: diffusion and intensity (preview only)."""
        self.diffusion_spin = double_spin(0, 1, 0.15, decimals=2, step=0.01)
        self.intensity_spin = int_spin(50, 300, 100)
        form.addRow(tr("sep.light_diffusion"), with_slider(self.diffusion_spin, 100))
        form.addRow(tr("sep.backlight_intensity"), with_slider(self.intensity_spin, 1))

    def _preview_pane(self):
        """Previews: original, engraving, printing, simulation, chosen by buttons at the head of the area."""
        self.preview = ImagePreview(tr("sep.preview_empty"))
        self.pane = PreviewPane(self.preview, fit_tip=tr("sep.zoom_fit"), shortcuts=self)
        self.preview_choice = ChoiceButtons()
        for index, key in enumerate(PREVIEW_KEYS):
            self.preview_choice.addItem(tr(key), index)
        self.preview_choice.setCurrentIndex(PREVIEW_SIMULATION)
        self.preview_choice.currentIndexChanged.connect(self._preview_chosen)
        self.pane.add_tool(self.preview_choice)
        return self.pane

    def _footer(self):
        """Footer: "Reset" on the left, the state in the middle, "Export" on the right, always visible."""
        row = QHBoxLayout()
        self.reset_button = QPushButton(tr("generators.reset"))
        self.reset_button.setToolTip(tr("sep.reset_tip"))
        self.reset_button.clicked.connect(self.reset_requested)
        self.status_label = QLabel()
        self.status_label.setStyleSheet(MUTED)
        self.export_button = QPushButton(tr("sep.export_btn"))
        self.export_button.setToolTip(tr("sep.export_tip"))
        self.export_button.setProperty("role", "primary")
        self.export_button.clicked.connect(self.export_requested)
        row.addWidget(self.reset_button)
        row.addWidget(self.status_label, 1)
        row.addWidget(self.export_button)
        self._refresh_state()
        return row

    # -- modèle et contrôleur

    def bind_settings(self, settings):
        """Bind the fields of the tab to the `settings` settings (SeparationSettings).

        Args:
            settings: SeparationSettings model to bind the fields to.
        """
        self.settings = settings
        for widget, field in (
            (self.keep_ratio_check, "keep_ratio"),
            (self.plate_width_spin, "plate_w"),
            (self.plate_height_spin, "plate_h"),
            (self.framing_choice, "framing"),
            (self.crop_zoom_spin, "crop_zoom"),
            (self.crop_x_spin, "crop_x"),
            (self.crop_y_spin, "crop_y"),
            (self.gain_spin, "gain"),
            (self.support_choice, "support"),
            (self.saturation_spin, "saturation"),
            (self.lightness_spin, "lightness"),
            (self.print_dpi_spin, "print_dpi"),
            (self.mirror_print_check, "mirror_print"),
            (self.intensity_spin, "intensity"),
        ):
            bind(widget, settings, field)
        bind(self.diffusion_spin, settings, "diffusion", to_widget=lambda v: v / 100.0,
             from_widget=lambda v: round(v * 100))
        collapsed = settings.collapsed_sections()
        for key, section in self.sections.items():
            section.set_expanded(key not in collapsed)
            section.toggled.connect(self._save_sections)
        settings.changed.connect(self._settings_changed)
        self._settings_changed(settings.to_dict())

    def _save_sections(self, *_args):
        self.settings.update(collapsed=",".join(key for key, s in self.sections.items() if not s.is_expanded()))

    def _settings_changed(self, changes):
        settings = self.settings
        if "collapsed" in changes:
            collapsed = settings.collapsed_sections()
            for key, section in self.sections.items():
                section.set_expanded(key not in collapsed)
        self.framing_choice.setEnabled(not settings.keep_ratio)
        for widget in self.crop_rows:
            widget.setEnabled(settings.crop_active())
        if settings.fits_a4():
            self.a4_alert.show_alert([])
        else:
            self.a4_alert.show_alert(
                [format_numbers(tr("sep.a4_alert"), w=settings.plate_w, h=settings.plate_h)],
                (tr("sep.a4_fix"), self.fit_a4_requested.emit))
        self._refresh_size()

    def current_preview(self):
        """Displayed preview (index of PREVIEW_KEYS).

        Returns:
            The index in PREVIEW_KEYS of the chosen preview.
        """
        return self.preview_choice.currentIndex()

    def set_source(self, ratio, file_name, size=None):
        """Image loaded, rotated (proportions, file name, size in px) or removed (None):
        SeparationController.source_changed.

        Args:
            ratio: proportions of the image, None if it was removed.
            file_name: file name, "" to keep the label.
            size: (width, height) in pixels, or None.
        """
        self._has_image = ratio is not None
        if ratio is None:
            self.file_label.setText(tr("sep.no_image_loaded"))
            self.size_info.setText("")
            self.clear_previews()
        else:
            if file_name:
                self.file_label.setText(file_name)
            if size:
                self.size_info.setText(tr("sep.image_size").format(w=size[0], h=size[1]))
        self._refresh_state()

    def show_preview(self, index, image):
        """Keep the PIL image `image` of the preview `index`, and show it if it is the chosen preview.

        Args:
            index: index of the preview in PREVIEW_KEYS.
            image: PIL image of the preview.
        """
        w, h = image.size
        # QImage lit `data` sans le copier : il doit vivre jusqu'au copy().
        if image.mode == "L":
            data = image.tobytes()
            qimg = QImage(data, w, h, w, QImage.Format.Format_Grayscale8).copy()
        else:
            data = image.convert("RGB").tobytes()
            qimg = QImage(data, w, h, 3 * w, QImage.Format.Format_RGB888).copy()
        self._previews[index] = qimg
        if index == self.current_preview():
            self.preview.set_image(qimg)

    def clear_previews(self):
        """Forget all the previews."""
        self._previews = {}
        self.preview.set_image(None)

    def _preview_chosen(self, index):
        # L'image déjà calculée s'affiche tout de suite ; le contrôleur la refait si elle n'est plus à jour.
        self.preview.set_image(self._previews.get(index))
        self.preview_tab_changed.emit(index)

    def set_engrave_dpi(self, dpi):
        """Engraving resolution, that of the canvas image (according to the focal of the machine profile).

        Args:
            dpi: engraving resolution of the canvas image.
        """
        self._engrave_dpi = dpi
        self.engrave_dpi_label.setText(tr("sep.engrave_dpi").format(dpi=dpi))
        self._refresh_size()

    def set_busy(self, busy):
        """A computation is running (SeparationController.busy_changed): "Computing…" in the footer.

        Args:
            busy: True while a computation runs.
        """
        self._busy = busy
        self._refresh_state()

    def reset_crop(self):
        """Put the cropping back to its default."""
        if self.settings is not None:
            self.settings.update(crop_zoom=100, crop_x=50, crop_y=50)

    def _refresh_state(self):
        if not self._has_image:
            text = tr("sep.status_empty")
        else:
            text = tr("sep.status_busy") if self._busy else tr("sep.status_ready")
        self.status_label.setText(text)
        self.export_button.setEnabled(self._has_image)

    def _refresh_size(self):
        """Line under the preview: size of the plate, of the engraving file and of the printing file."""
        s = self.settings
        if s is None:
            return
        engrave = (round(s.plate_w / 25.4 * self._engrave_dpi), round(s.plate_h / 25.4 * self._engrave_dpi))
        printed = (round(s.plate_w / 25.4 * s.print_dpi), round(s.plate_h / 25.4 * s.print_dpi))
        self.pane.size_label.setText(format_numbers(
            tr("sep.size_line"), w=float(s.plate_w), h=float(s.plate_h), ew=engrave[0], eh=engrave[1],
            dpi=self._engrave_dpi, pw=printed[0], ph=printed[1]))

    # -- glisser-déposer

    def dragEnterEvent(self, event):
        """Accept dragged files.

        Args:
            event: Qt drag event.
        """
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        """Load the first dropped image.

        Args:
            event: Qt drop event.
        """
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            if path.lower().endswith(IMAGE_EXTENSIONS):
                event.acceptProposedAction()
                self.image_dropped.emit(path)
                return
