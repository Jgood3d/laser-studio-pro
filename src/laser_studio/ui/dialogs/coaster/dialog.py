"""Dialogue du générateur de dessous de verre (forme, bordure, texte, image, trou)."""
from __future__ import annotations

import os

from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QImage, QPainter, QPen, QPolygonF
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFontComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from laser_studio.core.debug_log import get_logger
from laser_studio.i18n import tr
from laser_studio.i18n.errors import coaster_warning_text, generator_error_text
from laser_studio.ui.fonts import TEXT_FONT
from laser_studio.ui.widgets.csv_import import add_csv_button
from laser_studio.ui.widgets.plate_3d_view import Plate3DPanel, texture_from_pil
from laser_studio.ui.widgets.scroll_fit import fit_scroll_width
from laser_studio.models.layer_modes import MODE_CUT
from laser_studio.models.layers import ENGRAVE_MODE, layer_label
from laser_studio.vector import coaster_generator as cg
from laser_studio.vector import coaster_image as ci
from laser_studio.vector import plate_texture
from laser_studio.ui.widgets.spin_boxes import double_spin, int_spin


log = get_logger()


class CoasterPreview(QWidget):
    """Aperçu Plan : plaque, texte, art vectoriel, et image (filigrane) pour le placement."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.result = None
        self._thumb = (None, None)  # (path, QImage)
        self._composed = (None, None)  # (clé, (QImage, w_mm, h_mm))
        self.setMinimumSize(280, 280)

    def set_result(self, result):
        self.result = result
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
        # Limiter la vignette pour rester fluide
        if max(image.width(), image.height()) > 800:
            image = image.scaled(800, 800, Qt.AspectRatioMode.KeepAspectRatio,
                                 Qt.TransformationMode.SmoothTransformation)
        self._thumb = (path, image)
        return image

    def _composed_raster(self, res):
        """Image raster composée (WYSIWYG), mise en cache : un paint ne doit pas relire le disque."""
        path = getattr(res, "image_path", "") or ""
        box = getattr(res, "image_box", None)
        key = (
            path,
            box,
            getattr(res, "crop_px", None),
            int(getattr(res, "brightness", 0) or 0),
            int(getattr(res, "contrast", 0) or 0),
            round(float(getattr(res, "width", 0) or 0), 3),
            round(float(getattr(res, "height", 0) or 0), 3),
        )
        if self._composed[0] == key and self._composed[1] is not None:
            return self._composed[1]
        try:
            from laser_studio.vector.coaster_image import compose_piece_raster
            composed = compose_piece_raster(res, ppm=8.0)  # aperçu : pas besoin du plein ppm
        except Exception:
            log.warning("Dessous de verre : aperçu de l'image impossible", exc_info=True)
            composed = None
        if composed is None:
            self._composed = (key, None)
            return None
        pil_img, w_mm, h_mm = composed
        # Borne la résolution d'affichage (fluide même avec une photo 20 Mpx)
        max_px = 900
        if max(pil_img.size) > max_px:
            from PIL import Image as PilImage
            ratio = max_px / max(pil_img.size)
            pil_img = pil_img.resize(
                (max(1, int(pil_img.width * ratio)), max(1, int(pil_img.height * ratio))),
                PilImage.Resampling.BILINEAR,
            )
        rgba = pil_img.convert("RGBA")
        data = rgba.tobytes("raw", "RGBA")
        qimg = QImage(data, rgba.width, rgba.height, rgba.width * 4,
                      QImage.Format.Format_RGBA8888).copy()
        value = (qimg, w_mm, h_mm)
        self._composed = (key, value)
        return value

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), QColor("#2b303b"))
        if self.result is None:
            p.setPen(QColor("#8b93a7"))
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, tr("coaster.preview_empty"))
            return

        pieces = list(getattr(self.result, "pieces", None) or [])
        if not pieces:
            pieces = [self.result]

        w = max(getattr(self.result, "width", 1.0) or 1.0, 1e-3)
        h = max(getattr(self.result, "height", 1.0) or 1.0, 1e-3)
        margin = 16
        scale = min((self.width() - 2 * margin) / w, (self.height() - 2 * margin) / h)
        ox = (self.width() - w * scale) / 2
        oy = (self.height() - h * scale) / 2

        def to_screen(x, y):
            return ox + x * scale, oy + (h - y) * scale

        def poly_path(polys):
            from PyQt6.QtGui import QPainterPath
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

        def draw_polys(polys, pen, brush=None):
            p.setPen(pen)
            p.setBrush(brush if brush is not None else Qt.BrushStyle.NoBrush)
            for poly in polys or []:
                if len(poly) < 2:
                    continue
                pts = [QPointF(*to_screen(x, y)) for x, y in poly]
                p.drawPolygon(QPolygonF(pts))

        def draw_image_on(res, clip_path):
            box = getattr(res, "image_box", None)
            path = getattr(res, "image_path", "") or ""
            if not path:
                return
            engrave = getattr(res, "engrave", "") or ""
            # Raster : même composition que la gravure (WYSIWYG), cache dans `_composed_raster`
            if engrave == "raster":
                composed = self._composed_raster(res)
                if composed is not None:
                    qimg, w_mm, h_mm = composed
                    # Pièce entière : son coin bas-gauche est (mx, my) dans la grille d'un lot, (0, 0) seule.
                    # L'image PIL est Y-down : sans flip, le haut de l'image va en haut de l'écran.
                    mx, my = ci.piece_origin(res)
                    target = QRectF(ox + mx * scale, oy + (h - my - h_mm) * scale,
                                    w_mm * scale, h_mm * scale)
                    p.save()
                    if not clip_path.isEmpty():
                        p.setClipPath(clip_path, Qt.ClipOperation.IntersectClip)
                    p.setOpacity(0.9)
                    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
                    p.drawImage(target, qimg)
                    p.restore()
                    if box:
                        bx, by, bw, bh = box
                        p.setBrush(Qt.BrushStyle.NoBrush)
                        p.setPen(QPen(QColor("#6cb6ff"), 1.2, Qt.PenStyle.DashLine))
                        p.drawRect(QRectF(
                            ox + bx * scale, oy + (h - by - bh) * scale,
                            bw * scale, bh * scale))
                    return
            # Vector / fallback : image source dans image_box
            if not box:
                return
            bx, by, bw, bh = box
            target = QRectF(
                ox + bx * scale,
                oy + (h - by - bh) * scale,
                bw * scale,
                bh * scale,
            )
            thumb = self._thumbnail(path)
            if thumb is None:
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.setPen(QPen(QColor("#6cb6ff"), 1.2, Qt.PenStyle.DashLine))
                p.drawRect(target)
                return
            p.save()
            if not clip_path.isEmpty():
                p.setClipPath(clip_path, Qt.ClipOperation.IntersectClip)
            p.setOpacity(0.85)
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
            p.drawImage(target, thumb)
            p.restore()
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor("#6cb6ff"), 1.2, Qt.PenStyle.DashLine))
            p.drawRect(target)

        for res in pieces:
            base = res.base_contours or []
            clip = poly_path(base)
            # plaque
            draw_polys(base[:1], QPen(QColor("#c4a574"), 1.5), QColor("#d4b896"))
            if len(base) > 1:
                draw_polys(base[1:], QPen(QColor("#2b303b"), 1.0), QColor("#2b303b"))
            # image en filigrane (raster ou simple aperçu de placement)
            draw_image_on(res, clip)
            # art vectoriel puis texte par-dessus
            draw_polys(getattr(res, "art_contours", None), QPen(QColor("#5c4033"), 0.8), QColor("#5c4033"))
            draw_polys(getattr(res, "text_contours", None), QPen(QColor("#4da6ff"), 0.9), QColor(77, 166, 255, 180))


DEFAULT_SETTINGS = {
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
    "text_height_mm": 12.0,
    "letter_spacing": 100.0,
    "text_offset_x_mm": 0.0,
    "text_offset_y_mm": 0.0,
    "text_rotation_deg": 0.0,
    "text_batch": True,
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
    def __init__(self, parent=None, layers=None, saved_settings=None, job_offset=None):
        super().__init__(parent)
        self.setWindowTitle(tr("coaster.title"))
        self.resize(900, 600)
        self.layers = layers or []
        saved = {**DEFAULT_SETTINGS, **(saved_settings or {})}
        self._has_job_offset = job_offset is not None
        jx, jy = (job_offset if job_offset is not None else (0.0, 0.0))

        root = QHBoxLayout(self)
        left_host = QWidget()
        left = QVBoxLayout(left_host)
        form = QFormLayout()
        self._form = form

        # Shape & size
        self.combo_shape = QComboBox()
        for key in cg.SHAPES:
            self.combo_shape.addItem(tr(f"coaster.shape.{key}"), key)
        self._select(self.combo_shape, saved.get("shape", "circle"))
        form.addRow(tr("coaster.shape"), self.combo_shape)

        self.spin_size = self._spin(cg.SIZE_MIN_MM, cg.SIZE_MAX_MM, saved.get("size_mm", 90.0), " mm")
        form.addRow(tr("coaster.size"), self.spin_size)

        self.spin_corner = self._spin(0.0, 50.0, saved.get("corner_mm", 8.0), " mm")
        form.addRow(tr("coaster.corner"), self.spin_corner)

        self.combo_border = QComboBox()
        for key in cg.BORDERS:
            self.combo_border.addItem(tr(f"coaster.border.{key}"), key)
        self._select(self.combo_border, saved.get("border", "smooth"))
        form.addRow(tr("coaster.border"), self.combo_border)

        self.spin_border_depth = self._spin(0.5, 20.0, saved.get("border_depth_mm", 3.0), " mm")
        form.addRow(tr("coaster.border_depth"), self.spin_border_depth)

        self.spin_border_count = int_spin(6, 120, int(saved.get("border_count", 24)))
        form.addRow(tr("coaster.border_count"), self.spin_border_count)

        # Hole
        self.chk_hole = QCheckBox(tr("coaster.hole"))
        self.chk_hole.setChecked(bool(saved.get("hole", False)))
        form.addRow("", self.chk_hole)

        self.spin_hole_d = self._spin(2.0, 30.0, saved.get("hole_d", 5.0), " mm")
        form.addRow(tr("coaster.hole_d"), self.spin_hole_d)

        self.combo_hole_pos = QComboBox()
        for key in cg.HOLE_POSITIONS:
            self.combo_hole_pos.addItem(tr(f"coaster.hole_pos.{key}"), key)
        self._select(self.combo_hole_pos, saved.get("hole_position", "edge"))
        form.addRow(tr("coaster.hole_position"), self.combo_hole_pos)

        # Source
        self.combo_source = QComboBox()
        self.combo_source.addItem(tr("coaster.source_text"), "text")
        self.combo_source.addItem(tr("coaster.source_image"), "image")
        self.combo_source.addItem(tr("coaster.source_both"), "both")
        self._select(self.combo_source, saved.get("source", "text"))
        form.addRow(tr("coaster.source"), self.combo_source)

        self.edit_text = QPlainTextEdit(saved.get("text", ""))
        self.edit_text.setPlaceholderText(tr("coaster.text_placeholder_batch"))
        self.edit_text.setToolTip(tr("coaster.text_tip"))
        self.edit_text.setFixedHeight(90)
        form.addRow(tr("coaster.text"), self.edit_text)
        add_csv_button(form, self.edit_text)

        self.combo_font = QFontComboBox()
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

        self.spin_text_h = self._spin(4.0, 80.0, saved.get("text_height_mm", 12.0), " mm")
        form.addRow(tr("coaster.text_height"), self.spin_text_h)

        self.spin_spacing = self._spin(50.0, 200.0, saved.get("letter_spacing", 100.0), " %")
        form.addRow(tr("coaster.letter_spacing"), self.spin_spacing)

        self.spin_text_ox = self._spin(-80.0, 80.0, saved.get("text_offset_x_mm", 0.0), " mm")
        form.addRow(tr("coaster.text_offset_x"), self.spin_text_ox)
        self.spin_text_oy = self._spin(-80.0, 80.0, saved.get("text_offset_y_mm", 0.0), " mm")
        form.addRow(tr("coaster.text_offset_y"), self.spin_text_oy)
        self.spin_text_rot = self._spin(-180.0, 180.0, saved.get("text_rotation_deg", 0.0), " °")
        form.addRow(tr("coaster.text_rotation"), self.spin_text_rot)

        self.chk_text_batch = QCheckBox(tr("coaster.text_batch"))
        self.chk_text_batch.setChecked(bool(saved.get("text_batch", True)))
        self.chk_text_batch.setToolTip(tr("coaster.text_batch_tip"))
        form.addRow("", self.chk_text_batch)

        # Image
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

        self.spin_image_h = self._spin(5.0, 140.0, saved.get("image_height_mm", 40.0), " mm")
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
        from laser_studio.image.dithering import ALGORITHMS
        for name in ALGORITHMS:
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

        self.spin_off_x = self._spin(-80.0, 80.0, saved.get("image_offset_x_mm", 0.0), " mm")
        self.spin_off_y = self._spin(-80.0, 80.0, saved.get("image_offset_y_mm", 0.0), " mm")
        form.addRow(tr("coaster.offset_x"), self.spin_off_x)
        form.addRow(tr("coaster.offset_y"), self.spin_off_y)

        self.chk_fit_inside = QCheckBox(tr("coaster.image_fit_inside"))
        self.chk_fit_inside.setChecked(bool(saved.get("image_fit_inside", False)))
        self.chk_fit_inside.setToolTip(tr("coaster.image_fit_inside_tip"))
        form.addRow("", self.chk_fit_inside)

        # Planche : plusieurs modèles (texte / image / les deux), comme les porte-clés
        self._sheet = []
        self._ok_text = ""
        self.sheet_box = QWidget()
        sheet_col = QVBoxLayout(self.sheet_box)
        sheet_col.setContentsMargins(0, 0, 0, 0)
        sheet_row = QHBoxLayout()
        self.spin_copies = QSpinBox()
        self.spin_copies.setRange(1, 50)
        self.spin_copies.setPrefix("× ")
        self.spin_copies.setToolTip(tr("coaster.sheet.copies_tip"))
        self.spin_gap = self._spin(0.5, 20.0, 2.0, " mm")
        self.spin_gap.setToolTip(tr("coaster.sheet.gap_tip"))
        sheet_row.addWidget(self.spin_copies)
        sheet_row.addWidget(self.spin_gap)
        sheet_col.addLayout(sheet_row)
        self.btn_sheet_add = QPushButton(tr("coaster.sheet.add_btn"))
        self.btn_sheet_add.setToolTip(tr("coaster.sheet_tip"))
        self.btn_sheet_add.clicked.connect(self._sheet_add)
        sheet_col.addWidget(self.btn_sheet_add)
        self.list_sheet = QListWidget()
        self.list_sheet.setMaximumHeight(96)
        sheet_col.addWidget(self.list_sheet)
        list_row = QHBoxLayout()
        self.btn_sheet_remove = QPushButton(tr("coaster.sheet.remove"))
        self.btn_sheet_remove.clicked.connect(self._sheet_remove)
        self.btn_sheet_clear = QPushButton(tr("coaster.sheet.clear_btn"))
        self.btn_sheet_clear.clicked.connect(self._sheet_clear)
        list_row.addWidget(self.btn_sheet_remove)
        list_row.addWidget(self.btn_sheet_clear)
        sheet_col.addLayout(list_row)
        form.addRow(tr("coaster.sheet"), self.sheet_box)

        # Layers
        self.combo_cut_layer = QComboBox()

        self.combo_engrave_layer = QComboBox()
        cut_idx = eng_idx = 0
        for i, layer in enumerate(self.layers):
            lbl = layer_label(layer)
            self.combo_cut_layer.addItem(lbl, layer.id)
            self.combo_engrave_layer.addItem(lbl, layer.id)
            if layer.mode == MODE_CUT:
                cut_idx = i
            elif layer.mode == ENGRAVE_MODE:
                eng_idx = i
        if self.layers:
            self.combo_cut_layer.setCurrentIndex(cut_idx)
            self.combo_engrave_layer.setCurrentIndex(eng_idx)
        form.addRow(tr("coaster.cut_layer"), self.combo_cut_layer)
        form.addRow(tr("coaster.engrave_layer"), self.combo_engrave_layer)

        if self._has_job_offset:
            self.spin_job_x = self._spin(-500.0, 500.0, float(jx), " mm")
            self.spin_job_y = self._spin(-500.0, 500.0, float(jy), " mm")
            form.addRow(tr("coaster.job_x"), self.spin_job_x)
            form.addRow(tr("coaster.job_y"), self.spin_job_y)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        form_host = QWidget()
        form_host.setLayout(form)
        scroll.setWidget(form_host)
        fit_scroll_width(scroll)
        left.addWidget(scroll, 1)

        btn_reset = QPushButton(tr("coaster.reset"))
        btn_reset.clicked.connect(self._reset_settings)
        left.addWidget(btn_reset)

        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        left.addWidget(self.buttons)
        self._refresh_sheet()

        # Aperçu Plan / 3D (comme les porte-clés)
        right = QVBoxLayout()
        self.preview = CoasterPreview()
        page_flat = QWidget()
        lay_flat = QVBoxLayout(page_flat)
        lay_flat.setContentsMargins(0, 0, 0, 0)
        lay_flat.addWidget(QLabel(tr("coaster.preview")))
        lay_flat.addWidget(self.preview, 1)
        self.lbl_error = QLabel()
        self.lbl_error.setWordWrap(True)
        self.lbl_error.setStyleSheet("color: #e06c75;")
        lay_flat.addWidget(self.lbl_error)
        self.lbl_warning = QLabel()
        self.lbl_warning.setWordWrap(True)
        self.lbl_warning.setStyleSheet("color: #d19a66;")
        lay_flat.addWidget(self.lbl_warning)
        self.panel_3d = Plate3DPanel(saved)
        self.tabs_preview = QTabWidget()
        self.tabs_preview.addTab(page_flat, tr("plate3d.tab_plan"))
        self.tabs_preview.addTab(self.panel_3d, tr("plate3d.tab_3d"))
        right.addWidget(self.tabs_preview, 1)
        hint = QLabel(tr("coaster.hint_3d"))
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #8b93a7; font-size: 12px;")
        right.addWidget(hint)

        root.addWidget(left_host, 1)
        root.addLayout(right, 1)

        self._dirty_3d = True
        self._last_result = None

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(150)
        self._timer.timeout.connect(self._refresh_preview)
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
        ):
            getattr(w, sig).connect(self._schedule)

        self._prev_source = self._source()
        self.combo_source.currentIndexChanged.connect(self._on_source_changed)
        self.combo_source.currentIndexChanged.connect(self._update_visibility)
        self.combo_shape.currentIndexChanged.connect(self._update_visibility)
        self.combo_border.currentIndexChanged.connect(self._update_visibility)
        self.combo_engrave.currentIndexChanged.connect(self._update_visibility)
        self.chk_hole.toggled.connect(self._update_visibility)
        self._update_visibility()
        self._refresh_preview()

    @staticmethod
    def _spin(lo, hi, value, suffix, decimals=1):
        return double_spin(lo, hi, value, decimals, suffix=suffix or "")

    @staticmethod
    def _select(combo, data):
        idx = combo.findData(data)
        if idx >= 0:
            combo.setCurrentIndex(idx)

    def _schedule(self, *_args):
        self._timer.start()

    def _on_source_changed(self, *_args):
        """Du texte seul vers l'image ou texte+image → gravure raster par défaut. Passer de l'image à
        texte+image (ou l'inverse) garde le mode choisi."""
        previous, src = self._prev_source, self._source()
        self._prev_source = src
        if previous == "text" and src in ("image", "both"):
            idx = self.combo_engrave.findData("raster")
            if idx >= 0:
                self.combo_engrave.setCurrentIndex(idx)

    def _update_visibility(self):

        is_round = self.combo_shape.currentData() == "rounded_square"
        self.spin_corner.setEnabled(is_round)
        lab = self._form.labelForField(self.spin_corner)
        if lab:
            lab.setEnabled(is_round)

        decorative = self.combo_border.currentData() != "smooth"
        for w in (self.spin_border_depth, self.spin_border_count):
            w.setEnabled(decorative)
            lab = self._form.labelForField(w)
            if lab:
                lab.setEnabled(decorative)

        hole = self.chk_hole.isChecked()
        for w in (self.spin_hole_d, self.combo_hole_pos):
            w.setEnabled(hole)
            lab = self._form.labelForField(w)
            if lab:
                lab.setEnabled(hole)

        src = self.combo_source.currentData()
        want_text = src in ("text", "both")
        want_image = src in ("image", "both")
        for w in (self.edit_text, self.combo_font, self.chk_bold, self.chk_italic,
                  self.spin_text_h, self.spin_spacing, self.spin_text_ox, self.spin_text_oy,
                  self.spin_text_rot, self.chk_text_batch):
            w.setEnabled(want_text)
        # Lot pertinent dès qu'il y a du texte (y compris texte + image)
        self.chk_text_batch.setEnabled(want_text)
        for w in (self.image_box, self.spin_image_h, self.combo_engrave, self.spin_off_x, self.spin_off_y,
                  self.spin_brightness, self.spin_contrast):
            w.setEnabled(want_image)
        self.combo_algo.setEnabled(want_image and self.combo_engrave.currentData() == "raster")
        if hasattr(self, "chk_fit_inside"):
            self.chk_fit_inside.setEnabled(want_image)


    def _current_entry(self):
        from laser_studio.vector.coaster_sheet import SheetEntry
        try:
            family, bold, italic = self.font_options()
            result = cg.build_coaster(self.params(), family, bold, italic)
        except cg.CoasterError:
            return None
        img = self._image_params()
        path = getattr(img, "image_path", "") if img is not None else ""
        label = os.path.basename(path) if path else (self.edit_text.toPlainText().strip().replace("\n", ", ") or "?")
        return SheetEntry(label, result, self.spin_copies.value())

    def _sheet_add(self):
        entry = self._current_entry()
        if entry is not None:
            self._sheet.append(entry)
            self._refresh_sheet()

    def _sheet_remove(self):
        row = self.list_sheet.currentRow()
        if 0 <= row < len(self._sheet):
            del self._sheet[row]
            self._refresh_sheet()

    def _sheet_clear(self):
        self._sheet.clear()
        self._refresh_sheet()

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
        buttons = getattr(self, "buttons", None)
        if buttons is None:
            return
        ok = buttons.button(QDialogButtonBox.StandardButton.Ok)
        if not self._ok_text:
            self._ok_text = ok.text()
        if self._sheet:
            ok.setText(tr("coaster.sheet.ok_place"))
            ok.setEnabled(True)
        else:
            ok.setText(self._ok_text)

    def sheet_entries(self):
        if self._sheet:
            return list(self._sheet)
        if self.spin_copies.value() > 1:
            entry = self._current_entry()
            return [entry] if entry is not None else None
        return None

    def sheet_gap(self):
        return self.spin_gap.value()

    def _browse_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, tr("image.open_title"), self.edit_image.text(), tr("image.file_filter")
        )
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
        src = self._source()
        if src not in ("image", "both"):
            return None
        return ci.ImageCoasterParams(
            image_path=self.edit_image.text().strip(),
            height_mm=self.spin_image_h.value(),
            engrave=self.combo_engrave.currentData(),
            offset_x_mm=self.spin_off_x.value(),
            offset_y_mm=self.spin_off_y.value(),
            fit_inside=self.chk_fit_inside.isChecked() if hasattr(self, "chk_fit_inside") else False,
            brightness=int(self.spin_brightness.value()),
            contrast=int(self.spin_contrast.value()),
        )

    def params(self) -> cg.CoasterParams:
        src = self._source()
        text = self.edit_text.toPlainText() if src in ("text", "both") else ""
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
            image=self._image_params(),
        )

    def settings(self):
        return {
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
            "letter_spacing": self.spin_spacing.value(),
            "text_offset_x_mm": self.spin_text_ox.value(),
            "text_offset_y_mm": self.spin_text_oy.value(),
            "text_rotation_deg": self.spin_text_rot.value(),
            "text_batch": self.chk_text_batch.isChecked(),
            "image_path": self.edit_image.text(),
            "image_height_mm": self.spin_image_h.value(),
            "image_engrave": self.combo_engrave.currentData(),
            "raster_algo": self.combo_algo.currentData() or "",
            "image_brightness": int(self.spin_brightness.value()),
            "image_contrast": int(self.spin_contrast.value()),
            "image_offset_x_mm": self.spin_off_x.value(),
            "image_offset_y_mm": self.spin_off_y.value(),
            "image_fit_inside": self.chk_fit_inside.isChecked() if hasattr(self, "chk_fit_inside") else False,
            **(self.panel_3d.settings() if hasattr(self, "panel_3d") else {}),
        }

    def _reset_settings(self):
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
        self.spin_spacing.setValue(d["letter_spacing"])
        self.spin_text_ox.setValue(d.get("text_offset_x_mm", 0.0))
        self.spin_text_oy.setValue(d.get("text_offset_y_mm", 0.0))
        self.spin_text_rot.setValue(d.get("text_rotation_deg", 0.0))
        self.chk_text_batch.setChecked(d.get("text_batch", False))
        self.combo_font.setCurrentFont(QFont(d["font"]))
        self.chk_bold.setChecked(d["bold"])
        self.chk_italic.setChecked(d["italic"])
        self.spin_copies.setValue(1)
        self.spin_gap.setValue(2.0)
        self.spin_image_h.setValue(d.get("image_height_mm", 40.0))
        self._select(self.combo_engrave, d["image_engrave"])
        self._select(self.combo_algo, d.get("raster_algo", ""))
        self.spin_brightness.setValue(d.get("image_brightness", 0))
        self.spin_contrast.setValue(d.get("image_contrast", 0))
        self.spin_off_x.setValue(0.0)
        self.spin_off_y.setValue(0.0)
        if hasattr(self, "chk_fit_inside"):
            self.chk_fit_inside.setChecked(False)
        self._update_visibility()
        self._timer.start()

    def _refresh_preview(self):
        try:
            family, bold, italic = self.font_options()
            result = cg.build_coaster(self.params(), family, bold, italic)
            self.preview.set_result(result)
            self._last_result = result
            self.lbl_error.clear()
            self.lbl_warning.setText("\n".join(coaster_warning_text(w) for w in cg.collect_warnings(result)))
            self._dirty_3d = True
            self._show_3d_if_needed()
            self._sync_ok_for_sheet()
        except cg.CoasterError as e:
            self.preview.set_result(None)
            self._last_result = None
            msg = generator_error_text("coaster", e)
            self.lbl_error.setText(msg)
            self.lbl_warning.clear()
            if hasattr(self, "panel_3d"):
                self.panel_3d.set_message(msg)
        except Exception as e:
            self.preview.set_result(None)
            self._last_result = None
            self.lbl_error.setText(str(e))
            self.lbl_warning.clear()
            if hasattr(self, "panel_3d"):
                self.panel_3d.set_message(str(e))

    def _show_3d_if_needed(self, *_args):
        if not hasattr(self, "panel_3d") or not hasattr(self, "tabs_preview"):
            return
        if getattr(self, "_dirty_3d", False) and self.tabs_preview.currentWidget() is self.panel_3d:
            self._rebuild_3d()

    def _rebuild_3d(self):
        if not hasattr(self, "panel_3d"):
            return
        self._dirty_3d = False
        result = getattr(self, "_last_result", None)
        if result is None:
            try:
                family, bold, italic = self.font_options()
                result = cg.build_coaster(self.params(), family, bold, italic)
                self._last_result = result
            except Exception as e:  # erreur affichée dans le panneau 3D
                self.panel_3d.set_message(str(e))
                return
        note = ""
        pieces = getattr(result, "pieces", None) or []
        if pieces:
            note = tr("coaster.batch_3d_note").format(n=len(pieces))
        try:
            faces = cg.coaster_faces(result, self.panel_3d.thickness())
            if faces:
                first = pieces[0] if pieces else result
                texture = texture_from_pil(plate_texture.coaster_texture(first))      # gravure raster : image visible
                self.panel_3d.set_faces(faces, note, texture)
            else:
                self.panel_3d.set_message(tr("plate3d.empty"))
        except Exception as e:  # erreur affichée dans le panneau 3D
            self.panel_3d.set_message(str(e))
