"""Dialogue puzzle : valeurs toujours visibles (QLabel + boutons − / +), aperçu du vrai puzzle.

L'aperçu est calculé ET dessiné dans un fil à part (BackgroundPreview) : le fil de l'interface ne fait que poser
l'image. Le zoom refait l'image à la nouvelle échelle avec le puzzle gardé (net à tout zoom)."""
from PyQt6.QtCore import Qt, QPointF, QRectF, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QImage, QPainter, QPalette, QPen, QPolygonF, QTransform
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QComboBox, QDialogButtonBox, QLabel, QWidget, QGroupBox,
    QToolButton,
)
from laser_studio.plugin_api import generator_error_text, get_current_language, tr
from laser_studio.plugin_ui import (
    BackgroundPreview, double_spin, int_spin, layer_label, palette_icon, theme_color, zoom_shortcuts,
)

from .geometry import PuzzleError, PuzzleParams, build_puzzle, new_seed, validate_params

# Couleurs des tracés de l'aperçu, reprises par les pastilles de la légende
EDGE_COLORS = {"outline": "#ff4b4b", "edges": "#4da6ff"}
PAD = 16                     # marge (px) autour du puzzle cadré
ZOOM_STEP = 1.25             # un cran de zoom de l'aperçu (boutons, molette, Ctrl++ / Ctrl+-)
ZOOM_MAX = 16.0
GHOST_OPACITY = 0.3          # dernier puzzle valide, estompé, sous un message d'erreur
BUSY_DELAY_MS = 150          # « Calcul de l'aperçu… » n'apparaît qu'au-delà de ce délai
MUTED = "color: palette(placeholder-text);"     # texte discret, couleur du thème
# Champs en cause pour chaque code d'erreur (PuzzleError) : encadrés en rouge (propriété « error » du thème).
# « piece_too_small » : choisis selon le côté trop petit (voir _error_fields_for).
ERROR_FIELDS = {"size": ("spin_w", "spin_h"), "grid": ("spin_cols", "spin_rows")}


def fit_scale(width_mm, height_mm, width_px, height_px):
    """Échelle (px/mm) du puzzle entier cadré dans l'aperçu (zoom 1)."""
    return max(1e-6, min((width_px - 2 * PAD) / max(width_mm, 1e-6), (height_px - 2 * PAD) / max(height_mm, 1e-6)))


def render_puzzle(result, width, height, zoom, pan, ratio):
    """Image (fond transparent) du puzzle vu à `zoom`, déplacé de `pan` (px), dans un aperçu de `width` x `height`
    px. Faite dans le fil de l'aperçu : QImage et QPainter y sont permis. Une polyligne par arête : un seul chemin
    de milliers de sous-chemins coûte 9 fois plus cher à lisser (étude du puzzle, O1). Renvoie (image, échelle)."""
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
    for key, lines in (("edges", result.edges), ("outline", [result.outline])):    # contour par-dessus
        p.setPen(QPen(QColor(EDGE_COLORS[key]), 1.3))
        for line in lines:
            p.drawPolyline(view.map(QPolygonF([QPointF(x, y) for x, y in line])))
    p.end()
    return image, scale


class PuzzlePreview(QWidget):
    """Aperçu du puzzle : pose l'image faite dans le fil, avec zoom (boutons, molette), glisser pour déplacer et
    double-clic pour cadrer. Chaque changement de vue émet `view_changed` : la fenêtre refait l'image à la nouvelle
    échelle ; en attendant, l'image affichée est étirée et déplacée pour suivre le geste."""

    view_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(300, 220)
        self.image = None
        self._image_view = None             # (centre + déplacement, échelle) de l'image posée
        self._dims = (1.0, 1.0)             # largeur, hauteur (mm) du puzzle de l'image
        self.message = ""                   # erreur : dite par-dessus le dernier puzzle valide, estompé
        self.zoom = 1.0                     # 1 : le puzzle entier, cadré
        self.pan = QPointF()                # déplacement de la vue (px), zoom > 1 seulement
        self._drag = None

    def view(self):
        """Ce que le fil doit dessiner : largeur, hauteur (px), zoom, déplacement, densité de pixels de l'écran."""
        return self.width(), self.height(), self.zoom, QPointF(self.pan), self.devicePixelRatioF()

    def set_image(self, image, dims, view, scale):
        """Image faite par `render_puzzle` pour `view` (voir `view()`), puzzle de `dims` (mm)."""
        self.image = image
        self._dims = dims
        width, height, _zoom, pan, _ratio = view
        self._image_view = (QPointF(width / 2, height / 2) + pan, scale)
        self.update()

    def set_message(self, message):
        self.message = message
        self.update()

    # -- zoom : boutons, molette, glisser pour déplacer ; « Cadrer » revient au puzzle entier ------------------
    def zoom_in(self):
        self._set_zoom(self.zoom * ZOOM_STEP)

    def zoom_out(self):
        self._set_zoom(self.zoom / ZOOM_STEP)

    def fit(self):
        self._set_zoom(1.0)

    def _set_zoom(self, zoom, anchor=None):
        """Zoom borné ; `anchor` (px) reste sous la souris, sinon le centre de l'aperçu."""
        zoom = min(max(zoom, 1.0), ZOOM_MAX)     # jamais plus petit que le puzzle cadré
        if zoom == 1.0:
            self.pan = QPointF()
        else:
            center = QPointF(self.width() / 2, self.height() / 2)
            rel = (anchor if anchor is not None else center) - center
            self.pan = rel - (rel - self.pan) * (zoom / self.zoom)
        self.zoom = zoom
        self._view_changed()

    def _view_changed(self):
        self.update()
        self.view_changed.emit()

    def wheelEvent(self, event):
        step = event.angleDelta().y()
        if step:
            self._set_zoom(self.zoom * (ZOOM_STEP if step > 0 else 1 / ZOOM_STEP), event.position())
        event.accept()

    def mousePressEvent(self, event):
        self._drag = event.position()

    def mouseMoveEvent(self, event):
        if self._drag is not None and self.zoom > 1.0:
            self.pan += event.position() - self._drag
            self._drag = event.position()
            self._view_changed()

    def mouseReleaseEvent(self, _event):
        self._drag = None

    def mouseDoubleClickEvent(self, _event):
        self.fit()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.view_changed.emit()

    def paintEvent(self, _event):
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


class PlusMinusRow(QWidget):
    """label | − | valeur (QLabel) | +   — toujours lisible, sans spinbox."""
    changed = pyqtSignal()

    def __init__(self, label, lo, hi, value, step=0.01, decimals=2, suffix="", parent=None):
        super().__init__(parent)
        self.lo = float(lo)
        self.hi = float(hi)
        self.step = float(step)
        self.decimals = int(decimals)
        self.suffix = suffix
        self._value = float(value)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)

        lbl = QLabel(label)
        lbl.setMinimumWidth(140)
        lay.addWidget(lbl)

        btn_m = QToolButton()
        btn_m.setText("−")
        btn_m.setFixedSize(30, 28)
        btn_m.clicked.connect(lambda: self._nudge(-1))
        lay.addWidget(btn_m)

        self.val_lbl = QLabel()
        self.val_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.val_lbl.setFixedWidth(80)
        self.val_lbl.setStyleSheet(
            "QLabel { background: #2a2f3a; color: #e8eaed; border: 1px solid #4a5160;"
            " border-radius: 4px; padding: 4px 6px; font-weight: 600; }"
        )
        lay.addWidget(self.val_lbl)

        btn_p = QToolButton()
        btn_p.setText("+")
        btn_p.setFixedSize(30, 28)
        btn_p.clicked.connect(lambda: self._nudge(+1))
        lay.addWidget(btn_p)
        lay.addStretch(1)
        self._refresh()

    def _nudge(self, direction):
        self.setValue(self._value + direction * self.step)

    def setValue(self, v):
        self._value = max(self.lo, min(self.hi, float(v)))
        self._refresh()
        self.changed.emit()

    def value(self):
        return self._value

    def _refresh(self):
        txt = f"{self._value:.{self.decimals}f}"
        if self.suffix:
            txt += self.suffix
        self.val_lbl.setText(txt)


class PuzzleGeneratorDialog(QDialog):
    def __init__(self, parent=None, layers=None, bed_w=400.0, bed_h=400.0,
                 saved_settings=None, target_image_rect=None):
        super().__init__(parent)
        self.setWindowTitle(tr("puzzle.title"))
        self.resize(740, 520)
        self.layers = layers or []
        saved = saved_settings or {}
        # Graine du tirage, gardée avec les réglages : mêmes réglages = même puzzle. Anciens réglages sans graine
        # (ou graine illisible) : on en tire une, enregistrée à la validation.
        seed = saved.get("seed")
        self.seed = seed if isinstance(seed, int) and not isinstance(seed, bool) else new_seed()

        if target_image_rect:
            self.def_x, self.def_y, self.def_w, self.def_h = target_image_rect
        else:
            self.def_w = saved.get("w", 119.21)
            self.def_h = saved.get("h", 65.02)
            self.def_x = saved.get("x", 0.0)
            self.def_y = saved.get("y", 0.0)

        root = QHBoxLayout(self)
        left = QVBoxLayout()

        info = QLabel(tr("puzzle.fitted_info"))
        info.setWordWrap(True)
        info.setStyleSheet("font-weight: bold; color: #27ae60;")
        left.addWidget(info)

        form = QFormLayout()
        self.combo_style = QComboBox()
        self.combo_style.addItem(tr("puzzle.style_classic"), "Classique")
        self.combo_style.addItem(tr("puzzle.style_wavy"), "Organique")
        if "style" in saved:
            idx = self.combo_style.findData(saved["style"])
            if idx >= 0:
                self.combo_style.setCurrentIndex(idx)
        self.combo_style.currentIndexChanged.connect(self._on_style_changed)
        form.addRow(tr("puzzle.style"), self.combo_style)

        self.combo_layer = QComboBox()
        default_index = 0
        for idx, layer in enumerate(self.layers):
            self.combo_layer.addItem(layer_label(layer), layer.id)
            if "découpe" in layer.mode.lower() or "cut" in layer.mode.lower():
                default_index = idx
        if self.combo_layer.count() > 0:
            self.combo_layer.setCurrentIndex(default_index)
        form.addRow(tr("box.cut_layer"), self.combo_layer)

        # Dimensions : spinbox standards (flèches OK ici, champ principal)
        self.spin_w = double_spin(1, 3000, self.def_w, decimals=2, suffix=" mm")
        self.spin_h = double_spin(1, 3000, self.def_h, decimals=2, suffix=" mm")
        form.addRow(tr("vector.dlg.width"), self.spin_w)
        form.addRow(tr("vector.dlg.height"), self.spin_h)

        self.spin_cols = int_spin(2, 50, saved.get("cols", 5))
        self.spin_rows = int_spin(2, 50, saved.get("rows", 4))
        form.addRow(tr("puzzle.cols"), self.spin_cols)
        form.addRow(tr("puzzle.rows"), self.spin_rows)

        self.spin_x = double_spin(0, 3000, self.def_x, decimals=2, suffix=" mm")
        self.spin_y = double_spin(0, 3000, self.def_y, decimals=2, suffix=" mm")
        form.addRow(tr("puzzle.pos_x"), self.spin_x)
        form.addRow(tr("puzzle.pos_y"), self.spin_y)
        left.addLayout(form)

        self.grp_shape = QGroupBox(tr("puzzle.tab_group"))
        shape_lay = QVBoxLayout(self.grp_shape)

        def pm(label, lo, hi, key, default, step=0.01):
            w = PlusMinusRow(label, lo, hi, saved.get(key, default), step=step)
            shape_lay.addWidget(w)
            return w

        self.row_depth = pm(tr("puzzle.tab_depth"), 0.14, 0.30, "tab_depth", 0.22)
        self.row_span = pm(tr("puzzle.tab_span"), 0.22, 0.46, "tab_span", 0.34)
        self.row_neck = pm(tr("puzzle.tab_neck"), 0.32, 0.60, "neck_width", 0.45)
        self.row_pos = pm(tr("puzzle.tab_random"), 0.00, 1.00, "pos_random", 0.60, 0.05)
        self.row_jitter = pm(tr("puzzle.tab_jitter"), 0.00, 0.30, "jitter", 0.10)
        left.addWidget(self.grp_shape)

        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        left.addWidget(self.buttons)

        right = QVBoxLayout()
        self.preview = PuzzlePreview()
        # En haut : légende en pastilles et zoom ; en bas : état du calcul et dimensions
        head = QHBoxLayout()
        legend = QLabel("&nbsp;&nbsp;&nbsp;".join(
            f'<span style="color:{EDGE_COLORS[key]}">\u25cf</span>&nbsp;{tr(f"puzzle.legend.{key}")}'
            for key in ("outline", "edges")))
        legend.setWordWrap(True)
        head.addWidget(legend, 1)
        for icon, tip, slot in (("zoom-out", tr("ui.zoom_out_tip"), self.preview.zoom_out),
                                ("zoom-in", tr("ui.zoom_in_tip"), self.preview.zoom_in),
                                ("zoom-fit-best", tr("puzzle.zoom_fit"), self.preview.fit)):
            button = QToolButton()
            button.setIcon(palette_icon(icon, self.palette()))
            button.setToolTip(tip)
            button.setAutoRaise(True)
            button.clicked.connect(slot)
            head.addWidget(button)
        zoom_shortcuts(self, self.preview.zoom_in, self.preview.zoom_out)
        right.addLayout(head)
        right.addWidget(self.preview, 1)
        foot = QHBoxLayout()
        self.status = QLabel()
        self.size_label = QLabel()
        for label in (self.status, self.size_label):
            label.setStyleSheet(MUTED)
            label.setMinimumHeight(label.fontMetrics().height())    # vide (erreur), la ligne garde sa place
        foot.addWidget(self.status, 1)
        foot.addWidget(self.size_label)
        right.addLayout(foot)
        hint = QLabel(tr("puzzle.tab_hint"))
        hint.setWordWrap(True)
        hint.setStyleSheet(MUTED + " font-size: 12px;")
        right.addWidget(hint)

        root.addLayout(left, 3)
        root.addLayout(right, 4)
        self._on_style_changed()

        # Aperçu calculé et dessiné dans un fil à part, 180 ms après le dernier changement : la fenêtre ne fige pas.
        self._worker = BackgroundPreview(self._prepare_preview, self._show_preview, 180, self)
        self._built = {}                         # dernier puzzle calculé dans le fil : {"key", "result"}
        self._shown = (None, None)               # (réglages, puzzle) de l'aperçu affiché
        self._shown_grid = (1, 1)                # (colonnes, lignes) de ce puzzle
        self._last_valid = None                  # dernier puzzle valide, montré estompé sous une erreur
        self._error_fields = []                  # champs encadrés en rouge
        self._busy_timer = QTimer(self)
        self._busy_timer.setSingleShot(True)
        self._busy_timer.setInterval(BUSY_DELAY_MS)
        # « Calcul de l'aperçu… » seulement si le calcul dure : quelques ms ne doivent pas faire clignoter l'état
        self._busy_timer.timeout.connect(lambda: self._refresh_status(True))
        self._worker.busy_changed.connect(self._show_busy)
        for widget in (self.spin_w, self.spin_h, self.spin_cols, self.spin_rows, self.spin_x, self.spin_y):
            widget.valueChanged.connect(self._worker.schedule)
        self.combo_style.currentIndexChanged.connect(self._worker.schedule)
        for row in (self.row_depth, self.row_span, self.row_neck, self.row_pos, self.row_jitter):
            row.changed.connect(self._worker.schedule)
        self.preview.view_changed.connect(self._worker.run_now)    # zoom : seule l'image est refaite
        self._worker.run_now()                   # la fenêtre s'ouvre sans attendre le calcul

    def _on_style_changed(self):
        self.grp_shape.setEnabled(self.combo_style.currentData() == "Classique")

    # -- aperçu ---------------------------------------------------------------------------------------------
    @staticmethod
    def _preview_key(params):
        """Ce qui fait le puzzle : tous les réglages sauf le calque (le même puzzle va sur n'importe quel calque)."""
        return repr({k: v for k, v in vars(params).items() if k != "cut_layer_id"})

    def _prepare_preview(self):
        """Fil de l'interface : lit et vérifie les réglages (erreur dans la fenêtre, tout de suite), puis renvoie le
        calcul et le dessin à faire dans le fil de l'aperçu."""
        params = self.params()
        ok = self.buttons.button(QDialogButtonBox.StandardButton.Ok)
        try:
            validate_params(params)
        except PuzzleError as e:
            self._mark_error(self._error_fields_for(e, params))
            ok.setEnabled(False)
            self._shown = (None, None)
            self.preview.set_message(generator_error_text("puzzle", e))
            self._refresh_status()
            ghost = self._last_valid
            if ghost is None:
                return None
            view = self.preview.view()
            return lambda: (None, ghost, None, view, *render_puzzle(ghost, *view))   # zoom sur le puzzle estompé
        self._mark_error([])
        ok.setEnabled(True)
        key, view, built = self._preview_key(params), self.preview.view(), self._built
        grid = (params.nx, params.ny)

        def job():
            if built.get("key") == key:
                result = built["result"]                # même puzzle, autre vue (zoom) : seule l'image est refaite
            else:
                result = build_puzzle(params, with_pieces=False)    # l'aperçu dessine les arêtes, pas les pièces
                built.update(key=key, result=result)
            return (key, result, grid, view, *render_puzzle(result, *view))
        return job

    def _show_preview(self, res, error):
        """Résultat du fil, rendu au fil de l'interface : (réglages ou None si erreur, puzzle, (colonnes, lignes),
        vue, image, échelle)."""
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

    def _show_busy(self, busy):
        if busy:
            self._busy_timer.start()
        else:
            self._busy_timer.stop()
            self._refresh_status()

    def _refresh_status(self, busy=False):
        """Sous l'aperçu : « Calcul de l'aperçu… » ou « Aperçu à jour », le nombre et la taille des pièces."""
        _key, result = self._shown
        self.status.setText(tr("puzzle.computing") if busy else tr("puzzle.status_ok") if result is not None else "")
        if result is None:
            self.size_label.setText("")
            return
        nx, ny = self._shown_grid                # celles du puzzle affiché, pas des champs (calcul peut-être en cours)
        size = tr("puzzle.preview_size").format(
            count=nx * ny, pw=self._mm(result.width / nx), ph=self._mm(result.height / ny),
            w=self._mm(result.width), h=self._mm(result.height))
        self.size_label.setText(size)

    @staticmethod
    def _mm(value):
        text = f"{value:.1f}"
        return text if get_current_language() == "en" else text.replace(".", ",")

    def _error_fields_for(self, error, params):
        """Champs à encadrer pour l'erreur : pièces trop petites, les colonnes et/ou les lignes en cause."""
        if error.code == "piece_too_small":
            names = [name for name, side in (("spin_cols", params.width / params.nx),
                                             ("spin_rows", params.height / params.ny))
                     if side < error.info["minimum"]]
        else:
            names = ERROR_FIELDS.get(error.code, ())
        return [getattr(self, name) for name in names]

    def _mark_error(self, fields):
        """Encadre en rouge les champs `fields` (liste vide : plus d'erreur)."""
        for widget in set(self._error_fields) | set(fields):
            widget.setProperty("error", widget in fields)
            widget.style().unpolish(widget)      # le thème relit la propriété
            widget.style().polish(widget)
            widget.update()
        self._error_fields = fields

    def preview_busy(self) -> bool:
        """Vrai tant que l'aperçu attend ou fait un calcul."""
        return self._worker.busy()

    def preview_result(self):
        """Le puzzle de l'aperçu s'il correspond aux réglages affichés, sinon None : « Importer » le reprend tel quel
        au lieu de le recalculer."""
        key, result = self._shown
        return result if result is not None and key == self._preview_key(self.params()) else None

    def cut_layer_id(self):
        return self.combo_layer.currentData()

    def params(self):
        return PuzzleParams(
            width=self.spin_w.value(),
            height=self.spin_h.value(),
            nx=self.spin_cols.value(),
            ny=self.spin_rows.value(),
            x=self.spin_x.value(),
            y=self.spin_y.value(),
            style=self.combo_style.currentData(),
            cut_layer_id=self.cut_layer_id(),
            tab_depth=self.row_depth.value(),
            tab_span=self.row_span.value(),
            neck_width=self.row_neck.value(),
            pos_random=self.row_pos.value(),
            jitter=self.row_jitter.value(),
            seed=self.seed,
        )

    def settings(self):
        return {
            "style": self.combo_style.currentData(),
            "w": self.spin_w.value(),
            "h": self.spin_h.value(),
            "cols": self.spin_cols.value(),
            "rows": self.spin_rows.value(),
            "x": self.spin_x.value(),
            "y": self.spin_y.value(),
            "tab_depth": self.row_depth.value(),
            "tab_span": self.row_span.value(),
            "neck_width": self.row_neck.value(),
            "pos_random": self.row_pos.value(),
            "jitter": self.row_jitter.value(),
            "seed": self.seed,
        }
