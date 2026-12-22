"""Dialogue « Porte-clés prénom » (façon NameKey) : aperçu en direct découpe + gravure."""
import os

from PyQt6.QtCore import QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QImage, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFontComboBox, QFormLayout,
    QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget, QPlainTextEdit, QPushButton, QScrollArea, QSpinBox, QTabWidget,
    QVBoxLayout,
    QWidget,
)

from laser_studio.plugin_api import MODE_CUT, generator_error_text, get_logger, plate_3d, plate_texture, tr
from laser_studio.plugin_ui import (
    ENGRAVE_MODE, TEXT_FONT, Plate3DPanel, BackgroundPreview, add_csv_button, double_spin, fit_scroll_width,
    layer_label, texture_from_pil, theme_color,
)

from . import generator as kg
from . import image as ki


log = get_logger()
BUSY_DELAY_MS = 150          # « Calcul de l'aperçu… » n'apparaît qu'au-delà de ce délai


class KeychainPreview(QWidget):
    """Aperçu en direct : base découpée (rouge) et texte gravé (bleu/cyan), Y vers le haut."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(360, 280)
        self.result: kg.KeychainResult | None = None
        self.message = ""
        self.busy = False                   # calcul de l'aperçu en cours (et qui dure)
        self._thumb = (None, None)          # (chemin, QImage) : vignette du porte-clés raster

    def set_result(self, result: kg.KeychainResult | None, message: str = ""):
        self.result = result
        self.message = message
        self.update()

    def set_busy(self, busy: bool):
        self.busy = busy
        self.update()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), theme_color("canvas", "#1a1d24"))

        if self.result and self.result.base_contours:
            w = max(self.result.width, 1e-6)
            h = max(self.result.height, 1e-6)
            pad = 24
            s = min((self.width() - 2 * pad) / w, (self.height() - 2 * pad) / h)
            ox = (self.width() - w * s) / 2.0
            oy = (self.height() - h * s) / 2.0 + h * s

            def to_qpath(contours):
                qp = QPainterPath()
                qp.setFillRule(Qt.FillRule.OddEvenFill)
                for c in contours:
                    qp.moveTo(ox + c[0][0] * s, oy - c[0][1] * s)
                    for x, y in c[1:]:
                        qp.lineTo(ox + x * s, oy - y * s)
                    qp.closeSubpath()
                return qp

            two = getattr(self.result, "two_layers", False)
            glue = getattr(self.result, "glue_letters", False)
            box = getattr(self.result, "image_box", None)
            raster = getattr(self.result, "engrave", "") == "raster" and box

            # --- Pièce GAUCHE (fond) ---
            if self.result.base_contours:
                base_qp = to_qpath(self.result.base_contours)
                p.setBrush(QColor(201, 164, 107, 75))
                p.setPen(QPen(QColor("#ff4b4b"), 1.6))
                p.drawPath(base_qp)

            if raster:
                # Gravure raster : l'image recadrée sur l'objet, dans son cadre (là où l'image du canevas ira)
                target = QRectF(ox + box[0] * s, oy - (box[1] + box[3]) * s, box[2] * s, box[3] * s)
                thumb = self._thumbnail()
                left, top, right, bottom = self.result.crop_px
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
                        p.setOpacity(0.92)
                        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
                        p.drawImage(part, thumb, QRectF(x0, y0, x1 - x0, y1 - y0))
                        p.restore()
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.setPen(QPen(QColor("#4da6ff"), 1.2, Qt.PenStyle.DashLine))
                p.drawRect(target)

            if two:
                # Contour fin du prénom (guide de collage)
                if getattr(self.result, "outline_contours", None):
                    out_qp = to_qpath(self.result.outline_contours)
                    p.setBrush(Qt.BrushStyle.NoBrush)
                    p.setPen(QPen(QColor("#4da6ff"), 1.4))
                    p.drawPath(out_qp)

                # --- Pièce DROITE (dessus) ---
                top_base = getattr(self.result, "top_base_contours", None) or []
                if top_base:
                    top_qp = to_qpath(top_base)
                    p.setBrush(QColor(201, 164, 107, 55))
                    p.setPen(QPen(QColor("#ff4b4b"), 1.6))
                    p.drawPath(top_qp)

                top_text = getattr(self.result, "top_text_contours", None) or []
                if top_text:
                    letters_qp = to_qpath(top_text)
                    p.setBrush(QColor(120, 220, 140, 180))
                    p.setPen(QPen(QColor("#3dba5c"), 1.0))
                    p.drawPath(letters_qp)
            else:
                # Classique : texte gravé. Lettres à coller : le même texte gravé = repère de placement
                if self.result.text_contours:
                    text_qp = to_qpath(self.result.text_contours)
                    p.setBrush(QColor(77, 166, 255, 160))
                    p.setPen(QPen(QColor("#4da6ff"), 1.0))
                    p.drawPath(text_qp)
                # --- Pièce DROITE : les lettres seules, découpées, à coller sur la gravure ---
                glue_letters = getattr(self.result, "top_text_contours", None) or []
                if glue and glue_letters:
                    letters_qp = to_qpath(glue_letters)
                    p.setBrush(QColor(120, 220, 140, 180))
                    p.setPen(QPen(QColor("#3dba5c"), 1.0))
                    p.drawPath(letters_qp)

            # Dimensions totales affichées en bas
            p.setPen(QColor("#a0a8b8"))
            p.drawText(
                self.rect().adjusted(10, 6, -10, -6),
                Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignRight,
                f"{self.result.width:.1f} × {self.result.height:.1f} mm",
            )

        if self.busy:
            p.setPen(QColor("#a0a8b8"))
            p.drawText(self.rect().adjusted(10, 6, -10, -6),
                       Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignLeft, tr("keychain.computing"))

        if self.message:
            p.setPen(QColor("#ffb86b"))
            p.drawText(
                self.rect().adjusted(10, 8, -10, -8),
                Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap,
                self.message,
            )
        p.end()


    def _thumbnail(self):
        """Image source (éventuellement tonifiée) à la taille ORIGINALE.

        `crop_px` du résultat est en pixels de l'image d'origine : on ne redimensionne pas ici,
        sinon le cadrage de l'aperçu part en vrille. Conversion PIL → QImage toujours en RGBA8888
        (lignes 4-octets alignées : Format_RGB888 sans bytesPerLine fausse l'image).
        """
        path = getattr(self.result, "image_path", "")
        bright = int(getattr(self.result, "brightness", 0) or 0)
        contrast = int(getattr(self.result, "contrast", 0) or 0)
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
    "source": "text", "text": "Emma", "font": TEXT_FONT, "bold": True, "italic": False,
    "text_height_mm": 14.0, "letter_spacing": 100.0, "margin_mm": 3.0, "bridge_isolated": True,
    "glue_letters": False, "two_layers": False,
    "ring_position": "Gauche", "ring_outer_d": 9.0, "ring_hole_d": 4.0, "ring_overlap_mm": 2.0,
    "image_path": "", "image_height_mm": 30.0, "image_engrave": "vector", "image_invert": False,
    "raster_algo": "",
    "image_brightness": 0, "image_contrast": 0,
    "image_shape": "silhouette", "image_corner_mm": 5.0, "image_mask": "auto", "image_threshold": 0,
    "image_smooth_mm": 0.0, "image_offset_x_mm": 0.0, "image_offset_y_mm": 0.0,
}


class KeychainGeneratorDialog(QDialog):
    """`job_offset` : (X, Y) actuels de « Position du job » (mm), ou None. Le champ « Décalage du job » en part et
    n'apparaît que s'il est donné : ce n'est pas un réglage du porte-clés, il vient du job et y retourne."""

    def __init__(self, parent=None, layers=None, saved_settings=None, job_offset=None):
        super().__init__(parent)
        self.setWindowTitle(tr("keychain.title"))
        self.resize(840, 560)
        self.layers = layers or []
        saved = {**DEFAULT_SETTINGS, **(saved_settings or {})}

        root = QHBoxLayout(self)
        left = QVBoxLayout()
        form = QFormLayout()
        self._form = form

        # Source : un prénom (texte) ou une image (silhouette + gravure de l'image)
        self.combo_source = QComboBox()
        self.combo_source.addItem(tr("keychain.source_text"), "text")
        self.combo_source.addItem(tr("keychain.source_image"), "image")
        self._select(self.combo_source, saved.get("source", "text"))
        form.addRow(tr("keychain.source"), self.combo_source)

        self.image_box = QWidget()
        image_row = QHBoxLayout(self.image_box)
        image_row.setContentsMargins(0, 0, 0, 0)
        self.edit_image = QLineEdit(saved.get("image_path", ""))
        self.edit_image.setPlaceholderText(tr("keychain.image_placeholder"))
        self.btn_image = QPushButton(tr("keychain.image_browse"))
        self.btn_image.clicked.connect(self._browse_image)
        image_row.addWidget(self.edit_image, 1)
        image_row.addWidget(self.btn_image)
        form.addRow(tr("keychain.image_file"), self.image_box)

        self.spin_image_h = self._spin(4.0, 150.0, saved.get("image_height_mm", 30.0), " mm")
        form.addRow(tr("keychain.image_height"), self.spin_image_h)

        self.combo_engrave = QComboBox()
        self.combo_engrave.addItem(tr("keychain.engrave_vector"), "vector")
        self.combo_engrave.addItem(tr("keychain.engrave_raster"), "raster")
        self.combo_engrave.addItem(tr("keychain.engrave_none"), "none")
        self._select(self.combo_engrave, saved.get("image_engrave", "vector"))
        self.combo_engrave.setToolTip(tr("keychain.engrave_tip"))
        form.addRow(tr("keychain.image_engrave"), self.combo_engrave)

        self.combo_algo = QComboBox()
        self.combo_algo.addItem(tr("gen.raster_algo.default"), "")
        from laser_studio.plugin_api import dithering
        ALGORITHMS = dithering.ALGORITHMS
        for name in ALGORITHMS:
            self.combo_algo.addItem(name, name)
        self._select(self.combo_algo, saved.get("raster_algo", ""))
        self.combo_algo.setToolTip(tr("gen.raster_algo.tip"))
        form.addRow(tr("gen.raster_algo"), self.combo_algo)

        self.chk_invert = QCheckBox(tr("keychain.image_invert"))
        self.chk_invert.setChecked(saved.get("image_invert", False))
        form.addRow("", self.chk_invert)

        self.spin_brightness = self._spin(-100, 100, saved.get("image_brightness", 0), "", decimals=0)
        self.spin_brightness.setToolTip(tr("gen.brightness_tip"))
        form.addRow(tr("gen.brightness"), self.spin_brightness)
        self.spin_contrast = self._spin(-100, 100, saved.get("image_contrast", 0), "", decimals=0)
        self.spin_contrast.setToolTip(tr("gen.contrast_tip"))
        form.addRow(tr("gen.contrast"), self.spin_contrast)

        # Forme de la découpe : suivre l'objet, ou le cadre de l'image (photo, image pleine page)
        self.combo_shape = QComboBox()
        for key in ki.SHAPES:
            self.combo_shape.addItem(tr(f"keychain.shape.{key}"), key)
        self._select(self.combo_shape, saved.get("image_shape", "silhouette"))
        self.combo_shape.setToolTip(tr("keychain.shape_tip"))
        form.addRow(tr("keychain.shape"), self.combo_shape)

        self.spin_corner = self._spin(0.0, 100.0, saved.get("image_corner_mm", 5.0), " mm")
        form.addRow(tr("keychain.corner"), self.spin_corner)

        self.combo_mask = QComboBox()
        self.combo_mask.addItem(tr("keychain.mask.auto"), "auto")
        self.combo_mask.addItem(tr("keychain.mask.ai"), "ai")
        self.combo_mask.addItem(tr("keychain.mask.ai_text"), "ai_text")
        self._select(self.combo_mask, saved.get("image_mask", "auto"))
        self.combo_mask.setToolTip(tr("keychain.mask_tip"))
        form.addRow(tr("keychain.mask"), self.combo_mask)

        self.spin_threshold = self._spin(0, 254, saved.get("image_threshold", 0), "", decimals=0)
        self.spin_threshold.setSpecialValueText(tr("keychain.threshold_auto"))
        self.spin_threshold.setToolTip(tr("keychain.threshold_tip"))
        form.addRow(tr("keychain.threshold"), self.spin_threshold)

        self.spin_smooth = self._spin(0.0, 10.0, saved.get("image_smooth_mm", 0.0), " mm")
        self.spin_smooth.setToolTip(tr("keychain.smooth_tip"))
        form.addRow(tr("keychain.smooth"), self.spin_smooth)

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
        form.addRow(tr("keychain.image_offset"), self.offset_box)

        self.edit_text = QPlainTextEdit(saved.get("text", "Emma"))
        self.edit_text.setMinimumHeight(72)
        self.edit_text.setMaximumHeight(110)
        self.edit_text.setPlaceholderText(tr("keychain.text_placeholder"))
        form.addRow(tr("keychain.text"), self.edit_text)
        add_csv_button(form, self.edit_text)

        self.font_box = QWidget()
        font_row = QHBoxLayout(self.font_box)
        font_row.setContentsMargins(0, 0, 0, 0)
        self.combo_font = QFontComboBox()
        self.combo_font.setCurrentFont(QFont(saved.get("font", TEXT_FONT)))
        self.chk_bold = QCheckBox(tr("vector.dlg.bold"))
        self.chk_bold.setChecked(saved.get("bold", True))
        self.chk_italic = QCheckBox(tr("vector.dlg.italic"))
        self.chk_italic.setChecked(saved.get("italic", False))
        font_row.addWidget(self.combo_font, 1)
        font_row.addWidget(self.chk_bold)
        font_row.addWidget(self.chk_italic)
        form.addRow(tr("vector.dlg.font"), self.font_box)

        self.spin_text_h = self._spin(4.0, 150.0, saved.get("text_height_mm", 14.0), " mm")
        form.addRow(tr("keychain.text_height"), self.spin_text_h)

        self.spin_spacing = self._spin(70.0, 200.0, saved.get("letter_spacing", 100.0), " %", decimals=0)
        form.addRow(tr("keychain.letter_spacing"), self.spin_spacing)

        self.spin_margin = self._spin(1.0, 30.0, saved.get("margin_mm", 3.0), " mm")
        form.addRow(tr("keychain.margin"), self.spin_margin)

        self.chk_bridge = QCheckBox(tr("keychain.bridge_islands"))
        self.chk_bridge.setChecked(saved.get("bridge_isolated", True))
        form.addRow("", self.chk_bridge)

        # Trois façons de faire la pièce : gravée, 2 couches (dessus évidé), ou lettres découpées à coller
        self.combo_mode = QComboBox()
        self.combo_mode.addItem(tr("keychain.mode_classic"), "classic")
        self.combo_mode.addItem(tr("keychain.two_layers"), "two_layers")
        self.combo_mode.addItem(tr("keychain.mode_glue"), "glue")
        # Libellés longs : la liste ne doit pas imposer sa largeur à la colonne de gauche
        self.combo_mode.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.combo_mode.setMinimumContentsLength(16)
        saved_mode = "glue" if saved.get("glue_letters") else "two_layers" if saved.get("two_layers") else "classic"
        self.combo_mode.setCurrentIndex(max(0, self.combo_mode.findData(saved_mode)))
        self.combo_mode.setToolTip("\n\n".join((
            tr("keychain.mode_classic_tip"), tr("keychain.two_layers_tip"), tr("keychain.mode_glue_tip"))))
        form.addRow(tr("keychain.mode"), self.combo_mode)

        self.combo_ring = QComboBox()
        for key in kg.RING_POSITIONS:
            self.combo_ring.addItem(tr(f"keychain.ring.{key}"), key)
        self._select(self.combo_ring, saved.get("ring_position", "Gauche"))
        form.addRow(tr("keychain.ring_position"), self.combo_ring)

        self.spin_ring_d = self._spin(4.0, 40.0, saved.get("ring_outer_d", 9.0), " mm")
        form.addRow(tr("keychain.ring_outer"), self.spin_ring_d)

        self.spin_hole_d = self._spin(1.5, 25.0, saved.get("ring_hole_d", 4.0), " mm")
        form.addRow(tr("keychain.ring_hole"), self.spin_hole_d)

        self.spin_overlap = self._spin(0.5, 15.0, saved.get("ring_overlap_mm", 2.0), " mm")
        form.addRow(tr("keychain.ring_overlap"), self.spin_overlap)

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
        job_row.addWidget(self.spin_job_x)
        job_row.addWidget(self.spin_job_y)
        form.addRow(tr("keychain.job_offset"), self.job_offset_box)
        self.job_offset_box.setVisible(self._has_job_offset)
        label = form.labelForField(self.job_offset_box)
        if label is not None:
            label.setVisible(self._has_job_offset)

        # Planche : plusieurs modèles (prénoms, images) rangés sur la même feuille par l'imbrication. On règle un
        # modèle, on l'ajoute, on en règle un autre... puis « Poser la planche » (le bouton OK) range tout. Sans modèle
        # ajouté, OK pose le modèle affiché (× exemplaires). La liste n'est pas mémorisée.
        self._sheet = []                       # [SheetEntry] ajoutés dans cette fenêtre
        self._ok_text = ""
        self.sheet_box = QWidget()
        sheet_col = QVBoxLayout(self.sheet_box)
        sheet_col.setContentsMargins(0, 0, 0, 0)
        sheet_row = QHBoxLayout()
        self.spin_copies = QSpinBox()
        self.spin_copies.setRange(1, 50)
        self.spin_copies.setPrefix("\u00d7 ")
        self.spin_copies.setToolTip(tr("keychain.sheet.copies_tip"))
        self.spin_gap = self._spin(0.5, 20.0, 2.0, " mm")
        self.spin_gap.setToolTip(tr("keychain.sheet.gap_tip"))
        sheet_row.addWidget(self.spin_copies)
        sheet_row.addWidget(self.spin_gap)
        sheet_col.addLayout(sheet_row)
        self.btn_sheet_add = QPushButton(tr("keychain.sheet.add_btn"))
        self.btn_sheet_add.setToolTip(tr("keychain.sheet_tip"))
        self.btn_sheet_add.clicked.connect(self._sheet_add)
        sheet_col.addWidget(self.btn_sheet_add)
        self.list_sheet = QListWidget()
        self.list_sheet.setMaximumHeight(96)
        sheet_col.addWidget(self.list_sheet)
        list_row = QHBoxLayout()
        self.btn_sheet_remove = QPushButton(tr("keychain.sheet.remove"))
        self.btn_sheet_remove.clicked.connect(self._sheet_remove)
        self.btn_sheet_clear = QPushButton(tr("keychain.sheet.clear_btn"))
        self.btn_sheet_clear.clicked.connect(self._sheet_clear)
        list_row.addWidget(self.btn_sheet_remove)
        list_row.addWidget(self.btn_sheet_clear)
        sheet_col.addLayout(list_row)
        form.addRow(tr("keychain.sheet"), self.sheet_box)
        self._refresh_sheet()

        # Sélection des calques Découpe et Gravure
        self.combo_cut_layer = QComboBox()
        self.combo_engrave_layer = QComboBox()
        cut_idx = 0
        eng_idx = 0
        for idx, layer in enumerate(self.layers):
            lbl = layer_label(layer)
            self.combo_cut_layer.addItem(lbl, layer.id)
            self.combo_engrave_layer.addItem(lbl, layer.id)
            if layer.mode == MODE_CUT:
                cut_idx = idx
            elif layer.mode == ENGRAVE_MODE:
                eng_idx = idx
        if self.layers:
            self.combo_cut_layer.setCurrentIndex(cut_idx)
            self.combo_engrave_layer.setCurrentIndex(eng_idx)

        form.addRow(tr("keychain.cut_layer"), self.combo_cut_layer)
        form.addRow(tr("keychain.engrave_layer"), self.combo_engrave_layer)

        # Les réglages défilent : en mode image la liste est longue, et sans défilement la fenêtre grandissait
        # au-delà de l'écran (bouton « Importer » hors de vue). Les boutons restent sous la liste, toujours visibles.
        form_host = QWidget()
        form_host.setLayout(form)
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setWidget(form_host)
        fit_scroll_width(self._scroll)
        self._form_host = form_host
        left.addWidget(self._scroll, 1)

        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        btn_reset = self.buttons.addButton(tr("keychain.reset"), QDialogButtonBox.ButtonRole.ResetRole)
        btn_reset.setToolTip(tr("keychain.reset_tip"))
        btn_reset.clicked.connect(self._reset_settings)
        left.addWidget(self.buttons)

        right = QVBoxLayout()
        # Deux vues de la même pièce : le plan (ce que le laser suit) et la plaque en 3D, dans la matière choisie.
        self.preview = KeychainPreview()
        page_flat = QWidget()
        lay_flat = QVBoxLayout(page_flat)
        lay_flat.setContentsMargins(0, 0, 0, 0)
        lay_flat.addWidget(QLabel(tr("keychain.preview")))
        lay_flat.addWidget(self.preview, 1)
        self.panel_3d = Plate3DPanel(saved)
        self.tabs_preview = QTabWidget()
        self.tabs_preview.addTab(page_flat, tr("plate3d.tab_plan"))
        self.tabs_preview.addTab(self.panel_3d, tr("plate3d.tab_3d"))
        right.addWidget(self.tabs_preview, 1)
        hint = QLabel(tr("keychain.hint"))
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #8b93a7; font-size: 12px;")
        right.addWidget(hint)

        root.addLayout(left, 4)
        root.addLayout(right, 5)

        # Aperçu calculé dans un fil à part, 180 ms après le dernier changement : la fenêtre ne fige pas.
        self._worker = BackgroundPreview(self._update_preview, self._show_preview, 180, self)
        self._shown = (None, None)               # (réglages, porte-clés) de l'aperçu affiché
        self._request_key = None                 # réglages du dernier calcul demandé
        self._busy_timer = QTimer(self)
        self._busy_timer.setSingleShot(True)
        self._busy_timer.setInterval(BUSY_DELAY_MS)
        # « Calcul de l'aperçu… » seulement si le calcul dure : quelques ms ne doivent pas faire clignoter l'aperçu
        self._busy_timer.timeout.connect(lambda: self.preview.set_busy(True))
        self._worker.busy_changed.connect(self._show_busy)
        # La pièce 3D se construit seulement quand son onglet est ouvert : le plan, lui, suit chaque frappe.
        self._source_3d = ("message", "")
        self._dirty_3d = True
        self.tabs_preview.currentChanged.connect(self._show_3d_if_needed)
        self.panel_3d.thickness_changed.connect(self._rebuild_3d)

        for widget, signal in (
            (self.combo_source, "currentIndexChanged"),
            (self.edit_image, "textChanged"),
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
            (self.edit_text, "textChanged"),
            (self.combo_font, "currentFontChanged"),
            (self.chk_bold, "toggled"),
            (self.chk_italic, "toggled"),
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

        self._worker.run_now()                   # la fenêtre s'ouvre sans attendre le calcul

    @staticmethod
    def _spin(lo, hi, value, suffix, decimals=1):
        return double_spin(lo, hi, value, decimals=decimals, suffix=suffix)

    @staticmethod
    def _select(combo, data):
        idx = combo.findData(data)
        if idx >= 0:
            combo.setCurrentIndex(idx)

    def _schedule(self, *_args):
        self._worker.schedule()

    def _show_busy(self, busy):
        if busy:
            self._busy_timer.start()
        else:
            self._busy_timer.stop()
            self.preview.set_busy(False)

    def preview_busy(self) -> bool:
        """Vrai tant que l'aperçu attend ou fait un calcul."""
        return self._worker.busy()

    def _preview_key(self):
        return repr(vars(self.params())), self.font_options()

    def preview_result(self):
        """Le porte-clés de l'aperçu s'il correspond aux réglages affichés, sinon None : « Importer » et la planche
        le reprennent au lieu de tout recalculer."""
        key, result = self._shown
        return result if result is not None and key == self._preview_key() else None

    def cut_layer_id(self):
        return self.combo_cut_layer.currentData()

    def engrave_layer_id(self):
        return self.combo_engrave_layer.currentData()

    def _current_entry(self):
        """Le modèle affiché, avec ses exemplaires, prêt pour la planche ; None si le modèle est invalide (l'aperçu
        montre alors l'erreur)."""
        from .sheet import SheetEntry

        result = self.preview_result()
        if result is None:
            try:
                family, bold, italic = self.font_options()
                result = kg.build_keychain(self.params(), family, bold, italic)
            except kg.KeychainError as e:
                self.preview.set_result(None, error_text(e))
                return None
        image = self._image_params()
        path = getattr(image, "image_path", "") if image is not None else ""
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
        """Liste des modèles ajoutés ; le bouton OK devient « Poser la planche » tant qu'elle n'est pas vide."""
        self.list_sheet.clear()
        for entry in self._sheet:
            self.list_sheet.addItem(f"{entry.label}  \u00d7 {entry.copies}")
        has = bool(self._sheet)
        self.list_sheet.setVisible(has)
        self.btn_sheet_remove.setVisible(has)
        self.btn_sheet_clear.setVisible(has)
        self._sync_ok_for_sheet()

    def _sync_ok_for_sheet(self):
        buttons = getattr(self, "buttons", None)
        if buttons is None:                    # appelé pendant la construction, avant les boutons
            return
        ok = buttons.button(QDialogButtonBox.StandardButton.Ok)
        if not self._ok_text:
            self._ok_text = ok.text()
        if self._sheet:
            ok.setText(tr("keychain.sheet.ok_place"))
            ok.setEnabled(True)                # la planche se pose même si le modèle affiché est incomplet
        else:
            ok.setText(self._ok_text)

    def sheet_entries(self):
        """Modèles à ranger sur la planche : ceux ajoutés dans la fenêtre ; sinon le modèle affiché s'il a plusieurs
        exemplaires ; sinon None (pose du seul modèle affiché, comme avant)."""
        if self._sheet:
            return list(self._sheet)
        if self.spin_copies.value() > 1:
            entry = self._current_entry()
            return [entry] if entry is not None else None
        return None

    def sheet_gap(self):
        return self.spin_gap.value()

    def job_offset(self):
        """(X, Y) voulus pour « Position du job » (mm), ou None si la fenêtre n'a pas reçu la position du job."""
        if not self._has_job_offset:
            return None
        return self.spin_job_x.value(), self.spin_job_y.value()

    def font_options(self):
        return (
            self.combo_font.currentFont().family(),
            self.chk_bold.isChecked(),
            self.chk_italic.isChecked(),
        )

    def _reset_settings(self):
        """Remet les réglages par défaut (tailles, bordure, anneau, mode, forme, détection, décalage…). Le contenu
        reste : source, prénom, police, fichier image, calques, matière 3D."""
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

    def _browse_image(self):
        path, _filter = QFileDialog.getOpenFileName(self, tr("image.open_title"), self.edit_image.text(),
                                                    tr("image.file_filter"))
        if path:
            self.edit_image.setText(path)

    def _image_params(self):
        """Réglages de l'image (porte-clés d'après une image), ou None en mode prénom."""
        if not self._is_image():
            return None
        return ki.ImageKeychainParams(
            image_path=self.edit_image.text().strip(),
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
        image = self._image_params()
        return kg.KeychainParams(
            image=image,
            text=self.edit_text.toPlainText(),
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
        p = self.params()
        family, bold, italic = self.font_options()
        return {
            "text": p.text,
            "font": family,
            "bold": bold,
            "italic": italic,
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
            "image_path": self.edit_image.text().strip(),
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
            **self.panel_3d.settings(),
        }

    def _update_preview(self):
        """Lit les réglages (fil de l'interface) et renvoie le calcul à faire dans le fil de l'aperçu, ou None (lot
        de prénoms : rien à calculer)."""
        job = self._update_preview_core()
        # une planche non vide garde OK actif, même si le modèle affiché est invalide
        self._sync_ok_for_sheet()
        return job

    def _update_preview_core(self):
        has_ring = self.combo_ring.currentData() != "Aucun"
        for w in (self.spin_ring_d, self.spin_hole_d, self.spin_overlap):
            w.setEnabled(has_ring)

        self._show_source_rows()
        ok = self.buttons.button(QDialogButtonBox.StandardButton.Ok)
        names = [ln.strip() for ln in self.edit_text.toPlainText().splitlines() if ln.strip()]
        if self._is_image():
            names = []                       # une image : un seul porte-clés, jamais en lot

        # Lot (plusieurs prénoms) : pas de génération live (trop lent).
        # On affiche juste le nombre et on active OK.
        if len(names) > 1:
            msg = tr("keychain.batch_preview").format(n=len(names))
            self.preview.set_result(None, msg)
            self._set_source_3d(("batch", names[0]))
            ok.setEnabled(True)
            return None

        params, (family, bold, italic) = self.params(), self.font_options()
        self._request_key = repr(vars(params)), (family, bold, italic)
        return lambda: kg.build_keychain(params, family, bold, italic)

    def _show_preview(self, res, error):
        """Résultat du calcul de l'aperçu, rendu au fil de l'interface."""
        ok = self.buttons.button(QDialogButtonBox.StandardButton.Ok)
        if isinstance(error, kg.KeychainError):
            self._shown = (None, None)
            self.preview.set_result(None, error_text(error))
            self._set_source_3d(("message", error_text(error)))
            ok.setEnabled(False)
        elif error is not None:
            raise error
        else:
            self._shown = (self._request_key, res)
            self.preview.set_result(res)
            self._set_source_3d(("result", res))
            ok.setEnabled(True)
        self._sync_ok_for_sheet()

    def _show_source_rows(self):
        """Montre les champs de la source choisie : texte (prénom, police, espacement) ou image."""
        image = self._is_image()
        shape = self.combo_shape.currentData()
        follows_object = image and shape in ("silhouette", "envelope")      # sinon : cadre de l'image
        text_rows = (self.edit_text, self.font_box, self.spin_text_h, self.spin_spacing, self.combo_mode)
        engrave_on = image and self.combo_engrave.currentData() != "none"
        shown = {
            self.image_box: image, self.spin_image_h: image, self.combo_engrave: image, self.combo_shape: image,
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
            widget.setVisible(visible)
            label = self._form.labelForField(widget)
            if label is not None:
                label.setVisible(visible)
        self._fit_form_width()

    def hideEvent(self, event):
        # Fenêtre des générateurs fermée (ou autre générateur choisi) : les photos gardées pour l'aperçu libèrent
        # la mémoire ; rouvrir la page les relit une fois.
        ki.clear_image_cache()
        super().hideEvent(event)

    def _fit_form_width(self):
        """La colonne des réglages garde la largeur de son contenu (plus celle de l'ascenseur) : le défilement ne
        doit jamais la rétrécir au point de couper les champs."""
        host = self._form_host
        width = host.minimumSizeHint().width() + self._scroll.verticalScrollBar().sizeHint().width() + 6
        self._scroll.setMinimumWidth(width)

    # -- aperçu 3D ------------------------------------------------------------------------------------------
    def _set_source_3d(self, source):
        """Ce que la vue 3D montrera : ("result", KeychainResult), ("batch", premier prénom) ou ("message", texte)."""
        self._source_3d = source
        self._dirty_3d = True
        self._show_3d_if_needed()

    def _show_3d_if_needed(self, *_args):
        if self._dirty_3d and self.tabs_preview.currentWidget() is self.panel_3d:
            self._rebuild_3d()

    def _rebuild_3d(self):
        """Construit la plaque 3D de la source courante (appelé onglet 3D ouvert, ou épaisseur changée)."""
        self._dirty_3d = False
        kind, value = self._source_3d
        note = ""
        if kind == "batch":
            # Lot : le plan n'est pas calculé (trop lent), mais un seul prénom l'est vite : le premier.
            params = self.params()
            params.text = value
            try:
                family, bold, italic = self.font_options()
                value = kg.build_keychain(params, family, bold, italic)
            except kg.KeychainError as e:
                self.panel_3d.set_message(error_text(e))
                return
            note = tr("plate3d.batch_first").format(name=params.text)
            kind = "result"
        if kind == "result" and value.base_contours:
            texture = texture_from_pil(plate_texture.keychain_texture(value))     # gravure raster : l'image visible
            self.panel_3d.set_faces(plate_3d.keychain_faces(value, self.panel_3d.thickness()), note, texture)
        else:
            self.panel_3d.set_message(value if kind == "message" and value else tr("plate3d.empty"))


def error_text(error: kg.KeychainError) -> str:
    return generator_error_text("keychain", error)
