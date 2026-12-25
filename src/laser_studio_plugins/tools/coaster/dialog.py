"""Dialogue du générateur de dessous de verre (forme, bordure, texte, image, trou, série)."""
from __future__ import annotations

import math
import os
import threading
from collections import OrderedDict

from PyQt6.QtCore import QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QImage, QPainter, QPainterPath, QPalette, QPen
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QGroupBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from laser_studio.plugin_api import generator_error_text, get_logger, tr
from laser_studio.plugin_ui import (
    TEXT_FONT, BackgroundPreview, FontComboBox, LayerPicker, PageState, Plate3DPanel, Section, add_csv_button,
    double_spin, fit_scroll_width, int_spin, texture_from_pil, theme_color,
)

from . import generator as cg
from . import image as ci
from .generator import warning_text as coaster_warning_text


log = get_logger()

# Couleurs de matière de l'aperçu (bois et gravure, pas des couleurs d'interface) : la gravure foncée sur le bois se lit
# à plus de 4,5:1 ; l'orange marque la matière trop fine (THIN_MM).
WOOD_EDGE = QColor("#a8875a")
WOOD = QColor("#d4b896")
ENGRAVE = QColor("#4a3426")
THIN = QColor(230, 120, 0, 200)
DEFAULT_SHEET = (400.0, 400.0)
BUSY_DELAY_MS = 150            # « Calcul… » seulement si le calcul dure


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


def _thin_overlay(piece):
    """QImage orange (transparent ailleurs) de la matière trop fine de la pièce, ou None."""
    found = cg.thin_material(piece)
    if found is None:
        return None
    mask, _ppm = found
    import numpy as np
    rgba = np.zeros(mask.shape + (4,), np.uint8)
    rgba[mask > 0] = (THIN.red(), THIN.green(), THIN.blue(), THIN.alpha())
    h, w = mask.shape
    return QImage(rgba.tobytes(), w, h, 4 * w, QImage.Format.Format_RGBA8888).copy()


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


class CoasterPreview(QWidget):
    """Aperçu Plan : plaque, texte, art vectoriel, image (filigrane) et matière trop fine (orange)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.result = None
        self.thin = None               # QImage de la matière trop fine de la première pièce
        self._thumb = (None, None)     # (path, QImage)
        self.setMinimumSize(280, 280)

    def set_result(self, result, thin=None):
        self.result = result
        self.thin = thin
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
        w = max(self.result.width or 1.0, 1e-3)
        h = max(self.result.height or 1.0, 1e-3)
        margin = 16
        scale = min((self.width() - 2 * margin) / w, (self.height() - 2 * margin) / h)
        ox = (self.width() - w * scale) / 2
        oy = (self.height() - h * scale) / 2
        frame_pen = QPen(self.palette().color(QPalette.ColorRole.Highlight), 1.2, Qt.PenStyle.DashLine)

        def to_screen(x, y):
            return ox + x * scale, oy + (h - y) * scale

        def draw_polys(polys, pen, brush=None):
            p.setPen(pen)
            p.setBrush(brush if brush is not None else Qt.BrushStyle.NoBrush)
            p.drawPath(_poly_path(polys, to_screen))      # pair-impair : l'intérieur des O reste vide

        def box_rect(box):
            bx, by, bw, bh = box
            return QRectF(ox + bx * scale, oy + (h - by - bh) * scale, bw * scale, bh * scale)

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
                    p.drawImage(QRectF(ox + mx * scale, oy + (h - my - h_mm) * scale, w_mm * scale, h_mm * scale),
                                qimg)
                    p.restore()
                    if res.image_box:
                        p.setBrush(Qt.BrushStyle.NoBrush)
                        p.setPen(frame_pen)
                        p.drawRect(box_rect(res.image_box))
                    return
            if not res.image_box:
                return
            target = box_rect(res.image_box)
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
                pw, ph = res.width, res.height
                p.drawImage(QRectF(ox + mx * scale, oy + (h - my - ph) * scale, pw * scale, ph * scale), self.thin)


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


class CoasterGeneratorDialog(QDialog):
    def __init__(self, parent=None, layers=None, saved_settings=None, job_offset=None, sheet=None):
        super().__init__(parent)
        # Pas de boutons à elle : « Importer » (« Poser 6 dessous »), « Réinitialiser » et l'erreur sont dans le pied
        # de la fenêtre des générateurs, qui lit page_state.
        self.page_state = PageState(self)
        self._error_text = ""
        self.setWindowTitle(tr("coaster.title"))
        self.resize(900, 600)
        self.layers = layers or []
        saved = {**DEFAULT_SETTINGS, **cg.migrate_settings(saved_settings, TEXT_FONT)}
        self._has_job_offset = job_offset is not None
        jx, jy = (job_offset if job_offset is not None else (0.0, 0.0))
        sheet_w, sheet_h = sheet or DEFAULT_SHEET

        root = QHBoxLayout(self)
        left_host = QWidget()
        left = QVBoxLayout(left_host)
        column = QVBoxLayout()
        self._forms = []
        group_shape, form = self._group(column, "coaster.group_shape")

        # Forme et taille. Champs aux bornes de la validation : leur maximum suit la taille (_update_bounds).
        self.combo_shape = QComboBox()
        for key in cg.SHAPES:
            self.combo_shape.addItem(tr(f"coaster.shape.{key}"), key)
        self._select(self.combo_shape, saved.get("shape", "circle"))
        form.addRow(tr("coaster.shape"), self.combo_shape)

        self.spin_size = self._spin(cg.SIZE_MIN_MM, cg.SIZE_MAX_MM, saved.get("size_mm", 90.0), " mm")
        form.addRow(tr("coaster.size"), self.spin_size)

        self.spin_corner = self._spin(0.0, cg.corner_max(cg.SIZE_MAX_MM), saved.get("corner_mm", 8.0), " mm")
        form.addRow(tr("coaster.corner"), self.spin_corner)

        self.combo_border = QComboBox()
        for key in cg.BORDERS:
            self.combo_border.addItem(tr(f"coaster.border.{key}"), key)
        self._select(self.combo_border, saved.get("border", "smooth"))
        form.addRow(tr("coaster.border"), self.combo_border)

        self.spin_border_depth = self._spin(0.5, cg.border_depth_max(cg.SIZE_MAX_MM),
                                            saved.get("border_depth_mm", 3.0), " mm")
        form.addRow(tr("coaster.border_depth"), self.spin_border_depth)

        self.spin_border_count = int_spin(cg.BORDER_COUNT_MIN, cg.BORDER_COUNT_MAX, int(saved.get("border_count", 24)))
        form.addRow(tr("coaster.border_count"), self.spin_border_count)

        # Trou
        group_hole, form = self._group(column, "coaster.group_hole")
        self.chk_hole = QCheckBox(tr("coaster.hole"))
        self.chk_hole.setChecked(bool(saved.get("hole", False)))
        form.addRow("", self.chk_hole)

        self.spin_hole_d = self._spin(cg.HOLE_D_MIN_MM, cg.hole_d_max(cg.SIZE_MAX_MM), saved.get("hole_d", 5.0), " mm")
        form.addRow(tr("coaster.hole_d"), self.spin_hole_d)

        self.combo_hole_pos = QComboBox()
        for key in cg.HOLE_POSITIONS:
            self.combo_hole_pos.addItem(tr(f"coaster.hole_pos.{key}"), key)
        self._select(self.combo_hole_pos, saved.get("hole_position", "edge"))
        form.addRow(tr("coaster.hole_position"), self.combo_hole_pos)

        # Contenu
        group_content, form = self._group(column, "coaster.group_content")
        self.combo_source = QComboBox()
        self.combo_source.addItem(tr("coaster.source_text"), "text")
        self.combo_source.addItem(tr("coaster.source_image"), "image")
        self.combo_source.addItem(tr("coaster.source_both"), "both")
        self._select(self.combo_source, saved.get("source", "text"))
        form.addRow(tr("coaster.source"), self.combo_source)

        self.group_text, form = self._group(column, "coaster.group_text")
        self.edit_text = QPlainTextEdit(saved.get("text", ""))
        self.edit_text.setPlaceholderText(tr("coaster.text_placeholder_batch"))
        self.edit_text.setToolTip(tr("coaster.text_tip"))
        self.edit_text.setFixedHeight(90)
        form.addRow(tr("coaster.text"), self.edit_text)
        add_csv_button(form, self.edit_text)

        self.combo_font = FontComboBox()
        self.combo_font.setCurrentFont(QFont(saved.get("font", TEXT_FONT)))
        form.addRow(tr("coaster.font"), self.combo_font)

        style_row = QWidget()
        style_l = QHBoxLayout(style_row)
        style_l.setContentsMargins(0, 0, 0, 0)
        self.chk_bold = QCheckBox(tr("coaster.bold"))
        self.chk_bold.setChecked(saved.get("bold", True))
        self.chk_italic = QCheckBox(tr("coaster.italic"))
        self.chk_italic.setChecked(saved.get("italic", False))
        style_l.addWidget(self.chk_bold)
        style_l.addWidget(self.chk_italic)
        style_l.addStretch()
        form.addRow("", style_row)

        self.spin_text_h = self._spin(cg.TEXT_HEIGHT_MIN_MM, cg.text_height_max(cg.SIZE_MAX_MM),
                                      saved.get("text_height_mm", 8.5), " mm")
        self.spin_text_h.setToolTip(tr("coaster.text_height_tip"))
        form.addRow(tr("coaster.text_height"), self.spin_text_h)

        self.chk_shrink = QCheckBox(tr("coaster.shrink_text"))
        self.chk_shrink.setChecked(bool(saved.get("shrink_text", True)))
        self.chk_shrink.setToolTip(tr("coaster.shrink_text_tip"))
        form.addRow("", self.chk_shrink)

        self.spin_spacing = self._spin(50.0, 200.0, saved.get("letter_spacing", 100.0), " %")
        form.addRow(tr("coaster.letter_spacing"), self.spin_spacing)

        self.spin_text_ox = self._spin(-80.0, 80.0, saved.get("text_offset_x_mm", 0.0), " mm")
        form.addRow(tr("coaster.text_offset_x"), self.spin_text_ox)
        self.spin_text_oy = self._spin(-80.0, 80.0, saved.get("text_offset_y_mm", 0.0), " mm")
        form.addRow(tr("coaster.text_offset_y"), self.spin_text_oy)
        self.spin_text_rot = self._spin(-180.0, 180.0, saved.get("text_rotation_deg", 0.0), " °")
        form.addRow(tr("coaster.text_rotation"), self.spin_text_rot)

        # Image
        self.group_image, form = self._group(column, "coaster.group_image")
        self.image_box = QWidget()
        image_row = QHBoxLayout(self.image_box)
        image_row.setContentsMargins(0, 0, 0, 0)
        self.edit_image = QLineEdit(saved.get("image_path", ""))
        self.edit_image.setPlaceholderText(tr("coaster.image_placeholder"))
        self.btn_image = QPushButton(tr("coaster.image_browse"))
        self.btn_image.clicked.connect(self._browse_image)
        image_row.addWidget(self.edit_image, 1)
        image_row.addWidget(self.btn_image)
        form.addRow(tr("coaster.image_file"), self.image_box)

        self.spin_image_h = self._spin(ci.IMAGE_HEIGHT_MIN_MM, ci.IMAGE_HEIGHT_MAX_MM,
                                       saved.get("image_height_mm", 40.0), " mm")
        self.spin_image_h.setToolTip(tr("coaster.image_height_tip"))
        form.addRow(tr("coaster.image_height"), self.spin_image_h)

        self.combo_engrave = QComboBox()
        self.combo_engrave.addItem(tr("coaster.engrave_vector"), "vector")
        self.combo_engrave.addItem(tr("coaster.engrave_raster"), "raster")
        self.combo_engrave.addItem(tr("coaster.engrave_none"), "none")
        self._select(self.combo_engrave, saved.get("image_engrave", "raster"))
        form.addRow(tr("coaster.image_engrave"), self.combo_engrave)

        self.combo_algo = QComboBox()
        self.combo_algo.addItem(tr("gen.raster_algo.default"), "")
        from laser_studio.plugin_api import dithering
        for name in dithering.ALGORITHMS:
            self.combo_algo.addItem(name, name)
        self._select(self.combo_algo, saved.get("raster_algo", ""))
        self.combo_algo.setToolTip(tr("gen.raster_algo.tip"))
        form.addRow(tr("gen.raster_algo"), self.combo_algo)

        self.spin_brightness = self._spin(-100, 100, saved.get("image_brightness", 0), "", decimals=0)
        self.spin_brightness.setToolTip(tr("gen.brightness_tip"))
        form.addRow(tr("gen.brightness"), self.spin_brightness)
        self.spin_contrast = self._spin(-100, 100, saved.get("image_contrast", 0), "", decimals=0)
        self.spin_contrast.setToolTip(tr("gen.contrast_tip"))
        form.addRow(tr("gen.contrast"), self.spin_contrast)

        self.spin_off_x = self._spin(-ci.OFFSET_MAX_MM, ci.OFFSET_MAX_MM, saved.get("image_offset_x_mm", 0.0), " mm")
        self.spin_off_y = self._spin(-ci.OFFSET_MAX_MM, ci.OFFSET_MAX_MM, saved.get("image_offset_y_mm", 0.0), " mm")
        form.addRow(tr("coaster.offset_x"), self.spin_off_x)
        form.addRow(tr("coaster.offset_y"), self.spin_off_y)

        self.chk_fit_inside = QCheckBox(tr("coaster.image_fit_inside"))
        self.chk_fit_inside.setChecked(bool(saved.get("image_fit_inside", False)))
        self.chk_fit_inside.setToolTip(tr("coaster.image_fit_inside_tip"))
        form.addRow("", self.chk_fit_inside)

        # Série : un seul endroit pour le lot (une ligne = un dessous), les exemplaires, les modèles, la feuille
        self._sheet = []
        self.series = Section(tr("coaster.series"))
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
        column.addStretch()
        form_host = QWidget()
        form_host.setLayout(column)
        scroll.setWidget(form_host)
        fit_scroll_width(scroll)
        left.addWidget(scroll, 1)

        # Aperçu Plan / 3D / Série
        right = QVBoxLayout()
        self.preview = CoasterPreview()
        self.panel_3d = Plate3DPanel(saved)
        self.series_preview = SeriesPreview()
        self.tabs_preview = QTabWidget()
        self.tabs_preview.addTab(self.preview, tr("plate3d.tab_plan"))
        self.tabs_preview.addTab(self.panel_3d, tr("plate3d.tab_3d"))
        self.tabs_preview.addTab(self.series_preview, tr("coaster.series.tab"))
        right.addWidget(self.tabs_preview, 1)
        self.lbl_warning = QLabel()
        self.lbl_warning.setWordWrap(True)
        self.lbl_warning.setProperty("warning", True)          # ambre du thème, lisible clair comme sombre
        right.addWidget(self.lbl_warning)
        hint = QLabel(tr("coaster.hint_3d"))
        hint.setWordWrap(True)
        hint.setObjectName("status_hint")                       # gris du thème
        right.addWidget(hint)

        root.addWidget(left_host, 1)
        root.addLayout(right, 1)

        self._dirty_3d = True
        self._last_result = None
        self._last_plan = None
        self._status = ""

        # Calcul de l'aperçu hors du fil de l'interface ; « Calcul… » s'il dure
        self._worker = BackgroundPreview(self._prepare_preview, self._show_preview, 150, self)
        self._busy_timer = QTimer(self)
        self._busy_timer.setSingleShot(True)
        self._busy_timer.setInterval(BUSY_DELAY_MS)
        self._busy_timer.timeout.connect(lambda: self.page_state.update(status=tr("coaster.computing"), level="busy"))
        self._worker.busy_changed.connect(lambda busy: self._busy_timer.start() if busy else self._busy_timer.stop())
        self.tabs_preview.currentChanged.connect(self._show_3d_if_needed)
        self.panel_3d.thickness_changed.connect(self._rebuild_3d)

        for w, sig in (
            (self.combo_shape, "currentIndexChanged"),
            (self.spin_size, "valueChanged"),
            (self.spin_corner, "valueChanged"),
            (self.combo_border, "currentIndexChanged"),
            (self.spin_border_depth, "valueChanged"),
            (self.spin_border_count, "valueChanged"),
            (self.chk_hole, "toggled"),
            (self.spin_hole_d, "valueChanged"),
            (self.combo_hole_pos, "currentIndexChanged"),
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
        self.chk_hole.toggled.connect(self._update_visibility)
        self._update_bounds()
        self._update_visibility()
        self._refresh_sheet()
        self._worker.run_now()                 # la fenêtre s'ouvre sans attendre le calcul

    @staticmethod
    def _spin(lo, hi, value, suffix, decimals=1):
        return double_spin(lo, hi, value, decimals, suffix=suffix or "")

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
        self.spin_border_depth.setMaximum(floor1(cg.border_depth_max(size)))
        self.spin_hole_d.setMaximum(floor1(cg.hole_d_max(size)))
        self.spin_text_h.setMaximum(cg.text_height_max(size))
        self.spin_border_count.setMaximum(cg.max_border_count(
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
            form = next(f for f in self._forms if f.getWidgetPosition(w)[0] >= 0)
            form.setRowVisible(w, visible)

    def _update_visibility(self):
        self._show_rows((self.spin_corner,), self.combo_shape.currentData() == "rounded_square")
        self._show_rows((self.spin_border_depth, self.spin_border_count), self.combo_border.currentData() != "smooth")
        self._show_rows((self.spin_hole_d, self.combo_hole_pos), self.chk_hole.isChecked())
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
            hole=self.chk_hole.isChecked(),
            hole_d=self.spin_hole_d.value(),
            hole_position=self.combo_hole_pos.currentData(),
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
            "hole": self.chk_hole.isChecked(),
            "hole_d": self.spin_hole_d.value(),
            "hole_position": self.combo_hole_pos.currentData(),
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
        self.chk_hole.setChecked(d["hole"])
        self.spin_hole_d.setValue(d["hole_d"])
        self._select(self.combo_hole_pos, d["hole_position"])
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

        def job():
            from .sheet import SheetEntry, SheetError, build_sheet
            result = cg.build_coaster(params, *font)
            pieces = result.pieces or [result]
            for piece in pieces:
                if piece.engrave == "raster":
                    composed_preview(piece)                    # image composée ici, pas au dessin
            thin = _thin_overlay(pieces[0]) if params.border != "smooth" else None
            entries = models or ([SheetEntry(label, result, copies)] if copies > 1 or result.pieces else [])
            plan, sheet_error = None, None
            if entries:
                try:
                    plan = build_sheet(entries, *sheet, gap, compose=False)
                except SheetError as e:
                    sheet_error = e
            return result, thin, plan, sheet_error

        return job

    def _show_preview(self, value, error):
        self._busy_timer.stop()
        if error is not None:
            if isinstance(error, cg.CoasterError):
                msg = generator_error_text("coaster", error)
            else:
                log.warning("Dessous de verre : aperçu impossible", exc_info=error)
                msg = str(error)
            self.preview.set_result(None)
            self.series_preview.set_plan(None)
            self._last_result = self._last_plan = None
            self.lbl_warning.clear()
            self.panel_3d.set_message(msg)
            self._show_error(msg)
            return
        result, thin, plan, sheet_error = value
        self.preview.set_result(result, thin)
        self.series_preview.set_plan(plan)
        self._last_result, self._last_plan = result, plan
        self.lbl_warning.setText("\n".join(coaster_warning_text(w) for w in cg.collect_warnings(result)))
        if sheet_error is not None:
            from .build import sheet_error_text
            self._status = sheet_error_text(sheet_error)
        else:
            self._status = self._series_status(plan)
        self._show_error("")
        self._dirty_3d = True
        self._show_3d_if_needed()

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
