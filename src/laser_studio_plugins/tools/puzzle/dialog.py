"""Puzzle dialog: settings in foldable sections (size, pieces, shape, cut and position), sliders linked to the
fields, preview of the real puzzle.

The preview is computed AND drawn in a separate thread (BackgroundPreview): the interface thread only places the
image. Zooming redoes the image at the new scale with the kept puzzle (sharp at any zoom).

The image shown under the cut is that of the canvas, or a photo chosen in the window ("Choose an image…", read in
another thread): this one takes precedence, and "Import" places it with the cut.
"""
import os

from PyQt6.QtCore import Qt, QPointF, QRectF
from PyQt6.QtGui import QColor, QImage, QPainter, QPalette, QPen, QPolygonF, QTransform
from PyQt6.QtWidgets import (
    QCheckBox, QDialog, QVBoxLayout, QHBoxLayout, QFileDialog, QFormLayout, QFrame,
    QLabel, QPushButton, QScrollArea, QWidget, QToolButton,
)
from laser_studio.plugin_api import (
    generator_error_text, get_current_language, image_file_filter, image_file_preview, tr,
)
from laser_studio.plugin_ui import (
    BackgroundPreview, ChoiceButtons, LayerPicker, PageState, PreviewPane, Section, ZoomablePreview, double_spin,
    fit_scroll_width, int_spin, palette_icon, theme_color, with_slider,
)

from .geometry import (
    GRID_MAX, GRID_MIN, SEED_MAX, PuzzleError, PuzzleParams, build_puzzle, grid_for_count, irregularity_from,
    irregularity_params, new_seed, validate_params,
)

# Couleurs des tracés de l'aperçu, reprises par les pastilles de la légende
EDGE_COLORS = {"outline": "#ff4b4b", "edges": "#4da6ff"}
PAD = 16                     # marge (px) autour du puzzle cadré
GHOST_OPACITY = 0.3          # dernier puzzle valide, estompé, sous un message d'erreur
MUTED = "color: palette(placeholder-text);"     # texte discret, couleur du thème
NUMBER_MIN_PX, NUMBER_MAX_PX = 7, 14            # taille des numéros des pièces dans l'aperçu (en deçà : aucun)
PICTURE_MAX_PX = 1024        # l'image du canevas, réduite une fois pour l'aperçu
IMAGE_NAME_PX = 110          # nom du fichier choisi, raccourci au milieu : la fenêtre ne s'élargit pas
# Sections repliables des réglages, dans l'ordre de la fenêtre ; « Découpe et position » (rarement touchée, déjà
# calée sur l'image) commence repliée.
SECTIONS = ("size", "pieces", "shape", "cut")
DEFAULT_FOLDED = ["cut"]
# Forme des ergots, en % du plus petit côté d'une pièce : (clé des réglages, minimum, maximum, par défaut). Les
# réglages gardent le rapport (0,22) : les anciens réglages se relisent tels quels.
COUNT_PRESETS = (24, 48, 100, 300)     # nombres de pièces proposés, comme les puzzles du commerce
COUNT_MIN, COUNT_MAX = 4, GRID_MAX * GRID_MAX
DEFAULT_COUNT = 24           # le plus proche des 5 × 4 = 20 pièces d'avant
TAB_SLIDERS = (("tab_depth", 14, 30, 22), ("tab_span", 22, 46, 34), ("neck_width", 32, 60, 45))
# Champs en cause pour chaque code d'erreur (PuzzleError) : encadrés en rouge (propriété « error » du thème).
# « piece_too_small » : choisis selon le côté trop petit (voir _error_fields_for).
ERROR_FIELDS = {"size": ("spin_w", "spin_h"), "grid": ("spin_cols", "spin_rows"), "kerf": ("spin_kerf",),
                "kerf_too_large": ("spin_kerf",)}


def fit_scale(width_mm, height_mm, width_px, height_px):
    """Scale (px/mm) of the whole puzzle framed in the preview (zoom 1).

    Args:
        width_mm: width of the puzzle in mm.
        height_mm: height of the puzzle in mm.
        width_px: width of the preview in px.
        height_px: height of the preview in px.

    Returns:
        The scale in px/mm, at least 1e-6.
    """
    return max(1e-6, min((width_px - 2 * PAD) / max(width_mm, 1e-6), (height_px - 2 * PAD) / max(height_mm, 1e-6)))


def render_puzzle(result, width, height, zoom, pan, ratio, picture=None, numbers=None):
    """Image (transparent background) of the puzzle seen at `zoom`, moved by `pan` (px), in a preview of `width` x
    `height` px. Made in the preview thread: QImage and QPainter are allowed there. One polyline per edge: a
    single path of thousands of subpaths costs 9 times more to smooth (puzzle study, O1). Returns (image, scale).
    `picture`: (QImage, (x, y, width, height) in mm) of the canvas image, drawn under the cut; `numbers`:
    ((columns, rows), text colour, background colour) to number the pieces, from left to right and from top to
    bottom.

    Args:
        result: `PuzzleResult` to draw.
        width: preview width in logical px.
        height: preview height in logical px.
        zoom: zoom factor, 1 frames the whole puzzle.
        pan: `QPointF` shift of the view in px.
        ratio: device pixel ratio of the screen.
        picture: (`QImage`, (x, y, width, height) in mm) drawn under the cut, or None.
        numbers: ((columns, rows), text colour, background colour) to number the pieces, or None.

    Returns:
        The pair (`QImage`, scale in px/mm).
    """
    image = QImage(max(1, round(width * ratio)), max(1, round(height * ratio)),
                   QImage.Format.Format_ARGB32_Premultiplied)
    image.setDevicePixelRatio(ratio)
    image.fill(Qt.GlobalColor.transparent)
    scale = fit_scale(result.width, result.height, width, height) * zoom
    view = QTransform()
    view.translate(width / 2 + pan.x(), height / 2 + pan.y())
    view.scale(scale, -scale)                                        # Y vers le haut, comme le canevas
    view.translate(-(result.x_offset + result.width / 2), -(result.y_offset + result.height / 2))
    p = QPainter(image)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    if picture is not None:
        source, (fx, fy, fw, fh) = picture
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.drawImage(view.mapRect(QRectF(fx, fy, fw, fh)), source)   # rectangle redressé : l'image reste à l'endroit
    for key, lines in (("edges", result.edges), ("outline", [result.outline])):    # contour par-dessus
        p.setPen(QPen(QColor(EDGE_COLORS[key]), 1.3))
        for line in lines:
            p.drawPolyline(view.map(QPolygonF([QPointF(x, y) for x, y in line])))
    if numbers is not None:
        _draw_numbers(p, view, result, scale, *numbers)
    p.end()
    return image, scale


def _draw_numbers(p, view, result, scale, grid, text_color, back_color):
    """Number of each piece in the centre of its cell, on a disc; nothing if the pieces are too small on screen to
    read it.

    Args:
        p: active painter on the preview image.
        view: transform from mm to logical px.
        result: puzzle being drawn.
        scale: scale in px/mm.
        grid: (columns, rows).
        text_color: `QColor` of the numbers.
        back_color: colour of the discs, drawn at 75 % opacity.
    """
    nx, ny = grid
    dx, dy = result.width / nx, result.height / ny
    size = min(dx, dy) * scale * 0.28
    if size < NUMBER_MIN_PX:
        return
    font = p.font()
    font.setPixelSize(round(min(size, NUMBER_MAX_PX)))
    p.setFont(font)
    metrics = p.fontMetrics()
    back = QColor(back_color)
    back.setAlphaF(0.75)
    p.setPen(Qt.PenStyle.NoPen)
    for row in range(ny):
        for col in range(nx):
            center = view.map(QPointF(result.x_offset + (col + 0.5) * dx,
                                      result.y_offset + result.height - (row + 0.5) * dy))
            text = str(row * nx + col + 1)
            box = QRectF(0, 0, metrics.horizontalAdvance(text) + 8, metrics.height() + 2)
            box.moveCenter(center)
            p.setBrush(back)
            p.drawRoundedRect(box, 4, 4)
            p.setPen(text_color)
            p.drawText(box, Qt.AlignmentFlag.AlignCenter, text)
            p.setPen(Qt.PenStyle.NoPen)


class PuzzlePreview(ZoomablePreview):
    """Preview of the puzzle: places the image made in the thread. Each change of view (zoom, panning) emits
    `view_changed`: the window redoes the image at the new scale; meanwhile, the displayed image is stretched and
    moved to follow the gesture.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(300, 220)
        self.image = None
        self._image_view = None             # (centre + déplacement, échelle) de l'image posée
        self._dims = (1.0, 1.0)             # largeur, hauteur (mm) du puzzle de l'image
        self.message = ""                   # erreur : dite par-dessus le dernier puzzle valide, estompé

    def view(self):
        """What the thread must draw: width, height (px), zoom, panning, pixel density of the screen.

        Returns:
            The tuple (width in px, height in px, zoom, pan as a `QPointF` copy, device pixel ratio).
        """
        return self.width(), self.height(), self.zoom, QPointF(self.pan), self.devicePixelRatioF()

    def set_image(self, image, dims, view, scale):
        """Image made by `render_puzzle` for `view` (see `view()`), puzzle of `dims` (mm).

        Args:
            image: `QImage` of the puzzle.
            dims: (width, height) of the puzzle in mm.
            view: view it was drawn for, as returned by `view()`.
            scale: scale of the image in px/mm.
        """
        self.image = image
        self._dims = dims
        width, height, _zoom, pan, _ratio = view
        self._image_view = (QPointF(width / 2, height / 2) + pan, scale)
        self.update()

    def set_message(self, message):
        """Show a message instead of the puzzle.

        Args:
            message: text shown over the faded image, "" to show the image normally.
        """
        self.message = message
        self.update()

    def paintEvent(self, _event):
        """Draw the image or the message.

        Args:
            _event: paint event, unused.
        """
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), theme_color("canvas", "#1a1d24"))
        p.setPen(self.palette().color(QPalette.ColorRole.Mid))      # bord : le fond clair se confond avec la fenêtre
        p.drawRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5))
        if self.image is not None:
            # L'image a été faite pour une vue peut-être déjà changée (zoom, déplacement, taille) : on l'étire et la
            # déplace jusqu'à ce que la nouvelle arrive du fil.
            origin, scale = self._image_view
            now = fit_scale(*self._dims, self.width(), self.height()) * self.zoom
            p.save()
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            p.setOpacity(GHOST_OPACITY if self.message else 1.0)
            p.translate(QPointF(self.width() / 2, self.height() / 2) + self.pan)
            p.scale(now / scale, now / scale)
            p.translate(-origin)
            p.drawImage(0, 0, self.image)
            p.restore()
        if self.message:
            p.setPen(self.palette().color(QPalette.ColorRole.WindowText))
            p.drawText(QRectF(self.rect()).adjusted(24, 24, -24, -24),
                       Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, self.message)
        p.end()


class PuzzleGeneratorDialog(QDialog):
    """Page of the puzzle generator."""

    def __init__(self, parent=None, layers=None, bed_w=400.0, bed_h=400.0,
                 saved_settings=None, target_image_rect=None, image_picture=None):
        super().__init__(parent)
        self.setWindowTitle(tr("puzzle.title"))
        self.layers = layers or []
        self.bed_w, self.bed_h = bed_w, bed_h
        saved = saved_settings or {}
        # Graine du tirage, gardée avec les réglages : mêmes réglages = même puzzle. Anciens réglages sans graine
        # (ou graine illisible) : on en tire une, enregistrée à la validation.
        seed = saved.get("seed")
        seed = seed if isinstance(seed, int) and not isinstance(seed, bool) and 0 <= seed <= SEED_MAX else new_seed()
        # Image choisie dans la fenêtre, gardée avec les réglages ; disparue : pas d'erreur, un mot discret.
        saved_path = saved.get("image_path")
        saved_path = saved_path if isinstance(saved_path, str) and saved_path else None
        reload_path = saved_path if saved_path and os.path.isfile(saved_path) else None

        if target_image_rect and reload_path is None:    # avec une image choisie : sa taille réglée d'avant
            self.def_x, self.def_y, self.def_w, self.def_h = target_image_rect
        else:
            self.def_w = saved.get("w", 119.21)
            self.def_h = saved.get("h", 65.02)
            self.def_x = saved.get("x", 0.0)
            self.def_y = saved.get("y", 0.0)

        root = QHBoxLayout(self)
        left = QVBoxLayout()
        column = QVBoxLayout()
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(2)

        # Réglages rangés en sections repliables ; l'état replié est gardé avec les réglages
        folded = set(saved.get("folded_sections", DEFAULT_FOLDED))
        self.sections = {}
        for key in SECTIONS:
            self.sections[key] = Section(tr(f"puzzle.section.{key}"), key not in folded)
            column.addWidget(self.sections[key])
        column.addStretch(1)
        size_form = self.sections["size"].form
        pieces_form = self.sections["pieces"].form
        shape_form = self.sections["shape"].form
        cut_form = self.sections["cut"].form

        # --- Taille du puzzle ---------------------------------------------------------------------------------
        self.spin_w = double_spin(1, 3000, self.def_w, decimals=2)
        self.spin_h = double_spin(1, 3000, self.def_h, decimals=2)
        size_form.addRow(tr("dim.width"), self.spin_w)
        size_form.addRow(tr("dim.height"), self.spin_h)
        # Image du puzzle : une photo choisie ici, sinon celle du canevas (sélectionnée, ou la seule) ; voir
        # _use_image_source.
        self._canvas_frame = tuple(target_image_rect) if target_image_rect else None
        self._canvas_picture = image_picture if self._canvas_frame else None
        self._file = None                    # (chemin, QImage réduite, cadre en mm) de la photo choisie
        self._loading = None                 # (chemin, caler dessus ?) de la photo en cours de lecture
        self._image_frame = self._canvas_frame
        self.btn_choose_image = QPushButton(tr("puzzle.choose_image"))
        self.btn_choose_image.setToolTip(tr("puzzle.choose_image_tip"))
        # Jamais rogné par un long nom de fichier à côté (le nom, lui, est raccourci)
        self.btn_choose_image.setMinimumWidth(self.btn_choose_image.sizeHint().width())
        self.btn_choose_image.clicked.connect(self.choose_image)
        self.image_label = QLabel()
        self.image_label.setStyleSheet(MUTED)
        self.btn_remove_image = QToolButton()
        self.btn_remove_image.setIcon(palette_icon("edit-delete", self.palette()))
        self.btn_remove_image.setToolTip(tr("puzzle.remove_image"))
        self.btn_remove_image.setAutoRaise(True)
        self.btn_remove_image.clicked.connect(self.remove_image)
        size_form.addRow("", self._row(self.btn_choose_image, self.image_label, self.btn_remove_image))
        # Photo introuvable ou illisible : le message en entier, sur sa propre ligne (pas raccourci comme le nom)
        self.image_error = QLabel()
        self.image_error.setStyleSheet(MUTED)
        self.image_error.setWordWrap(True)
        self.image_error.setVisible(False)
        size_form.addRow("", self.image_error)
        # Caler sur l'image : sa taille et sa position. Sans image, grisé.
        self.btn_fit_image = QPushButton(tr("puzzle.fit_image"))
        self.btn_fit_image.clicked.connect(self.fit_to_image)
        self.fitted_label = QLabel()
        self.fitted_label.setStyleSheet(MUTED)
        size_form.addRow("", self._row(self.btn_fit_image, self.fitted_label))

        # --- Pièces : un nombre de pièces (la grille est calculée), ou colonnes et lignes -----------------------
        self.combo_pieces_mode = ChoiceButtons()
        self.combo_pieces_mode.addItem(tr("puzzle.mode_count"), "count", tr("puzzle.mode_count_tip"))
        self.combo_pieces_mode.addItem(tr("puzzle.mode_grid"), "grid")
        # Nouvel utilisateur (aucun réglage) : par nombre ; réglages d'avant sans ce choix : colonnes × lignes, pour
        # que son puzzle ne change pas.
        self._select(self.combo_pieces_mode, saved.get("pieces_mode", "grid" if saved_settings else "count"))
        pieces_form.addRow(tr("puzzle.pieces_mode"), self.combo_pieces_mode)
        count = saved.get("count", DEFAULT_COUNT)
        count = count if isinstance(count, int) and COUNT_MIN <= count <= COUNT_MAX else DEFAULT_COUNT
        self.combo_count = ChoiceButtons()
        for preset in COUNT_PRESETS:
            self.combo_count.addItem(str(preset), preset)
        self.combo_count.addItem(tr("puzzle.count_other"), None)
        self._select(self.combo_count, count if count in COUNT_PRESETS else None)
        pieces_form.addRow(tr("puzzle.count"), self.combo_count)
        self.spin_count = int_spin(COUNT_MIN, COUNT_MAX, count)
        pieces_form.addRow(tr("puzzle.count_other_label"), self.spin_count)
        self.grid_label = QLabel()
        self.grid_label.setStyleSheet(MUTED)
        pieces_form.addRow("", self.grid_label)
        self.spin_cols = int_spin(GRID_MIN, GRID_MAX, saved.get("cols", 5))
        self.spin_rows = int_spin(GRID_MIN, GRID_MAX, saved.get("rows", 4))
        pieces_form.addRow(tr("puzzle.cols"), self.spin_cols)
        pieces_form.addRow(tr("puzzle.rows"), self.spin_rows)

        # --- Forme des pièces ---------------------------------------------------------------------------------
        self.combo_style = ChoiceButtons()
        self.combo_style.addItem(tr("puzzle.style_classic"), "Classique", tr("puzzle.style_classic_tip"))
        self.combo_style.addItem(tr("puzzle.style_wavy"), "Organique", tr("puzzle.style_wavy_tip"))
        self._select(self.combo_style, saved.get("style"))
        shape_form.addRow(tr("puzzle.style"), self.combo_style)

        self.tab_spins = {}
        for key, lo, hi, default in TAB_SLIDERS:
            spin = int_spin(lo, hi, round(100 * float(saved.get(key, default / 100))))
            spin.setToolTip(tr("puzzle.percent_tip"))
            self.tab_spins[key] = spin
            shape_form.addRow(tr(f"puzzle.{key}"), with_slider(spin, 1))
        # Un seul curseur pour les deux tirages des ergots ; d'anciens réglages (position aléatoire, variation
        # de taille) sont convertis.
        if "irregularity" in saved:
            irregularity = float(saved["irregularity"])
        else:
            irregularity = irregularity_from(saved.get("pos_random", 0.60), saved.get("jitter", 0.10))
        self.spin_irregularity = int_spin(0, 100, round(100 * irregularity))
        self.spin_irregularity.setToolTip(tr("puzzle.irregularity_tip"))
        shape_form.addRow(tr("puzzle.irregularity"), with_slider(self.spin_irregularity, 1))

        self.spin_seed = int_spin(0, SEED_MAX, seed)
        self.spin_seed.setToolTip(tr("puzzle.seed_tip"))
        self.btn_new_seed = QPushButton(tr("puzzle.new_seed"))
        self.btn_new_seed.setToolTip(tr("puzzle.new_seed_tip"))
        self.btn_new_seed.clicked.connect(self.new_draw)
        shape_form.addRow(tr("puzzle.seed"), self._row(self.spin_seed, self.btn_new_seed))

        # --- Découpe et position ------------------------------------------------------------------------------
        self.combo_layer = LayerPicker(self.layers, "cut")
        cut_form.addRow(tr("puzzle.cut_layer"), self.combo_layer)
        self.spin_kerf = double_spin(0.0, 1.0, saved.get("kerf", 0.1), decimals=2, step=0.05)
        self.spin_kerf.setToolTip(tr("puzzle.kerf_tip"))
        cut_form.addRow(tr("puzzle.kerf"), self.spin_kerf)
        # Négatives permises : une image posée à gauche ou sous l'origine reste « calée »
        self.spin_x = double_spin(-3000, 3000, self.def_x, decimals=2)
        self.spin_y = double_spin(-3000, 3000, self.def_y, decimals=2)
        cut_form.addRow(tr("puzzle.pos_x"), self.spin_x)
        cut_form.addRow(tr("puzzle.pos_y"), self.spin_y)

        # Une seule colonne de libellés pour toutes les sections : les champs s'alignent d'une section à l'autre
        forms = [section.form for section in self.sections.values()]
        labels = [form.itemAt(row, QFormLayout.ItemRole.LabelRole) for form in forms for row in range(form.rowCount())]
        labels = [item.widget() for item in labels if item is not None and item.widget() is not None]
        width = max(label.sizeHint().width() for label in labels)
        for label in labels:
            label.setMinimumWidth(width)

        form_host = QWidget()
        form_host.setLayout(column)
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setWidget(form_host)
        fit_scroll_width(self._scroll)
        left.addWidget(self._scroll, 1)

        # Pas de boutons à elle : « Importer », « Réinitialiser » et l'état sont dans le pied de la fenêtre des
        # générateurs, qui lit page_state.
        self.page_state = PageState(self, reset_tip=tr("puzzle.reset_tip"))
        self._error_text = ""                    # erreur des réglages affichés, montrée dans le pied

        self.preview = PuzzlePreview()
        # En haut : légende en pastilles, cases de l'aperçu et zoom ; en bas : dimensions. Ctrl++ / Ctrl+- dans
        # toute la page.
        self.pane = PreviewPane(self.preview, [(EDGE_COLORS[key], tr(f"puzzle.legend.{key}"))
                                               for key in ("outline", "edges")], tr("puzzle.zoom_fit"), self)
        # L'image sous la découpe (celle du canevas copiée à la première demande) et les numéros des pièces : aperçu
        # seulement, rien n'est gravé.
        self._get_picture = self._canvas_picture
        self._picture = None
        self._show_image_saved = bool(saved.get("show_image", True))
        self.chk_image = QCheckBox(tr("puzzle.show_image"))
        self.chk_image.setChecked(self._get_picture is not None and self._show_image_saved)
        self.chk_numbers = QCheckBox(tr("puzzle.show_numbers"))
        self.chk_numbers.setToolTip(tr("puzzle.show_numbers_tip"))
        self.chk_numbers.setChecked(saved.get("show_numbers", False))
        for check in (self.chk_image, self.chk_numbers):
            check.toggled.connect(lambda _on: self._worker.run_now())   # même puzzle : seule l'image est refaite
            self.pane.add_tool(check)

        root.addLayout(left, 3)
        root.addWidget(self.pane, 4)
        self.combo_style.currentIndexChanged.connect(self._on_style_changed)
        self._on_style_changed()

        # Aperçu calculé et dessiné dans un fil à part, 180 ms après le dernier changement : la fenêtre ne fige pas.
        self._worker = BackgroundPreview(self._prepare_preview, self._show_preview, 180, self)
        self._built = {}                         # dernier puzzle calculé dans le fil : {"key", "result"}
        self._shown = (None, None)               # (réglages, puzzle) de l'aperçu affiché
        self._shown_grid = (1, 1)                # (colonnes, lignes) de ce puzzle
        self._last_valid = None                  # dernier puzzle valide, montré estompé sous une erreur
        self._error_fields = []                  # champs encadrés en rouge
        # « Calcul de l'aperçu… » seulement si le calcul dure (voir PreviewPane)
        self.pane.follow(self._worker)
        self.pane.busy_shown.connect(self._refresh_status)
        for widget in (self.spin_w, self.spin_h, self.spin_cols, self.spin_rows, self.spin_x, self.spin_y,
                       self.spin_kerf, self.spin_irregularity, self.spin_seed, *self.tab_spins.values()):
            widget.valueChanged.connect(self._worker.schedule)
        self.combo_style.currentIndexChanged.connect(self._worker.schedule)
        for spin in (self.spin_w, self.spin_h, self.spin_x, self.spin_y):
            spin.valueChanged.connect(self._refresh_fitted)
        self._refresh_fitted()
        for signal in (self.combo_pieces_mode.currentIndexChanged, self.combo_count.currentIndexChanged,
                       self.spin_count.valueChanged, self.spin_w.valueChanged, self.spin_h.valueChanged):
            signal.connect(self._sync_grid)
        self._sync_grid()
        self.preview.view_changed.connect(self._worker.run_now)    # zoom : seule l'image est refaite
        # Photo choisie lue dans un autre fil : une grosse photo ne fige pas la fenêtre
        self._loader = BackgroundPreview(self._prepare_image, self._image_loaded, 0, self)
        self._use_image_source()                 # lance aussi le premier aperçu : la fenêtre s'ouvre sans l'attendre
        if reload_path:
            self._load_image(reload_path, fit=False)     # taille et position réglées d'avant, gardées
        elif saved_path:
            self._show_image_error(tr("puzzle.image_missing").format(name=os.path.basename(saved_path)), saved_path)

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

    @staticmethod
    def _select(combo, data):
        idx = combo.findData(data)
        if idx >= 0:
            combo.setCurrentIndex(idx)

    def _on_style_changed(self):
        # Ergots et irrégularité : puzzle classique seulement (la grille ondulée n'a pas d'ergot)
        classic = self.combo_style.currentData() == "Classique"
        for spin in (*self.tab_spins.values(), self.spin_irregularity):
            spin.parentWidget().setEnabled(classic)              # le champ et son curseur

    def _sync_grid(self):
        """By count: the grid closest to square pieces, put into the columns and rows (kept if one goes back to
        columns × rows) and stated under the choice; shows the fields of the chosen mode.
        """
        by_count = self.combo_pieces_mode.currentData() == "count"
        preset = self.combo_count.currentData()
        if preset is not None:
            self.spin_count.setValue(preset)
        form = self.sections["pieces"].form
        for widget, visible in ((self.combo_count, by_count), (self.spin_count, by_count and preset is None),
                                (self.grid_label, by_count), (self.spin_cols, not by_count),
                                (self.spin_rows, not by_count)):
            form.setRowVisible(widget, visible)
        if not by_count:
            return
        nx, ny = grid_for_count(self.spin_count.value(), self.spin_w.value(), self.spin_h.value())
        self.spin_cols.setValue(nx)
        self.spin_rows.setValue(ny)
        self.grid_label.setText(tr("puzzle.grid_info").format(
            nx=nx, ny=ny, count=nx * ny, pw=self._mm(self.spin_w.value() / nx), ph=self._mm(self.spin_h.value() / ny)))

    def fit_to_image(self):
        """"Fit to the image": the size and position of the image (chosen, otherwise that of the canvas)."""
        x, y, w, h = self._image_frame
        for spin, value in ((self.spin_w, w), (self.spin_h, h), (self.spin_x, x), (self.spin_y, y)):
            spin.setValue(value)

    # -- image choisie dans la fenêtre ----------------------------------------------------------------------
    def choose_image(self):
        """"Choose an image…": the photo becomes the image of the puzzle, which fits to it once read."""
        start = self._file[0] if self._file else ""
        path, _filter = QFileDialog.getOpenFileName(self, tr("image.open_title"), start, image_file_filter())
        if path:
            self._load_image(path, fit=True)

    def remove_image(self):
        """Remove the chosen photo: back to the canvas image, if there is one, otherwise to none."""
        self._loader.cancel()
        self._loading = None
        self._file = None
        self._use_image_source()

    def _load_image(self, path, fit):
        self._loading = (path, fit)
        self._set_image_text(tr("puzzle.image_loading"), path)
        self._loader.run_now()

    def _prepare_image(self):
        path, fit = self._loading
        bed = (self.bed_w, self.bed_h)
        return lambda: (path, fit, *image_file_preview(path, *bed, PICTURE_MAX_PX))

    def _image_loaded(self, res, error):
        """Photo read in the thread: it replaces the canvas image; unreadable, we go back without it."""
        path, _fit = self._loading
        self._loading = None
        if error is not None:
            self._file = None
            self._use_image_source()
            self._show_image_error(tr("puzzle.image_missing").format(name=os.path.basename(path)), f"{path}\n{error}")
            return
        path, fit, image, (width, height) = res
        # Posée en (0, 0) comme une image importée : « Importer » place ensuite l'image et la découpe ensemble
        self._file = (path, image, (0.0, 0.0, width, height))
        self._use_image_source()
        # Choisie : montrée et calée ; relue à l'ouverture : la case comme on l'avait laissée
        self.chk_image.setChecked(fit or self._show_image_saved)
        if fit:
            self.fit_to_image()

    def _use_image_source(self):
        """Connect the image of the puzzle (chosen photo, otherwise canvas image, otherwise none) to "Fit to the
        image", "Image below", the displayed name and the preview.
        """
        if self._file is not None:
            path, image, self._image_frame = self._file
            self._get_picture = lambda _max_px: image
        else:
            self._image_frame, self._get_picture = self._canvas_frame, self._canvas_picture
        self._picture = None
        has_image = self._image_frame is not None
        self.btn_fit_image.setEnabled(has_image)
        self.btn_fit_image.setToolTip(tr("puzzle.fit_image_tip" if has_image else "puzzle.no_image_tip"))
        self.chk_image.setEnabled(self._get_picture is not None)
        self.chk_image.setToolTip(tr("puzzle.show_image_tip" if self._get_picture else "puzzle.no_image_tip"))
        if self._get_picture is None:
            self.chk_image.setChecked(False)
        self._set_image_text(os.path.basename(path) if self._file else "", path if self._file else "")
        self.btn_remove_image.setVisible(self._file is not None)
        self._refresh_fitted()
        self._worker.run_now()

    def _set_image_text(self, text, tip):
        """Name of the photo (or state of its reading) beside the button, shortened in the middle; in full as a
        tooltip.

        Args:
            text: name of the photo or state of its reading.
            tip: full tooltip text.
        """
        metrics = self.image_label.fontMetrics()
        self.image_label.setText(metrics.elidedText(text, Qt.TextElideMode.ElideMiddle, IMAGE_NAME_PX))
        self.image_label.setToolTip(tip)
        self.image_error.setVisible(False)

    def _show_image_error(self, text, tip):
        """Photo not found or unreadable: the full message under the button, the detail as a tooltip."""
        self._set_image_text("", tip)
        self.image_error.setText(text)
        self.image_error.setToolTip(tip)
        self.image_error.setVisible(True)

    def image_path(self):
        """Path of the chosen and read photo ("Import" places it with the cut), or None.

        Returns:
            The path of the photo, or None if none is chosen and read.
        """
        return self._file[0] if self._file else None

    def _refresh_fitted(self):
        """"Fitted to the image" when the size and position are those of the image (to the hundredth of mm)."""
        frame = self._image_frame
        fitted = frame is not None and all(
            abs(spin.value() - value) < 0.006
            for spin, value in zip((self.spin_x, self.spin_y, self.spin_w, self.spin_h), frame))
        self.fitted_label.setText(tr("puzzle.fitted") if fitted else "")

    def new_draw(self):
        """"Another draw": another seed, hence another puzzle with the same settings."""
        seed = self.spin_seed.value()
        while seed == self.spin_seed.value():
            seed = new_seed()
        self.spin_seed.setValue(seed)

    def reset_settings(self):
        """"Reset" (footer of the generators window): default pieces and shape (by count, 24 pieces, classic), line
        of 0.1 mm. The size and position (fitted to the image), the draw and the layer stay.
        """
        self._select(self.combo_pieces_mode, "count")
        self._select(self.combo_count, DEFAULT_COUNT)
        self.spin_count.setValue(DEFAULT_COUNT)
        self._select(self.combo_style, "Classique")
        for key, _lo, _hi, default in TAB_SLIDERS:
            self.tab_spins[key].setValue(default)
        self.spin_irregularity.setValue(60)
        self.spin_kerf.setValue(0.1)
        self._sync_grid()

    def folded_sections(self):
        """Keys of the folded sections.

        Returns:
            The list of section keys.
        """
        return [key for key, section in self.sections.items() if not section.is_expanded()]

    # -- aperçu ---------------------------------------------------------------------------------------------
    @staticmethod
    def _preview_key(params):
        """What makes the puzzle: all the settings except the layer (the same puzzle goes on any layer)."""
        return repr({k: v for k, v in vars(params).items() if k != "cut_layer_id"})

    def _prepare_preview(self):
        """Interface thread: read and check the settings (error in the window, at once), then return the computation
        and the drawing to run in the preview thread.

        Returns:
            A function without argument to run in the preview thread, whose result goes to `_show_preview`;
            it returns (cache key or None, puzzle, grid, view, image, scale). None if the settings are
            invalid and there is no previous puzzle to fade.
        """
        params = self.params()
        picture = self._preview_picture()
        try:
            validate_params(params)
        except PuzzleError as e:
            self._mark_error(self._error_fields_for(e, params))
            self._shown = (None, None)
            self._error_text = generator_error_text("puzzle", e)
            self.preview.set_message(self._error_text)
            self.page_state.update(ready=False)
            self._refresh_status()
            ghost = self._last_valid
            if ghost is None:
                return None
            view = self.preview.view()
            return lambda: (None, ghost, None, view,                   # zoom sur le puzzle estompé
                            *render_puzzle(ghost, *view, picture=picture))
        self._mark_error([])
        self._error_text = ""
        self.page_state.update(ready=True)
        key, view, built = self._preview_key(params), self.preview.view(), self._built
        grid = (params.nx, params.ny)
        palette = self.palette()
        numbers = (grid, palette.color(QPalette.ColorRole.WindowText), palette.color(QPalette.ColorRole.Window)) \
            if self.chk_numbers.isChecked() else None

        def job():
            if built.get("key") == key:
                result = built["result"]                # même puzzle, autre vue (zoom) : seule l'image est refaite
            else:
                result = build_puzzle(params, with_pieces=False)    # l'aperçu dessine les arêtes, pas les pièces
                built.update(key=key, result=result)
            return (key, result, grid, view, *render_puzzle(result, *view, picture=picture, numbers=numbers))
        return job

    def _preview_picture(self):
        """(image, box) of the canvas image to show under the cut, or None; copied only once."""
        if not self.chk_image.isChecked():
            return None
        if self._picture is None:
            self._picture = self._get_picture(PICTURE_MAX_PX)
            if self._picture is None:                   # illisible (noté au journal par l'application)
                self.chk_image.setChecked(False)
                self.chk_image.setEnabled(False)
                return None
        return self._picture, self._image_frame

    def _show_preview(self, res, error):
        """Result of the thread, given back to the interface thread: (settings or None on error, puzzle, (columns,
        rows), view, image, scale).

        Args:
            res: (cache key or None if the settings are invalid, puzzle, (columns, rows), view, image,
                scale).
            error: exception raised by the thread, or None.
        """
        if error is not None:
            raise error                              # réglages vérifiés avant : une erreur ici est un bogue
        key, result, grid, view, image, scale = res
        self.preview.set_image(image, (result.width, result.height), view, scale)
        if key is not None:
            self._shown = (key, result)
            self._shown_grid = grid
            self._last_valid = result
            self.preview.set_message("")
        self._refresh_status()

    def _refresh_status(self, busy=False):
        """Footer of the window: the error, "Computing the preview…" or "Preview up to date"; under the preview: the
        number and size of the pieces.

        Args:
            busy: True while the preview is being computed.
        """
        _key, result = self._shown
        if self._error_text:
            self.page_state.update(status=self._error_text, level="error")
        elif busy:
            self.page_state.update(status=tr("puzzle.computing"), level="busy")
        else:
            self.page_state.update(status=tr("puzzle.status_ok") if result is not None else "", level="")
        if result is None:
            self.pane.size_label.setText("")
            return
        nx, ny = self._shown_grid                # celles du puzzle affiché, pas des champs (calcul peut-être en cours)
        size = tr("puzzle.preview_size").format(
            count=nx * ny, pw=self._mm(result.width / nx), ph=self._mm(result.height / ny),
            w=self._mm(result.width), h=self._mm(result.height))
        self.pane.size_label.setText(size)

    @staticmethod
    def _mm(value):
        text = f"{value:.1f}"
        return text if get_current_language() == "en" else text.replace(".", ",")

    def _error_fields_for(self, error, params):
        """Fields to frame for the error: pieces too small, the columns and/or rows at fault."""
        if error.code in ("piece_too_small", "grid") and self.combo_pieces_mode.currentData() == "count":
            names = ["spin_count" if self.combo_count.currentData() is None else "combo_count"]
        elif error.code == "piece_too_small":
            names = [name for name, side in (("spin_cols", params.width / params.nx),
                                             ("spin_rows", params.height / params.ny))
                     if side < error.info["minimum"]]
        else:
            names = ERROR_FIELDS.get(error.code, ())
        return [getattr(self, name) for name in names]

    def _mark_error(self, fields):
        """Frame in red the fields `fields` (empty list: no more error) and unfold their section."""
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

    def preview_busy(self) -> bool:
        """True while the preview is waiting for or running a computation, or the chosen photo is being read.

        Returns:
            True if a computation or a reading is pending or running.
        """
        return self._worker.busy() or self._loader.busy()

    def preview_result(self):
        """The puzzle of the preview if it matches the displayed settings, otherwise None: "Import" takes it as is
        instead of computing it again.

        Returns:
            The `PuzzleResult`, or None.
        """
        key, result = self._shown
        return result if result is not None and key == self._preview_key(self.params()) else None

    def cut_layer_id(self):
        """Identifier of the chosen cutting layer.

        Returns:
            The identifier of the layer chosen in the list.
        """
        return self.combo_layer.currentData()

    def params(self):
        """Parameters of the puzzle read from the fields.

        Returns:
            A `PuzzleParams`, dimensions in mm, tab settings as ratios (0..1).
        """
        pos_random, jitter = irregularity_params(self.spin_irregularity.value() / 100)
        return PuzzleParams(
            width=self.spin_w.value(),
            height=self.spin_h.value(),
            nx=self.spin_cols.value(),
            ny=self.spin_rows.value(),
            x=self.spin_x.value(),
            y=self.spin_y.value(),
            kerf=self.spin_kerf.value(),
            style=self.combo_style.currentData(),
            cut_layer_id=self.cut_layer_id(),
            tab_depth=self.tab_spins["tab_depth"].value() / 100,
            tab_span=self.tab_spins["tab_span"].value() / 100,
            neck_width=self.tab_spins["neck_width"].value() / 100,
            pos_random=pos_random,
            jitter=jitter,
            seed=self.spin_seed.value(),
        )

    def settings(self):
        """Settings to remember.

        Returns:
            A dictionary of the settings, as given back in `saved_settings` at the next opening.
        """
        params = self.params()
        return {
            "style": params.style,
            "w": params.width,
            "h": params.height,
            "pieces_mode": self.combo_pieces_mode.currentData(),
            "count": self.spin_count.value(),
            "cols": params.nx,
            "rows": params.ny,
            "x": params.x,
            "y": params.y,
            "kerf": params.kerf,
            "tab_depth": params.tab_depth,
            "tab_span": params.tab_span,
            "neck_width": params.neck_width,
            "irregularity": self.spin_irregularity.value() / 100,
            # Gardés aussi sous leurs anciens noms : une version précédente les relit
            "pos_random": params.pos_random,
            "jitter": params.jitter,
            "seed": params.seed,
            "folded_sections": self.folded_sections(),
            # Sans image, la case est grisée : on garde le choix d'avant pour la prochaine image
            "show_image": self.chk_image.isChecked() if self.chk_image.isEnabled() else self._show_image_saved,
            "show_numbers": self.chk_numbers.isChecked(),
            # Photo choisie (ou encore en lecture), relue à la prochaine ouverture
            "image_path": self._loading[0] if self._loading else self.image_path(),
        }
