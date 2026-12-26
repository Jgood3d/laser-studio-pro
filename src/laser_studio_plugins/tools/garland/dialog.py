"""Page « Guirlande / Prénom » : le type en deux boutons, des rubriques repliables (seuls les réglages utiles sont
montrés), des alertes qui proposent la correction ; aperçu Plan / 3D calculé hors du fil de l'interface, avec la
taille de l'ensemble face au plateau."""
from __future__ import annotations

import dataclasses

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import (
    QColor, QFont, QFontDatabase, QImage, QPainter, QPainterPath, QPalette, QPen, QPolygonF, QTransform,
)
from PyQt6.QtWidgets import (
    QAbstractSpinBox, QCheckBox, QComboBox, QDialog, QFileDialog, QFrame, QHBoxLayout, QLabel, QLineEdit,
    QPlainTextEdit, QPushButton, QScrollArea, QTabWidget, QVBoxLayout, QWidget,
)

from laser_studio.plugin_api import format_numbers, generator_error_text, get_logger, plate_3d, tr
from laser_studio.plugin_ui import (
    TEXT_FONT, Alert, BackgroundPreview, ChoiceButtons, FontComboBox, LayerPicker, PageState, Plate3DPanel,
    PreviewPane, Section, ZoomablePreview, double_spin, fit_scroll_width, int_spin, theme_color, with_slider,
)

from . import generator as gg
from . import layout as gl
from .generator import warning_text as garland_warning_text

log = get_logger()

DEFAULT_SETTINGS = {field: getattr(gl.GarlandParams(), field) for field in (
    "mode", "text", "text_height_mm", "letter_gap_mm", "line_gap_mm", "outline_mm", "bridge_parts", "holes",
    "hole_style", "plinth_bar",
    "hole_d_mm", "hole_wall_mm", "socle", "joined", "thickness_mm", "clearance_mm", "plinth_h_mm",
    "notch_depth_mm", "foot_width_mm", "foot_height_mm", "feet_per_piece", "plate_depth_mm", "plate_margin_mm",
    "decor", "decor_layout", "decor_mode", "decor_size_mm", "decor_gap_mm", "decor_margin_mm", "decor_svg",
    "decor_image", "decor_invert", "decor_brightness", "decor_contrast",
    "decor_zoom_pct", "decor_scope", "decor_dx_pct", "decor_dy_pct", "decor_raster")}
DEFAULT_SETTINGS.update({"font": TEXT_FONT, "bold": True, "italic": False, "raster_algo": ""})
# « Réinitialiser » garde ce que l'utilisateur a saisi lui-même : le texte, la police et les fichiers du dessin.
RESET_KEEPS = ("text", "font", "bold", "italic", "decor_svg", "decor_image", "decor_invert")
PARAM_FIELDS = {f.name for f in dataclasses.fields(gl.GarlandParams)}
DEFAULT_BED = (400.0, 400.0)           # plateau quand l'application ne le donne pas (tests)
# Rubriques dépliées à l'ouverture (l'état choisi ensuite est gardé dans les réglages, clé « sections »).
SECTIONS = {"text": True, "hook": True, "stand": True, "supports": False, "letters": False, "decor": False,
            "layers": False}

# Couleurs de matière de l'aperçu (bois, gravure), pas des couleurs d'interface ; les ponts ajoutés en vert, comme
# la boule de Noël.
WOOD = QColor("#d4b896")
WOOD_EDGE = QColor("#6b5233")
SUPPORT = QColor("#b9c98f")
ENGRAVE = QColor("#5c4033")
BRIDGE = QColor("#3fbf7f")


def _mm_path(contours):
    """QPainterPath des contours en mm (Y vers le haut), règle pair-impair."""
    path = QPainterPath()
    path.setFillRule(Qt.FillRule.OddEvenFill)
    for contour in contours:
        path.addPolygon(QPolygonF([QPointF(x, y) for x, y in contour]))
        path.closeSubpath()
    return path


def shapes_of(result):
    """Ce que l'aperçu dessine du résultat, calculé dans le fil de l'aperçu : lettres, pieds et socles, gravure,
    ponts ajoutés (chemins en mm)."""
    return {"letters": _mm_path([c for p in result.pieces if p.kind in ("letter", "word") for c in p.cut]),
            "supports": _mm_path([c for p in result.pieces if p.kind not in ("letter", "word") for c in p.cut]),
            "engrave": _mm_path(result.engrave_contours),
            "bridges": _mm_path([c for p in result.pieces for c in p.bridges])}


def raster_texture(params, result, ppm):
    """(QImage, largeur mm, hauteur mm) de l'image raster composée sur les lettres, ou None (se calcule dans un fil)."""
    if not params.decor_raster:
        return None
    from . import raster as garland_raster
    try:
        composed = garland_raster.compose_raster(
            result, params.decor_image, params.decor_zoom_pct, params.decor_scope, params.decor_dx_pct,
            params.decor_dy_pct, params.decor_margin_mm, params.decor_invert, ppm,
            brightness=params.decor_brightness, contrast=params.decor_contrast)
    except Exception:  # noqa: BLE001  fichier illisible : pas de filigrane, l'erreur sortira à l'import
        return None
    if composed is None:
        return None
    image, width, height = composed
    qimage = QImage(image.convert("RGBA").tobytes("raw", "RGBA"), image.width, image.height,
                    QImage.Format.Format_RGBA8888).copy()
    return qimage, width, height


def fits_bed(result, bed):
    """Vrai si l'ensemble tient sur le plateau (largeur, hauteur), tel qu'il sera posé."""
    return result.width <= bed[0] + 1e-6 and result.height <= bed[1] + 1e-6


def _plural(key, n):
    """Clé `key_1` pour un seul, `key` (avec {n}) sinon."""
    return tr(f"{key}_1") if n == 1 else tr(key).format(n=n)


class GarlandPreview(ZoomablePreview):
    """Les pièces vues de face, telles qu'elles seront découpées : lettres, pieds et socles, gravure, ponts ajoutés
    (vert), la ficelle en pointillé (aperçu seulement) et, si l'ensemble dépasse, le plateau en pointillé. Se zoome
    (molette, glisser, double-clic)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.result = None
        self.shapes = None
        self.texture = None            # QImage de l'image raster (filigrane), même cadre que le résultat
        self.bed = None                # (largeur, hauteur) du plateau à montrer, ou None
        self.message = tr("garland.preview_empty")
        self.setMinimumSize(300, 260)

    def set_result(self, result, shapes, texture=None, bed=None):
        self.result, self.shapes, self.texture, self.bed, self.message = result, shapes, texture, bed, ""
        self.update()

    def set_message(self, message):
        self.result, self.shapes, self.texture, self.bed, self.message = None, None, None, None, message
        self.update()

    def bed_rect(self):
        """Cadre du plateau (mm), centré sur l'ensemble ; pas plus haut que nécessaire pour une guirlande longue."""
        w, h = self.result.width, self.result.height
        bw, bh = self.bed
        rh = min(bh, h + 10.0)
        return QRectF((w - bw) / 2.0, (h - rh) / 2.0, bw, rh)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), theme_color("canvas", "#1a1d24"))
        p.setPen(self.palette().color(QPalette.ColorRole.Mid))      # bord : le fond clair se confond avec la fenêtre
        p.drawRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5))
        text_color = self.palette().color(QPalette.ColorRole.WindowText)
        if self.result is None:
            p.setPen(text_color)
            p.drawText(QRectF(self.rect()).adjusted(24, 24, -24, -24),
                       Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, self.message)
            return
        w, h = max(self.result.width, 1e-3), max(self.result.height, 1e-3)
        frame = QRectF(0.0, 0.0, w, h)
        if self.bed is not None:
            frame = frame.united(self.bed_rect())
        margin = 16
        scale = min((self.width() - 2 * margin) / frame.width(), (self.height() - 2 * margin) / frame.height())
        scale *= self.zoom
        ox = (self.width() - frame.width() * scale) / 2 + self.pan.x() - frame.left() * scale
        oy = (self.height() - frame.height() * scale) / 2 + self.pan.y()
        to_screen = QTransform(scale, 0.0, 0.0, -scale, ox, oy + frame.bottom() * scale)     # mm -> écran
        p.save()
        p.setTransform(to_screen)
        pen = QPen(WOOD_EDGE, 1.0)
        pen.setCosmetic(True)
        p.setPen(pen)
        for key, color in (("letters", WOOD), ("supports", SUPPORT)):
            p.setBrush(color)
            p.drawPath(self.shapes[key])
        p.setPen(Qt.PenStyle.NoPen)
        for key, color in (("engrave", ENGRAVE), ("bridges", BRIDGE)):
            if not self.shapes[key].isEmpty():
                p.setBrush(color)
                p.drawPath(self.shapes[key])
        p.restore()
        if self.texture is not None:
            # Image raster en filigrane sur les lettres (comme les dessous de verre) : le blanc laisse le bois.
            p.save()
            p.setClipPath(to_screen.map(self.shapes["letters"]))
            p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Multiply)
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
            p.drawImage(to_screen.mapRect(QRectF(0.0, 0.0, w, h)), self.texture)
            p.restore()
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(text_color, 1, Qt.PenStyle.DashLine))
        for a, b in self.result.strings:
            p.drawLine(to_screen.map(QPointF(*a)), to_screen.map(QPointF(*b)))
        if self.bed is not None:
            p.setPen(QPen(self.palette().color(QPalette.ColorRole.Highlight), 1.2, Qt.PenStyle.DashLine))
            p.drawRect(to_screen.mapRect(self.bed_rect()))


class GarlandGeneratorDialog(QDialog):
    def __init__(self, parent=None, layers=None, saved_settings=None, bed=None):
        super().__init__(parent)
        # Pas de boutons à elle : « Importer », « Réinitialiser » et l'erreur sont dans le pied de la fenêtre des
        # générateurs, qui lit page_state. Pas de taille à elle non plus : la fenêtre la donne.
        self.page_state = PageState(self, reset_tip=tr("garland.reset_tip"))
        self.setWindowTitle(tr("garland.title"))
        self.layers = layers or []
        self.bed = tuple(bed) if bed else DEFAULT_BED
        saved = {**DEFAULT_SETTINGS, **(saved_settings or {})}
        opened = {**SECTIONS, **(saved.get("sections") if isinstance(saved.get("sections"), dict) else {})}
        self._forms = []
        self._sections = {}
        self._hole_style = "ears"
        column = QVBoxLayout()

        # -- type : deux boutons en haut, la moitié de la page en dépend
        self.combo_mode = self._choices([(f"garland.mode.{m}", m) for m in gl.MODES])
        self.combo_mode.setAccessibleName(tr("garland.mode"))
        column.addWidget(self.combo_mode)

        # -- Texte
        form = self._section(column, "text", "garland.group_text", opened)
        self.edit_text = QPlainTextEdit()
        self.edit_text.setPlaceholderText(tr("garland.text_placeholder"))
        # 3 lignes visibles. Par la feuille de style : le min-height du thème remplacerait un setFixedHeight.
        lines = round(3 * self.edit_text.fontMetrics().lineSpacing() + 2 * self.edit_text.document().documentMargin())
        self.edit_text.setStyleSheet(f"QPlainTextEdit {{ min-height: {lines}px; max-height: {lines}px; }}")
        form.addRow(tr("garland.text"), self.edit_text)
        self.combo_font = FontComboBox()
        self.chk_bold = QCheckBox(tr("garland.bold"))
        self.chk_italic = QCheckBox(tr("garland.italic"))
        form.addRow(tr("garland.font"), self._row(self.combo_font, self.chk_bold, self.chk_italic))
        self.spin_height = double_spin(10.0, 300.0, 50.0, 1)
        form.addRow(tr("garland.text_height"), with_slider(self.spin_height, 1))
        self.alert_text = Alert(form)

        # -- Accroche (guirlande) : oreille, dans la lettre ou aucun trou
        form = self._section(column, "hook", "garland.group_garland", opened)
        self.combo_hook = self._choices([("garland.hole_style.ears", "ears"), ("garland.hole_style.inside", "inside"),
                                         ("garland.holes.0", "none")])
        form.addRow(tr("garland.holes"), self.combo_hook)
        self.combo_holes = self._choices([("garland.holes.1", 1), ("garland.holes.2", 2)])
        form.addRow(tr("garland.holes_per_letter"), self.combo_holes)
        self.spin_hole_d = double_spin(2.0, 15.0, 4.0, 1)
        form.addRow(tr("garland.hole_d"), with_slider(self.spin_hole_d, 10))
        self.spin_hole_wall = double_spin(1.5, 10.0, 2.5, 1)
        form.addRow(tr("garland.hole_wall"), self.spin_hole_wall)
        self.alert_hook = Alert(form)

        # -- Socle (prénom à poser)
        form = self._section(column, "stand", "garland.group_stand", opened)
        self.combo_socle = self._choices([(f"garland.socle.{s}", s) for s in ("cross", "base", "notch", "none")],
                                         columns=2)
        form.addRow(tr("garland.socle"), self.combo_socle)
        self.lbl_socle = QLabel()
        self.lbl_socle.setWordWrap(True)
        self.lbl_socle.setObjectName("status_hint")                    # gris du thème
        form.addRow("", self.lbl_socle)
        self.combo_joined = self._choices([("garland.pieces.word", True), ("garland.pieces.letter", False)])
        form.addRow(tr("garland.pieces"), self.combo_joined)
        self.chk_bar = QCheckBox(tr("garland.plinth_bar"))
        form.addRow("", self.chk_bar)
        self.spin_thickness = double_spin(1.0, 20.0, 3.0, 1)
        form.addRow(tr("garland.thickness"), with_slider(self.spin_thickness, 10))
        supports = Section(tr("garland.group_supports"), expanded=bool(opened["supports"]))
        self._sections["supports"] = supports
        self._forms.append(supports.form)
        form.addRow(supports)
        form = supports.form
        self.spin_clearance = double_spin(0.0, 1.0, 0.1, 2, 0.05)
        form.addRow(tr("garland.clearance"), self.spin_clearance)
        self.spin_plinth = double_spin(2.6, 60.0, 9.0, 1)
        form.addRow(tr("garland.plinth_h"), self.spin_plinth)
        self.spin_notch = double_spin(2.0, 58.0, 5.0, 1)
        form.addRow(tr("garland.notch_depth"), self.spin_notch)
        self.spin_foot_w = double_spin(8.0, 200.0, 40.0, 1)
        form.addRow(tr("garland.foot_width"), self.spin_foot_w)
        self.spin_foot_h = double_spin(5.0, 100.0, 14.0, 1)
        form.addRow(tr("garland.foot_height"), self.spin_foot_h)
        self.combo_feet = self._choices([("garland.feet.2", 2), ("garland.feet.1", 1)])
        form.addRow(tr("garland.feet"), self.combo_feet)
        self.spin_plate_d = double_spin(8.0, 200.0, 40.0, 1)
        form.addRow(tr("garland.plate_depth"), self.spin_plate_d)
        self.spin_plate_m = double_spin(0.0, 50.0, 8.0, 1)
        form.addRow(tr("garland.plate_margin"), self.spin_plate_m)

        # -- Lettres : écarts, contour, ponts (repliée, résumé dans le titre)
        form = self._section(column, "letters", "garland.group_letters", opened)
        self.spin_letter_gap = double_spin(0.0, 50.0, 4.0, 1)
        form.addRow(tr("garland.letter_gap"), self.spin_letter_gap)
        self.spin_line_gap = double_spin(0.0, 100.0, 6.0, 1)
        form.addRow(tr("garland.line_gap"), self.spin_line_gap)
        self.spin_outline = double_spin(0.0, 10.0, 0.0, 1)
        form.addRow(tr("garland.outline"), self.spin_outline)
        self.chk_bridge = QCheckBox(tr("garland.bridge"))
        form.addRow("", self.chk_bridge)

        # -- Dessin dans les lettres
        form = self._section(column, "decor", "garland.group_decor", opened)
        self.combo_decor = self._combo(form, "garland.decor", [(f"garland.decor.{k}", k) for k in gl.DECOR_KINDS])
        self.combo_layout = self._combo(form, "garland.decor_layout",
                                        [(f"garland.decor_layout.{k}", k) for k in gl.DECOR_LAYOUTS])
        self.combo_decor_mode = self._choices([(f"garland.decor_mode.{k}", k) for k in gl.DECOR_MODES])
        form.addRow(tr("garland.decor_mode"), self.combo_decor_mode)
        self.spin_decor_size = double_spin(3.0, 60.0, 12.0, 1)
        form.addRow(tr("garland.decor_size"), self.spin_decor_size)
        self.spin_zoom = double_spin(10.0, 1000.0, 100.0, 0, 10.0)
        form.addRow(tr("garland.decor_zoom"), self.spin_zoom)
        self.combo_scope = self._choices([(f"garland.decor_scope.{k}", k) for k in gl.DECOR_SCOPES])
        form.addRow(tr("garland.decor_scope"), self.combo_scope)
        self.combo_render = self._choices([("garland.decor_render.vector", False),
                                           ("garland.decor_render.raster", True)])
        form.addRow(tr("garland.decor_render"), self.combo_render)
        from laser_studio.plugin_api import dithering   # tramages : chargés avec la page, pas au démarrage
        self.combo_algo = self._combo(form, "garland.raster_algo", [("garland.raster_algo.default", "")])
        for name in dithering.ALGORITHMS:
            self.combo_algo.addItem(dithering.algorithm_label(name), name)
        self.combo_algo.setToolTip(tr("gen.raster_algo.tip"))
        self.spin_dx = double_spin(-200.0, 200.0, 0.0, 0, 5.0)
        form.addRow(tr("garland.decor_dx"), self.spin_dx)
        self.spin_dy = double_spin(-200.0, 200.0, 0.0, 0, 5.0)
        form.addRow(tr("garland.decor_dy"), self.spin_dy)
        self.spin_decor_gap = double_spin(0.5, 40.0, 4.0, 1)
        form.addRow(tr("garland.decor_gap"), self.spin_decor_gap)
        self.spin_decor_margin = double_spin(0.5, 10.0, 2.0, 1)
        form.addRow(tr("garland.decor_margin"), self.spin_decor_margin)
        self.edit_svg = QLineEdit()
        self.edit_svg.setPlaceholderText(tr("garland.svg_placeholder"))
        self.btn_svg = QPushButton(tr("garland.svg_browse"))
        self.btn_svg.clicked.connect(self._browse_svg)
        self._svg_row = self._row(self.edit_svg, self.btn_svg)
        form.addRow(tr("garland.svg_file"), self._svg_row)
        self.edit_image = QLineEdit()
        self.edit_image.setPlaceholderText(tr("garland.image_placeholder"))
        self.btn_image = QPushButton(tr("garland.svg_browse"))
        self.btn_image.clicked.connect(self._browse_image)
        self._image_row = self._row(self.edit_image, self.btn_image)
        form.addRow(tr("garland.image_file"), self._image_row)
        self.chk_invert = QCheckBox(tr("garland.invert"))
        form.addRow("", self.chk_invert)
        self.spin_brightness = int_spin(-100, 100, 0)
        self.spin_brightness.setToolTip(tr("gen.brightness_tip"))
        form.addRow(tr("gen.brightness"), self.spin_brightness)
        self.spin_contrast = int_spin(-100, 100, 0)
        self.spin_contrast.setToolTip(tr("gen.contrast_tip"))
        form.addRow(tr("gen.contrast"), self.spin_contrast)

        # -- Calques
        form = self._section(column, "layers", "garland.group_layers", opened)
        self.combo_cut_layer = LayerPicker(self.layers, "cut")
        form.addRow(tr("garland.cut_layer"), self.combo_cut_layer)
        self.combo_engrave_layer = LayerPicker(self.layers, "engrave")
        form.addRow(tr("garland.engrave_layer"), self.combo_engrave_layer)

        column.addStretch(1)
        host = QWidget()
        host.setLayout(column)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(host)
        self._scroll = scroll
        self._fitted = False

        # -- aperçu : le plan (zoomable, légende, ligne d'état) et les pièces en 3D
        self.preview = GarlandPreview()
        self.pane = PreviewPane(self.preview, [], tr("garland.zoom_fit"), self)
        self.panel_3d = Plate3DPanel(saved)
        self.tabs_preview = QTabWidget()
        self.tabs_preview.addTab(self.pane, tr("plate3d.tab_plan"))
        self.tabs_preview.addTab(self.panel_3d, tr("plate3d.tab_3d"))
        root = QHBoxLayout(self)
        root.addWidget(scroll, 4)
        root.addWidget(self.tabs_preview, 5)

        # Réglage enregistré -> champ (une seule table : ouverture, réglages gardés, « Réinitialiser »).
        self._fields = {
            "mode": self.combo_mode, "text": self.edit_text, "text_height_mm": self.spin_height,
            "letter_gap_mm": self.spin_letter_gap, "line_gap_mm": self.spin_line_gap, "outline_mm": self.spin_outline,
            "bridge_parts": self.chk_bridge, "hole_d_mm": self.spin_hole_d, "hole_wall_mm": self.spin_hole_wall,
            "socle": self.combo_socle, "joined": self.combo_joined, "plinth_bar": self.chk_bar,
            "thickness_mm": self.spin_thickness, "clearance_mm": self.spin_clearance, "plinth_h_mm": self.spin_plinth,
            "notch_depth_mm": self.spin_notch, "foot_width_mm": self.spin_foot_w, "foot_height_mm": self.spin_foot_h,
            "feet_per_piece": self.combo_feet, "plate_depth_mm": self.spin_plate_d,
            "plate_margin_mm": self.spin_plate_m, "decor": self.combo_decor, "decor_layout": self.combo_layout,
            "decor_mode": self.combo_decor_mode, "decor_size_mm": self.spin_decor_size,
            "decor_gap_mm": self.spin_decor_gap, "decor_margin_mm": self.spin_decor_margin, "decor_svg": self.edit_svg,
            "decor_image": self.edit_image, "decor_invert": self.chk_invert, "decor_brightness": self.spin_brightness,
            "decor_contrast": self.spin_contrast, "decor_zoom_pct": self.spin_zoom, "decor_scope": self.combo_scope,
            "decor_dx_pct": self.spin_dx, "decor_dy_pct": self.spin_dy, "decor_raster": self.combo_render,
            "bold": self.chk_bold, "italic": self.chk_italic, "raster_algo": self.combo_algo,
        }
        self._apply(saved)

        self._built = None                  # (paramètres, GarlandResult) de l'aperçu ; None : erreur ou pas encore
        self._error = ""
        self._dirty_3d = True
        self._worker = BackgroundPreview(self._prepare_preview, self._show_preview, 150, self)
        self.pane.follow(self._worker)
        self.pane.busy_shown.connect(self._refresh_status)
        for widget in list(self._fields.values()) + [self.combo_hook, self.combo_holes]:
            self._signal(widget).connect(self._schedule)
        self.combo_font.currentFontChanged.connect(self._schedule)
        self.combo_font.currentFontChanged.connect(self._update_italic)
        for widget in (self.combo_cut_layer, self.combo_engrave_layer):
            widget.currentIndexChanged.connect(self._update_summaries)
        for section in self._sections.values():
            section.toggled.connect(self._update_summaries)
        self.tabs_preview.currentChanged.connect(self._show_3d_if_needed)
        self.panel_3d.thickness_changed.connect(self._thickness_from_3d)
        self.spin_thickness.valueChanged.connect(self._thickness_to_3d)
        self._update_italic()
        self._update_visibility()
        self._update_summaries()
        self._worker.run_now()                 # la page s'ouvre sans attendre le calcul

    def showEvent(self, event):
        super().showEvent(event)
        if not self._fitted:
            # Largeur de la colonne à la première apparition (le thème a posé ses marges), rubriques dépliées : en
            # déplier une plus tard ne la coupe pas à droite.
            self._fitted = True
            for section in self._sections.values():
                section.body.setVisible(True)
            fit_scroll_width(self._scroll)
            for section in self._sections.values():
                section.body.setVisible(section.is_expanded())

    # -- fabrique de champs ----------------------------------------------------------------------------------

    def _section(self, column, key, title_key, opened):
        """Rubrique repliable (titre `title_key`), ajoutée à la colonne ; renvoie son formulaire."""
        section = Section(tr(title_key), expanded=bool(opened.get(key, True)))
        section.setProperty("title", tr(title_key))
        self._sections[key] = section
        self._forms.append(section.form)
        column.addWidget(section)
        return section.form

    @staticmethod
    def _choices(items, columns=0):
        """Choix en boutons côte à côte (`columns` : en grille) : [(clé du texte, donnée)]."""
        buttons = ChoiceButtons(columns=columns)
        for key, data in items:
            buttons.addItem(tr(key), data)
        return buttons

    @staticmethod
    def _combo(form, key, items):
        """Liste déroulante (choix nombreux ou longs) : [(clé du texte ou None : la donnée telle quelle, donnée)]."""
        combo = QComboBox()
        for text_key, data in items:
            combo.addItem(tr(text_key) if text_key else str(data), data)
        form.addRow(tr(key), combo)
        return combo

    @staticmethod
    def _row(*widgets):
        """Plusieurs champs sur une ligne du formulaire, le premier prend la place."""
        box = QWidget()
        row = QHBoxLayout(box)
        row.setContentsMargins(0, 0, 0, 0)
        for i, widget in enumerate(widgets):
            row.addWidget(widget, 0 if i else 1)
        return box

    @staticmethod
    def _signal(widget):
        """Le signal « la valeur a changé » du champ."""
        if isinstance(widget, QCheckBox):
            return widget.toggled
        if isinstance(widget, (QLineEdit, QPlainTextEdit)):
            return widget.textChanged
        if isinstance(widget, QAbstractSpinBox):
            return widget.valueChanged
        return widget.currentIndexChanged

    @staticmethod
    def _get(widget):
        if isinstance(widget, QCheckBox):
            return widget.isChecked()
        if isinstance(widget, QLineEdit):
            return widget.text().strip()
        if isinstance(widget, QPlainTextEdit):
            return widget.toPlainText()
        if isinstance(widget, QAbstractSpinBox):
            return widget.value()
        return widget.currentData()

    @staticmethod
    def _set(widget, value):
        if isinstance(widget, QCheckBox):
            widget.setChecked(bool(value))
        elif isinstance(widget, QLineEdit):
            widget.setText(str(value or ""))
        elif isinstance(widget, QPlainTextEdit):
            widget.setPlainText(str(value or ""))
        elif isinstance(widget, QAbstractSpinBox):
            # Valeur illisible : l'erreur fait refaire la page avec les réglages par défaut (fenêtre des générateurs).
            widget.setValue(type(widget.value())(value))
        else:
            index = widget.findData(value)
            if index >= 0:
                widget.setCurrentIndex(index)

    def _apply(self, settings):
        """Recopie des réglages enregistrés (ou ceux par défaut) dans les champs."""
        for key, widget in self._fields.items():
            if key in settings:
                self._set(widget, settings[key])
        if "font" in settings:
            self.combo_font.setCurrentFont(QFont(settings["font"] or TEXT_FONT))
        holes = settings.get("holes", 2)
        if settings.get("hole_style") in gl.HOLE_STYLES:
            self._hole_style = settings["hole_style"]
        self._set(self.combo_hook, "none" if holes == 0 else self._hole_style)
        self._set(self.combo_holes, holes if holes in (1, 2) else DEFAULT_SETTINGS["holes"])

    def _show_rows(self, widgets, visible):
        """Une option sans effet dans le choix en cours est cachée, avec son libellé."""
        for w in widgets:
            # Le widget lui-même, ou la ligne qui le porte (champ avec son curseur, fichier et « Parcourir… »)
            while w is not None and not any(f.getWidgetPosition(w)[0] >= 0 for f in self._forms):
                w = w.parentWidget()
            if w is None:
                continue
            form = next(f for f in self._forms if f.getWidgetPosition(w)[0] >= 0)
            form.setRowVisible(w, visible)

    def _schedule(self, *_args):
        self._update_visibility()
        self._update_summaries()
        self._worker.schedule()

    def preview_busy(self):
        """Vrai tant qu'un calcul de l'aperçu attend ou tourne (tests)."""
        return self._worker.busy()

    def _update_italic(self, *_args):
        """« Italique » grisé quand la police n'a pas de style italique (Rubik embarqué, Dancing Script)."""
        styles = QFontDatabase.styles(self.combo_font.currentFont().family())
        has_italic = any("italic" in style.lower() or "oblique" in style.lower() for style in styles)
        self.chk_italic.setEnabled(has_italic)
        self.chk_italic.setToolTip("" if has_italic else tr("garland.italic_none"))

    def _update_visibility(self, *_args):
        """Seuls les réglages qui changent quelque chose dans le choix en cours sont montrés."""
        stand = self.combo_mode.currentData() == "stand"
        self._sections["hook"].setVisible(not stand)
        self._sections["stand"].setVisible(stand)
        self._show_rows((self.combo_holes, self.spin_hole_d, self.spin_hole_wall),
                        self.combo_hook.currentData() != "none")
        socle = self.combo_socle.currentData()
        self.lbl_socle.setText(tr(f"garland.socle_tip.{socle}"))
        self._show_rows((self.spin_thickness, self.spin_clearance), socle != "none")
        self._show_rows((self.chk_bar,), socle == "base")
        no_bar = socle == "notch" or (socle == "base" and not self.chk_bar.isChecked())
        if no_bar and self.combo_joined.currentData():
            self._set(self.combo_joined, False)         # une lettre = une pièce (encoche ou tenon dans la lettre)
        self.combo_joined.setEnabled(not no_bar)
        joined_plinth = socle == "none" and self.combo_joined.currentData()
        self._show_rows((self.spin_plinth,), socle == "cross" or (socle == "base" and not no_bar) or joined_plinth)
        self._show_rows((self.spin_notch, self.spin_foot_w, self.spin_foot_h, self.combo_feet),
                        socle in ("cross", "notch"))
        self._show_rows((self.spin_plate_d, self.spin_plate_m), socle == "base")
        self._show_rows((self._sections["supports"],), socle != "none" or bool(joined_plinth))
        decor = self.combo_decor.currentData()
        has_decor = decor != "none"
        # « Recouvre la lettre » : image ou SVG seulement, et gravé (découpée, elle ferait tomber la lettre)
        fill_item = self.combo_layout.model().item(self.combo_layout.findData("fill"))
        fill_ok = decor in ("svg", "image")
        fill_item.setEnabled(fill_ok)
        if not fill_ok and self.combo_layout.currentData() == "fill":
            self._set(self.combo_layout, "single")
        fill = has_decor and self.combo_layout.currentData() == "fill"
        if fill and self.combo_decor_mode.currentData() != "engrave":
            self._set(self.combo_decor_mode, "engrave")
        self._show_rows((self.combo_layout, self.spin_decor_margin), has_decor)
        self._show_rows((self.combo_decor_mode, self.spin_decor_size), has_decor and not fill)
        self._show_rows((self.spin_zoom, self.combo_scope, self.spin_dx, self.spin_dy), fill)
        self._show_rows((self.combo_render,), fill and decor == "image")
        self._show_rows((self.combo_algo,), fill and decor == "image" and bool(self.combo_render.currentData()))
        self._show_rows((self.spin_decor_gap,), has_decor and self.combo_layout.currentData() == "pattern")
        # Ajouré : une cloison de moins de MIN_WALL_MM entre deux dessins casserait à la découpe.
        self.spin_decor_gap.setMinimum(gl.MIN_WALL_MM if self.combo_decor_mode.currentData() == "cut" else 0.5)
        self.spin_letter_gap.setMinimum(0.0 if stand else 1.0)      # guirlande : des pièces séparées
        self._show_rows((self._svg_row,), decor == "svg")
        self._show_rows((self._image_row, self.chk_invert, self.spin_brightness, self.spin_contrast),
                        decor == "image")

    def _update_summaries(self, *_args):
        """Le titre d'une rubrique repliée résume ses réglages (« Lettres · écart 4 mm · points reliés »)."""
        letters = [format_numbers(tr("garland.summary.gap"), gap=self.spin_letter_gap.value())]
        if self.spin_outline.value() > 0:
            letters.append(format_numbers(tr("garland.summary.outline"), outline=self.spin_outline.value()))
        if self.chk_bridge.isChecked():
            letters.append(tr("garland.summary.bridged"))
        summaries = {"letters": letters, "decor": [self.combo_decor.currentText()],
                     "layers": [self.combo_cut_layer.currentText(), self.combo_engrave_layer.currentText()]}
        for key, parts in summaries.items():
            section = self._sections[key]
            shown = [p for p in parts if p] if not section.is_expanded() else []
            section.header.setText("  ·  ".join([section.property("title")] + shown))

    def _browse_svg(self):
        path, _ = QFileDialog.getOpenFileName(self, tr("garland.svg_file"), self.edit_svg.text(), "SVG (*.svg)")
        if path:
            self.edit_svg.setText(path)

    def _browse_image(self):
        path, _ = QFileDialog.getOpenFileName(self, tr("garland.image_file"), self.edit_image.text(),
                                              "Images (*.png *.jpg *.jpeg *.bmp *.webp *.gif)")
        if path:
            self.edit_image.setText(path)

    # -- valeurs lues par le contrôleur ----------------------------------------------------------------------

    def cut_layer_id(self):
        return self.combo_cut_layer.currentData()

    def engrave_layer_id(self):
        return self.combo_engrave_layer.currentData()

    def font_options(self):
        italic = self.chk_italic.isChecked() and self.chk_italic.isEnabled()
        return self.combo_font.currentFont().family(), self.chk_bold.isChecked(), italic

    def hole_style(self):
        """Trou choisi ; sans trou, le dernier choisi (gardé dans les réglages)."""
        hook = self.combo_hook.currentData()
        if hook in gl.HOLE_STYLES:
            self._hole_style = hook
        return self._hole_style

    def params(self) -> gl.GarlandParams:
        values = {key: self._get(widget) for key, widget in self._fields.items() if key in PARAM_FIELDS}
        values.update(
            holes=0 if self.combo_hook.currentData() == "none" else self.combo_holes.currentData(),
            hole_style=self.hole_style(),
            decor_raster=self.combo_render.currentData() is True and self.combo_render.isVisibleTo(self))
        return gl.GarlandParams(**values)

    def settings(self):
        """Les réglages mémorisés pour la prochaine ouverture."""
        p = self.params()
        saved = {field: getattr(p, field) for field in DEFAULT_SETTINGS if hasattr(p, field)}
        saved.update({"font": self.combo_font.currentFont().family(), "bold": self.chk_bold.isChecked(),
                      # gardé même grisé : il revient avec une police qui l'a
                      "italic": self.chk_italic.isChecked(),
                      "material": self.panel_3d.material(), "raster_algo": self.combo_algo.currentData() or "",
                      "sections": {key: section.is_expanded() for key, section in self._sections.items()}})
        return saved

    def reset_settings(self):
        """« Réinitialiser » (pied de la fenêtre des générateurs) : réglages par défaut ; restent le texte, la police,
        les fichiers du dessin et les calques."""
        self._apply({k: v for k, v in DEFAULT_SETTINGS.items() if k not in RESET_KEEPS})
        self._update_visibility()
        self._update_summaries()
        self._worker.run_now()

    # -- corrections proposées par les alertes ---------------------------------------------------------------

    def _split_line(self, index, position):
        lines = self.edit_text.toPlainText().splitlines()
        line = lines[index]
        lines[index:index + 1] = [line[:position].rstrip(), line[position + 1:].lstrip()]
        self.edit_text.setPlainText("\n".join(lines))

    def _use_ears(self):
        self._set(self.combo_hook, "ears")

    # -- aperçu (fil à part) ---------------------------------------------------------------------------------

    def _prepare_preview(self):
        """Dans le fil de l'interface : lit les réglages, renvoie le calcul à faire dans le fil de l'aperçu."""
        params, font = self.params(), self.font_options()

        def job():
            result = gg.build_garland(params, *font)
            return params, result, shapes_of(result), raster_texture(params, result, 6.0)

        return job

    def _show_preview(self, value, error):
        if error is not None:
            if isinstance(error, gl.GarlandError):
                message = generator_error_text("garland", error)
            else:
                log.warning("Guirlande : aperçu impossible", exc_info=error)
                message = str(error)
            self._built, self._error = None, message
            self.preview.set_message(message)
            self.pane.size_label.clear()
            self.alert_text.show_alert([])
            self.alert_hook.show_alert([])
        else:
            params, result, shapes, texture = value
            self._built, self._error = (params, result), ""
            fits = fits_bed(result, self.bed)
            self.preview.set_result(result, shapes, texture[0] if texture else None, None if fits else self.bed)
            bw, bh = self.bed
            line = [format_numbers(tr("garland.size"), w=result.width, h=result.height),
                    _plural("garland.pieces_n", len(result.pieces)),
                    format_numbers(tr("garland.fits" if fits else "garland.too_big"), w=bw, h=bh)]
            self.pane.size_label.setText(" · ".join(line))
            self._show_alerts(result, fits)
            self._set_legend(result, shapes)
        self._refresh_status()
        self._dirty_3d = True
        self._show_3d_if_needed()

    def _show_alerts(self, result, fits):
        """Alerte de la rubrique Texte (taille, caractères absents, lettres fines) et de la rubrique Accroche (lettres
        sans trou), chacune avec sa correction en un clic quand elle est simple."""
        lines, fix = [], None
        if not fits:
            lines.append(format_numbers(tr("garland.alert.too_big"), w=result.width, h=result.height,
                                        bw=self.bed[0], bh=self.bed[1]))
            split = gl.split_suggestion(self.edit_text.toPlainText())
            if split is not None:
                index, position = split
                word = self.edit_text.toPlainText().splitlines()[index][:position].split()[-1]
                fix = (tr("garland.fix.split").format(word=word), lambda: self._split_line(index, position))
        no_hole = []
        for warning in result.warnings:
            code, _, letter = warning.partition(":")
            if code == "no_hole":
                if letter not in no_hole:
                    no_hole.append(letter)
            else:
                lines.append(garland_warning_text(warning))
        self.alert_text.show_alert(lines, fix)
        if no_hole:
            self.alert_hook.show_alert([garland_warning_text("no_hole:" + ", ".join(no_hole))],
                                       (tr("garland.fix.ears"), self._use_ears))
        else:
            self.alert_hook.show_alert([])

    def _set_legend(self, result, shapes):
        legend = [(WOOD.name(), tr("garland.legend.cut"))]
        if not shapes["engrave"].isEmpty():
            legend.append((ENGRAVE.name(), tr("garland.legend.engrave")))
        if not shapes["supports"].isEmpty():
            legend.append((SUPPORT.name(), tr("garland.legend.supports")))
        if result.strings:
            legend.append((self.palette().color(QPalette.ColorRole.WindowText).name(), tr("garland.legend.string")))
        if not shapes["bridges"].isEmpty():
            legend.append((BRIDGE.name(), tr("garland.legend.bridge")))
        self.pane.set_legend(legend)

    def _refresh_status(self, *_args):
        """Pied de la page : erreur, « Calcul… », ou l'ensemble plus grand que le plateau ; « Importer 10 pièces »."""
        if self._error:
            self.page_state.update(ready=False, status=self._error, level="error", import_text="")
            return
        if self.pane.busy:
            self.page_state.update(status=tr("garland.computing"), level="busy")
            return
        if self._built is None:
            self.page_state.update(ready=False, status="", level="", import_text="")
            return
        result = self._built[1]
        self.page_state.update(ready=True, level="",
                               status="" if fits_bed(result, self.bed) else tr("garland.status_too_big"),
                               import_text=_plural("garland.import_n", len(result.pieces)))

    # -- aperçu 3D -------------------------------------------------------------------------------------------

    def _thickness_from_3d(self):
        self.spin_thickness.setValue(min(max(self.panel_3d.thickness(), 1.0), 20.0))
        self._rebuild_3d()

    def _thickness_to_3d(self, value):
        spin = self.panel_3d.spin_thickness
        spin.blockSignals(True)
        spin.setValue(value)
        spin.blockSignals(False)

    def _show_3d_if_needed(self, *_args):
        if self._dirty_3d and self.tabs_preview.currentWidget() is self.panel_3d:
            self._rebuild_3d()

    def _rebuild_3d(self):
        self._dirty_3d = False
        if self._built is None:
            self.panel_3d.set_message(self._error or tr("plate3d.empty"))
            return
        params, result = self._built
        try:
            faces = plate_3d.garland_faces(result, self.panel_3d.thickness())
            if faces:
                self.panel_3d.set_faces(faces, "", raster_texture(params, result, 10.0))
            else:
                self.panel_3d.set_message(tr("plate3d.empty"))
        except Exception as e:  # noqa: BLE001  l'aperçu 3D ne doit jamais faire tomber la page
            self.panel_3d.set_message(str(e))
