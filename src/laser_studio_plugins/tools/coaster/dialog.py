"""Dialogue du générateur de dessous de verre (forme, bordure, texte, image, trou, série)."""
from __future__ import annotations

import math
import os
import threading
from collections import OrderedDict

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QImage, QPainter, QPainterPath, QPalette, QPen, QTransform
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSlider,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from laser_studio.plugin_api import generator_error_text, get_logger, tr
from laser_studio.plugin_ui import (
    TEXT_FONT, BackgroundPreview, ChoiceButtons, FontComboBox, LayerPicker, PageState, Plate3DPanel, PreviewPane,
    Section, ZoomablePreview, double_spin, fit_scroll_width, import_names, int_spin, texture_from_pil, theme_color,
    warning_color, with_slider,
)

from . import generator as cg
from . import image as ci
from .generator import warning_text as coaster_warning_text


log = get_logger()

# Couleurs de matière de l'aperçu (bois et gravure, pas des couleurs d'interface) : la gravure foncée sur le bois se lit
# à plus de 4,5:1. Ce qui ne va pas prend les couleurs du thème : outside_color (hors de la pièce, impossible) et
# warning_color (matière trop fine, THIN_MM).
WOOD_EDGE = QColor("#a8875a")
WOOD = QColor("#d4b896")
ENGRAVE = QColor("#4a3426")
DEFAULT_SHEET = (400.0, 400.0)
# Codes d'avertissement qui parlent du texte (alerte de la rubrique Texte) ; les autres vont sous l'image.
TEXT_WARNINGS = ("text_overflow", "text_hole_overlap", "text_near_hole", "text_small", "missing_glyphs")


def outside_color():
    """Rouge des erreurs du thème (champ en erreur, arrêt d'urgence) : gravure hors de la pièce ou sur le trou."""
    return theme_color("canvas_error", "#d32f2f")


def thin_color():
    """Ambre des avertissements, lisible sur le fond de l'aperçu."""
    return QColor(warning_color(theme_color("canvas", "#1a1d24").name()))


# Image raster composée d'une pièce, pour l'aperçu : la même pour toutes les pièces d'un lot qui partagent l'image
# (la clé ne dépend pas de la place de la pièce), calculée une fois, dans le fil de l'aperçu.
_RASTER_CACHE: OrderedDict = OrderedDict()
_RASTER_CACHE_MAX = 32
_RASTER_LOCK = threading.Lock()


def _raster_key(res):
    mx, my = ci.piece_origin(res)
    box = res.image_box
    rel = (round(box[0] - mx, 3), round(box[1] - my, 3), round(box[2], 3), round(box[3], 3)) if box else None
    contours = tuple(tuple((round(x - mx, 2), round(y - my, 2)) for x, y in poly) for poly in res.base_contours)
    return (res.image_path, rel, tuple(res.crop_px), res.brightness, res.contrast, hash(contours))


def composed_preview(res):
    """(QImage, largeur mm, hauteur mm) de la gravure raster de la pièce, ou None ; gardée en cache."""
    key = _raster_key(res)
    with _RASTER_LOCK:
        if key in _RASTER_CACHE:
            _RASTER_CACHE.move_to_end(key)
            return _RASTER_CACHE[key]
    try:
        composed = ci.compose_piece_raster(res, ppm=8.0)       # aperçu : pas besoin du plein ppm
    except Exception:
        log.warning("Dessous de verre : aperçu de l'image impossible", exc_info=True)
        composed = None
    value = None
    if composed is not None:
        pil_img, w_mm, h_mm = composed
        pil_img.thumbnail((900, 900))                          # fluide même avec une photo de 20 Mpx
        gray = pil_img.convert("L")
        qimg = QImage(gray.tobytes(), gray.width, gray.height, gray.width, QImage.Format.Format_Grayscale8).copy()
        value = (qimg, w_mm, h_mm)
    with _RASTER_LOCK:
        _RASTER_CACHE[key] = value
        while len(_RASTER_CACHE) > _RASTER_CACHE_MAX:
            _RASTER_CACHE.popitem(last=False)
    return value


def _thin_overlay(piece, color):
    """QImage de la couleur `color` (transparente ailleurs) de la matière trop fine de la pièce, ou None."""
    found = cg.thin_material(piece)
    if found is None:
        return None
    mask, _ppm = found
    import numpy as np
    rgba = np.zeros(mask.shape + (4,), np.uint8)
    rgba[mask > 0] = (color.red(), color.green(), color.blue(), 230)
    h, w = mask.shape
    return QImage(rgba.tobytes(), w, h, 4 * w, QImage.Format.Format_RGBA8888).copy()


def _mm_path(polys):
    """QPainterPath des contours, en mm (Y vers le haut), règle pair-impair."""
    return _poly_path(polys, lambda x, y: (x, y))


def outside_path(piece):
    """Gravure de la pièce hors de sa découpe ou sur son trou (zone rouge de l'aperçu), en mm ; None s'il n'y en a
    pas. Calculée seulement quand un avertissement le dit (texte qui dépasse, qui touche le trou)."""
    codes = {w.split(":", 1)[0] for w in piece.warnings}
    if not piece.text_contours or not codes & {"text_overflow", "text_hole_overlap"}:
        return None
    text = _mm_path(piece.text_contours)
    out = text.subtracted(_mm_path(piece.base_contours[:1]))
    if len(piece.base_contours) > 1:
        out = out.united(text.intersected(_mm_path(piece.base_contours[1:])))
    return None if out.isEmpty() else out


def _poly_path(polys, to_screen):
    path = QPainterPath()
    path.setFillRule(Qt.FillRule.OddEvenFill)
    for poly in polys or []:
        if len(poly) < 2:
            continue
        path.moveTo(*to_screen(*poly[0]))
        for pt in poly[1:]:
            path.lineTo(*to_screen(*pt))
        path.closeSubpath()
    return path


class CoasterPreview(ZoomablePreview):
    """Aperçu Plan : plaque, texte, art vectoriel, image (filigrane), gravure hors de la pièce (rouge) et matière trop
    fine (ambre). Se zoome (molette, glisser, double-clic) ; le cadre englobe aussi ce qui dépasse."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.result = None
        self.thin = None               # QImage de la matière trop fine de la première pièce
        self.outside = []              # QPainterPath (mm) de la gravure hors de chaque pièce
        self._thumb = (None, None)     # (path, QImage)
        self.setMinimumSize(280, 280)

    def set_result(self, result, thin=None, outside=()):
        self.result = result
        self.thin = thin
        self.outside = [path for path in outside if path is not None]
        self.update()

    def _thumbnail(self, path: str):
        if not path:
            return None
        cached_path, img = self._thumb
        if cached_path == path and img is not None and not img.isNull():
            return img
        image = QImage(path)
        if image.isNull():
            self._thumb = (path, None)
            return None
        if max(image.width(), image.height()) > 800:
            image = image.scaled(800, 800, Qt.AspectRatioMode.KeepAspectRatio,
                                 Qt.TransformationMode.SmoothTransformation)
        self._thumb = (path, image)
        return image

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        background = theme_color("canvas", "#1a1d24")      # fond du thème, comme la boule et le porte-clés
        p.fillRect(self.rect(), background)
        if self.result is None:
            p.setPen(self.palette().color(QPalette.ColorRole.PlaceholderText))
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, tr("coaster.preview_empty"))
            return

        pieces = self.result.pieces or [self.result]
        frame = QRectF(0.0, 0.0, max(self.result.width or 1.0, 1e-3), max(self.result.height or 1.0, 1e-3))
        for path in self.outside:
            frame = frame.united(path.boundingRect())          # le texte qui dépasse reste visible
        x0, y1 = frame.left(), frame.bottom()           # QRectF en mm : bottom() = Y le plus grand
        margin = 16
        scale = min((self.width() - 2 * margin) / frame.width(), (self.height() - 2 * margin) / frame.height())
        scale *= self.zoom
        ox = (self.width() - frame.width() * scale) / 2 + self.pan.x() - x0 * scale
        oy = (self.height() - frame.height() * scale) / 2 + self.pan.y()
        frame_pen = QPen(self.palette().color(QPalette.ColorRole.Highlight), 1.2, Qt.PenStyle.DashLine)

        def to_screen(x, y):
            return ox + x * scale, oy + (y1 - y) * scale

        def draw_polys(polys, pen, brush=None):
            p.setPen(pen)
            p.setBrush(brush if brush is not None else Qt.BrushStyle.NoBrush)
            p.drawPath(_poly_path(polys, to_screen))      # pair-impair : l'intérieur des O reste vide

        def box_rect(bx, by, bw, bh):
            left, top = to_screen(bx, by + bh)
            return QRectF(left, top, bw * scale, bh * scale)

        def draw_image_on(res, clip_path):
            if not res.image_path:
                return
            if res.engrave == "raster":
                composed = composed_preview(res)       # même composition que la gravure (WYSIWYG)
                if composed is not None:
                    qimg, w_mm, h_mm = composed
                    mx, my = ci.piece_origin(res)
                    p.save()
                    p.setClipPath(clip_path, Qt.ClipOperation.IntersectClip)
                    p.setOpacity(0.9)
                    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
                    p.drawImage(box_rect(mx, my, w_mm, h_mm), qimg)
                    p.restore()
                    if res.image_box:
                        p.setBrush(Qt.BrushStyle.NoBrush)
                        p.setPen(frame_pen)
                        p.drawRect(box_rect(*res.image_box))
                    return
            if not res.image_box:
                return
            target = box_rect(*res.image_box)
            thumb = self._thumbnail(res.image_path)
            if thumb is not None:
                p.save()
                p.setClipPath(clip_path, Qt.ClipOperation.IntersectClip)
                p.setOpacity(0.85)
                p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
                p.drawImage(target, thumb)
                p.restore()
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(frame_pen)
            p.drawRect(target)

        for res in pieces:
            base = res.base_contours or []
            clip = _poly_path(base, to_screen)
            draw_polys(base[:1], QPen(WOOD_EDGE, 1.5), WOOD)
            if len(base) > 1:
                draw_polys(base[1:], QPen(background, 1.0), background)     # trous : le fond se voit
            draw_image_on(res, clip)
            draw_polys(res.art_contours, QPen(ENGRAVE, 0.8), ENGRAVE)
            draw_polys(res.text_contours, QPen(ENGRAVE, 0.9), ENGRAVE)
            if self.thin is not None and base:
                mx, my = ci.piece_origin(res)
                p.drawImage(box_rect(mx, my, res.width, res.height), self.thin)
        if self.outside:
            p.save()
            p.setTransform(QTransform(scale, 0.0, 0.0, -scale, ox, oy + y1 * scale))     # mm -> écran
            for path in self.outside:
                p.fillPath(path, outside_color())
            p.restore()


class SeriesPreview(QWidget):
    """Aperçu Série : la feuille (et les suivantes) avec le rangement réel de l'import."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.plan = None
        self.setMinimumSize(280, 280)

    def set_plan(self, plan):
        self.plan = plan
        self.update()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        background = theme_color("canvas", "#1a1d24")
        p.fillRect(self.rect(), background)
        plan = self.plan
        if plan is None:
            p.setPen(self.palette().color(QPalette.ColorRole.PlaceholderText))
            p.drawText(self.rect().adjusted(12, 0, -12, 0), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap,
                       tr("coaster.series.none"))
            return
        from .sheet import SHEET_SPACING_MM
        sw, sh = plan.sheet_size
        k = max(1, len(plan.sheets))
        total_w = k * sw + (k - 1) * SHEET_SPACING_MM
        margin = 12
        scale = min((self.width() - 2 * margin) / total_w, (self.height() - 2 * margin) / sh)
        ox = (self.width() - total_w * scale) / 2
        oy = (self.height() - sh * scale) / 2
        x_shift, y_shift = plan.origin           # repère du résultat -> repère de la 1re feuille

        def to_screen(x, y):
            return ox + (x + x_shift) * scale, oy + (sh - (y + y_shift)) * scale

        p.setPen(QPen(self.palette().color(QPalette.ColorRole.Mid), 1.0))
        p.setBrush(self.palette().color(QPalette.ColorRole.Base))
        for i in range(k):
            p.drawRect(QRectF(ox + i * (sw + SHEET_SPACING_MM) * scale, oy, sw * scale, sh * scale))
        for piece in plan.result.pieces:
            for polys, pen, brush in ((piece.base_contours[:1], QPen(WOOD_EDGE, 1.0), WOOD),
                                      (piece.base_contours[1:], QPen(WOOD_EDGE, 0.8), background),
                                      (piece.text_contours + piece.art_contours, Qt.PenStyle.NoPen, ENGRAVE)):
                p.setPen(pen)
                p.setBrush(brush)
                p.drawPath(_poly_path(polys, to_screen))      # pair-impair : l'intérieur des O reste vide


DEFAULT_SETTINGS = {
    "settings_version": cg.SETTINGS_VERSION,
    "shape": "circle",
    "size_mm": 90.0,
    "corner_mm": 8.0,
    "border": "smooth",
    "border_depth_mm": 3.0,
    "border_count": 24,
    "hole": False,
    "hole_d": 5.0,
    "hole_position": "edge",
    "source": "text",  # text | image | both
    "text": "",
    "font": TEXT_FONT,
    "bold": True,
    "italic": False,
    "text_height_mm": 8.5,
    "shrink_text": True,
    "letter_spacing": 100.0,
    "text_offset_x_mm": 0.0,
    "text_offset_y_mm": 0.0,
    "text_rotation_deg": 0.0,
    "text_batch": True,
    "copies": 1,
    "gap_mm": 2.0,
    "image_path": "",
    "image_height_mm": 40.0,
    "image_engrave": "raster",
    "raster_algo": "",
    "image_brightness": 0,
    "image_contrast": 0,
    "image_offset_x_mm": 0.0,
    "image_offset_y_mm": 0.0,
    "image_fit_inside": False,
}


class _Alert(QFrame):
    """Alerte sous une rubrique : ce qui ne va pas (ambre du thème) et, quand la correction est simple, le bouton qui
    la fait. Ligne pleine largeur de `form`, cachée sans alerte."""

    def __init__(self, form):
        super().__init__()
        self.setFrameShape(QFrame.Shape.StyledPanel)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 4, 6, 4)
        self.label = QLabel()
        self.label.setWordWrap(True)
        self.label.setProperty("warning", True)
        self.button = QPushButton()
        self._fix = None
        self.button.clicked.connect(lambda: self._fix and self._fix())
        layout.addWidget(self.label)
        layout.addWidget(self.button, 0, Qt.AlignmentFlag.AlignRight)
        self._form = form
        form.addRow(self)
        self.show_alert([])

    def show_alert(self, lines, fix=None):
        """`lines` : textes de l'alerte ([] : cachée) ; `fix` : (texte du bouton, fonction) ou None."""
        self.label.setText("\n".join(lines))
        self._fix = fix[1] if fix else None
        self.button.setText(fix[0] if fix else "")
        self.button.setVisible(fix is not None)
        self._form.setRowVisible(self, bool(lines))


class CoasterGeneratorDialog(QDialog):
    def __init__(self, parent=None, layers=None, saved_settings=None, job_offset=None, sheet=None):
        super().__init__(parent)
        # Pas de boutons à elle : « Importer » (« Poser 6 dessous »), « Réinitialiser » et l'erreur sont dans le pied
        # de la fenêtre des générateurs, qui lit page_state. Pas de taille à elle non plus : la fenêtre la donne.
        self.page_state = PageState(self)
        self._error_text = ""
        self.setWindowTitle(tr("coaster.title"))
        self.layers = layers or []
        saved = {**DEFAULT_SETTINGS, **cg.migrate_settings(saved_settings, TEXT_FONT)}
        self._has_job_offset = job_offset is not None
        jx, jy = (job_offset if job_offset is not None else (0.0, 0.0))
        sheet_w, sheet_h = sheet or DEFAULT_SHEET
        self._sliders = {}                     # champ -> (curseur, crans par unité) : bornes qui suivent la taille

        root = QHBoxLayout(self)
        column = QVBoxLayout()
        self._forms = []
        self.group_shape, form = self._group(column, "coaster.group_shape")

        # Forme et taille. Champs aux bornes de la validation : leur maximum suit la taille (_update_bounds).
        self.combo_shape = self._choices(cg.SHAPES, "coaster.shape.", saved.get("shape"))
        form.addRow(tr("coaster.shape"), self.combo_shape)

        self.spin_size = self._spin(cg.SIZE_MIN_MM, cg.SIZE_MAX_MM, saved.get("size_mm", 90.0), " mm")
        form.addRow(tr("coaster.size"), self._slider(self.spin_size, 1))

        self.spin_corner = self._spin(0.0, cg.corner_max(cg.SIZE_MAX_MM), saved.get("corner_mm", 8.0), " mm")
        form.addRow(tr("coaster.corner"), self.spin_corner)

        self.combo_border = self._choices(cg.BORDERS, "coaster.border.", saved.get("border"))
        form.addRow(tr("coaster.border"), self.combo_border)

        self.spin_border_depth = self._spin(0.5, cg.border_depth_max(cg.SIZE_MAX_MM),
                                            saved.get("border_depth_mm", 3.0), " mm")
        form.addRow(tr("coaster.border_depth"), self._slider(self.spin_border_depth, 10))

        self.spin_border_count = int_spin(cg.BORDER_COUNT_MIN, cg.BORDER_COUNT_MAX, int(saved.get("border_count", 24)))
        form.addRow(tr("coaster.border_count"), self._slider(self.spin_border_count, 1))

        # Trou : aucun, au bord, au centre (réglages « hole » et « hole_position » gardés tels quels)
        self._hole_position = saved.get("hole_position", "edge")
        self.combo_hole = self._choices(("none",) + tuple(reversed(cg.HOLE_POSITIONS)), "coaster.hole_pos.",
                                        self._hole_position if saved.get("hole") else "none")
        form.addRow(tr("coaster.hole"), self.combo_hole)
        self.spin_hole_d = self._spin(cg.HOLE_D_MIN_MM, cg.hole_d_max(cg.SIZE_MAX_MM), saved.get("hole_d", 5.0), " mm")
        form.addRow(tr("coaster.hole_d"), self.spin_hole_d)
        self.alert_shape = _Alert(form)

        # Contenu
        group_content, form = self._group(column, "coaster.group_content")
        self.combo_source = self._choices(("text", "image", "both"), "coaster.source_", saved.get("source"))
        form.addRow(tr("coaster.source"), self.combo_source)

        self.group_text, form = self._group(column, "coaster.group_text")
        self.edit_text = QPlainTextEdit(saved.get("text", ""))
        self.edit_text.setPlaceholderText(tr("coaster.text_placeholder_batch"))
        self.edit_text.setToolTip(tr("coaster.text_tip"))
        # 3 lignes visibles. Par la feuille de style : le min-height du thème remplacerait un setFixedHeight, et la
        # colonne qui défile ramène chaque champ à sa hauteur minimale.
        lines = round(3 * self.edit_text.fontMetrics().lineSpacing() + 2 * self.edit_text.document().documentMargin())
        self.edit_text.setStyleSheet(f"QPlainTextEdit {{ min-height: {lines}px; max-height: {lines}px; }}")
        self.btn_csv = QPushButton(tr("csv.button"))      # à côté du champ, comme la boule : une ligne de moins
        self.btn_csv.setToolTip(tr("csv.button_tip"))
        self.btn_csv.clicked.connect(self._import_csv)
        text_row = self._row(self.edit_text, self.btn_csv, stretch=False)
        text_row.layout().setAlignment(self.btn_csv, Qt.AlignmentFlag.AlignTop)
        form.addRow(tr("coaster.text"), text_row)

        self.combo_font = FontComboBox()
        self.combo_font.setCurrentFont(QFont(saved.get("font", TEXT_FONT)))
        self.chk_bold = QCheckBox(tr("coaster.bold"))
        self.chk_bold.setChecked(saved.get("bold", True))
        self.chk_italic = QCheckBox(tr("coaster.italic"))
        self.chk_italic.setChecked(saved.get("italic", False))
        form.addRow(tr("coaster.font"), self._row(self.combo_font, self.chk_bold, self.chk_italic, stretch=False))

        self.spin_text_h = self._spin(cg.TEXT_HEIGHT_MIN_MM, cg.text_height_max(cg.SIZE_MAX_MM),
                                      saved.get("text_height_mm", 8.5), " mm")
        self.spin_text_h.setToolTip(tr("coaster.text_height_tip"))
        form.addRow(tr("coaster.text_height"), self._slider(self.spin_text_h, 10))

        self.chk_shrink = QCheckBox(tr("coaster.shrink_text"))
        self.chk_shrink.setChecked(bool(saved.get("shrink_text", True)))
        self.chk_shrink.setToolTip(tr("coaster.shrink_text_tip"))
        form.addRow("", self.chk_shrink)

        # Espacement, décalages et rotation : rarement changés, repliés sauf s'ils ne sont pas à leur valeur par défaut
        more_text = self._more(form, saved, ("letter_spacing", "text_offset_x_mm", "text_offset_y_mm",
                                             "text_rotation_deg"))
        self.spin_spacing = self._spin(50.0, 200.0, saved.get("letter_spacing", 100.0), " %")
        more_text.addRow(tr("coaster.letter_spacing"), self.spin_spacing)
        self.spin_text_ox = self._spin(-80.0, 80.0, saved.get("text_offset_x_mm", 0.0), " mm")
        more_text.addRow(tr("coaster.text_offset_x"), self.spin_text_ox)
        self.spin_text_oy = self._spin(-80.0, 80.0, saved.get("text_offset_y_mm", 0.0), " mm")
        more_text.addRow(tr("coaster.text_offset_y"), self.spin_text_oy)
        self.spin_text_rot = self._spin(-180.0, 180.0, saved.get("text_rotation_deg", 0.0), " °")
        more_text.addRow(tr("coaster.text_rotation"), self.spin_text_rot)
        self.alert_text = _Alert(form)

        # Image
        self.group_image, form = self._group(column, "coaster.group_image")
        self.edit_image = QLineEdit(saved.get("image_path", ""))
        self.edit_image.setPlaceholderText(tr("coaster.image_placeholder"))
        self.btn_image = QPushButton(tr("coaster.image_browse"))
        self.btn_image.clicked.connect(self._browse_image)
        self.image_box = self._row(self.edit_image, self.btn_image, stretch=False)
        form.addRow(tr("coaster.image_file"), self.image_box)

        self.spin_image_h = self._spin(ci.IMAGE_HEIGHT_MIN_MM, ci.IMAGE_HEIGHT_MAX_MM,
                                       saved.get("image_height_mm", 40.0), " mm")
        self.spin_image_h.setToolTip(tr("coaster.image_height_tip"))
        form.addRow(tr("coaster.image_height"), self._slider(self.spin_image_h, 1))

        self.combo_engrave = self._choices(("vector", "raster", "none"), "coaster.engrave_", saved.get("image_engrave"))
        form.addRow(tr("coaster.image_engrave"), self.combo_engrave)

        self.combo_algo = QComboBox()
        self.combo_algo.addItem(tr("gen.raster_algo.default"), "")
        from laser_studio.plugin_api import dithering
        for name in dithering.ALGORITHMS:
            self.combo_algo.addItem(dithering.algorithm_label(name), name)
        self._select(self.combo_algo, saved.get("raster_algo", ""))
        self.combo_algo.setToolTip(tr("gen.raster_algo.tip"))
        form.addRow(tr("gen.raster_algo"), self.combo_algo)

        self.chk_fit_inside = QCheckBox(tr("coaster.image_fit_inside"))
        self.chk_fit_inside.setChecked(bool(saved.get("image_fit_inside", False)))
        self.chk_fit_inside.setToolTip(tr("coaster.image_fit_inside_tip"))
        form.addRow("", self.chk_fit_inside)

        more_image = self._more(form, saved, ("image_brightness", "image_contrast", "image_offset_x_mm",
                                              "image_offset_y_mm"))
        self.spin_brightness = self._spin(-100, 100, saved.get("image_brightness", 0), "", decimals=0)
        self.spin_brightness.setToolTip(tr("gen.brightness_tip"))
        more_image.addRow(tr("gen.brightness"), self.spin_brightness)
        self.spin_contrast = self._spin(-100, 100, saved.get("image_contrast", 0), "", decimals=0)
        self.spin_contrast.setToolTip(tr("gen.contrast_tip"))
        more_image.addRow(tr("gen.contrast"), self.spin_contrast)
        self.spin_off_x = self._spin(-ci.OFFSET_MAX_MM, ci.OFFSET_MAX_MM, saved.get("image_offset_x_mm", 0.0), " mm")
        self.spin_off_y = self._spin(-ci.OFFSET_MAX_MM, ci.OFFSET_MAX_MM, saved.get("image_offset_y_mm", 0.0), " mm")
        more_image.addRow(tr("coaster.offset_x"), self.spin_off_x)
        more_image.addRow(tr("coaster.offset_y"), self.spin_off_y)
        self.alert_image = _Alert(form)

        # Série : un seul endroit pour le lot (une ligne = un dessous), les exemplaires, les modèles, la feuille
        self._sheet = []
        self.series = Section(tr("coaster.series"), expanded=int(saved.get("copies", 1) or 1) > 1)
        series_form = self.series.form
        self.chk_text_batch = QCheckBox(tr("coaster.text_batch"))
        self.chk_text_batch.setChecked(bool(saved.get("text_batch", True)))
        self.chk_text_batch.setToolTip(tr("coaster.text_batch_tip"))
        series_form.addRow("", self.chk_text_batch)
        self.spin_copies = int_spin(1, 50, int(saved.get("copies", 1) or 1))
        self.spin_copies.setPrefix("× ")
        self.spin_copies.setToolTip(tr("coaster.sheet.copies_tip"))
        series_form.addRow(tr("coaster.series.copies"), self.spin_copies)
        models = QWidget()
        models_col = QVBoxLayout(models)
        models_col.setContentsMargins(0, 0, 0, 0)
        self.btn_sheet_add = QPushButton(tr("coaster.sheet.add_btn"))
        self.btn_sheet_add.setToolTip(tr("coaster.sheet_tip"))
        self.btn_sheet_add.clicked.connect(self._sheet_add)
        models_col.addWidget(self.btn_sheet_add)
        self.list_sheet = QListWidget()
        self.list_sheet.setMaximumHeight(96)
        models_col.addWidget(self.list_sheet)
        list_row = QHBoxLayout()
        self.btn_sheet_remove = QPushButton(tr("coaster.sheet.remove"))
        self.btn_sheet_remove.clicked.connect(self._sheet_remove)
        self.btn_sheet_clear = QPushButton(tr("coaster.sheet.clear_btn"))
        self.btn_sheet_clear.clicked.connect(self._sheet_clear)
        list_row.addWidget(self.btn_sheet_remove)
        list_row.addWidget(self.btn_sheet_clear)
        models_col.addLayout(list_row)
        series_form.addRow(tr("coaster.series.models"), models)
        sheet_row = QWidget()
        sheet_l = QHBoxLayout(sheet_row)
        sheet_l.setContentsMargins(0, 0, 0, 0)
        self.spin_sheet_w = self._spin(50.0, 3000.0, sheet_w, "", decimals=0)
        self.spin_sheet_h = self._spin(50.0, 3000.0, sheet_h, "", decimals=0)
        sheet_l.addWidget(self.spin_sheet_w)
        sheet_l.addWidget(QLabel("×"))
        sheet_l.addWidget(self.spin_sheet_h)
        series_form.addRow(tr("coaster.series.sheet"), sheet_row)
        self.spin_gap = self._spin(0.5, 20.0, float(saved.get("gap_mm", 2.0)), "")
        self.spin_gap.setToolTip(tr("coaster.sheet.gap_tip"))
        series_form.addRow(tr("coaster.series.gap"), self.spin_gap)
        column.addWidget(self.series)

        # Calques
        group_layers, form = self._group(column, "coaster.group_layers")
        self.combo_cut_layer = LayerPicker(self.layers, "cut")
        self.combo_engrave_layer = LayerPicker(self.layers, "engrave")
        form.addRow(tr("coaster.cut_layer"), self.combo_cut_layer)
        form.addRow(tr("coaster.engrave_layer"), self.combo_engrave_layer)

        if self._has_job_offset:
            self.spin_job_x = self._spin(-500.0, 500.0, float(jx), " mm")
            self.spin_job_y = self._spin(-500.0, 500.0, float(jy), " mm")
            form.addRow(tr("coaster.job_x"), self.spin_job_x)
            form.addRow(tr("coaster.job_y"), self.spin_job_y)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        column.addStretch()
        form_host = QWidget()
        form_host.setLayout(column)
        scroll.setWidget(form_host)
        fit_scroll_width(scroll)

        # Aperçu Plan (zone commune : légende, zoom, ligne d'état) / 3D / Série
        self.preview = CoasterPreview()
        self.pane = PreviewPane(self.preview, self._legend(), tr("coaster.zoom_fit"), self)
        self.panel_3d = Plate3DPanel(saved)
        self.series_preview = SeriesPreview()
        self.tabs_preview = QTabWidget()
        self.tabs_preview.addTab(self.pane, tr("plate3d.tab_plan"))
        self.tabs_preview.addTab(self.panel_3d, tr("plate3d.tab_3d"))
        self.tabs_preview.addTab(self.series_preview, tr("coaster.series.tab"))

        root.addWidget(scroll, 1)
        root.addWidget(self.tabs_preview, 1)

        self._dirty_3d = True
        self._last_result = None
        self._last_plan = None
        self._status = ""

        # Calcul de l'aperçu hors du fil de l'interface ; « Calcul… » s'il dure
        self._worker = BackgroundPreview(self._prepare_preview, self._show_preview, 150, self)
        self.pane.follow(self._worker)
        self.pane.busy_shown.connect(
            lambda busy: busy and self.page_state.update(status=tr("coaster.computing"), level="busy"))
        self.tabs_preview.currentChanged.connect(self._show_3d_if_needed)
        self.panel_3d.thickness_changed.connect(self._rebuild_3d)

        for w, sig in (
            (self.combo_shape, "currentIndexChanged"),
            (self.spin_size, "valueChanged"),
            (self.spin_corner, "valueChanged"),
            (self.combo_border, "currentIndexChanged"),
            (self.spin_border_depth, "valueChanged"),
            (self.spin_border_count, "valueChanged"),
            (self.combo_hole, "currentIndexChanged"),
            (self.spin_hole_d, "valueChanged"),
            (self.combo_source, "currentIndexChanged"),
            (self.edit_text, "textChanged"),
            (self.combo_font, "currentFontChanged"),
            (self.chk_bold, "toggled"),
            (self.chk_italic, "toggled"),
            (self.spin_text_h, "valueChanged"),
            (self.chk_shrink, "toggled"),
            (self.spin_spacing, "valueChanged"),
            (self.spin_text_ox, "valueChanged"),
            (self.spin_text_oy, "valueChanged"),
            (self.spin_text_rot, "valueChanged"),
            (self.chk_text_batch, "toggled"),
            (self.edit_image, "textChanged"),
            (self.spin_image_h, "valueChanged"),
            (self.combo_engrave, "currentIndexChanged"),
            (self.combo_algo, "currentIndexChanged"),
            (self.spin_brightness, "valueChanged"),
            (self.spin_contrast, "valueChanged"),
            (self.spin_off_x, "valueChanged"),
            (self.spin_off_y, "valueChanged"),
            (self.chk_fit_inside, "toggled"),
            (self.spin_copies, "valueChanged"),
            (self.spin_sheet_w, "valueChanged"),
            (self.spin_sheet_h, "valueChanged"),
            (self.spin_gap, "valueChanged"),
        ):
            getattr(w, sig).connect(self._schedule)

        for w in (self.combo_shape, self.combo_border):
            w.currentIndexChanged.connect(self._update_bounds)
        for w in (self.spin_size, self.spin_corner, self.spin_border_depth):
            w.valueChanged.connect(self._update_bounds)
        self._prev_source = self._source()
        self.combo_source.currentIndexChanged.connect(self._on_source_changed)
        self.combo_source.currentIndexChanged.connect(self._update_visibility)
        self.combo_shape.currentIndexChanged.connect(self._update_visibility)
        self.combo_border.currentIndexChanged.connect(self._update_visibility)
        self.combo_engrave.currentIndexChanged.connect(self._update_visibility)
        self.combo_hole.currentIndexChanged.connect(self._update_visibility)
        self._update_bounds()
        self._update_visibility()
        self._refresh_sheet()
        self._worker.run_now()                 # la fenêtre s'ouvre sans attendre le calcul

    @staticmethod
    def _spin(lo, hi, value, suffix, decimals=1):
        return double_spin(lo, hi, value, decimals, suffix=suffix or "")

    def _choices(self, keys, prefix, current):
        """Choix en boutons côte à côte (textes `<prefix><clé>`), `current` coché s'il existe."""
        buttons = ChoiceButtons()
        for key in keys:
            buttons.addItem(tr(f"{prefix}{key}"), key)
        self._select(buttons, current)
        return buttons

    def _slider(self, spin, scale):
        """Champ avec son curseur (with_slider) ; le curseur suit les bornes posées par _set_maximum."""
        row = with_slider(spin, scale)
        self._sliders[spin] = (row.findChild(QSlider), scale)
        return row

    def _set_maximum(self, spin, value):
        spin.setMaximum(value)
        if spin in self._sliders:
            slider, scale = self._sliders[spin]
            slider.setMaximum(round(spin.maximum() * scale))

    @staticmethod
    def _row(*widgets, stretch=True):
        """Plusieurs champs sur une ligne du formulaire (le premier prend la place s'il n'y a pas de ressort)."""
        box = QWidget()
        row = QHBoxLayout(box)
        row.setContentsMargins(0, 0, 0, 0)
        for i, widget in enumerate(widgets):
            row.addWidget(widget, 0 if stretch or i else 1)
        if stretch:
            row.addStretch(1)
        return box

    def _more(self, form, saved, keys):
        """Sous-section repliable « Plus de réglages » au bas de `form` ; dépliée si un de ces réglages enregistrés
        n'est pas à sa valeur par défaut (on ne cache pas un décalage en cours). Renvoie son formulaire."""
        changed = any(saved.get(key, DEFAULT_SETTINGS[key]) != DEFAULT_SETTINGS[key] for key in keys)
        section = Section(tr("coaster.more"), expanded=changed)
        self._forms.append(section.form)
        form.addRow(section)
        return section.form

    def _legend(self, outside=False, thin=False):
        items = [(WOOD.name(), tr("coaster.legend.cut")), (ENGRAVE.name(), tr("coaster.legend.engrave"))]
        if outside:
            items.append((outside_color().name(), tr("coaster.legend.outside")))
        if thin:
            items.append((thin_color().name(), tr("coaster.legend.thin")))
        return items

    def _import_csv(self):
        names = import_names(self)
        if names:
            self.edit_text.setPlainText("\n".join(names))

    @staticmethod
    def _select(combo, data):
        idx = combo.findData(data)
        if idx >= 0:
            combo.setCurrentIndex(idx)

    def _schedule(self, *_args):
        self._worker.schedule()

    def preview_busy(self):
        """Vrai tant qu'un calcul de l'aperçu attend ou tourne (tests)."""
        return self._worker.busy()

    def _update_bounds(self, *_args):
        """Maximum de chaque champ = celui de la validation pour la taille, la forme et la profondeur choisies : le
        champ s'arrête là où la pièce tient (nombre de motifs qui ne cassent pas, trou, coin, texte)."""
        size = self.spin_size.value()

        def floor1(value):
            return math.floor(value * 10.0 + 1e-6) / 10.0

        self.spin_corner.setMaximum(floor1(cg.corner_max(size)))
        self._set_maximum(self.spin_border_depth, floor1(cg.border_depth_max(size)))
        self.spin_hole_d.setMaximum(floor1(cg.hole_d_max(size)))
        self._set_maximum(self.spin_text_h, cg.text_height_max(size))
        self._set_maximum(self.spin_border_count, cg.max_border_count(
            self.combo_shape.currentData(), size, self.spin_corner.value(), self.combo_border.currentData(),
            self.spin_border_depth.value()))

    def _on_source_changed(self, *_args):
        """Du texte seul vers l'image ou texte+image → gravure raster par défaut. Passer de l'image à
        texte+image (ou l'inverse) garde le mode choisi."""
        previous, src = self._prev_source, self._source()
        self._prev_source = src
        if previous == "text" and src in ("image", "both"):
            idx = self.combo_engrave.findData("raster")
            if idx >= 0:
                self.combo_engrave.setCurrentIndex(idx)

    def _group(self, column, key):
        """Cadre titré (comme la guirlande) et son formulaire, ajoutés à la colonne des réglages."""
        group = QGroupBox(tr(key))
        form = QFormLayout(group)
        self._forms.append(form)
        column.addWidget(group)
        return group, form

    def _show_rows(self, widgets, visible):
        """Une option sans effet dans le choix en cours est cachée, avec son libellé."""
        for w in widgets:
            # Le widget lui-même, ou la ligne qui le porte (champ avec son curseur)
            while w is not None and not any(f.getWidgetPosition(w)[0] >= 0 for f in self._forms):
                w = w.parentWidget()
            if w is None:
                continue
            form = next(f for f in self._forms if f.getWidgetPosition(w)[0] >= 0)
            form.setRowVisible(w, visible)

    def _update_visibility(self):
        self._show_rows((self.spin_corner,), self.combo_shape.currentData() == "rounded_square")
        self._show_rows((self.spin_border_depth, self.spin_border_count), self.combo_border.currentData() != "smooth")
        self._show_rows((self.spin_hole_d,), self.combo_hole.currentData() != "none")
        src = self.combo_source.currentData()
        want_text = src in ("text", "both")
        want_image = src in ("image", "both")
        self.group_text.setVisible(want_text)
        self.series.form.setRowVisible(self.chk_text_batch, want_text)
        self.group_image.setVisible(want_image)
        self._show_rows((self.combo_algo,), self.combo_engrave.currentData() == "raster")

    # -- série

    def _entry_label(self, image_params):
        path = image_params.image_path if image_params is not None else ""
        return os.path.basename(path) if path else (self.edit_text.toPlainText().strip().replace("\n", ", ") or "?")

    def _current_entry(self):
        from .sheet import SheetEntry
        try:
            family, bold, italic = self.font_options()
            result = cg.build_coaster(self.params(), family, bold, italic)
        except cg.CoasterError:
            return None
        return SheetEntry(self._entry_label(self._image_params()), result, self.spin_copies.value())

    def _sheet_add(self):
        entry = self._current_entry()
        if entry is not None:
            self._sheet.append(entry)
            self._refresh_sheet()
            self._schedule()

    def _sheet_remove(self):
        row = self.list_sheet.currentRow()
        if 0 <= row < len(self._sheet):
            del self._sheet[row]
            self._refresh_sheet()
            self._schedule()

    def _sheet_clear(self):
        self._sheet.clear()
        self._refresh_sheet()
        self._schedule()

    def _refresh_sheet(self):
        self.list_sheet.clear()
        for entry in self._sheet:
            self.list_sheet.addItem(f"{entry.label}  × {entry.copies}")
        has = bool(self._sheet)
        self.list_sheet.setVisible(has)
        self.btn_sheet_remove.setVisible(has)
        self.btn_sheet_clear.setVisible(has)
        self._sync_ok_for_sheet()

    def _sync_ok_for_sheet(self):
        """« Importer » dit « Poser 6 dessous » pour une série ; grisé sur une erreur des réglages, sauf si des modèles
        sont déjà dans la liste (ils ne dépendent pas des réglages affichés)."""
        plan = self._last_plan
        self.page_state.update(import_text=tr("coaster.series.place").format(n=plan.placed) if plan else "",
                               ready=bool(self._sheet) or not self._error_text)

    def _series_status(self, plan):
        """Ligne d'état de la série, avant l'import : combien de dessous, sur combien de feuilles, ce qui ne tient
        pas."""
        if plan is None:
            return ""
        from .build import unplaced_text
        w, h = (f"{v:g}" for v in plan.sheet_size)
        if len(plan.sheets) > 1:
            text = tr("coaster.series.status_more").format(n=plan.placed, k=len(plan.sheets), w=w, h=h,
                                                           first=plan.sheets[0])
        else:
            text = tr("coaster.series.status_one").format(n=plan.placed, w=w, h=h)
        if plan.unplaced:
            text += " " + unplaced_text(plan.unplaced, *plan.sheet_size)
        return text

    def sheet_entries(self):
        """Modèles de la série, ou None pour un seul dessous : la liste, sinon les réglages affichés quand ils font
        plusieurs dessous (un par ligne) ou plusieurs exemplaires."""
        if self._sheet:
            return list(self._sheet)
        if self.spin_copies.value() > 1 or cg.batch_names(self.params()):
            entry = self._current_entry()
            return [entry] if entry is not None else None
        return None

    def sheet_gap(self):
        return self.spin_gap.value()

    def sheet_size(self):
        return self.spin_sheet_w.value(), self.spin_sheet_h.value()

    def _browse_image(self):
        from laser_studio.plugin_api import image_file_filter
        path, _ = QFileDialog.getOpenFileName(self, tr("image.open_title"), self.edit_image.text(),
                                              image_file_filter())
        if path:
            self.edit_image.setText(path)

    def cut_layer_id(self):
        return self.combo_cut_layer.currentData()

    def engrave_layer_id(self):
        return self.combo_engrave_layer.currentData()

    def job_offset(self):
        if not self._has_job_offset:
            return None
        return self.spin_job_x.value(), self.spin_job_y.value()

    def font_options(self):
        return self.combo_font.currentFont().family(), self.chk_bold.isChecked(), self.chk_italic.isChecked()

    def hole_position(self):
        """Position du trou choisie ; sans trou, la dernière choisie (gardée dans les réglages)."""
        position = self.combo_hole.currentData()
        if position != "none":
            self._hole_position = position
        return self._hole_position

    def _source(self):
        return self.combo_source.currentData()

    def _image_params(self):
        if self._source() not in ("image", "both"):
            return None
        return ci.ImageCoasterParams(
            image_path=self.edit_image.text().strip(),
            height_mm=self.spin_image_h.value(),
            engrave=self.combo_engrave.currentData(),
            offset_x_mm=self.spin_off_x.value(),
            offset_y_mm=self.spin_off_y.value(),
            fit_inside=self.chk_fit_inside.isChecked(),
            brightness=int(self.spin_brightness.value()),
            contrast=int(self.spin_contrast.value()),
        )

    def params(self) -> cg.CoasterParams:
        text = self.edit_text.toPlainText() if self._source() in ("text", "both") else ""
        return cg.CoasterParams(
            shape=self.combo_shape.currentData(),
            size_mm=self.spin_size.value(),
            corner_mm=self.spin_corner.value(),
            border=self.combo_border.currentData(),
            border_depth_mm=self.spin_border_depth.value(),
            border_count=self.spin_border_count.value(),
            hole=self.combo_hole.currentData() != "none",
            hole_d=self.spin_hole_d.value(),
            hole_position=self.hole_position(),
            text=text,
            text_height_mm=self.spin_text_h.value(),
            letter_spacing=self.spin_spacing.value(),
            text_offset_x_mm=self.spin_text_ox.value(),
            text_offset_y_mm=self.spin_text_oy.value(),
            text_rotation_deg=self.spin_text_rot.value(),
            text_batch=self.chk_text_batch.isChecked(),
            shrink_text=self.chk_shrink.isChecked(),
            image=self._image_params(),
        )

    def settings(self):
        return {
            "settings_version": cg.SETTINGS_VERSION,
            "shape": self.combo_shape.currentData(),
            "size_mm": self.spin_size.value(),
            "corner_mm": self.spin_corner.value(),
            "border": self.combo_border.currentData(),
            "border_depth_mm": self.spin_border_depth.value(),
            "border_count": self.spin_border_count.value(),
            "hole": self.combo_hole.currentData() != "none",
            "hole_d": self.spin_hole_d.value(),
            "hole_position": self.hole_position(),
            "source": self.combo_source.currentData(),
            "text": self.edit_text.toPlainText(),
            "font": self.combo_font.currentFont().family(),
            "bold": self.chk_bold.isChecked(),
            "italic": self.chk_italic.isChecked(),
            "text_height_mm": self.spin_text_h.value(),
            "shrink_text": self.chk_shrink.isChecked(),
            "letter_spacing": self.spin_spacing.value(),
            "text_offset_x_mm": self.spin_text_ox.value(),
            "text_offset_y_mm": self.spin_text_oy.value(),
            "text_rotation_deg": self.spin_text_rot.value(),
            "text_batch": self.chk_text_batch.isChecked(),
            "copies": self.spin_copies.value(),
            "gap_mm": self.spin_gap.value(),
            "image_path": self.edit_image.text(),
            "image_height_mm": self.spin_image_h.value(),
            "image_engrave": self.combo_engrave.currentData(),
            "raster_algo": self.combo_algo.currentData() or "",
            "image_brightness": int(self.spin_brightness.value()),
            "image_contrast": int(self.spin_contrast.value()),
            "image_offset_x_mm": self.spin_off_x.value(),
            "image_offset_y_mm": self.spin_off_y.value(),
            "image_fit_inside": self.chk_fit_inside.isChecked(),
            **self.panel_3d.settings(),
        }

    def reset_settings(self):
        """« Réinitialiser » (pied de la fenêtre des générateurs) : forme, texte, image et série par défaut. Les
        textes, le fichier image, les modèles de la série, la feuille et les calques restent."""
        d = DEFAULT_SETTINGS
        self._select(self.combo_shape, d["shape"])
        self.spin_size.setValue(d["size_mm"])
        self.spin_corner.setValue(d["corner_mm"])
        self._select(self.combo_border, d["border"])
        self.spin_border_depth.setValue(d["border_depth_mm"])
        self.spin_border_count.setValue(d["border_count"])

        self.spin_hole_d.setValue(d["hole_d"])
        self._hole_position = d["hole_position"]
        self._select(self.combo_hole, d["hole_position"] if d["hole"] else "none")
        self.spin_text_h.setValue(d["text_height_mm"])
        self.chk_shrink.setChecked(d["shrink_text"])
        self.spin_spacing.setValue(d["letter_spacing"])
        self.spin_text_ox.setValue(d["text_offset_x_mm"])
        self.spin_text_oy.setValue(d["text_offset_y_mm"])
        self.spin_text_rot.setValue(d["text_rotation_deg"])
        self.chk_text_batch.setChecked(d["text_batch"])
        self.combo_font.setCurrentFont(QFont(d["font"]))
        self.chk_bold.setChecked(d["bold"])
        self.chk_italic.setChecked(d["italic"])
        self.spin_copies.setValue(d["copies"])
        self.spin_gap.setValue(d["gap_mm"])
        self.spin_image_h.setValue(d["image_height_mm"])
        self._select(self.combo_engrave, d["image_engrave"])
        self._select(self.combo_algo, d["raster_algo"])
        self.spin_brightness.setValue(d["image_brightness"])
        self.spin_contrast.setValue(d["image_contrast"])
        self.spin_off_x.setValue(d["image_offset_x_mm"])
        self.spin_off_y.setValue(d["image_offset_y_mm"])
        self.chk_fit_inside.setChecked(d["image_fit_inside"])
        self._update_visibility()
        self._worker.run_now()

    # -- aperçu (fil à part)

    def _prepare_preview(self):
        """Dans le fil de l'interface : lit les réglages, renvoie le calcul à faire dans le fil de l'aperçu."""
        params, font = self.params(), self.font_options()
        models = list(self._sheet)
        copies, label = self.spin_copies.value(), self._entry_label(params.image)
        sheet, gap = self.sheet_size(), self.spin_gap.value()
        thin_rgb = thin_color()

        def job():
            from .sheet import SheetEntry, SheetError, build_sheet
            result = cg.build_coaster(params, *font)
            pieces = result.pieces or [result]
            for piece in pieces:
                if piece.engrave == "raster":
                    composed_preview(piece)                    # image composée ici, pas au dessin
            thin = _thin_overlay(pieces[0], thin_rgb) if params.border != "smooth" else None
            sturdy = cg.sturdy_border_count(params) if thin is not None else None     # « Passer à N motifs »
            outside = [outside_path(piece) for piece in pieces]
            entries = models or ([SheetEntry(label, result, copies)] if copies > 1 or result.pieces else [])
            plan, sheet_error = None, None
            if entries:
                try:
                    plan = build_sheet(entries, *sheet, gap, compose=False)
                except SheetError as e:
                    sheet_error = e
            return result, thin, sturdy, outside, params.shape, plan, sheet_error

        return job

    def _show_preview(self, value, error):
        if error is not None:
            if isinstance(error, cg.CoasterError):
                msg = generator_error_text("coaster", error)
            else:
                log.warning("Dessous de verre : aperçu impossible", exc_info=error)
                msg = str(error)
            self.preview.set_result(None)
            self.series_preview.set_plan(None)
            self._last_result = self._last_plan = None
            self.pane.size_label.clear()
            for alert in (self.alert_shape, self.alert_text, self.alert_image):
                alert.show_alert([])
            self.panel_3d.set_message(msg)
            self._show_error(msg)
            return
        result, thin, sturdy, outside, shape, plan, sheet_error = value
        self.preview.set_result(result, thin, outside)
        self.series_preview.set_plan(plan)
        self._last_result, self._last_plan = result, plan
        has_outside = any(path is not None for path in outside)
        self._show_alerts(result, thin is not None, sturdy)
        self.pane.set_legend(self._legend(has_outside, thin is not None))
        self.pane.size_label.setText(self._line(result, shape, has_outside, thin is not None))
        if sheet_error is not None:
            from .build import sheet_error_text
            self._status = sheet_error_text(sheet_error)
        else:
            self._status = self._series_status(plan)
        self._show_error("")
        self._dirty_3d = True
        self._show_3d_if_needed()

    def _show_alerts(self, result, thin, sturdy):
        """Alertes sous la rubrique en cause, avec le bouton qui corrige quand c'est simple."""
        warnings = cg.collect_warnings(result)
        text_codes = [w for w in warnings if w.split(":", 1)[0] in TEXT_WARNINGS]
        codes = {w.split(":", 1)[0] for w in text_codes}
        fix = None
        if "text_overflow" in codes and not self.chk_shrink.isChecked():
            fix = (tr("coaster.fix.shrink"), lambda: self.chk_shrink.setChecked(True))
        elif codes & {"text_hole_overlap", "text_near_hole"} and self.combo_hole.currentData() == "center":
            fix = (tr("coaster.fix.hole_edge"), lambda: self._select(self.combo_hole, "edge"))
        self.alert_text.show_alert([coaster_warning_text(w) for w in text_codes], fix)
        self.alert_image.show_alert([coaster_warning_text(w) for w in warnings if w not in text_codes])
        fix = (tr("coaster.fix.count").format(n=sturdy), lambda: self.spin_border_count.setValue(sturdy)) \
            if sturdy else None
        self.alert_shape.show_alert([tr("coaster.warn.thin")] if thin else [], fix)

    @staticmethod
    def _line(result, shape, outside, thin):
        """Ligne d'état sous l'aperçu : taille d'un dessous, nombre, ce qui ne va pas."""
        piece = (result.pieces or [result])[0]

        def mm(value):
            return cg._number(f"{value:.1f}".removesuffix(".0"))

        if shape == "circle":
            parts = [tr("coaster.line.diameter").format(d=mm(piece.width))]
        else:
            parts = [tr("coaster.line.size").format(w=mm(piece.width), h=mm(piece.height))]
        if len(result.pieces) > 1:
            parts.append(tr("coaster.line.count").format(n=len(result.pieces)))
        if outside:
            parts.append(tr("coaster.line.outside"))
        if thin:
            parts.append(tr("coaster.line.thin"))
        return " · ".join(parts)

    def _show_error(self, message):
        """Erreur des réglages (ou "" : plus d'erreur) dans le pied de la fenêtre des générateurs ; sans erreur, la
        ligne d'état de la série."""
        self._error_text = message
        if message:
            self.page_state.update(status=message, level="error")
        else:
            self.page_state.update(status=self._status, level="")
        self._sync_ok_for_sheet()

    def _show_3d_if_needed(self, *_args):
        if self._dirty_3d and self.tabs_preview.currentWidget() is self.panel_3d:
            self._rebuild_3d()

    def _rebuild_3d(self):
        self._dirty_3d = False
        result = self._last_result
        if result is None:
            return
        pieces = result.pieces
        note = tr("coaster.batch_3d_note").format(n=len(pieces)) if pieces else ""
        try:
            faces = cg.coaster_faces(result, self.panel_3d.thickness())
            if faces:
                texture = texture_from_pil(ci.coaster_texture(pieces[0] if pieces else result))
                self.panel_3d.set_faces(faces, note, texture)
            else:
                self.panel_3d.set_message(tr("plate3d.empty"))
        except Exception as e:  # erreur affichée dans le panneau 3D
            self.panel_3d.set_message(str(e))
