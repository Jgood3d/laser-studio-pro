""""Christmas bauble" page: models as a banner, settings in titled frames (only the useful ones are shown), list of
the names of a series with the state of each, Plan / 3D preview computed off the interface thread.
"""
from PyQt6.QtCore import QPointF, QRectF, QSize, Qt
from PyQt6.QtGui import QColor, QIcon, QImage, QPainter, QPainterPath, QPalette, QPen, QPixmap
from PyQt6.QtWidgets import (
    QAbstractItemView, QCheckBox, QComboBox, QDialog, QFrame, QHBoxLayout, QHeaderView,
    QLabel, QListWidget, QListWidgetItem, QPlainTextEdit, QPushButton, QScrollArea, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget,
)

from laser_studio.plugin_api import format_numbers, generator_error_text, get_logger, plate_3d, tr
from laser_studio.plugin_ui import (
    TEXT_FONT, BackgroundPreview, ChoiceButtons, FontRow, LayerPicker, PageState, PlanAnd3DTabs, Plate3DPanel,
    PreviewPane, Section, ZoomablePreview, double_spin, fit_scroll_width, import_names, int_spin, theme_color,
    warning_color, with_slider,
)

from . import batch as ornament_batch
from . import geometry as og
from . import presets as ornament_presets
from .build import warning_text
from .region import SETTINGS_VERSION, cached_parts, migrate_settings

log = get_logger()

# Couleurs de l'aperçu, sur le fond du canevas : la découpe en rouge (comme le laser la suit), la gravure en bleu,
# les ponts ajoutés en vert ; ce qui tombera à la découpe prend l'ambre des avertissements du thème.
CUT_COLOR = QColor("#ff4b4b")
ENGRAVE_COLOR = QColor("#5aa9ff")
BRIDGE_COLOR = QColor("#3fbf7f")
WOOD = QColor(201, 164, 107, 70)
THUMB = 56                  # côté d'une vignette de modèle (px)
# Réglages remis par « Réinitialiser » : ceux d'une boule neuve (tests/test_ornament_dialog.py le vérifie)
DEFAULTS = {
    "diameter": 80.0, "ring_width": 4.0, "hole_diameter": 3.0, "hanger": "Anneau", "crown": "Aucune",
    "motif": "Flocons", "flake_layout": "Suspendus", "flake_style": "Classique", "flake_count": 3,
    "flake_size": 16.0, "motif_drop": 0.0, "stem_width": 0.0, "fill": "Aucun", "fill_zone": "Haut et bas",
    "fill_pitch": 6.0, "name_offset": None, "name_size": 0.0, "name_mode": "Découpé", "support": "Barre",
    "band_height": 0.0, "band_frame": False, "bridge": True,
}
# Vignettes déjà dessinées : (modèle, prénom, police, gras, italique, diamètre, anneau, fond) -> QImage.
_THUMBS = {}
_THUMBS_MAX = 200


def _path(contours, w, h):
    """QPainterPath of the contours, in mm, Y flipped (downwards) in a box of `w` × `h`."""
    path = QPainterPath()
    path.setFillRule(Qt.FillRule.OddEvenFill)
    for contour in contours:
        path.moveTo(contour[0][0], h - contour[0][1])
        for x, y in contour[1:]:
            path.lineTo(x, h - y)
        path.closeSubpath()
    return path


def shapes_of(parts):
    """What the preview draws of a bauble (`OrnamentParts`), computed in the preview thread: width, height and paths
    of the cut, of the engraving, of the bridges and of the pieces which will fall.

    Args:
        parts: `OrnamentParts`.

    Returns:
        A dictionary with w, h in mm and the `QPainterPath` cut, engrave, bridges and islands.
    """
    w, h = parts.geometry.width, parts.geometry.height
    return {"w": w, "h": h, "cut": _path(parts.cut, w, h),
            "engrave": _path(list(parts.name) + list(parts.frame), w, h),
            "bridges": _path(parts.bridge_contours, w, h), "islands": _path(parts.island_contours, w, h)}


def paint_shapes(p, shapes, rect, background, zoom=1.0, pan=None, pad=14, line=1.6):
    """Draw a bauble (`shapes_of`) framed in `rect`, at the given zoom and offset: preview and thumbnails.

    Args:
        p: active painter.
        shapes: dictionary from `shapes_of`.
        rect: `QRectF` to fill, in px.
        background: `QColor` of the background.
        zoom: zoom factor, 1 frames the bauble.
        pan: `QPointF` shift in px, or None.
        pad: free border in px.
        line: width of the cut line in px.
    """
    w, h = max(shapes["w"], 1e-6), max(shapes["h"], 1e-6)
    scale = min((rect.width() - 2 * pad) / w, (rect.height() - 2 * pad) / h) * zoom
    if scale <= 0:
        return
    p.save()
    p.translate(rect.center() + (pan if pan is not None else QPointF()))
    p.scale(scale, scale)
    p.translate(-w / 2, -h / 2)
    pen = QPen(CUT_COLOR, line)
    pen.setCosmetic(True)                   # trait de la même épaisseur à tous les zooms
    p.setPen(pen)
    p.setBrush(WOOD)
    p.drawPath(shapes["cut"])
    p.setPen(Qt.PenStyle.NoPen)
    for key, color in (("engrave", ENGRAVE_COLOR), ("bridges", BRIDGE_COLOR),
                       ("islands", QColor(warning_color(background.name())))):
        if not shapes[key].isEmpty():
            p.setBrush(color)
            p.drawPath(shapes[key])
    p.restore()


def render_thumbnail(parts, size, background):
    """`size` × `size` thumbnail of a model (QImage: can be drawn outside the interface thread).

    Args:
        parts: `OrnamentParts`.
        size: side of the image in px.
        background: `QColor` of the background.

    Returns:
        The `QImage`.
    """
    image = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(background)
    p = QPainter(image)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    paint_shapes(p, shapes_of(parts), QRectF(0, 0, size, size), background, pad=4, line=1.0)
    p.end()
    return image


def _plural(n, key):
    """Key `key_1` for a single one, `key` otherwise."""
    return tr(f"{key}_1") if n == 1 else tr(key).format(n=n)


def summary(parts):
    """Added bridges or pieces which will fall, in a few words (line under the preview, footer of the page); "".

    Args:
        parts: `OrnamentParts`.

    Returns:
        The line, or "" without bridge or piece that would fall.
    """
    if parts.islands:
        return _plural(parts.islands, "ornament.line.islands")
    if parts.bridges:
        return _plural(parts.bridges, "ornament.line.bridges")
    return ""


def state_text(parts, error=None):
    """State of a name in the list of the series: (text, true if there is a problem).

    Args:
        parts: `OrnamentParts`, ignored with an error.
        error: `OrnamentError`, or None.

    Returns:
        The pair (text, True if there is a problem).
    """
    if error is not None:
        return tr("ornament.state.error").format(error=error_text(error)), True
    for code, values in parts.warnings:
        if code == "islands":
            return "⚠ " + _plural(values["n"], "ornament.line.islands"), True
        if code in ("small_cut", "small_engraved"):
            return format_numbers(tr("ornament.state.small"), size=float(values["size"])), True
        if code == "missing":
            return tr("ornament.state.missing").format(chars=values["chars"]), True
    if parts.bridges:
        return "✓ " + _plural(parts.bridges, "ornament.line.bridges"), False
    return "✓", False


class OrnamentPreview(ZoomablePreview):
    """Contours exactly as the laser will follow them (after welding), Y up: the cut in red, the engraved name and
    the rule in blue, the added bridges in green, what will fall in amber. Zoomable (wheel, drag, double click).
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(300, 300)
        self.shapes = None
        self.message = ""

    def set_shapes(self, shapes, message=""):
        """Show the computed shapes, or a message.

        Args:
            shapes: dictionary from `shapes_of`, or None.
            message: text shown instead of the bauble.
        """
        self.shapes = shapes
        self.message = message
        self.update()

    def paintEvent(self, _event):
        """Draw the bauble.

        Args:
            _event: paint event, unused.
        """
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        background = theme_color("canvas", "#1a1d24")
        p.fillRect(self.rect(), background)
        p.setPen(self.palette().color(QPalette.ColorRole.Mid))      # bord : le fond clair se confond avec la fenêtre
        p.drawRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5))
        if self.shapes is not None and not self.message:
            paint_shapes(p, self.shapes, QRectF(self.rect()), background, self.zoom, self.pan)
        if self.message:
            p.setPen(self.palette().color(QPalette.ColorRole.WindowText))
            p.drawText(QRectF(self.rect()).adjusted(24, 24, -24, -24),
                       Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, self.message)
        p.end()


class OrnamentGeneratorDialog(QDialog):
    """Page of the Christmas bauble generator."""

    def __init__(self, parent=None, layers=None, saved_settings=None, sheet=(300.0, 200.0)):
        super().__init__(parent)
        self.setWindowTitle(tr("ornament.title"))
        self.layers = layers or []
        saved = {**DEFAULTS, **migrate_settings(saved_settings, TEXT_FONT)}
        # Pas de boutons à elle : « Importer », « Réinitialiser » et l'erreur sont dans le pied de la fenêtre des
        # générateurs, qui lit page_state.
        self.page_state = PageState(self, reset_tip=tr("ornament.reset_tip"))
        self._forms = []
        # Rubriques repliables ; l'état choisi est gardé dans les réglages (clé « sections »), comme la guirlande.
        self._opened = saved.get("sections") if isinstance(saved.get("sections"), dict) else {}
        self._sections = {}
        column = QVBoxLayout()

        # -- Modèles : un bandeau de vignettes au prénom saisi ; un clic recopie les réglages du modèle --------------
        _group, form = self._group(column, "ornament.group_models")
        self.list_presets = QListWidget()
        self.list_presets.setViewMode(QListWidget.ViewMode.IconMode)
        self.list_presets.setFlow(QListWidget.Flow.LeftToRight)
        self.list_presets.setWrapping(False)
        self.list_presets.setMovement(QListWidget.Movement.Static)
        self.list_presets.setWordWrap(False)
        self.list_presets.setTextElideMode(Qt.TextElideMode.ElideRight)     # nom entier dans l'infobulle
        self.list_presets.setIconSize(QSize(THUMB, THUMB))
        self.list_presets.setGridSize(QSize(THUMB + 34, THUMB + 22))
        self.list_presets.setFixedHeight(THUMB + 44)
        self.list_presets.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list_presets.setToolTip(tr("ornament.models_tip"))
        blank = QPixmap(THUMB, THUMB)
        blank.fill(theme_color("canvas", "#1a1d24"))
        for preset in ornament_presets.PRESETS:
            item = QListWidgetItem(QIcon(blank), tr(f"ornament.preset.{preset.key}"))
            item.setData(Qt.ItemDataRole.UserRole, preset.key)
            item.setToolTip(item.text())
            item.setTextAlignment(Qt.AlignmentFlag.AlignHCenter)
            self.list_presets.addItem(item)
        self.list_presets.itemClicked.connect(lambda item: self.apply_preset(item.data(Qt.ItemDataRole.UserRole)))
        self.list_presets.itemActivated.connect(lambda item: self.apply_preset(item.data(Qt.ItemDataRole.UserRole)))
        form.addRow(self.list_presets)

        # -- Prénom ----------------------------------------------------------------------------------------------------
        _group, form = self._group(column, "ornament.group_name")
        # Un prénom par ligne = une boule par ligne (comme pour les porte-clés).
        self.edit_name = QPlainTextEdit(str(saved.get("name", "Emma")))
        self.edit_name.setFixedHeight(56)
        self.edit_name.setPlaceholderText(tr("ornament.name_placeholder"))
        self.edit_name.setToolTip(tr("ornament.names_tip"))
        # « CSV… » à côté du champ, comme dans la maquette : une ligne de moins.
        self.btn_csv = QPushButton(tr("csv.button"))
        self.btn_csv.setToolTip(tr("csv.button_tip"))
        self.btn_csv.clicked.connect(self._import_csv)
        name_row = QWidget()
        name_layout = QHBoxLayout(name_row)
        name_layout.setContentsMargins(0, 0, 0, 0)
        name_layout.addWidget(self.edit_name, 1)
        name_layout.addWidget(self.btn_csv, 0, Qt.AlignmentFlag.AlignTop)
        form.addRow(tr("ornament.name"), name_row)
        # Série : l'état de chaque prénom (calculé en fond) ; un clic montre sa boule dans l'aperçu.
        self.table_names = QTableWidget(0, 2)
        self.table_names.setHorizontalHeaderLabels([tr("ornament.list.name"), tr("ornament.list.state")])
        self.table_names.verticalHeader().setVisible(False)
        self.table_names.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table_names.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table_names.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table_names.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table_names.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table_names.setMinimumHeight(120)
        self.table_names.setMaximumHeight(170)
        self.table_names.itemSelectionChanged.connect(self._on_name_selected)
        form.addRow(self.table_names)

        self.font_row = FontRow(saved)
        form.addRow(tr("ornament.font"), self.font_row)

        self.combo_name_mode = self._choices(og.NAME_MODES, "ornament.name_mode", saved.get("name_mode"))
        self.combo_name_mode.setToolTip(tr("ornament.name_mode_tip"))
        form.addRow(tr("ornament.name_mode"), self.combo_name_mode)
        self.combo_support = self._choices(og.SUPPORTS, "ornament.support", saved.get("support"))
        self.combo_support.setToolTip(tr("ornament.support_tip"))
        form.addRow(tr("ornament.support"), self.combo_support)
        self.chk_bridge = QCheckBox(tr("ornament.bridge"))
        self.chk_bridge.setChecked(bool(saved.get("bridge", True)))
        self.chk_bridge.setToolTip(tr("ornament.bridge_tip"))
        form.addRow("", self.chk_bridge)
        # Ce qui tomberait, les lettres trop petites, les caractères absents : dit ici, sans bloquer l'import.
        self.lbl_name_warning = QLabel()
        self.lbl_name_warning.setWordWrap(True)
        self.lbl_name_warning.setProperty("warning", True)       # ambre du thème, lisible clair comme sombre
        form.addRow(self.lbl_name_warning)

        self.chk_auto_size = QCheckBox(tr("ornament.auto"))
        self.chk_auto_size.setChecked(not saved.get("name_size"))
        self.spin_size = self._spin(2, 300, saved.get("name_size") or 20.0, " mm")
        self.spin_size.setToolTip(tr("ornament.name_size_tip"))
        form.addRow(tr("ornament.name_size"), self._row(self.chk_auto_size, self.spin_size))
        self.chk_auto_offset = QCheckBox(tr("ornament.auto"))
        self.chk_auto_offset.setChecked(saved.get("name_offset") is None)
        self.spin_offset = self._spin(-200, 200, saved.get("name_offset") or 0.0, " mm")
        self.spin_offset.setToolTip(tr("ornament.name_offset_tip"))
        form.addRow(tr("ornament.name_offset"), self._row(self.chk_auto_offset, self.spin_offset))
        self.spin_band = self._spin(0, 240, saved.get("band_height", 0.0), " mm")
        self.spin_band.setSpecialValueText(tr("ornament.auto"))   # 0 = automatique
        form.addRow(tr("ornament.band_height"), self.spin_band)
        self.chk_frame = QCheckBox(tr("ornament.band_frame"))
        self.chk_frame.setChecked(bool(saved.get("band_frame", False)))
        form.addRow("", self.chk_frame)

        # -- Boule -----------------------------------------------------------------------------------------------------
        _group, form = self._group(column, "ornament.group_ball")
        self.spin_d = self._spin(30, 400, saved.get("diameter", 80.0), " mm")
        form.addRow(tr("ornament.diameter"), with_slider(self.spin_d, scale=1))
        self.spin_ring = self._spin(1.5, 100, saved.get("ring_width", 4.0), " mm")
        form.addRow(tr("ornament.ring_width"), self.spin_ring)
        self.combo_hanger = self._choices(og.HANGERS, "ornament.hanger", saved.get("hanger"))
        form.addRow(tr("ornament.hanger"), self.combo_hanger)
        self.spin_hole = self._spin(1.5, 10, saved.get("hole_diameter", 3.0), " mm")
        form.addRow(tr("ornament.hole"), self.spin_hole)
        self.combo_crown = self._choices(og.CROWNS, "ornament.crown", saved.get("crown"))
        form.addRow(tr("ornament.crown"), self.combo_crown)

        # -- Motif -----------------------------------------------------------------------------------------------------
        _group, form = self._group(column, "ornament.group_motif")
        self.combo_motif = QComboBox()
        for key in og.MOTIFS:
            self.combo_motif.addItem(tr(f"ornament.motif.{key}"), key)
        self._select(self.combo_motif, saved.get("motif"))
        form.addRow(tr("ornament.motif"), self.combo_motif)
        self.combo_layout = self._choices(og.FLAKE_LAYOUTS, "ornament.layout", saved.get("flake_layout"))
        form.addRow(tr("ornament.layout"), self.combo_layout)
        self.combo_style = QComboBox()
        self._fill_styles(saved.get("flake_style"))
        form.addRow(tr("ornament.style"), self.combo_style)
        # Deux champs par ligne (nombre et taille, écart et suspente) : la colonne reste courte.
        self.spin_count = int_spin(1, 7, int(saved.get("flake_count", 3)))
        self.spin_flake = self._spin(8, 240, saved.get("flake_size", 16.0), " mm")
        self.spin_flake.setToolTip(tr("ornament.flake_size"))
        form.addRow(tr("ornament.count"),
                    self._row(self.spin_count, QLabel(tr("ornament.flake_size_short")), self.spin_flake))
        self.spin_drop = self._spin(-10, 60, saved.get("motif_drop", 0.0), " mm")
        self.spin_drop.setToolTip(tr("ornament.drop_tip"))
        # Largeur de la suspente (le fil qui relie le motif à l'anneau) ; 0 = automatique.
        self.spin_stem = self._spin(0, 8, saved.get("stem_width", 0.0), " mm")
        self.spin_stem.setSpecialValueText(tr("ornament.stem_auto"))
        self.spin_stem.setToolTip(tr("ornament.stem_tip"))
        form.addRow(tr("ornament.drop"), self._row(self.spin_drop, QLabel(tr("ornament.stem_short")), self.spin_stem))

        # -- Remplissage -----------------------------------------------------------------------------------------------
        _group, form = self._group(column, "ornament.group_fill")
        self.combo_fill = QComboBox()
        for key in og.FILLS:
            self.combo_fill.addItem(tr(f"ornament.fill.{key}"), key)
        self._select(self.combo_fill, saved.get("fill"))
        form.addRow(tr("ornament.fill"), self.combo_fill)
        self.combo_fill_zone = self._choices(og.FILL_ZONES, "ornament.fill_zone", saved.get("fill_zone"))
        form.addRow(tr("ornament.fill_zone"), self.combo_fill_zone)
        self.spin_fill_pitch = self._spin(4.5, 120, saved.get("fill_pitch", 6.0), " mm")
        form.addRow(tr("ornament.fill_pitch"), self.spin_fill_pitch)

        # -- Calques et feuille ----------------------------------------------------------------------------------------
        _group, form = self._group(column, "ornament.group_layers")
        self.combo_layer = LayerPicker(self.layers, "cut")
        form.addRow(tr("ornament.layer"), self.combo_layer)
        self.combo_engrave_layer = LayerPicker(self.layers, "engrave")
        form.addRow(tr("ornament.engrave_layer"), self.combo_engrave_layer)
        # Dimensions du matériau : elles bornent la planche d'une série, et sont reprises par l'imbrication.
        self.spin_sheet_w = self._spin(10, 5000, float(sheet[0]), "", decimals=0)
        self.spin_sheet_h = self._spin(10, 5000, float(sheet[1]), "", decimals=0)
        sheet_row = self._row(self.spin_sheet_w, QLabel("×"), self.spin_sheet_h)
        sheet_row.setToolTip(tr("ornament.sheet_tip"))
        form.addRow(tr("ornament.sheet"), sheet_row)

        column.addStretch(1)
        host = QWidget()
        host.setLayout(column)
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setWidget(host)
        # Largeur mesurée rubriques dépliées : en déplier une plus tard ne la coupe pas à droite.
        for section in self._sections.values():
            section.body.setVisible(True)
        fit_scroll_width(self._scroll)
        for section in self._sections.values():
            section.body.setVisible(section.is_expanded())

        # -- Aperçu : le plan (ce que le laser suit, zoomable) et la plaque en 3D ------------------------------------
        self.preview = OrnamentPreview()
        self.pane = PreviewPane(self.preview, [(CUT_COLOR.name(), tr("ornament.legend.cut")),
                                               (ENGRAVE_COLOR.name(), tr("ornament.legend.engrave")),
                                               (BRIDGE_COLOR.name(), tr("ornament.legend.bridge"))],
                                tr("ornament.zoom_fit"), self)
        self.panel_3d = Plate3DPanel(saved)
        self.tabs_preview = PlanAnd3DTabs(self.pane, self.panel_3d, self._rebuild_3d)

        root = QHBoxLayout(self)
        root.addWidget(self._scroll, 4)
        root.addWidget(self.tabs_preview, 5)

        self._parts = None               # boule de l'aperçu (OrnamentParts) ; None : erreur
        self._error = ""
        self._series = {}                # prénom -> (OrnamentParts ou None, OrnamentError ou None)
        self._preview_name = None        # prénom de la série montré dans l'aperçu ; None : le premier
        # Trois calculs hors du fil de l'interface : l'aperçu, la liste de la série, les vignettes des modèles.
        self._worker = BackgroundPreview(self._prepare_preview, self._show_preview, 150, self)
        self._series_worker = BackgroundPreview(self._prepare_series, self._show_series, 250, self)
        self._thumbs_worker = BackgroundPreview(self._prepare_thumbs, self._show_thumbs, 400, self)
        self.pane.follow(self._worker)
        self.pane.busy_shown.connect(self._refresh_status)
        self.panel_3d.thickness_changed.connect(self._rebuild_3d)
        self.combo_motif.currentIndexChanged.connect(self._on_motif_changed)
        self.spin_d.valueChanged.connect(self._update_bounds)
        for widget, signal in (
            (self.edit_name, "textChanged"), (self.font_row, "changed"), (self.spin_d, "valueChanged"),
            (self.spin_ring, "valueChanged"), (self.combo_hanger, "currentIndexChanged"),
            (self.spin_hole, "valueChanged"), (self.combo_motif, "currentIndexChanged"),
            (self.combo_layout, "currentIndexChanged"), (self.combo_style, "currentIndexChanged"),
            (self.spin_count, "valueChanged"), (self.spin_flake, "valueChanged"), (self.spin_drop, "valueChanged"),
            (self.spin_stem, "valueChanged"), (self.chk_bridge, "toggled"),
            (self.chk_auto_offset, "toggled"), (self.spin_offset, "valueChanged"),
            (self.chk_auto_size, "toggled"), (self.spin_size, "valueChanged"),
            (self.combo_support, "currentIndexChanged"), (self.combo_name_mode, "currentIndexChanged"),
            (self.spin_band, "valueChanged"), (self.chk_frame, "toggled"), (self.combo_crown, "currentIndexChanged"),
            (self.combo_fill, "currentIndexChanged"), (self.combo_fill_zone, "currentIndexChanged"),
            (self.spin_fill_pitch, "valueChanged"), (self.spin_sheet_w, "valueChanged"),
            (self.spin_sheet_h, "valueChanged"),
        ):
            getattr(widget, signal).connect(self._schedule)
        for widget, signal in ((self.edit_name, "textChanged"), (self.font_row, "changed"),
                               (self.spin_d, "valueChanged"), (self.spin_ring, "valueChanged")):
            getattr(widget, signal).connect(self._thumbs_worker.schedule)
        self._update_bounds()
        self._update_visibility()
        self._worker.run_now()                 # la page s'ouvre sans attendre le calcul
        # La liste de la série et les vignettes après leur délai : l'aperçu d'abord, sans leur disputer le fil.
        self._series_worker.schedule()
        self._thumbs_worker.schedule()

    # -- aides ---------------------------------------------------------------------------------------------
    @staticmethod
    def _spin(lo, hi, value, suffix, decimals=1):
        return double_spin(lo, hi, float(value), decimals=decimals, suffix=suffix)

    @staticmethod
    def _select(combo, data):
        index = combo.findData(data)
        if index >= 0:
            combo.setCurrentIndex(index)

    @staticmethod
    def _row(*widgets):
        """Several fields on one row of the form."""
        box = QWidget()
        row = QHBoxLayout(box)
        row.setContentsMargins(0, 0, 0, 0)
        for widget in widgets:
            row.addWidget(widget)
        row.addStretch(1)
        return box

    def _choices(self, keys, prefix, current):
        """Choice as buttons side by side (texts `prefix.<key>`), `current` checked if it exists."""
        buttons = ChoiceButtons()
        for key in keys:
            buttons.addItem(tr(f"{prefix}.{key}"), key)
        self._select(buttons, current)
        return buttons

    def _group(self, column, key):
        """Foldable heading (like the other tools) and its form, added to the settings column."""
        name = key.rsplit(".", 1)[-1].removeprefix("group_")
        section = Section(tr(key), expanded=bool(self._opened.get(name, True)))
        self._sections[name] = section
        self._forms.append(section.form)
        column.addWidget(section)
        return section, section.form

    def _show_rows(self, widgets, visible):
        """An option without effect in the current choice is hidden, with its label."""
        for w in widgets:
            # Le widget lui-même, ou la ligne qui le porte (champ avec son curseur, case « Auto » et champ)
            while w is not None and not any(f.getWidgetPosition(w)[0] >= 0 for f in self._forms):
                w = w.parentWidget()
            if w is None:
                continue
            form = next(f for f in self._forms if f.getWidgetPosition(w)[0] >= 0)
            form.setRowVisible(w, visible)

    def _fill_styles(self, wanted=None):
        """List the styles of the chosen motif; keep `wanted` if it exists for this motif."""
        motif = self.combo_motif.currentData()
        styles = og.MOTIF_STYLES.get(motif, ("Classique",))
        blocked = self.combo_style.blockSignals(True)
        try:
            self.combo_style.clear()
            for key in styles:
                self.combo_style.addItem(tr(f"ornament.style.{key}"), key)
            index = self.combo_style.findData(wanted)
            self.combo_style.setCurrentIndex(max(index, 0))
        finally:
            self.combo_style.blockSignals(blocked)

    def _on_motif_changed(self, *_args):
        """Another motif: its styles, and a size which suits it (a Santa Claus of 16 mm would have no face)."""
        self._fill_styles(self.combo_style.currentData())
        default = og.MOTIF_DEFAULT_SIZE.get(self.combo_motif.currentData())
        if default:
            self.spin_flake.setValue(default)
        self.spin_drop.setValue(0.0)   # le bon décalage dépend du motif : on repart de zéro

    def _update_bounds(self, *_args):
        """Maximum of the fields = that of the validation for the chosen diameter: one can no longer type a ring or
        a motif larger than the bauble allows.

        Args:
            _args: signal arguments, unused.
        """
        d = self.spin_d.value()
        self.spin_ring.setMaximum(d * 0.25)
        self.spin_flake.setMaximum(d * 0.6)
        self.spin_fill_pitch.setMaximum(d * 0.4)
        self.spin_band.setMaximum(0.6 * d)

    def _update_visibility(self, *_args):
        """Only the settings which change something in the current choice are shown."""
        engraved = self.is_engraved()
        motif = self.combo_motif.currentData()
        has_motif, garland = motif != "Aucun", motif == "Guirlande"
        self._show_rows((self.combo_support, self.chk_bridge), not engraved)
        self._show_rows((self.spin_band, self.chk_frame, self.combo_engrave_layer), engraved)
        self._show_rows((self.combo_layout, self.spin_drop), has_motif and not garland)
        self._show_rows((self.combo_style,), has_motif and len(og.MOTIF_STYLES.get(motif, ())) > 1)
        self._show_rows((self.spin_count,), has_motif)
        self._show_rows((self.spin_hole,), self.combo_hanger.currentData() != "Aucun")
        self._show_rows((self.combo_fill_zone, self.spin_fill_pitch), self.combo_fill.currentData() != "Aucun")
        self._show_rows((self.table_names,), len(self.names()) > 1)
        self._show_rows((self.lbl_name_warning,), bool(self.lbl_name_warning.text()))
        self.spin_offset.setEnabled(not self.chk_auto_offset.isChecked())
        self.spin_size.setEnabled(not self.chk_auto_size.isChecked())

    def _schedule(self, *_args):
        self._update_visibility()
        self._sync_preset_selection()
        self._worker.schedule()
        self._series_worker.schedule()

    def _import_csv(self):
        names = import_names(self, ornament_batch.MAX_BALLS)
        if names:
            self.edit_name.setPlainText("\n".join(names))

    def preview_busy(self):
        """True while a computation of the preview or of the series is waiting or running (tests).

        Returns:
            True if the preview or series thread is busy.
        """
        return self._worker.busy() or self._series_worker.busy()

    # -- modèles ---------------------------------------------------------------------------------------------
    def apply_preset(self, key):
        """Copy the settings of a model into the form (name, font, dimensions and layers stay).

        Args:
            key: key of the model, unknown ones are ignored.
        """
        preset = ornament_presets.BY_KEY.get(key)
        if preset is not None:
            self._apply_settings(preset.settings)

    def _preset_values(self):
        """Settings of the form that a model sets, to recognise the applied model."""
        p = self.params()
        return {key: getattr(p, key) for key in ornament_presets.SETTING_KEYS}

    def _sync_preset_selection(self):
        """The thumbnail of the model whose settings the page has exactly is selected (none otherwise)."""
        current = self._preset_values()
        blocked = self.list_presets.blockSignals(True)
        try:
            self.list_presets.clearSelection()
            for row, preset in enumerate(ornament_presets.PRESETS):
                wanted = dict(preset.settings)
                if wanted.get("flake_style") is None:
                    wanted["flake_style"] = og.MOTIF_STYLES.get(wanted["motif"], ("Classique",))[0]
                if wanted == current:
                    self.list_presets.item(row).setSelected(True)
                    break
        finally:
            self.list_presets.blockSignals(blocked)

    def _prepare_thumbs(self):
        """Thumbnails of the models with the first name, the current font and dimensions: those already drawn are
        reused, the others are computed in the thread (one by one).

        Returns:
            A function for the thread returning one `QImage` per model, a null one if the model is invalid.
        """
        family, bold, italic = self.font_options()
        name = (self.names() or [""])[0] or "Emma"
        diameter, ring = self.spin_d.value(), self.spin_ring.value()
        background = theme_color("canvas", "#1a1d24")

        def job():
            out = []
            for preset in ornament_presets.PRESETS:
                key = (preset.key, name, family, bold, italic, diameter, ring, background.name())
                image = _THUMBS.get(key)
                if image is None:
                    settings = dict(preset.settings, diameter=diameter, ring_width=min(ring, diameter * 0.25),
                                    name=name)
                    try:
                        image = render_thumbnail(cached_parts(og.OrnamentParams(**settings), family, bold, italic),
                                                 THUMB, background)
                    except og.OrnamentError:
                        image = QImage()
                    if len(_THUMBS) >= _THUMBS_MAX:
                        _THUMBS.clear()
                    _THUMBS[key] = image
                out.append(image)
            return out

        return job

    def _show_thumbs(self, images, error):
        if error is not None:
            log.warning("Boule de Noël : vignettes des modèles impossibles", exc_info=error)
            return
        for row, image in enumerate(images):
            if not image.isNull():
                self.list_presets.item(row).setIcon(QIcon(QPixmap.fromImage(image)))

    def reset_settings(self):
        """"Reset" (footer of the generators window): default dimensions, hanging, motifs and band; the names, the
        font, the layers, the sheet and the 3D view stay.
        """
        self.spin_d.setValue(DEFAULTS["diameter"])
        self.spin_ring.setValue(DEFAULTS["ring_width"])
        self.spin_hole.setValue(DEFAULTS["hole_diameter"])
        self._apply_settings(DEFAULTS)

    def _apply_settings(self, s):
        """Copy the settings of a model (or the default ones) into the form."""
        # Le motif d'abord : en changer remet la taille et le décalage par défaut, qu'on écrase ensuite.
        self._select(self.combo_motif, s["motif"])
        self._fill_styles(s.get("flake_style"))
        self._select(self.combo_layout, s["flake_layout"])
        self.spin_count.setValue(s["flake_count"])
        self.spin_flake.setValue(s["flake_size"])
        self.spin_drop.setValue(s["motif_drop"])
        self.spin_stem.setValue(s.get("stem_width", 0.0))
        self._select(self.combo_name_mode, s["name_mode"])
        self._select(self.combo_support, s["support"])
        self.spin_band.setValue(s["band_height"])
        self.chk_frame.setChecked(bool(s["band_frame"]))
        self._select(self.combo_crown, s["crown"])
        self._select(self.combo_fill, s["fill"])
        self._select(self.combo_fill_zone, s["fill_zone"])
        self.spin_fill_pitch.setValue(s["fill_pitch"])
        self._select(self.combo_hanger, s["hanger"])
        self.chk_auto_offset.setChecked(s["name_offset"] is None)
        if s["name_offset"] is not None:
            self.spin_offset.setValue(s["name_offset"])
        self.chk_auto_size.setChecked(not s["name_size"])
        if s["name_size"]:
            self.spin_size.setValue(s["name_size"])
        if "bridge" in s:
            self.chk_bridge.setChecked(bool(s["bridge"]))
        self._update_visibility()
        self._sync_preset_selection()
        self._worker.run_now()
        self._series_worker.run_now()

    # -- état ----------------------------------------------------------------------------------------------
    def cut_layer_id(self):
        """Identifier of the chosen cutting layer.

        Returns:
            The identifier of the layer chosen in the list.
        """
        return self.combo_layer.currentData()

    def engrave_layer_id(self):
        """Identifier of the chosen engraving layer.

        Returns:
            The identifier of the layer chosen in the list.
        """
        return self.combo_engrave_layer.currentData()

    def is_engraved(self):
        """True if the name is engraved.

        Returns:
            True for an engraved name, False for a cut one.
        """
        return self.combo_name_mode.currentData() == "Gravé"

    def font_options(self):
        """(family, bold, italic) of the name.

        Returns:
            The tuple (family, bold, italic).
        """
        return self.font_row.value()

    def sheet(self):
        """Dimensions of the material (width, height) in mm.

        Returns:
            The pair (width, height) in mm.
        """
        return self.spin_sheet_w.value(), self.spin_sheet_h.value()

    def names(self):
        """The typed names, one per line (one bauble each).

        Returns:
            The list of names.
        """
        return ornament_batch.parse_names(self.edit_name.toPlainText())

    def params(self, name=None):
        """Parameters of a bauble; without `name`, that of the first name.

        Args:
            name: name engraved on the bauble, None for the first typed one.

        Returns:
            An `OrnamentParams`.
        """
        if name is None:
            name = (self.names() or [""])[0]
        return og.OrnamentParams(
            diameter=self.spin_d.value(), ring_width=self.spin_ring.value(), hanger=self.combo_hanger.currentData(),
            hole_diameter=self.spin_hole.value(), name=name,
            name_size=0.0 if self.chk_auto_size.isChecked() else self.spin_size.value(),
            name_offset=None if self.chk_auto_offset.isChecked() else self.spin_offset.value(),
            support=self.combo_support.currentData(), motif=self.combo_motif.currentData(),
            flake_layout=self.combo_layout.currentData(), flake_style=self.combo_style.currentData(),
            flake_count=self.spin_count.value(), flake_size=self.spin_flake.value(),
            motif_drop=self.spin_drop.value(), stem_width=self.spin_stem.value(),
            name_mode=self.combo_name_mode.currentData(),
            band_height=self.spin_band.value(), band_frame=self.chk_frame.isChecked(),
            crown=self.combo_crown.currentData(), fill=self.combo_fill.currentData(),
            fill_zone=self.combo_fill_zone.currentData(), fill_pitch=self.spin_fill_pitch.value(),
            bridge=self.chk_bridge.isChecked(),
        )

    def settings(self):
        """Settings to remember.

        Returns:
            A dictionary of settings, with `settings_version`, the unfolded sections and the 3D panel.
        """
        p = self.params()
        return {
            "settings_version": SETTINGS_VERSION,
            "sections": {key: section.is_expanded() for key, section in self._sections.items()},
            "name": "\n".join(self.names()), **self.font_row.settings(), "diameter": p.diameter,
            "ring_width": p.ring_width, "hanger": p.hanger, "hole_diameter": p.hole_diameter,
            "motif": p.motif, "flake_layout": p.flake_layout, "flake_style": p.flake_style,
            "flake_count": p.flake_count, "flake_size": p.flake_size, "name_offset": p.name_offset,
            "name_size": p.name_size, "support": p.support, "motif_drop": p.motif_drop, "stem_width": p.stem_width,
            "name_mode": p.name_mode, "band_height": p.band_height, "band_frame": p.band_frame,
            "crown": p.crown, "fill": p.fill, "fill_zone": p.fill_zone, "fill_pitch": p.fill_pitch,
            "bridge": p.bridge,
            **self.panel_3d.settings(),
        }

    # -- aperçu (fil à part) ---------------------------------------------------------------------------------
    def _shown_name(self):
        names = self.names()
        return self._preview_name if self._preview_name in names else (names or [""])[0]

    def _prepare_preview(self):
        """In the interface thread: read the settings, return the computation to run in the preview thread."""
        params, font = self.params(self._shown_name()), self.font_options()

        def job():
            parts = cached_parts(params, *font)
            return parts, shapes_of(parts)

        return job

    def _show_preview(self, value, error):
        if error is not None:
            if isinstance(error, og.OrnamentError):
                message = error_text(error)
            else:
                log.warning("Boule de Noël : aperçu impossible", exc_info=error)
                message = str(error)
            self._parts, self._error = None, message
            self.preview.set_shapes(None, message)
            self.pane.size_label.clear()
            self.lbl_name_warning.clear()
        else:
            parts, shapes = value
            self._parts, self._error = parts, ""
            self.preview.set_shapes(shapes)
            g = parts.geometry
            line = [format_numbers(tr("ornament.size"), w=float(g.width), h=float(g.height))]
            if len(self.names()) > 1:
                line.append(f"« {self._shown_name()} »")
            if summary(parts):
                line.append(summary(parts))
            self.pane.size_label.setText(" · ".join(line))
            self.lbl_name_warning.setText("\n".join(warning_text(code, values) for code, values in parts.warnings))
            legend = [(CUT_COLOR.name(), tr("ornament.legend.cut")),
                      (ENGRAVE_COLOR.name(), tr("ornament.legend.engrave")),
                      (BRIDGE_COLOR.name(), tr("ornament.legend.bridge"))]
            if parts.islands:
                legend.append((warning_color(theme_color("canvas", "#1a1d24").name()), tr("ornament.legend.island")))
            self.pane.set_legend(legend)
        self._update_visibility()
        self._refresh_status()
        self.tabs_preview.invalidate()

    def _prepare_series(self):
        """Series: each name computed in the thread (taken from the cache if it already was), for its state in the
        list and the board; the placement will only have to place them.

        Returns:
            A function for the thread returning {name: (parts or None, error or None)}, or None with less
            than two names.
        """
        names = self.names()
        if len(names) < 2:
            self._series = {}
            self._fill_table()
            self._refresh_status()
            return None
        balls, font = [(name, self.params(name)) for name in names], self.font_options()

        def job():
            out = {}
            for name, params in balls:
                try:
                    out[name] = (cached_parts(params, *font), None)
                except og.OrnamentError as e:
                    out[name] = (None, e)
            return out

        return job

    def _show_series(self, value, error):
        if error is not None:
            log.warning("Boule de Noël : série impossible", exc_info=error)
            value = {}
        self._series = value
        self._fill_table()
        self._refresh_status()

    def _fill_table(self):
        """One row per name and its state; the row of the name shown in the preview stays selected."""
        names = self.names() if len(self.names()) > 1 else []
        shown = self._shown_name()
        blocked = self.table_names.blockSignals(True)
        try:
            self.table_names.setRowCount(len(names))
            for row, name in enumerate(names):
                parts, error = self._series.get(name, (None, None))
                text, problem = state_text(parts, error) if (parts or error) else ("…", False)
                self.table_names.setItem(row, 0, QTableWidgetItem(name))
                state = QTableWidgetItem(text)
                if problem:
                    state.setToolTip(text)
                self.table_names.setItem(row, 1, state)
                if name == shown:
                    self.table_names.selectRow(row)
        finally:
            self.table_names.blockSignals(blocked)

    def _on_name_selected(self):
        rows = self.table_names.selectionModel().selectedRows()
        if rows:
            self._preview_name = self.table_names.item(rows[0].row(), 0).text()
            self._worker.run_now()

    def _series_layout(self):
        """(baubles, sheets) of the computed series; (0, 0) while it is not."""
        ok = [parts for parts, _error in self._series.values() if parts is not None and parts.cut]
        if not ok:
            return 0, 0
        boxes = [ornament_batch.contours_bounds(list(p.cut) + list(p.name) + list(p.frame)) for p in ok]
        _offsets, sheets = ornament_batch.layout(boxes, *self.sheet())
        return len(ok), sheets

    def _refresh_status(self, *_args):
        """Footer of the page: error, "Computing…", state of the series (baubles, sheets) or of the bauble."""
        if self._error:
            self.page_state.update(ready=False, status=self._error, level="error", import_text="")
            return
        if self.pane.busy:
            self.page_state.update(status=tr("ornament.computing"), level="busy")
            return
        n = len(self.names())
        if n > 1:
            count, sheets = self._series_layout()
            if count:
                w, h = self.sheet()
                status = format_numbers(tr("ornament.series_status_1" if sheets == 1 else "ornament.series_status"),
                                        n=count, sheets=sheets, w=w, h=h)
            else:
                status = tr("ornament.computing")
            self.page_state.update(ready=True, status=status, level="",
                                   import_text=tr("ornament.import_n").format(n=count or n))
            return
        self.page_state.update(ready=bool(self._parts and self._parts.cut), import_text="", level="",
                               status=summary(self._parts) if self._parts else "")

    # -- aperçu 3D ------------------------------------------------------------------------------------------
    def _rebuild_3d(self):
        """Build the 3D plate of the bauble of the preview (3D tab open, or thickness changed)."""
        if self._parts is not None and self._parts.cut:
            note = tr("plate3d.batch_first").format(name=self._shown_name()) if len(self.names()) > 1 else ""
            self.panel_3d.set_faces(plate_3d.ornament_faces(self._parts, self.panel_3d.thickness()), note)
        else:
            self.panel_3d.set_message(self._error or tr("plate3d.empty"))


def error_text(error):
    """Translated message of an OrnamentError (key `ornament.err.<code>`).

    Args:
        error: `OrnamentError`.

    Returns:
        The translated message.
    """
    return generator_error_text("ornament", error)
