"""Fenêtre du générateur de guirlande de lettres et de prénom à poser : réglages à gauche, aperçu à droite."""
from __future__ import annotations

from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QFontDatabase, QImage, QPainter, QPainterPath, QPen, QPolygonF
from PyQt6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDoubleSpinBox, QFileDialog, QFormLayout,
    QGroupBox, QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit, QPushButton, QScrollArea, QTabWidget, QVBoxLayout,
    QWidget,
)

from laser_studio.plugin_api import generator_error_text, plate_3d, tr
from laser_studio.plugin_ui import (
    TEXT_FONT, FontComboBox, LayerPicker, PageState, Plate3DPanel, fit_scroll_width, theme_color,
)

from . import generator as gg
from . import layout as gl
from .generator import warning_text as garland_warning_text

DEFAULT_SETTINGS = {field: getattr(gl.GarlandParams(), field) for field in (
    "mode", "text", "text_height_mm", "letter_gap_mm", "line_gap_mm", "outline_mm", "bridge_parts", "holes",
    "hole_style", "plinth_bar",
    "hole_d_mm", "hole_wall_mm", "socle", "joined", "thickness_mm", "clearance_mm", "plinth_h_mm",
    "notch_depth_mm", "foot_width_mm", "foot_height_mm", "feet_per_piece", "plate_depth_mm", "plate_margin_mm",
    "decor", "decor_layout", "decor_mode", "decor_size_mm", "decor_gap_mm", "decor_margin_mm", "decor_svg",
    "decor_image", "decor_invert", "decor_brightness", "decor_contrast",
    "decor_zoom_pct", "decor_scope", "decor_dx_pct", "decor_dy_pct", "decor_raster")}
DEFAULT_SETTINGS.update({"font": TEXT_FONT, "bold": True, "italic": False, "raster_algo": ""})

PIECE_COLORS = {"letter": "#d4b896", "word": "#d4b896", "foot": "#b9c98f", "plate": "#c9b08f"}


class GarlandPreview(QWidget):
    """Les pièces vues de face, telles qu'elles seront découpées ; la ficelle en pointillé (aperçu seulement)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.result = None
        self.texture = None                       # QImage de l'image raster (filigrane), même cadre que le résultat
        self.setMinimumSize(320, 280)

    def set_result(self, result, texture=None):
        self.result = result
        self.texture = texture
        self.update()

    @staticmethod
    def _path(contours, to_screen):
        path = QPainterPath()
        path.setFillRule(Qt.FillRule.OddEvenFill)
        for contour in contours:
            path.addPolygon(QPolygonF([QPointF(*to_screen(x, y)) for x, y in contour]))
            path.closeSubpath()
        return path

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), theme_color("canvas", "#1a1d24"))   # fond du thème, comme la boule et le porte-clés
        if self.result is None:
            p.setPen(QColor("#8b93a7"))
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, tr("garland.preview_empty"))
            return
        w, h = max(self.result.width, 1e-3), max(self.result.height, 1e-3)
        margin = 16
        scale = min((self.width() - 2 * margin) / w, (self.height() - 2 * margin) / h)
        ox, oy = (self.width() - w * scale) / 2, (self.height() - h * scale) / 2

        def to_screen(x, y):
            return ox + x * scale, oy + (h - y) * scale

        for piece in self.result.pieces:
            p.setPen(QPen(QColor("#6b5233"), 1.0))
            p.setBrush(QColor(PIECE_COLORS.get(piece.kind, "#d4b896")))
            p.drawPath(self._path(piece.cut, to_screen))
            if piece.engrave:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor("#5c4033"))
                p.drawPath(self._path(piece.engrave, to_screen))
        if self.texture is not None:
            # Image raster en filigrane sur les lettres (comme les dessous de verre) : le blanc laisse le bois.
            art = QPainterPath()
            for piece in self.result.pieces:
                if piece.kind in ("letter", "word"):
                    art.addPath(self._path(piece.cut, to_screen))
            p.save()
            p.setClipPath(art)
            p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Multiply)
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
            p.drawImage(QRectF(ox, oy, w * scale, h * scale), self.texture)
            p.restore()
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor("#e8e8e8"), 1, Qt.PenStyle.DashLine))
        for (x0, y0), (x1, y1) in self.result.strings:
            a, b = to_screen(x0, y0), to_screen(x1, y1)
            p.drawLine(QPointF(*a), QPointF(*b))


class GarlandGeneratorDialog(QDialog):
    def __init__(self, parent=None, layers=None, saved_settings=None):
        super().__init__(parent)
        # Pas de boutons à elle : « Importer », « Réinitialiser » et l'erreur sont dans le pied de la fenêtre des
        # générateurs, qui lit page_state.
        self.page_state = PageState(self)
        self._error_text = ""
        self.setWindowTitle(tr("garland.title"))
        self.resize(980, 680)
        self.layers = layers or []
        saved = {**DEFAULT_SETTINGS, **(saved_settings or {})}

        root = QHBoxLayout(self)
        left_host = QWidget()
        left = QVBoxLayout(left_host)
        content = QWidget()
        column = QVBoxLayout(content)

        # -- type et texte
        main_form = QFormLayout()
        self.combo_mode = self._combo(main_form, "garland.mode", [(tr(f"garland.mode.{m}"), m) for m in gl.MODES],
                                      saved["mode"])
        self.edit_text = QPlainTextEdit(saved["text"])
        self.edit_text.setPlaceholderText(tr("garland.text_placeholder"))
        self.edit_text.setFixedHeight(70)
        main_form.addRow(tr("garland.text"), self.edit_text)
        font_row = QWidget()
        font_layout = QHBoxLayout(font_row)
        font_layout.setContentsMargins(0, 0, 0, 0)
        self.combo_font = FontComboBox()
        self.combo_font.setCurrentFont(QFont(saved["font"]))
        self.chk_bold = QCheckBox(tr("garland.bold"))
        self.chk_bold.setChecked(bool(saved["bold"]))
        self.chk_italic = QCheckBox(tr("garland.italic"))
        self.chk_italic.setChecked(bool(saved["italic"]))
        font_layout.addWidget(self.combo_font, 1)
        font_layout.addWidget(self.chk_bold)
        font_layout.addWidget(self.chk_italic)
        main_form.addRow(tr("garland.font"), font_row)
        self.spin_height = self._spin(main_form, "garland.text_height", 10.0, 300.0, saved["text_height_mm"])
        self.spin_letter_gap = self._spin(main_form, "garland.letter_gap", 0.0, 50.0, saved["letter_gap_mm"])
        self.spin_line_gap = self._spin(main_form, "garland.line_gap", 0.0, 100.0, saved["line_gap_mm"])
        self.spin_outline = self._spin(main_form, "garland.outline", 0.0, 10.0, saved["outline_mm"])
        self.chk_bridge = QCheckBox(tr("garland.bridge"))
        self.chk_bridge.setChecked(bool(saved["bridge_parts"]))
        main_form.addRow("", self.chk_bridge)
        column.addLayout(main_form)

        # -- guirlande : trous d'accroche
        self.group_garland = QGroupBox(tr("garland.group_garland"))
        garland_form = QFormLayout(self.group_garland)
        self._garland_form = garland_form
        self.combo_holes = self._combo(garland_form, "garland.holes",
                                       [(tr(f"garland.holes.{n}"), n) for n in (2, 1, 0)], saved["holes"])
        self.combo_hole_style = self._combo(garland_form, "garland.hole_style",
                                            [(tr(f"garland.hole_style.{k}"), k) for k in gl.HOLE_STYLES],
                                            saved["hole_style"])
        self.spin_hole_d = self._spin(garland_form, "garland.hole_d", 2.0, 15.0, saved["hole_d_mm"])
        self.spin_hole_wall = self._spin(garland_form, "garland.hole_wall", 1.5, 10.0, saved["hole_wall_mm"])
        column.addWidget(self.group_garland)

        # -- prénom à poser : socle
        self.group_stand = QGroupBox(tr("garland.group_stand"))
        stand_form = QFormLayout(self.group_stand)
        self.combo_socle = self._combo(stand_form, "garland.socle",
                                       [(tr(f"garland.socle.{s}"), s) for s in gl.SOCLES], saved["socle"])
        self.chk_joined = QCheckBox(tr("garland.joined"))
        self.chk_joined.setChecked(bool(saved["joined"]))
        stand_form.addRow("", self.chk_joined)
        self.chk_bar = QCheckBox(tr("garland.plinth_bar"))
        self.chk_bar.setChecked(bool(saved["plinth_bar"]))
        stand_form.addRow("", self.chk_bar)
        self.spin_thickness = self._spin(stand_form, "garland.thickness", 1.0, 20.0, saved["thickness_mm"])
        self.spin_clearance = self._spin(stand_form, "garland.clearance", 0.0, 1.0, saved["clearance_mm"], 2, 0.05)
        self.spin_plinth = self._spin(stand_form, "garland.plinth_h", 2.6, 60.0, saved["plinth_h_mm"])
        self.spin_notch = self._spin(stand_form, "garland.notch_depth", 2.0, 58.0, saved["notch_depth_mm"])
        self.spin_foot_w = self._spin(stand_form, "garland.foot_width", 8.0, 200.0, saved["foot_width_mm"])
        self.spin_foot_h = self._spin(stand_form, "garland.foot_height", 5.0, 100.0, saved["foot_height_mm"])
        self.combo_feet = self._combo(stand_form, "garland.feet", [(tr(f"garland.feet.{n}"), n) for n in (2, 1)],
                                      saved["feet_per_piece"])
        self.spin_plate_d = self._spin(stand_form, "garland.plate_depth", 8.0, 200.0, saved["plate_depth_mm"])
        self.spin_plate_m = self._spin(stand_form, "garland.plate_margin", 0.0, 50.0, saved["plate_margin_mm"])
        self._stand_form = stand_form
        column.addWidget(self.group_stand)

        # -- dessin dans les lettres
        group_decor = QGroupBox(tr("garland.group_decor"))
        decor_form = QFormLayout(group_decor)
        self.combo_decor = self._combo(decor_form, "garland.decor",
                                       [(tr(f"garland.decor.{k}"), k) for k in gl.DECOR_KINDS], saved["decor"])
        self.combo_layout = self._combo(decor_form, "garland.decor_layout",
                                        [(tr(f"garland.decor_layout.{k}"), k) for k in gl.DECOR_LAYOUTS],
                                        saved["decor_layout"])
        self.combo_decor_mode = self._combo(decor_form, "garland.decor_mode",
                                            [(tr(f"garland.decor_mode.{k}"), k) for k in gl.DECOR_MODES],
                                            saved["decor_mode"])
        self.spin_decor_size = self._spin(decor_form, "garland.decor_size", 3.0, 60.0, saved["decor_size_mm"])
        self.spin_zoom = self._spin(decor_form, "garland.decor_zoom", 10.0, 1000.0, saved["decor_zoom_pct"], 0, 10.0)
        self.combo_scope = self._combo(decor_form, "garland.decor_scope",
                                       [(tr(f"garland.decor_scope.{k}"), k) for k in gl.DECOR_SCOPES],
                                       saved["decor_scope"])
        self.combo_render = self._combo(decor_form, "garland.decor_render",
                                        [(tr("garland.decor_render.vector"), False),
                                         (tr("garland.decor_render.raster"), True)], bool(saved["decor_raster"]))
        from laser_studio.plugin_api import dithering
        ALGORITHMS = dithering.ALGORITHMS
        self.combo_algo = self._combo(
            decor_form, "garland.raster_algo",
            [(tr("garland.raster_algo.default"), "")] + [(name, name) for name in ALGORITHMS],
            saved.get("raster_algo", ""))
        self.combo_algo.setToolTip(tr("gen.raster_algo.tip"))
        self.spin_dx = self._spin(decor_form, "garland.decor_dx", -200.0, 200.0, saved["decor_dx_pct"], 0, 5.0)
        self.spin_dy = self._spin(decor_form, "garland.decor_dy", -200.0, 200.0, saved["decor_dy_pct"], 0, 5.0)
        self.spin_decor_gap = self._spin(decor_form, "garland.decor_gap", 0.5, 40.0, saved["decor_gap_mm"])
        self.spin_decor_margin = self._spin(decor_form, "garland.decor_margin", 0.5, 10.0, saved["decor_margin_mm"])
        svg_row = QWidget()
        svg_layout = QHBoxLayout(svg_row)
        svg_layout.setContentsMargins(0, 0, 0, 0)
        self.edit_svg = QLineEdit(saved["decor_svg"])
        self.edit_svg.setPlaceholderText(tr("garland.svg_placeholder"))
        self.btn_svg = QPushButton(tr("garland.svg_browse"))
        self.btn_svg.clicked.connect(self._browse_svg)
        svg_layout.addWidget(self.edit_svg, 1)
        svg_layout.addWidget(self.btn_svg)
        decor_form.addRow(tr("garland.svg_file"), svg_row)
        image_row = QWidget()
        image_layout = QHBoxLayout(image_row)
        image_layout.setContentsMargins(0, 0, 0, 0)
        self.edit_image = QLineEdit(saved["decor_image"])
        self.edit_image.setPlaceholderText(tr("garland.image_placeholder"))
        self.btn_image = QPushButton(tr("garland.svg_browse"))
        self.btn_image.clicked.connect(self._browse_image)
        image_layout.addWidget(self.edit_image, 1)
        image_layout.addWidget(self.btn_image)
        decor_form.addRow(tr("garland.image_file"), image_row)
        self.chk_invert = QCheckBox(tr("garland.invert"))
        self.chk_invert.setChecked(bool(saved["decor_invert"]))
        decor_form.addRow("", self.chk_invert)
        self.spin_brightness = self._spin(decor_form, "gen.brightness", -100, 100,
                                          saved.get("decor_brightness", 0), 0)
        self.spin_brightness.setToolTip(tr("gen.brightness_tip"))
        self.spin_contrast = self._spin(decor_form, "gen.contrast", -100, 100,
                                        saved.get("decor_contrast", 0), 0)
        self.spin_contrast.setToolTip(tr("gen.contrast_tip"))
        self._decor_form = decor_form
        self._svg_row = svg_row
        self._image_row = image_row
        column.addWidget(group_decor)

        # -- calques
        layer_form = QFormLayout()
        self.combo_cut_layer = LayerPicker(self.layers, "cut")
        self.combo_engrave_layer = LayerPicker(self.layers, "engrave")
        layer_form.addRow(tr("garland.cut_layer"), self.combo_cut_layer)
        layer_form.addRow(tr("garland.engrave_layer"), self.combo_engrave_layer)
        column.addLayout(layer_form)
        column.addStretch(1)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(content)
        fit_scroll_width(scroll)
        left.addWidget(scroll, 1)

        right = QVBoxLayout()
        self.preview = GarlandPreview()
        page_flat = QWidget()
        flat = QVBoxLayout(page_flat)
        flat.setContentsMargins(0, 0, 0, 0)
        flat.addWidget(self.preview, 1)
        self.lbl_warning = QLabel()
        self.lbl_warning.setWordWrap(True)
        self.lbl_warning.setStyleSheet("color: #e5c07b;")
        flat.addWidget(self.lbl_warning)
        self.panel_3d = Plate3DPanel(saved)
        self.tabs_preview = QTabWidget()
        self.tabs_preview.addTab(page_flat, tr("garland.tab_plan"))
        self.tabs_preview.addTab(self.panel_3d, tr("garland.tab_3d"))
        right.addWidget(self.tabs_preview, 1)
        hint = QLabel(tr("garland.hint_3d"))
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #8b93a7; font-size: 12px;")
        right.addWidget(hint)
        self._dirty_3d = True
        self._built = None
        root.addWidget(left_host, 1)
        root.addLayout(right, 1)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(250)
        self._timer.timeout.connect(self._refresh_preview)
        for widget, signal in (
            (self.combo_mode, "currentIndexChanged"), (self.edit_text, "textChanged"),
            (self.combo_font, "currentFontChanged"), (self.chk_bold, "toggled"), (self.chk_italic, "toggled"),
            (self.spin_height, "valueChanged"), (self.spin_letter_gap, "valueChanged"),
            (self.spin_line_gap, "valueChanged"), (self.spin_outline, "valueChanged"),
            (self.chk_bridge, "toggled"), (self.combo_holes, "currentIndexChanged"),
            (self.combo_hole_style, "currentIndexChanged"), (self.spin_hole_d, "valueChanged"),
            (self.spin_zoom, "valueChanged"), (self.combo_scope, "currentIndexChanged"),
            (self.spin_dx, "valueChanged"), (self.spin_dy, "valueChanged"),
            (self.combo_render, "currentIndexChanged"), (self.combo_algo, "currentIndexChanged"),
            (self.spin_hole_wall, "valueChanged"), (self.edit_image, "textChanged"), (self.chk_invert, "toggled"),
            (self.spin_brightness, "valueChanged"), (self.spin_contrast, "valueChanged"),
            (self.combo_socle, "currentIndexChanged"), (self.chk_joined, "toggled"), (self.chk_bar, "toggled"),
            (self.spin_thickness, "valueChanged"), (self.spin_clearance, "valueChanged"),
            (self.spin_plinth, "valueChanged"), (self.spin_notch, "valueChanged"),
            (self.spin_foot_w, "valueChanged"), (self.spin_foot_h, "valueChanged"),
            (self.combo_feet, "currentIndexChanged"), (self.spin_plate_d, "valueChanged"),
            (self.spin_plate_m, "valueChanged"), (self.combo_decor, "currentIndexChanged"),
            (self.combo_layout, "currentIndexChanged"), (self.combo_decor_mode, "currentIndexChanged"),
            (self.spin_decor_size, "valueChanged"), (self.spin_decor_gap, "valueChanged"),
            (self.spin_decor_margin, "valueChanged"), (self.edit_svg, "textChanged"),
        ):
            getattr(widget, signal).connect(self._schedule)
        self.chk_bar.toggled.connect(self._update_visibility)
        self.chk_joined.toggled.connect(self._update_visibility)
        self.tabs_preview.currentChanged.connect(self._show_3d_if_needed)
        self.panel_3d.thickness_changed.connect(self._thickness_from_3d)
        self.spin_thickness.valueChanged.connect(self._thickness_to_3d)
        for widget in (self.combo_mode, self.combo_socle, self.combo_decor, self.combo_layout, self.combo_holes,
                        self.combo_render, self.combo_decor_mode):
            widget.currentIndexChanged.connect(self._update_visibility)
        self.combo_font.currentFontChanged.connect(self._update_italic)
        self._update_italic()
        self._update_visibility()
        self._refresh_preview()

    # -- fabrique de champs

    @staticmethod
    def _spin(form, key, lo, hi, value, decimals=1, step=None):
        spin = QDoubleSpinBox()
        spin.setRange(lo, hi)
        spin.setDecimals(decimals)
        if step:
            spin.setSingleStep(step)
        spin.setValue(float(value))
        form.addRow(tr(key), spin)
        return spin

    @staticmethod
    def _combo(form, key, items, current):
        combo = QComboBox()
        for label, data in items:
            combo.addItem(label, data)
        index = combo.findData(current)
        if index >= 0:
            combo.setCurrentIndex(index)
        form.addRow(tr(key), combo)
        return combo

    @staticmethod
    def _show_row(form, widget, visible):
        """Montre ou cache un champ de formulaire avec son libellé."""
        widget.setVisible(visible)
        label = form.labelForField(widget)
        if label is not None:
            label.setVisible(visible)

    def _schedule(self, *_args):
        self._timer.start()

    def _update_italic(self, *_args):
        """« Italique » grisé quand la police n'a pas de style italique (Rubik embarqué, Dancing Script)."""
        styles = QFontDatabase.styles(self.combo_font.currentFont().family())
        has_italic = any("italic" in style.lower() or "oblique" in style.lower() for style in styles)
        self.chk_italic.setEnabled(has_italic)
        self.chk_italic.setToolTip("" if has_italic else tr("garland.italic_none"))

    def _update_visibility(self, *_args):
        stand = self.combo_mode.currentData() == "stand"
        self.group_garland.setVisible(not stand)
        has_holes = self.combo_holes.currentData() != 0
        for widget in (self.combo_hole_style, self.spin_hole_d, self.spin_hole_wall):
            self._show_row(self._garland_form, widget, has_holes)
        self.group_stand.setVisible(stand)
        socle = self.combo_socle.currentData()
        form = self._stand_form
        self._show_row(form, self.spin_thickness, socle != "none")
        self._show_row(form, self.spin_clearance, socle != "none")
        self._show_row(form, self.chk_bar, socle == "base")
        no_bar = socle == "notch" or (socle == "base" and not self.chk_bar.isChecked())
        if no_bar and self.chk_joined.isChecked():
            self.chk_joined.setChecked(False)            # une lettre = une pièce (encoche ou tenon dans la lettre)
        self.chk_joined.setEnabled(not no_bar)
        joined_plinth = socle == "none" and self.chk_joined.isChecked()
        self._show_row(form, self.spin_plinth, socle == "cross" or (socle == "base" and not no_bar) or joined_plinth)
        for widget in (self.spin_notch, self.spin_foot_w, self.spin_foot_h):
            self._show_row(form, widget, socle in ("cross", "notch"))
        self._show_row(form, self.combo_feet, socle in ("cross", "notch"))
        for widget in (self.spin_plate_d, self.spin_plate_m):
            self._show_row(form, widget, socle == "base")
        decor = self.combo_decor.currentData()
        has_decor = decor != "none"
        dform = self._decor_form
        # « Recouvre la lettre » : image ou SVG seulement, et gravé (découpée, elle ferait tomber la lettre)
        fill_item = self.combo_layout.model().item(self.combo_layout.findData("fill"))
        fill_ok = decor in ("svg", "image")
        fill_item.setEnabled(fill_ok)
        if not fill_ok and self.combo_layout.currentData() == "fill":
            self.combo_layout.setCurrentIndex(self.combo_layout.findData("single"))
        fill = has_decor and self.combo_layout.currentData() == "fill"
        if fill and self.combo_decor_mode.currentData() != "engrave":
            self.combo_decor_mode.setCurrentIndex(self.combo_decor_mode.findData("engrave"))
        self._show_row(dform, self.combo_layout, has_decor)
        self._show_row(dform, self.combo_decor_mode, has_decor and not fill)
        self._show_row(dform, self.spin_decor_size, has_decor and not fill)
        self._show_row(dform, self.spin_decor_margin, has_decor)
        for widget in (self.spin_zoom, self.combo_scope, self.spin_dx, self.spin_dy):
            self._show_row(dform, widget, fill)
        self._show_row(dform, self.combo_render, fill and decor == "image")
        self._show_row(dform, self.combo_algo,
                       fill and decor == "image" and bool(self.combo_render.currentData()))
        self._show_row(dform, self.spin_decor_gap, has_decor and self.combo_layout.currentData() == "pattern")
        # Ajouré : une cloison de moins de MIN_WALL_MM entre deux dessins casserait à la découpe.
        self.spin_decor_gap.setMinimum(gl.MIN_WALL_MM if self.combo_decor_mode.currentData() == "cut" else 0.5)
        self.spin_letter_gap.setMinimum(0.0 if stand else 1.0)      # guirlande : des pièces séparées
        self._show_row(dform, self._svg_row, decor == "svg")
        self._show_row(dform, self._image_row, decor == "image")
        self._show_row(dform, self.chk_invert, decor == "image")
        self._show_row(dform, self.spin_brightness, decor == "image")
        self._show_row(dform, self.spin_contrast, decor == "image")

    def _browse_svg(self):
        path, _ = QFileDialog.getOpenFileName(self, tr("garland.svg_file"), self.edit_svg.text(),
                                              "SVG (*.svg)")
        if path:
            self.edit_svg.setText(path)

    def _browse_image(self):
        path, _ = QFileDialog.getOpenFileName(self, tr("garland.image_file"), self.edit_image.text(),
                                              "Images (*.png *.jpg *.jpeg *.bmp *.webp *.gif)")
        if path:
            self.edit_image.setText(path)

    # -- valeurs lues par le contrôleur

    def cut_layer_id(self):
        return self.combo_cut_layer.currentData()

    def engrave_layer_id(self):
        return self.combo_engrave_layer.currentData()

    def font_options(self):
        italic = self.chk_italic.isChecked() and self.chk_italic.isEnabled()
        return self.combo_font.currentFont().family(), self.chk_bold.isChecked(), italic

    def params(self) -> gl.GarlandParams:
        return gl.GarlandParams(
            mode=self.combo_mode.currentData(), text=self.edit_text.toPlainText(),
            text_height_mm=self.spin_height.value(), letter_gap_mm=self.spin_letter_gap.value(),
            line_gap_mm=self.spin_line_gap.value(), outline_mm=self.spin_outline.value(),
            bridge_parts=self.chk_bridge.isChecked(), holes=self.combo_holes.currentData(),
            hole_style=self.combo_hole_style.currentData(),
            hole_d_mm=self.spin_hole_d.value(), hole_wall_mm=self.spin_hole_wall.value(),
            socle=self.combo_socle.currentData(), joined=self.chk_joined.isChecked(),
            plinth_bar=self.chk_bar.isChecked(),
            thickness_mm=self.spin_thickness.value(), clearance_mm=self.spin_clearance.value(),
            plinth_h_mm=self.spin_plinth.value(), notch_depth_mm=self.spin_notch.value(),
            foot_width_mm=self.spin_foot_w.value(), foot_height_mm=self.spin_foot_h.value(),
            feet_per_piece=self.combo_feet.currentData(), plate_depth_mm=self.spin_plate_d.value(),
            plate_margin_mm=self.spin_plate_m.value(), decor=self.combo_decor.currentData(),
            decor_layout=self.combo_layout.currentData(), decor_mode=self.combo_decor_mode.currentData(),
            decor_size_mm=self.spin_decor_size.value(), decor_gap_mm=self.spin_decor_gap.value(),
            decor_margin_mm=self.spin_decor_margin.value(), decor_svg=self.edit_svg.text().strip(),
            decor_image=self.edit_image.text().strip(), decor_invert=self.chk_invert.isChecked(),
            decor_brightness=int(self.spin_brightness.value()),
            decor_contrast=int(self.spin_contrast.value()),
            decor_zoom_pct=self.spin_zoom.value(), decor_scope=self.combo_scope.currentData(),
            decor_dx_pct=self.spin_dx.value(), decor_dy_pct=self.spin_dy.value(),
            decor_raster=self.combo_render.currentData() is True and self.combo_render.isVisibleTo(self))

    def settings(self):
        """Les réglages mémorisés pour la prochaine ouverture."""
        p = self.params()
        family, bold, _italic = self.font_options()
        italic = self.chk_italic.isChecked()            # gardé même grisé : il revient avec une police qui l'a
        saved = {field: getattr(p, field) for field in DEFAULT_SETTINGS if hasattr(p, field)}
        saved.update({"font": family, "bold": bold, "italic": italic, "material": self.panel_3d.material(),
                      "raster_algo": self.combo_algo.currentData() or ""})
        return saved

    def reset_settings(self):
        """« Réinitialiser » (pied de la fenêtre des générateurs) : tous les réglages par défaut."""
        d = DEFAULT_SETTINGS
        for combo, key in ((self.combo_mode, "mode"), (self.combo_holes, "holes"),
                           (self.combo_hole_style, "hole_style"), (self.combo_socle, "socle"),
                           (self.combo_feet, "feet_per_piece"), (self.combo_decor, "decor"),
                           (self.combo_layout, "decor_layout"), (self.combo_decor_mode, "decor_mode"),
                           (self.combo_scope, "decor_scope"), (self.combo_render, "decor_raster"),
                           (self.combo_algo, "raster_algo")):
            combo.setCurrentIndex(max(0, combo.findData(d.get(key))))
        for spin, key in ((self.spin_height, "text_height_mm"), (self.spin_letter_gap, "letter_gap_mm"),
                          (self.spin_line_gap, "line_gap_mm"), (self.spin_outline, "outline_mm"),
                          (self.spin_hole_d, "hole_d_mm"), (self.spin_hole_wall, "hole_wall_mm"),
                          (self.spin_thickness, "thickness_mm"), (self.spin_clearance, "clearance_mm"),
                          (self.spin_plinth, "plinth_h_mm"), (self.spin_notch, "notch_depth_mm"),
                          (self.spin_foot_w, "foot_width_mm"), (self.spin_foot_h, "foot_height_mm"),
                          (self.spin_plate_d, "plate_depth_mm"), (self.spin_plate_m, "plate_margin_mm"),
                          (self.spin_decor_size, "decor_size_mm"), (self.spin_decor_gap, "decor_gap_mm"),
                          (self.spin_decor_margin, "decor_margin_mm"), (self.spin_zoom, "decor_zoom_pct"),
                          (self.spin_dx, "decor_dx_pct"), (self.spin_dy, "decor_dy_pct"),
                          (self.spin_brightness, "decor_brightness"), (self.spin_contrast, "decor_contrast")):
            spin.setValue(d.get(key, 0) if key in ("decor_brightness", "decor_contrast") else d[key])
        self.chk_bridge.setChecked(d["bridge_parts"])
        self.chk_joined.setChecked(d["joined"])
        self.chk_bar.setChecked(d["plinth_bar"])
        self._update_visibility()
        self._timer.start()

    def _raster_texture(self, params, result, ppm):
        """(QImage, largeur mm, hauteur mm) de l'image raster composée sur les lettres, ou None."""
        if not params.decor_raster:
            return None
        from . import raster as garland_raster
        try:
            composed = garland_raster.compose_raster(
                result, params.decor_image, params.decor_zoom_pct, params.decor_scope, params.decor_dx_pct,
                params.decor_dy_pct, params.decor_margin_mm, params.decor_invert, ppm,
                brightness=getattr(params, "decor_brightness", 0),
                contrast=getattr(params, "decor_contrast", 0))
        except Exception:  # noqa: BLE001  fichier illisible : pas de filigrane, l'erreur sortira à l'import
            return None
        if composed is None:
            return None
        image, width, height = composed
        qimage = QImage(image.convert("RGBA").tobytes("raw", "RGBA"), image.width, image.height,
                        QImage.Format.Format_RGBA8888).copy()
        return qimage, width, height

    def _thickness_from_3d(self):
        self.spin_thickness.setValue(min(max(self.panel_3d.thickness(), 1.0), 20.0))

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
        result = self._built
        if result is None:
            self.panel_3d.set_message(self._error_text or tr("plate3d.empty"))
            return
        try:
            faces = plate_3d.garland_faces(result, self.spin_thickness.value())
            texture = self._raster_texture(self.params(), result, 10.0)
            if faces:
                self.panel_3d.set_faces(faces, "", texture)
            else:
                self.panel_3d.set_message(tr("plate3d.empty"))
        except Exception as e:  # noqa: BLE001
            self.panel_3d.set_message(str(e))

    def _refresh_preview(self):
        try:
            family, bold, italic = self.font_options()
            params = self.params()
            result = gg.build_garland(params, family, bold, italic)
            self._built = result
            texture = self._raster_texture(params, result, 6.0)
            self.preview.set_result(result, texture[0] if texture else None)
            self.lbl_warning.setText("\n".join(garland_warning_text(w) for w in result.warnings))
            self._show_error("")
        except gl.GarlandError as e:
            self._built = None
            self.preview.set_result(None)
            self.lbl_warning.clear()
            self._show_error(generator_error_text("garland", e))
        except Exception as e:  # noqa: BLE001  l'aperçu ne doit jamais faire tomber la fenêtre (comme les autres)
            self._built = None
            self.preview.set_result(None)
            self._show_error(str(e))
        self._dirty_3d = True
        self._show_3d_if_needed()

    def _show_error(self, message):
        """Erreur des réglages (ou "" : plus d'erreur) : dans le pied de la fenêtre des générateurs, Importer grisé."""
        self._error_text = message
        self.page_state.update(ready=not message, status=message, level="error" if message else "")
