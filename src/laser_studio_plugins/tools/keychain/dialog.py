""""Name keychain" dialog (NameKey way): live preview of cut + engraving."""
import os

import numpy as np
from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import (
    QAbstractItemView, QApplication, QCheckBox, QComboBox, QDialog, QFileDialog, QFormLayout,
    QFrame, QHBoxLayout, QHeaderView, QPushButton, QScrollArea, QTableView, QVBoxLayout, QWidget,
)

from laser_studio.plugin_api import (
    generator_error_text, get_current_language, get_logger, plate_3d, plate_texture, tr,
)
from laser_studio.plugin_ui import (
    TEXT_FONT, ChoiceButtons, FontRow, LayerPicker, PageState, PlanAnd3DTabs, Plate3DPanel, BackgroundPreview,
    PreviewPane, Section, ZoomablePreview, double_spin, fit_scroll_width, import_names, texture_from_pil, theme_color,
    warning_color, with_slider,
)

from . import build as kb
from . import generator as kg
from . import image as ki
from .sheet import SheetError, SheetPlan
from .rows import COPIES, VALUE, KeychainRows, rows_from_settings, split_lines


log = get_logger()
# Couleurs des pastilles de la légende : celles des tracés de KeychainPreview
LEGEND_COLORS = {"cut": "#ff4b4b", "engrave": "#4da6ff", "outline": "#4da6ff", "image": "#4da6ff",
                 "letters": "#3dba5c"}
GHOST_OPACITY = 0.3          # dernière pièce valide, estompée, sous un message d'erreur
# Sections repliables des réglages, dans l'ordre de la fenêtre (« text » en mode prénom, « image » et « engraving »
# en mode image)
SECTIONS = ("text", "image", "engraving", "plate", "ring", "sheet", "layers")
# Champ(s) en cause pour chaque code d'erreur (KeychainError, et KeychainImageError qui garde son code) : encadrés
# en rouge (propriété « error » du thème), leur section dépliée
ERROR_FIELDS = {
    "empty_text": ("table",), "text_height": ("spin_text_h",), "margin": ("spin_margin",),
    "ring_position": ("combo_ring",), "ring_outer": ("spin_ring_d",), "ring_hole": ("spin_hole_d",),
    "no_image": ("table",), "image_missing": ("table",), "image_unreadable": ("table",), "image_empty": ("table",),
    "image_height": ("spin_image_h",), "image_too_large": ("spin_image_h",), "image_engrave": ("combo_engrave",),
    "shape": ("combo_shape",), "corner": ("spin_corner",), "mask_source": ("combo_mask",),
    "ai_unavailable": ("combo_mask",), "ai_failed": ("combo_mask",), "threshold": ("spin_threshold",),
    "smooth": ("spin_smooth",), "offset": ("spin_off_x", "spin_off_y"), "brightness": ("spin_brightness",),
    "contrast": ("spin_contrast",),
}
COMBO_CHARS = 14             # largeur des listes (caractères) : un libellé long ne doit pas élargir la colonne
DEFAULT_SHEET = (400.0, 300.0)   # feuille de la planche si la fenêtre n'en reçoit pas (mm)


class KeychainPreview(ZoomablePreview):
    """Live preview: cut base (red) and engraved text (blue/cyan), Y up."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(360, 280)
        self.result: kg.KeychainResult | None = None
        self.ghost: kg.KeychainResult | None = None   # dernière pièce valide, estompée sous un message d'erreur
        self.message = ""
        self._thumb = (None, None)          # (chemin, QImage) : vignette du porte-clés raster

    def set_result(self, result: kg.KeychainResult | None, message: str = "", ghost=None):
        """`ghost`: part to show dimmed when `result` is missing (the last valid one, under the error message).

        Args:
            result: keychain or board result to draw, or None.
            message: error or information text.
            ghost: part to show dimmed.
        """
        self.result = result
        self.ghost = ghost if result is None else None
        self.message = message
        self.update()

    def paintEvent(self, _event):
        """Draw the keychain.

        Args:
            _event: paint event, unused.
        """
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), theme_color("canvas", "#1a1d24"))
        result = self.result or self.ghost
        faded = self.result is None and self.ghost is not None
        base_opacity = GHOST_OPACITY if faded else 1.0
        p.setOpacity(base_opacity)

        # Planche (ou ancien lot) : chaque pièce porte ses tracés ; un porte-clés seul est sa propre pièce
        pieces = (getattr(result, "pieces", None) or [result]) if result else []

        def gather(attr):
            return [c for piece in pieces for c in (getattr(piece, attr, None) or [])]

        base = gather("base_contours")
        if base:
            w = max(result.width, 1e-6)
            h = max(result.height, 1e-6)
            pad = 24
            s = min((self.width() - 2 * pad) / w, (self.height() - 2 * pad) / h) * self.zoom
            ox = (self.width() - w * s) / 2.0 + self.pan.x()
            oy = (self.height() - h * s) / 2.0 + h * s + self.pan.y()

            def to_qpath(contours):
                qp = QPainterPath()
                qp.setFillRule(Qt.FillRule.OddEvenFill)
                for c in contours:
                    qp.moveTo(ox + c[0][0] * s, oy - c[0][1] * s)
                    for x, y in c[1:]:
                        qp.lineTo(ox + x * s, oy - y * s)
                    qp.closeSubpath()
                return qp

            two = getattr(result, "two_layers", False)
            glue = getattr(result, "glue_letters", False)
            box = getattr(result, "image_box", None)
            raster = getattr(result, "engrave", "") == "raster" and box

            # --- Pièce GAUCHE (fond) ---
            if base:
                base_qp = to_qpath(base)
                p.setBrush(QColor(201, 164, 107, 75))
                p.setPen(QPen(QColor("#ff4b4b"), 1.6))
                p.drawPath(base_qp)

            if raster:
                # Gravure raster : l'image recadrée sur l'objet, dans son cadre (là où l'image du canevas ira)
                target = QRectF(ox + box[0] * s, oy - (box[1] + box[3]) * s, box[2] * s, box[3] * s)
                thumb = self._thumbnail(result)
                left, top, right, bottom = result.crop_px
                sw, sh = max(1, right - left), max(1, bottom - top)
                if thumb is not None:
                    # La zone déborde de l'image (bordure, anneau) : on ne dessine que la partie qui existe,
                    # à son échelle dans le cadre
                    x0, y0 = max(left, 0), max(top, 0)
                    x1, y1 = min(right, thumb.width()), min(bottom, thumb.height())
                    if x1 > x0 and y1 > y0:
                        part = QRectF(target.x() + (x0 - left) / sw * target.width(),
                                      target.y() + (y0 - top) / sh * target.height(),
                                      (x1 - x0) / sw * target.width(), (y1 - y0) / sh * target.height())
                        p.save()
                        p.setClipPath(base_qp)           # comme à la gravure : rien en dehors de la découpe
                        # Opacité haute pour juger luminosité/contraste ; le beige de fond ne doit pas noyer l'image
                        p.setOpacity(0.92 * base_opacity)
                        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
                        p.drawImage(part, thumb, QRectF(x0, y0, x1 - x0, y1 - y0))
                        p.restore()
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.setPen(QPen(QColor("#4da6ff"), 1.2, Qt.PenStyle.DashLine))
                p.drawRect(target)

            if two:
                # Contour fin du prénom (guide de collage)
                if gather("outline_contours"):
                    out_qp = to_qpath(gather("outline_contours"))
                    p.setBrush(Qt.BrushStyle.NoBrush)
                    p.setPen(QPen(QColor("#4da6ff"), 1.4))
                    p.drawPath(out_qp)

                # --- Pièce DROITE (dessus) ---
                top_base = gather("top_base_contours")
                if top_base:
                    top_qp = to_qpath(top_base)
                    p.setBrush(QColor(201, 164, 107, 55))
                    p.setPen(QPen(QColor("#ff4b4b"), 1.6))
                    p.drawPath(top_qp)

                top_text = gather("top_text_contours")
                if top_text:
                    letters_qp = to_qpath(top_text)
                    p.setBrush(QColor(120, 220, 140, 180))
                    p.setPen(QPen(QColor("#3dba5c"), 1.0))
                    p.drawPath(letters_qp)
            else:
                # Classique : texte gravé. Lettres à coller : le même texte gravé = repère de placement
                if gather("text_contours"):
                    text_qp = to_qpath(gather("text_contours"))
                    p.setBrush(QColor(77, 166, 255, 160))
                    p.setPen(QPen(QColor("#4da6ff"), 1.0))
                    p.drawPath(text_qp)
                # --- Pièce DROITE : les lettres seules, découpées, à coller sur la gravure ---
                glue_letters = gather("top_text_contours")
                if glue and glue_letters:
                    letters_qp = to_qpath(glue_letters)
                    p.setBrush(QColor(120, 220, 140, 180))
                    p.setPen(QPen(QColor("#3dba5c"), 1.0))
                    p.drawPath(letters_qp)

        p.setOpacity(1.0)

        if self.message:
            area = self.rect().adjusted(10, 8, -10, -8)
            flags = Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap
            if faded:
                # Le message passe sur la pièce estompée : un fond sombre le garde lisible
                box = p.boundingRect(area, flags, self.message).adjusted(-6, -4, 6, 4)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(0, 0, 0, 170))
                p.drawRoundedRect(QRectF(box), 4, 4)
            p.setPen(QColor(warning_color(theme_color("canvas", "#1a1d24").name())))
            p.drawText(area, flags, self.message)
        p.end()


    def _thumbnail(self, result):
        """Source image (possibly tone adjusted) at its ORIGINAL size.

        `crop_px` of the result is in pixels of the original image: it is not resized here, otherwise the framing
        of the preview goes wrong. PIL → QImage conversion always in RGBA8888 (4 byte aligned rows: Format_RGB888
        without bytesPerLine distorts the image).

        Args:
            result: result with `preview_image` or `image_path`.

        Returns:
            The `QImage`, or None without a readable image.
        """
        if getattr(result, "preview_image", None) is not None:    # planche : image composée, déjà en mémoire
            return result.preview_image
        path = getattr(result, "image_path", "")
        bright = int(getattr(result, "brightness", 0) or 0)
        contrast = int(getattr(result, "contrast", 0) or 0)
        key = (path, bright, contrast)
        if self._thumb[0] == key:
            return self._thumb[1]
        if not path:
            self._thumb = (key, None)
            return None
        try:
            if bright or contrast:
                from PIL import Image as PilImage
                from laser_studio.plugin_api import dithering
                apply_tone = dithering.apply_tone
                pil = PilImage.open(path)
                if pil.mode in ("RGBA", "LA") or (pil.mode == "P" and "transparency" in pil.info):
                    pil = PilImage.alpha_composite(
                        PilImage.new("RGBA", pil.size, (255, 255, 255, 255)),
                        pil.convert("RGBA"),
                    )
                pil = apply_tone(pil.convert("RGBA"), bright, contrast)
                # RGBA8888 : largeur × 4 toujours alignée — pas de décalage de lignes
                data = pil.tobytes("raw", "RGBA")
                qimg = QImage(data, pil.width, pil.height, pil.width * 4,
                              QImage.Format.Format_RGBA8888).copy()
            else:
                qimg = QImage(path)
                if qimg.isNull():
                    qimg = None
        except Exception:
            log.warning("Porte-clés : miniature de l'image impossible", exc_info=True)
            qimg = None
        self._thumb = (key, qimg)
        return qimg


# Valeurs par défaut des réglages (une seule source : le constructeur s'en sert pour les clés absentes d'un
# projet ou des préférences, et « Réinitialiser » les remet).
DEFAULT_SETTINGS = {
    "settings_version": kg.SETTINGS_VERSION,
    "source": "text", "text": "Emma", "font": TEXT_FONT, "bold": True, "italic": False,
    "text_height_mm": 14.0, "letter_spacing": 100.0, "margin_mm": 3.0, "bridge_isolated": True,
    "glue_letters": False, "two_layers": False,
    "ring_position": "Gauche", "ring_outer_d": 9.0, "ring_hole_d": 4.0, "ring_overlap_mm": 2.0,
    "image_path": "", "image_height_mm": 30.0, "image_engrave": "vector", "image_invert": False,
    "raster_algo": "",
    "image_brightness": 0, "image_contrast": 0,
    "image_shape": "silhouette", "image_corner_mm": 5.0, "image_mask": "auto", "image_threshold": 0,
    "image_smooth_mm": 0.0, "image_offset_x_mm": 0.0, "image_offset_y_mm": 0.0,
    "folded_sections": ["sheet", "layers"],
}


class KeychainGeneratorDialog(QDialog):
    """`job_offset`: current (X, Y) of "Job position" (mm), or None. The "Job position" field starts from it and
    only appears if it is given: it is not a setting of the keychain, it comes from the job and goes back to it.
    """

    def __init__(self, parent=None, layers=None, saved_settings=None, job_offset=None, sheet=None):
        super().__init__(parent)
        # Pas de boutons à elle : « Importer » (« Poser 10 porte-clés »), « Réinitialiser » et l'état sont dans le
        # pied de la fenêtre des générateurs, qui lit page_state.
        self.page_state = PageState(self, reset_tip=tr("keychain.reset_tip"))
        self._error_text = ""                    # erreur des réglages affichés, montrée dans le pied
        self.sheet = tuple(sheet or DEFAULT_SHEET)        # feuille (mm) où la planche est rangée
        self.setWindowTitle(tr("keychain.title"))
        self.layers = layers or []
        saved = {**DEFAULT_SETTINGS, **kg.migrate_settings(saved_settings, TEXT_FONT)}

        root = QHBoxLayout(self)
        left = QVBoxLayout()
        column = QVBoxLayout()
        column.setSpacing(2)

        # Source : un prénom (texte) ou une image (silhouette + gravure de l'image)
        self.combo_source = QComboBox()
        self.combo_source.addItem(tr("keychain.source_text"), "text")
        self.combo_source.addItem(tr("keychain.source_image"), "image")
        self._select(self.combo_source, saved.get("source", "text"))
        source_form = QFormLayout()
        source_form.setContentsMargins(18, 0, 0, 0)
        source_form.addRow(tr("keychain.source"), self.combo_source)
        column.addLayout(source_form)

        # Les porte-clés à fabriquer : une ligne par prénom (ou par image), avec ses exemplaires ; les réglages
        # en dessous sont communs à toutes les lignes. Une liste par source : passer à l'image ne perd pas les prénoms.
        self.lists = {source: KeychainRows(source, rows_from_settings(saved, source), self)
                      for source in ("text", "image")}
        self.table = QTableView()
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        triggers = QAbstractItemView.EditTrigger
        self.table.setEditTriggers(triggers.DoubleClicked | triggers.EditKeyPressed | triggers.AnyKeyPressed
                                   | triggers.SelectedClicked)
        self.table.verticalHeader().hide()
        self.table.setMinimumHeight(200)
        self.table.setMaximumHeight(200)        # environ 5 lignes
        list_buttons = QHBoxLayout()
        list_buttons.setContentsMargins(0, 0, 0, 0)
        self.btn_add = QPushButton(tr("keychain.list.add"))
        self.btn_add.clicked.connect(self._add_rows)
        self.btn_paste = QPushButton(tr("keychain.list.paste"))
        self.btn_paste.setToolTip(tr("keychain.list.paste_tip"))
        self.btn_paste.clicked.connect(self._paste_rows)
        self.btn_csv = QPushButton(tr("csv.button"))
        self.btn_csv.setToolTip(tr("csv.button_tip"))
        self.btn_csv.clicked.connect(self._import_csv)
        self.btn_remove = QPushButton(tr("keychain.sheet.remove"))
        self.btn_remove.clicked.connect(self._remove_rows)
        for button in (self.btn_add, self.btn_paste, self.btn_csv, self.btn_remove):
            list_buttons.addWidget(button)
        list_box = QVBoxLayout()
        list_box.setContentsMargins(18, 4, 0, 4)
        list_box.setSpacing(4)
        list_box.addWidget(self.table)
        list_box.addLayout(list_buttons)
        column.addLayout(list_box)

        # Réglages rangés en sections repliables ; l'état replié est gardé avec les réglages
        folded = set(saved.get("folded_sections", DEFAULT_SETTINGS["folded_sections"]))
        self.sections = {}
        for key in SECTIONS:
            # « Planche » : le libellé déjà traduit de la planche
            title = tr("keychain.sheet") if key == "sheet" else tr(f"keychain.section.{key}")
            section = Section(title, key not in folded)
            self.sections[key] = section
            column.addWidget(section)
        column.addStretch(1)
        text_form = self.sections["text"].form
        image_form = self.sections["image"].form
        engrave_form = self.sections["engraving"].form
        plate_form = self.sections["plate"].form
        ring_form = self.sections["ring"].form
        sheet_form = self.sections["sheet"].form
        layers_form = self.sections["layers"].form

        # --- Image : taille et forme de la découpe (les fichiers sont les lignes de la liste) ---------------------
        self.spin_image_h = self._spin(4.0, 150.0, saved.get("image_height_mm", 30.0), " mm")
        image_form.addRow(tr("keychain.image_height"), self._slider(self.spin_image_h))

        # Forme de la découpe : suivre l'objet, ou le cadre de l'image (photo, image pleine page)
        self.combo_shape = self._combo()
        for key in ki.SHAPES:
            self.combo_shape.addItem(tr(f"keychain.shape.{key}"), key)
        self._select(self.combo_shape, saved.get("image_shape", "silhouette"))
        self.combo_shape.setToolTip(tr("keychain.shape_tip"))
        image_form.addRow(tr("keychain.shape"), self.combo_shape)

        self.spin_corner = self._spin(0.0, 100.0, saved.get("image_corner_mm", 5.0), " mm")
        image_form.addRow(tr("keychain.corner"), self.spin_corner)

        self.combo_mask = self._combo()
        self.combo_mask.addItem(tr("keychain.mask.auto"), "auto")
        self.combo_mask.addItem(tr("keychain.mask.ai"), "ai")
        self.combo_mask.addItem(tr("keychain.mask.ai_text"), "ai_text")
        self._select(self.combo_mask, saved.get("image_mask", "auto"))
        self.combo_mask.setToolTip(tr("keychain.mask_tip"))
        image_form.addRow(tr("keychain.mask"), self.combo_mask)

        self.spin_threshold = self._spin(0, 254, saved.get("image_threshold", 0), "", decimals=0)
        self.spin_threshold.setSpecialValueText(tr("keychain.threshold_auto"))
        self.spin_threshold.setToolTip(tr("keychain.threshold_tip"))
        image_form.addRow(tr("keychain.threshold"), self._slider(self.spin_threshold, 1))

        self.chk_invert = QCheckBox(tr("keychain.image_invert"))
        self.chk_invert.setChecked(saved.get("image_invert", False))
        image_form.addRow("", self.chk_invert)

        self.spin_smooth = self._spin(0.0, 10.0, saved.get("image_smooth_mm", 0.0), " mm")
        self.spin_smooth.setToolTip(tr("keychain.smooth_tip"))
        image_form.addRow(tr("keychain.smooth"), self._slider(self.spin_smooth))

        # --- Gravure de l'image -------------------------------------------------------------------------------
        self.combo_engrave = self._combo()
        self.combo_engrave.addItem(tr("keychain.engrave_vector"), "vector")
        self.combo_engrave.addItem(tr("keychain.engrave_raster"), "raster")
        self.combo_engrave.addItem(tr("keychain.engrave_none"), "none")
        self._select(self.combo_engrave, saved.get("image_engrave", "vector"))
        self.combo_engrave.setToolTip(tr("keychain.engrave_tip"))
        engrave_form.addRow(tr("keychain.image_engrave"), self.combo_engrave)

        self.combo_algo = self._combo()
        self.combo_algo.addItem(tr("gen.raster_algo.default"), "")
        from laser_studio.plugin_api import dithering
        ALGORITHMS = dithering.ALGORITHMS
        for name in ALGORITHMS:
            self.combo_algo.addItem(dithering.algorithm_label(name), name)
        self._select(self.combo_algo, saved.get("raster_algo", ""))
        self.combo_algo.setToolTip(tr("gen.raster_algo.tip"))
        engrave_form.addRow(tr("keychain.raster_algo"), self.combo_algo)

        self.spin_brightness = self._spin(-100, 100, saved.get("image_brightness", 0), "", decimals=0)
        self.spin_brightness.setToolTip(tr("gen.brightness_tip"))
        engrave_form.addRow(tr("gen.brightness"), self._slider(self.spin_brightness, 1))
        self.spin_contrast = self._spin(-100, 100, saved.get("image_contrast", 0), "", decimals=0)
        self.spin_contrast.setToolTip(tr("gen.contrast_tip"))
        engrave_form.addRow(tr("gen.contrast"), self._slider(self.spin_contrast, 1))

        # Décalage de l'image dans la découpe : la découpe reste, l'image (gravure) glisse
        self.offset_box = QWidget()
        offset_row = QHBoxLayout(self.offset_box)
        offset_row.setContentsMargins(0, 0, 0, 0)
        self.spin_off_x = self._spin(-100.0, 100.0, saved.get("image_offset_x_mm", 0.0), " mm")
        self.spin_off_x.setPrefix("X ")
        self.spin_off_y = self._spin(-100.0, 100.0, saved.get("image_offset_y_mm", 0.0), " mm")
        self.spin_off_y.setPrefix("Y ")
        self.offset_box.setToolTip(tr("keychain.image_offset_tip"))
        offset_row.addWidget(self.spin_off_x)
        offset_row.addWidget(self.spin_off_y)
        engrave_form.addRow(tr("keychain.image_offset"), self.offset_box)

        # --- Texte (les prénoms sont les lignes de la liste) ----------------------------------------------------
        self.font_row = FontRow(saved)
        self._narrow(self.font_row.combo).setMinimumContentsLength(COMBO_CHARS - 6)     # Gras et Italique à côté
        text_form.addRow(tr("vector.dlg.font"), self.font_row)

        self.spin_text_h = self._spin(4.0, 150.0, saved.get("text_height_mm", 14.0), " mm")
        self.spin_text_h.setToolTip(tr("keychain.text_height_tip"))
        text_form.addRow(tr("keychain.text_height"), self._slider(self.spin_text_h))

        self.spin_spacing = self._spin(70.0, 200.0, saved.get("letter_spacing", 100.0), " %", decimals=0)
        text_form.addRow(tr("keychain.letter_spacing"), self._slider(self.spin_spacing, 1))

        # --- Plaque : bordure, îlots, et la façon de faire la pièce (prénom) -----------------------------------
        self.spin_margin = self._spin(1.0, 30.0, saved.get("margin_mm", 3.0), " mm")
        plate_form.addRow(tr("keychain.margin"), self._slider(self.spin_margin))

        self.chk_bridge = QCheckBox(tr("keychain.bridge_islands"))
        self.chk_bridge.setChecked(saved.get("bridge_isolated", True))
        plate_form.addRow("", self.chk_bridge)

        # Trois façons de faire la pièce : gravée, 2 couches (dessus évidé), ou lettres découpées à coller
        # Boutons côte à côte ; le nom complet du mode et son explication en infobulle
        self.combo_mode = ChoiceButtons()
        for key, name, tip in (("classic", "keychain.mode_classic", "keychain.mode_classic_tip"),
                               ("two_layers", "keychain.two_layers", "keychain.two_layers_tip"),
                               ("glue", "keychain.mode_glue", "keychain.mode_glue_tip")):
            self.combo_mode.addItem(tr(f"keychain.mode_short.{key}"), key, f"{tr(name)}\n\n{tr(tip)}")
        saved_mode = "glue" if saved.get("glue_letters") else "two_layers" if saved.get("two_layers") else "classic"
        self.combo_mode.setCurrentIndex(max(0, self.combo_mode.findData(saved_mode)))
        plate_form.addRow(tr("keychain.mode"), self.combo_mode)

        # --- Anneau : diamètre extérieur et trou côte à côte ----------------------------------------------------
        self.combo_ring = ChoiceButtons()
        for key in kg.RING_POSITIONS:
            self.combo_ring.addItem(tr(f"keychain.ring.{key}"), key)
        self._select(self.combo_ring, saved.get("ring_position", "Gauche"))
        ring_form.addRow(tr("keychain.ring_position"), self.combo_ring)

        self.spin_ring_d = self._spin(4.0, 40.0, saved.get("ring_outer_d", 9.0), " mm")
        self.spin_ring_d.setPrefix("Ø ")
        self.spin_ring_d.setToolTip(tr("keychain.ring_outer").rstrip(" :"))
        self.spin_hole_d = self._spin(1.5, 25.0, saved.get("ring_hole_d", 4.0), " mm")
        self.spin_hole_d.setPrefix(tr("keychain.ring_hole_prefix"))
        self.spin_hole_d.setToolTip(tr("keychain.ring_hole").rstrip(" :"))
        ring_form.addRow(tr("keychain.ring_diameters"), self._pair(self.spin_ring_d, self.spin_hole_d))

        self.spin_overlap = self._spin(0.5, 15.0, saved.get("ring_overlap_mm", 2.0), " mm")
        ring_form.addRow(tr("keychain.ring_overlap"), self.spin_overlap)

        # Planche : les porte-clés de la liste, exemplaires compris, rangés sur la feuille par l'imbrication (formes
        # réelles, rotations) ; l'aperçu montre la planche telle qu'elle sera posée.
        self.spin_gap = self._spin(0.5, 20.0, 2.0, " mm")
        self.spin_gap.setPrefix(tr("keychain.sheet.gap_prefix"))
        self.spin_gap.setToolTip(tr("keychain.sheet.gap_tip"))
        self.spin_gap.valueChanged.connect(self._schedule)
        sheet_form.addRow("", self.spin_gap)

        # --- Calques Découpe et Gravure, position du job ---------------------------------------------------------
        self.combo_cut_layer = self._narrow(LayerPicker(self.layers, "cut"))
        self.combo_engrave_layer = self._narrow(LayerPicker(self.layers, "engrave"))

        layers_form.addRow(tr("keychain.cut_layer"), self.combo_cut_layer)
        layers_form.addRow(tr("keychain.engrave_layer"), self.combo_engrave_layer)

        # Décalage du job : « Position du job » de l'application, qui déplace d'un bloc l'image raster et les objets
        # vectoriels (découpe, gravure). Pas de recalcul de l'aperçu : il ne change pas la pièce, seulement sa place.
        self._has_job_offset = job_offset is not None
        jx, jy = job_offset if job_offset is not None else (0.0, 0.0)
        self.job_offset_box = QWidget()
        job_row = QHBoxLayout(self.job_offset_box)
        job_row.setContentsMargins(0, 0, 0, 0)
        self.spin_job_x = self._spin(-1000.0, 1000.0, jx, " mm")
        self.spin_job_x.setPrefix("X ")
        self.spin_job_y = self._spin(-1000.0, 1000.0, jy, " mm")
        self.spin_job_y.setPrefix("Y ")
        self.job_offset_box.setToolTip(tr("keychain.job_offset_tip"))
        for spin in (self.spin_job_x, self.spin_job_y):
            spin.setMinimumWidth(110)          # « X -1000,0 mm » n'impose pas sa largeur à la colonne
            job_row.addWidget(spin)
        layers_form.addRow(tr("keychain.job_offset"), self.job_offset_box)
        layers_form.setRowVisible(self.job_offset_box, self._has_job_offset)

        # Une seule colonne de libellés pour toutes les sections : les champs s'alignent d'une section à l'autre
        forms = [source_form, *(section.form for section in self.sections.values())]
        labels = [form.itemAt(row, QFormLayout.ItemRole.LabelRole) for form in forms for row in range(form.rowCount())]
        labels = [item.widget() for item in labels if item is not None and item.widget() is not None]
        width = max(label.sizeHint().width() for label in labels)
        for label in labels:
            label.setMinimumWidth(width)

        # Les réglages défilent : en mode image la liste est longue, et sans défilement la fenêtre grandissait
        # au-delà de l'écran (bouton « Importer » hors de vue). Les boutons restent sous la liste, toujours visibles.
        form_host = QWidget()
        form_host.setLayout(column)
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setWidget(form_host)
        fit_scroll_width(self._scroll)
        self._form_host = form_host
        left.addWidget(self._scroll, 1)

        right = QVBoxLayout()
        # Deux vues de la même pièce : le plan (ce que le laser suit) et la plaque en 3D, dans la matière choisie.
        self.preview = KeychainPreview()
        # En haut : légende en pastilles (selon le mode) et zoom ; en bas : dimensions
        self.pane = PreviewPane(self.preview, fit_tip=tr("keychain.zoom_fit"))
        self.panel_3d = Plate3DPanel(saved)
        self.tabs_preview = PlanAnd3DTabs(self.pane, self.panel_3d, self._rebuild_3d)
        right.addWidget(self.tabs_preview, 1)

        root.addLayout(left, 4)
        root.addLayout(right, 5)

        # Aperçu calculé dans un fil à part, 180 ms après le dernier changement : la fenêtre ne fige pas.
        self._worker = BackgroundPreview(self._update_preview, self._show_preview, 180, self)
        self._shown = (None, None)               # (réglages, porte-clés) de l'aperçu affiché
        self._last_valid = (None, None)          # (source, porte-clés) : dernière pièce valide, montrée sous une erreur
        self._error_fields = []                  # champs encadrés en rouge
        self._request_key = None                 # réglages du dernier calcul demandé
        # « Calcul de l'aperçu… » seulement si le calcul dure (voir PreviewPane)
        self.pane.follow(self._worker)
        self.pane.busy_shown.connect(self._refresh_status)
        # La pièce 3D se construit seulement quand son onglet est ouvert : le plan, lui, suit chaque frappe.
        self._source_3d = ("message", "")
        self.panel_3d.thickness_changed.connect(self._rebuild_3d)

        for widget, signal in (
            (self.combo_source, "currentIndexChanged"),
            (self.spin_image_h, "valueChanged"),
            (self.combo_engrave, "currentIndexChanged"),
            (self.combo_algo, "currentIndexChanged"),
            (self.chk_invert, "toggled"),
            (self.spin_brightness, "valueChanged"),
            (self.spin_contrast, "valueChanged"),
            (self.combo_shape, "currentIndexChanged"),
            (self.spin_corner, "valueChanged"),
            (self.combo_mask, "currentIndexChanged"),
            (self.spin_threshold, "valueChanged"),
            (self.spin_smooth, "valueChanged"),
            (self.spin_off_x, "valueChanged"),
            (self.spin_off_y, "valueChanged"),
            (self.font_row, "changed"),
            (self.spin_text_h, "valueChanged"),
            (self.spin_spacing, "valueChanged"),
            (self.spin_margin, "valueChanged"),
            (self.chk_bridge, "toggled"),
            (self.combo_mode, "currentIndexChanged"),
            (self.combo_ring, "currentIndexChanged"),
            (self.spin_ring_d, "valueChanged"),
            (self.spin_hole_d, "valueChanged"),
            (self.spin_overlap, "valueChanged"),
        ):
            getattr(widget, signal).connect(self._schedule)
        self.combo_source.currentIndexChanged.connect(self._set_table_model)     # tout de suite, pas après le délai
        for rows in self.lists.values():
            for signal in (rows.dataChanged, rows.rowsInserted, rows.rowsRemoved, rows.modelReset):
                signal.connect(self._schedule)
        self._set_table_model()

        self._worker.run_now()                   # la fenêtre s'ouvre sans attendre le calcul

    @staticmethod
    def _spin(lo, hi, value, suffix, decimals=1):
        return double_spin(lo, hi, value, decimals=decimals, suffix=suffix)

    @staticmethod
    def _slider(spin, scale=10):
        return with_slider(spin, scale)

    @staticmethod
    def _narrow(combo):
        """List whose width does not follow its longest label (otherwise the settings column widens)."""
        combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        combo.setMinimumContentsLength(COMBO_CHARS)
        return combo

    def _combo(self):
        return self._narrow(QComboBox())

    @staticmethod
    def _pair(first, second):
        """Two linked fields on one row (diameters of the ring)."""
        box = QWidget()
        row = QHBoxLayout(box)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(first)
        row.addWidget(second)
        return box

    @staticmethod
    def _set_row_visible(widget, visible):
        """Show or hide the row of `widget` (label included), whether it is the field or inside the field (slider)."""
        field = widget
        while field.parentWidget() is not None:
            form = field.parentWidget().layout()
            if isinstance(form, QFormLayout) and form.indexOf(field) >= 0:
                form.setRowVisible(field, visible)
                return
            field = field.parentWidget()
        widget.setVisible(visible)

    def folded_sections(self):
        """Keys of the folded sections.

        Returns:
            The list of section keys.
        """
        return [key for key, section in self.sections.items() if not section.is_expanded()]

    @staticmethod
    def _select(combo, data):
        idx = combo.findData(data)
        if idx >= 0:
            combo.setCurrentIndex(idx)

    def _schedule(self, *_args):
        self._worker.schedule()

    def _refresh_status(self, *_busy):
        """Footer of the window: the error, "Computing the preview…", "Preview up to date" (or the number of
        keychains of the board); under the preview: the dimensions, or nothing (error).

        Args:
            _busy: signal arguments, unused.
        """
        result = self.preview.result
        plan = self._shown[1] if isinstance(self._shown[1], SheetPlan) else None
        level = ""
        if self._error_text:
            status, level = self._error_text, "error"
        elif self.pane.busy:
            status, level = tr("keychain.computing"), "busy"
        elif result is None:
            status = ""
        elif plan is not None:
            status = tr("keychain.list.status").format(n=plan.placed, w=self.sheet[0], h=self.sheet[1])
        else:
            status = tr("keychain.status_ok")
        self.page_state.update(status=status, level=level)
        size = f"{result.width:.1f} × {result.height:.1f} mm" if result is not None else ""
        self.pane.size_label.setText(size if get_current_language() == "en" else size.replace(".", ","))

    def _refresh_legend(self, result):
        """Colour swatches of the shown paths, according to the mode (the colours of KeychainPreview)."""
        if getattr(result, "two_layers", False):
            keys = ("cut", "outline", "letters")
        elif getattr(result, "glue_letters", False):
            keys = ("cut", "engrave", "letters")
        elif getattr(result, "engrave", "") == "raster":
            keys = ("cut", "image")
        elif getattr(result, "engrave", "") == "none":
            keys = ("cut",)
        else:
            keys = ("cut", "engrave")
        self.pane.set_legend([(LEGEND_COLORS[key], tr(f"keychain.legend.{key}")) for key in keys])

    def preview_busy(self) -> bool:
        """True while the preview is waiting for or running a computation.

        Returns:
            True if the preview thread is busy.
        """
        return self._worker.busy()

    def _sheet_rows(self):
        """Rows [(value, copies)] to arrange as a board, or None for a single keychain."""
        return self.rows.entries() if self.rows.total() > 1 else None

    def _preview_key(self):
        rows = self._sheet_rows()
        if rows is None:
            return repr(vars(self.params())), self.font_options()
        # Planche : la ligne choisie n'y change rien (elle ne sert qu'à la vue 3D)
        return repr(vars(kb.for_value(self.params(), ""))), self.font_options(), rows, self.spin_gap.value()

    def _fresh(self):
        """The displayed computation (keychain or board) if it matches the displayed settings, otherwise None."""
        key, shown = self._shown
        return shown if shown is not None and key == self._preview_key() else None

    def preview_result(self):
        """The keychain of the preview if it matches the displayed settings, otherwise None: "Import" takes it
        instead of computing everything again.

        Returns:
            The `KeychainResult`, or None.
        """
        shown = self._fresh()
        return None if isinstance(shown, SheetPlan) else shown

    def preview_plan(self):
        """The board of the preview (sheet.SheetPlan) if it is up to date, otherwise None: placed as is.

        Returns:
            The `SheetPlan`, or None.
        """
        shown = self._fresh()
        return shown if isinstance(shown, SheetPlan) else None

    def cut_layer_id(self):
        """Identifier of the chosen cutting layer.

        Returns:
            The identifier of the layer chosen in the list.
        """
        return self.combo_cut_layer.currentData()

    def engrave_layer_id(self):
        """Identifier of the chosen engraving layer.

        Returns:
            The identifier of the layer chosen in the list.
        """
        return self.combo_engrave_layer.currentData()

    def _sync_ok_for_sheet(self):
        """The "Import" button says what it does: "Place 10 keychains" as soon as there are several."""
        count = self.rows.total()
        self.page_state.update(import_text=tr("keychain.list.ok_place").format(n=count) if count > 1 else "")

    def sheet_entries(self):
        """Keychains to arrange as a board (SheetEntry: one per row of the list, with its copies), or None for a
        single keychain. Taken from the preview if it is up to date.

        Returns:
            A list of `SheetEntry`, or None; None also if a row cannot be made (the error is shown in the
            preview).
        """
        rows = self._sheet_rows()
        if rows is None:
            return None
        plan = self.preview_plan()
        if plan is not None:
            return plan.entries
        try:
            return kb.sheet_entries(self.params(), self.font_options(), rows)
        except kg.KeychainError as e:
            self.preview.set_result(None, error_text(e))
            return None

    def sheet_gap(self):
        """Gap between the parts (mm).

        Returns:
            The gap in mm.
        """
        return self.spin_gap.value()

    def job_offset(self):
        """(X, Y) wanted for "Job position" (mm), or None if the window did not receive the job position.

        Returns:
            The pair (x, y) in mm, or None.
        """
        if not self._has_job_offset:
            return None
        return self.spin_job_x.value(), self.spin_job_y.value()

    def font_options(self):
        """(family, bold, italic) of the name.

        Returns:
            The tuple (family, bold, italic).
        """
        return self.font_row.value()

    def reset_settings(self):
        """Put the default settings back (sizes, border, ring, mode, shape, detection, offset…). The content stays:
        source, name, font, image file, layers, 3D material.
        """
        d = DEFAULT_SETTINGS
        spins = {
            self.spin_text_h: "text_height_mm", self.spin_spacing: "letter_spacing", self.spin_margin: "margin_mm",
            self.spin_ring_d: "ring_outer_d", self.spin_hole_d: "ring_hole_d", self.spin_overlap: "ring_overlap_mm",
            self.spin_image_h: "image_height_mm", self.spin_corner: "image_corner_mm",
            self.spin_threshold: "image_threshold", self.spin_smooth: "image_smooth_mm",
            self.spin_off_x: "image_offset_x_mm", self.spin_off_y: "image_offset_y_mm",
            self.spin_brightness: "image_brightness", self.spin_contrast: "image_contrast",
        }
        combos = {
            self.combo_ring: "ring_position", self.combo_engrave: "image_engrave",
            self.combo_algo: "raster_algo",
            self.combo_shape: "image_shape", self.combo_mask: "image_mask",
        }
        checks = {self.chk_bridge: "bridge_isolated", self.chk_invert: "image_invert"}
        widgets = [*spins, *combos, *checks, self.combo_mode]
        for widget in widgets:                    # un seul recalcul de l'aperçu, pas un par champ
            widget.blockSignals(True)
        for spin, key in spins.items():
            spin.setValue(d[key])
        for combo, key in combos.items():
            self._select(combo, d[key])
        for check, key in checks.items():
            check.setChecked(d[key])
        self.combo_mode.setCurrentIndex(max(0, self.combo_mode.findData("classic")))
        for widget in widgets:
            widget.blockSignals(False)
        self._worker.schedule()

    def _is_image(self) -> bool:
        return self.combo_source.currentData() == "image"

    # -- liste des porte-clés ----------------------------------------------------------------------------------
    @property
    def rows(self) -> KeychainRows:
        """Rows of the chosen source (names or images)."""
        return self.lists[self.combo_source.currentData()]

    def _set_table_model(self):
        """The table shows the list of the chosen source; the selected row is kept per list."""
        rows = self.rows
        if self.table.model() is rows:
            return
        self.table.setModel(rows)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(VALUE, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(COPIES, QHeaderView.ResizeMode.ResizeToContents)
        self.table.selectionModel().currentRowChanged.connect(self._schedule)
        if rows.rowCount():
            self.table.selectRow(0)
        image = rows.source == "image"
        self.btn_paste.setVisible(not image)
        self.btn_csv.setVisible(not image)

    def _current_row(self):
        """Selected row in the table, otherwise the first filled row."""
        row = self.table.currentIndex().row()
        if row >= 0 and self.rows.value(row):
            return row
        return next((r for r in range(self.rows.rowCount()) if self.rows.value(r)), -1)

    def _current_value(self):
        return self.rows.value(self._current_row())

    def _select_rows(self, first):
        """Select the row `first` (added) and show it."""
        index = self.rows.index(first, VALUE)
        self.table.setCurrentIndex(index)
        self.table.scrollTo(index)

    def _add_rows(self):
        """"Add": a row to fill (name) or files to choose (one row per image)."""
        if self.rows.source == "image":
            paths, _filter = QFileDialog.getOpenFileNames(self, tr("image.open_title"), self._current_value(),
                                                          tr("image.file_filter"))
            if paths:
                self._select_rows(self.rows.add(paths))
            return
        first = self.rows.add([""])
        self._select_rows(first)
        self.table.edit(self.rows.index(first, VALUE))

    def _paste_rows(self):
        """"Paste a list": one row per copied name, added at the end."""
        names = split_lines(QApplication.clipboard().text())
        if names:
            self._select_rows(self.rows.add(names))

    def _import_csv(self):
        names = import_names(self)
        if names:
            self._select_rows(self.rows.add(names))

    def _remove_rows(self):
        selected = {index.row() for index in self.table.selectionModel().selectedRows()}
        self.rows.remove(selected or {self.table.currentIndex().row()})

    def _image_params(self):
        """Settings of the image (keychain from an image), or None in name mode."""
        if not self._is_image():
            return None
        return ki.ImageKeychainParams(
            image_path=self._current_value(),
            height_mm=self.spin_image_h.value(),
            margin_mm=self.spin_margin.value(),
            ring_position=self.combo_ring.currentData(),
            ring_outer_d=self.spin_ring_d.value(),
            ring_hole_d=self.spin_hole_d.value(),
            ring_overlap_mm=self.spin_overlap.value(),
            bridge_isolated=self.chk_bridge.isChecked(),
            shape=self.combo_shape.currentData(),
            corner_mm=self.spin_corner.value(),
            mask_source=self.combo_mask.currentData(),
            threshold=int(self.spin_threshold.value()),
            smooth_mm=self.spin_smooth.value(),
            offset_x_mm=self.spin_off_x.value(),
            offset_y_mm=self.spin_off_y.value(),
            invert=self.chk_invert.isChecked(),
            brightness=int(self.spin_brightness.value()),
            contrast=int(self.spin_contrast.value()),
            engrave=self.combo_engrave.currentData(),
        )

    def params(self) -> kg.KeychainParams:
        """Parameters of the keychain read from the fields.

        Returns:
            A `KeychainParams`.
        """
        image = self._image_params()
        return kg.KeychainParams(
            image=image,
            text=self._current_value(),
            text_height_mm=self.spin_text_h.value(),
            letter_spacing=self.spin_spacing.value(),
            margin_mm=self.spin_margin.value(),
            ring_position=self.combo_ring.currentData(),
            ring_outer_d=self.spin_ring_d.value(),
            ring_hole_d=self.spin_hole_d.value(),
            ring_overlap_mm=self.spin_overlap.value(),
            bridge_isolated=self.chk_bridge.isChecked(),
            two_layers=image is None and self.combo_mode.currentData() == "two_layers",
            glue_letters=image is None and self.combo_mode.currentData() == "glue",
        )

    def settings(self) -> dict:
        """Settings to remember.

        Returns:
            A dictionary of settings, with the two lists and the old keys `text` and `image_path`.
        """
        p = self.params()
        names, images = self.lists["text"].rows(), self.lists["image"].rows()
        return {
            "settings_version": kg.SETTINGS_VERSION,
            "names": names,
            "images": images,
            # Anciennes clés, toujours écrites : une version d'avant la liste retrouve ses prénoms et son image
            "text": "\n".join(name for name, _copies in names if name),
            "image_path": next((path for path, _copies in images if path), ""),
            **self.font_row.settings(),
            "text_height_mm": p.text_height_mm,
            "letter_spacing": p.letter_spacing,
            "margin_mm": p.margin_mm,
            "ring_position": p.ring_position,
            "ring_outer_d": p.ring_outer_d,
            "ring_hole_d": p.ring_hole_d,
            "ring_overlap_mm": p.ring_overlap_mm,
            "bridge_isolated": p.bridge_isolated,
            "two_layers": p.two_layers,
            "glue_letters": p.glue_letters,
            "source": self.combo_source.currentData(),
            "image_height_mm": self.spin_image_h.value(),
            "image_engrave": self.combo_engrave.currentData(),
            "raster_algo": self.combo_algo.currentData() or "",
            "image_invert": self.chk_invert.isChecked(),
            "image_brightness": int(self.spin_brightness.value()),
            "image_contrast": int(self.spin_contrast.value()),
            "image_shape": self.combo_shape.currentData(),
            "image_corner_mm": self.spin_corner.value(),
            "image_mask": self.combo_mask.currentData(),
            "image_threshold": int(self.spin_threshold.value()),
            "image_smooth_mm": self.spin_smooth.value(),
            "image_offset_x_mm": self.spin_off_x.value(),
            "image_offset_y_mm": self.spin_off_y.value(),
            "folded_sections": self.folded_sections(),
            **self.panel_3d.settings(),
        }

    def _update_preview(self):
        """Read the settings (interface thread) and return the computation to run in the preview thread, or None
        (another selected row of the same board: nothing to compute again).

        Returns:
            A function to run in the preview thread, or None.
        """
        job = self._update_preview_core()
        self._sync_ok_for_sheet()              # « Poser 10 porte-clés » suit la liste sans attendre le calcul
        return job

    def _update_preview_core(self):
        has_ring = self.combo_ring.currentData() != "Aucun"
        for w in (self.spin_ring_d, self.spin_hole_d, self.spin_overlap):
            w.setEnabled(has_ring)

        self._show_source_rows()
        params, (family, bold, italic) = self.params(), self.font_options()
        key, rows = self._preview_key(), self._sheet_rows()
        if rows is not None and key == self._shown[0]:
            self._set_source_3d(("batch", self._current_value()))     # autre ligne choisie : la planche reste
            return None
        self._request_key = key
        if rows is None:
            return lambda: kg.build_keychain(params, family, bold, italic)
        sheet_w, sheet_h, gap = *self.sheet, self.spin_gap.value()
        return lambda: _with_preview_image(kb.plan_sheet(params, (family, bold, italic), rows, sheet_w, sheet_h, gap))

    def _show_preview(self, res, error):
        """Result of the preview computation, given back to the interface thread."""
        if isinstance(error, (kg.KeychainError, SheetError)):
            message = error_text(error) if isinstance(error, kg.KeychainError) else sheet_error_text(error)
            self._shown = (None, None)
            self._error_text = message
            source, last = self._last_valid
            self.preview.set_result(None, message, ghost=last if source == self.combo_source.currentData() else None)
            self._set_source_3d(("message", message))
            self._mark_error(error.code)
            self.page_state.update(ready=False)
        elif error is not None:
            raise error
        else:
            plan = res if isinstance(res, SheetPlan) else None
            result = plan.result if plan is not None else res
            self._shown = (self._request_key, res)
            self._error_text = ""
            self._last_valid = (self.combo_source.currentData(), result)
            self._mark_error(None)
            message = ""
            if plan is not None and plan.unplaced:
                message = tr("keychain.sheet.unplaced").format(n=len(plan.unplaced), w=self.sheet[0], h=self.sheet[1],
                                                                names=", ".join(sorted(set(plan.unplaced))))
            self.preview.set_result(result, message)
            self._refresh_legend(result)
            # Planche : la vue 3D montre la ligne choisie (une plaque, pas toute la feuille)
            self._set_source_3d(("batch", self._current_value()) if plan is not None else ("result", res))
            self.page_state.update(ready=plan is None or plan.placed > 0)
        self._sync_ok_for_sheet()
        self._refresh_status()

    def _mark_error(self, code):
        """Frame in red the field(s) of the error `code` and unfold their section; None: no more error."""
        fields = [getattr(self, name) for name in ERROR_FIELDS.get(code, ())]
        for widget in set(self._error_fields) | set(fields):
            widget.setProperty("error", widget in fields)
            widget.style().unpolish(widget)      # le thème relit la propriété
            widget.style().polish(widget)
            widget.update()
        self._error_fields = fields
        for widget in fields:
            parent = widget.parentWidget()
            while parent is not None and not isinstance(parent, Section):
                parent = parent.parentWidget()
            if parent is not None:
                parent.set_expanded(True)

    def _show_source_rows(self):
        """Show the fields of the chosen source: text (name, font, spacing) or image."""
        image = self._is_image()
        shape = self.combo_shape.currentData()
        follows_object = image and shape in ("silhouette", "envelope")      # sinon : cadre de l'image
        text_rows = (self.combo_mode,)              # le reste du texte : sa section, cachée en mode image
        engrave_on = image and self.combo_engrave.currentData() != "none"
        shown = {
            self.spin_image_h: image, self.combo_engrave: image, self.combo_shape: image,
            self.combo_algo: image and self.combo_engrave.currentData() == "raster",
            self.spin_brightness: engrave_on, self.spin_contrast: engrave_on,
            self.spin_corner: image and shape == "rounded",
            self.combo_mask: follows_object,
            self.spin_threshold: follows_object and self.combo_mask.currentData() in ("auto", "ai_text"),
            self.chk_invert: follows_object and self.combo_mask.currentData() in ("auto", "ai_text"),
            self.spin_smooth: image and shape == "silhouette",
            self.offset_box: engrave_on,
        }
        shown.update(dict.fromkeys(text_rows, not image))
        for widget, visible in shown.items():
            self._set_row_visible(widget, visible)
        self.sections["text"].setVisible(not image)
        self.sections["image"].setVisible(image)
        self.sections["engraving"].setVisible(image)
        self._set_table_model()
        self._fit_form_width()

    def hideEvent(self, event):
        """Free the cached photos when the page is hidden.

        Args:
            event: Qt hide event.
        """
        # Fenêtre des générateurs fermée (ou autre générateur choisi) : les photos gardées pour l'aperçu libèrent
        # la mémoire ; rouvrir la page les relit une fois.
        ki.clear_image_cache()
        kb.clear_cache()
        super().hideEvent(event)

    def _fit_form_width(self):
        """The settings column keeps the width of its content (plus that of the scroll bar): scrolling must never
        shrink it to the point of cutting the fields.
        """
        host = self._form_host
        width = host.minimumSizeHint().width() + self._scroll.verticalScrollBar().sizeHint().width() + 6
        self._scroll.setMinimumWidth(width)

    # -- aperçu 3D ------------------------------------------------------------------------------------------
    def _set_source_3d(self, source):
        """What the 3D view will show: ("result", KeychainResult), ("batch", selected row of the board) or
        ("message", text).

        Args:
            source: pair ("result", result), ("batch", selected row) or ("message", text).
        """
        self._source_3d = source
        self.tabs_preview.invalidate()

    def _rebuild_3d(self):
        """Build the 3D plate of the current source (called with the 3D tab open, or thickness changed)."""
        kind, value = self._source_3d
        note = ""
        if kind == "batch":
            # Planche : une plaque de la feuille, celle de la ligne choisie (quelques ms)
            name = os.path.basename(value) if self._is_image() else value
            try:
                family, bold, italic = self.font_options()
                value = kg.build_keychain(kb.for_value(self.params(), value), family, bold, italic)
            except kg.KeychainError as e:
                self.panel_3d.set_message(error_text(e))
                return
            note = tr("keychain.list.3d_row").format(name=name)
            kind = "result"
        if kind == "result" and value.base_contours:
            texture = texture_from_pil(plate_texture.keychain_texture(value))     # gravure raster : l'image visible
            self.panel_3d.set_faces(plate_3d.keychain_faces(value, self.panel_3d.thickness()), note, texture)
        else:
            self.panel_3d.set_message(value if kind == "message" and value else tr("plate3d.empty"))


def error_text(error: kg.KeychainError) -> str:
    """Translated text of a KeychainError.

    Args:
        error: `KeychainError`.

    Returns:
        The translated message.
    """
    return generator_error_text("keychain", error)


def sheet_error_text(error: SheetError) -> str:
    """Translated text of a SheetError.

    Args:
        error: `SheetError`.

    Returns:
        The translated message.
    """
    return tr(f"keychain.sheet.err.{error.code}").format(**error.info)


def _with_preview_image(plan):
    """In the preview thread: the raster image of the board, converted once for display (QImage, not QPixmap:
    allowed outside the interface thread). White, which does not burn, becomes transparent: the material shows
    underneath, as in the preview of a single keychain.

    Args:
        plan: `SheetPlan`; its `result` receives `preview_image` if it has an image.

    Returns:
        The same `plan`.
    """
    if plan.image is not None:
        ink = 255 - np.asarray(plan.image, dtype=np.uint8)
        rgba = np.zeros((*ink.shape, 4), dtype=np.uint8)
        rgba[..., 3] = ink                                     # noir, opaque là où le laser grave
        height, width = ink.shape
        plan.result.preview_image = QImage(rgba.tobytes(), width, height, width * 4,
                                           QImage.Format.Format_RGBA8888).copy()
    return plan
