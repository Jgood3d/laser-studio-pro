"""Page « Bibliothèque » de la fenêtre des générateurs : la grille des modèles (recherche par mots, catégories qui
comptent les résultats, tri, vignettes calculées dans un fil) et, dans la même page, la fiche d'un modèle (réglages
en sections à gauche, aperçu calculé dans un fil à droite, alerte si le modèle dépasse le plateau).

    LibraryDialog       la page : pile grille / fiche, état du pied commun (PageState), réglages retenus
    LibraryDetails      la fiche d'un modèle (vue) : options, réglages, textes, images, « À propos du modèle »
"""
import os

from PyQt6.QtCore import QPointF, QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QFont, QIcon, QKeySequence, QPainter, QPixmap, QShortcut, QTransform
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QFileDialog, QFormLayout, QFrame, QHBoxLayout, QLabel, QLineEdit, QListView, QListWidget,
    QListWidgetItem, QMessageBox, QPushButton, QScrollArea, QSlider, QSpinBox, QSplitter, QStackedWidget, QTabBar,
    QVBoxLayout, QWidget,
)

from laser_studio.plugin_api import get_logger, library_image, svg_import, tr
from laser_studio.plugin_ui import (
    BackgroundPreview, ChoiceButtons, FontComboBox, PageState, PreviewPane, Section, ZoomablePreview, double_spin,
    int_spin, theme_color, with_slider,
)

from . import parametric
from .build import ICON_SIZE_DEFAULT
from .catalog import SECTIONS, SORT_NAME, SORT_RECENT, category_counts, filter_items, license_name, sort_items
from .image_view import ImageFraming
from .thumbnails import details_preview, photo_image, render_svg, stored_thumbnail, thumbnail

SvgImportError, TextChange, find_image_slots, find_texts, find_variant_groups, svg_preview = (
    svg_import.SvgImportError, svg_import.TextChange, svg_import.find_image_slots, svg_import.find_texts,
    svg_import.find_variant_groups, svg_import.svg_preview)

log = get_logger()

ICON_SIZE_MIN = 80
ICON_SIZE_MAX = 360
ALL_CATEGORIES = "*"
PREVIEW_PX = 1600                 # côté de l'aperçu de la fiche (px)
CHOICE_BUTTONS_MAX = 3            # au-delà, une liste déroulante
CHOICE_BUTTON_CHARS = 16          # nom d'option plus long : une liste déroulante
PANEL_WIDTH = 410                 # colonne des réglages de la fiche (px)
TAB_PREVIEW, TAB_PHOTO, TAB_SVG, TAB_ABOUT = "preview", "photo", "svg", "about"


def _muted(text):
    label = QLabel(text)
    label.setWordWrap(True)
    label.setStyleSheet("color: palette(placeholder-text);")
    return label


def _wrapped(text):
    label = QLabel(text)
    label.setWordWrap(True)
    return label


def _choice_widget(options):
    """Boutons côte à côte pour quelques choix courts, sinon une liste déroulante ; [(nom, donnée)]."""
    short = len(options) <= CHOICE_BUTTONS_MAX and all(len(name) <= CHOICE_BUTTON_CHARS for name, _ in options)
    widget = ChoiceButtons() if short else QComboBox()
    for name, data in options:
        widget.addItem(name, data)
    return widget


def _value(widget):
    return widget.currentData() if hasattr(widget, "currentData") else float(widget.value())


def _set_value(widget, value):
    if hasattr(widget, "findData"):
        widget.setCurrentIndex(max(0, widget.findData(value)))
    else:
        widget.setValue(int(round(value)) if isinstance(widget, QSpinBox) else value)


class LibraryDialog(QDialog):
    """Bibliothèque : grille des modèles des catégories `categories`, puis fiche du modèle choisi, dans la même page.

    - Recherche par mots (chaque mot dans le titre, la description, les mots-clés ou la catégorie), catégories avec
      le nombre de résultats, tri « récents d'abord » ou par nom, taille des vignettes (icon_size_changed(px)).
    - Double-clic, Entrée ou « Détails… » : la fiche remplace la grille ; « ‹ Tous les modèles » y revient.
    - « Importer » (pied de la fenêtre des générateurs, qui appelle accept()) : le modèle de la fiche avec ses
      réglages, ou celui de la grille avec ses réglages par défaut. Le choix est dans chosen() -> (modèle,
      {groupe de variantes: option}, {texte: TextChange}), chosen_params() et chosen_images().
    - settings() : catégorie, recherche, tri, dernier modèle et jeu des fentes, rendus par `saved`.
    `bed` : (largeur, hauteur) du plateau en mm, pour l'alerte de la fiche, ou None."""

    icon_size_changed = pyqtSignal(int)

    def __init__(self, parent, categories, icon_size=ICON_SIZE_DEFAULT, saved=None, bed=None):
        super().__init__(parent)
        self.setWindowTitle(tr("library.title"))
        self.resize(1100, 720)
        saved = saved if isinstance(saved, dict) else {}
        self._categories = categories
        self._items = {item.key: item for c in categories for item in c.items}
        self._bed = bed
        self._clearance = saved.get("clearance") if isinstance(saved.get("clearance"), (int, float)) else None
        self._last_model = saved.get("model") if saved.get("model") in self._items else None
        self._chosen = None
        self._chosen_params = {}
        self._chosen_images = {}
        self._entries = {}          # clé du modèle -> case de la grille
        self._pending = []          # modèles dont la vignette reste à calculer (clés)
        self.details = None
        self.page_state = PageState(self, reset_tip=tr("library.reset_tip_grid"))
        # Vignettes manquantes : une à une dans un fil, la grille les reçoit au fur et à mesure.
        self._loader = BackgroundPreview(self._next_thumbnail, self._thumbnail_ready, delay_ms=0, parent=self)

        self.stack = QStackedWidget()
        self.stack.addWidget(self._grid_page(icon_size))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.stack)
        self._restore(saved)
        self.refresh()

    # -- construction de la grille

    def _grid_page(self, icon_size):
        page = QWidget()
        col = QVBoxLayout(page)
        col.setContentsMargins(0, 0, 0, 0)
        row = QHBoxLayout()
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText(tr("library.search"))
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.setAccessibleName(tr("library.search"))
        row.addWidget(self.search_edit, 1)
        self.sort_combo = QComboBox()
        self.sort_combo.addItem(tr("library.sort_recent"), SORT_RECENT)
        self.sort_combo.addItem(tr("library.sort_name"), SORT_NAME)
        self.sort_combo.setAccessibleName(tr("library.sort"))
        row.addWidget(self.sort_combo)
        row.addSpacing(12)
        size_label = QLabel(tr("library.icon_size"))
        row.addWidget(size_label)
        self.size_slider = QSlider(Qt.Orientation.Horizontal)
        self.size_slider.setRange(ICON_SIZE_MIN, ICON_SIZE_MAX)
        self.size_slider.setSingleStep(10)
        self.size_slider.setPageStep(40)
        self.size_slider.setValue(max(ICON_SIZE_MIN, min(ICON_SIZE_MAX, icon_size)))
        self.size_slider.setFixedWidth(160)
        self.size_slider.setAccessibleName(tr("library.icon_size"))
        size_label.setBuddy(self.size_slider)
        self.size_slider.valueChanged.connect(self._apply_icon_size)
        self.size_slider.valueChanged.connect(self.icon_size_changed)
        row.addWidget(self.size_slider)
        col.addLayout(row)

        splitter = QSplitter()
        splitter.addWidget(self._category_list())
        self.grid_stack = QStackedWidget()
        self.grid_stack.addWidget(self._grid(icon_size))
        self.grid_stack.addWidget(self._empty_state())
        splitter.addWidget(self.grid_stack)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([200, 880])
        col.addWidget(splitter, 1)

        bottom = QHBoxLayout()
        self.count_label = _muted("")
        bottom.addWidget(self.count_label, 1)
        self.details_button = QPushButton(tr("library.details"))
        self.details_button.clicked.connect(lambda: self.show_details())
        bottom.addWidget(self.details_button)
        col.addLayout(bottom)
        # Branchés une fois tout construit : refresh() lit la grille et les compteurs.
        self.search_edit.textChanged.connect(self.refresh)
        self.sort_combo.currentIndexChanged.connect(self.refresh)
        self.category_list.currentRowChanged.connect(self.refresh)
        return page

    def _category_list(self):
        self.category_list = QListWidget()
        self.category_list.setAccessibleName(tr("library.categories"))
        for key in [ALL_CATEGORIES] + [c.key for c in self._categories]:
            entry = QListWidgetItem()
            entry.setData(Qt.ItemDataRole.UserRole, key)
            self.category_list.addItem(entry)
        self.category_list.setCurrentRow(0)
        return self.category_list

    def _grid(self, icon_size):
        self.grid = QListWidget()
        self.grid.setAccessibleName(tr("library.title"))
        self.grid.setViewMode(QListView.ViewMode.IconMode)
        self.grid.setResizeMode(QListView.ResizeMode.Adjust)        # colonnes refaites à chaque redimensionnement
        self.grid.setMovement(QListView.Movement.Static)
        self.grid.setWrapping(True)
        self.grid.setWordWrap(True)
        self.grid.setSpacing(6)
        # Double-clic ou Entrée. Pas aussi itemDoubleClicked : un double-clic émet les deux signaux.
        self.grid.itemActivated.connect(lambda _item: self.show_details())
        self.grid.currentItemChanged.connect(lambda *_a: self._update_state())
        self._apply_icon_size(icon_size)
        return self.grid

    def _empty_state(self):
        box = QFrame()
        box.setFrameShape(QFrame.Shape.StyledPanel)
        col = QVBoxLayout(box)
        col.addStretch(1)
        self.empty_title = QLabel()
        font = self.empty_title.font()
        font.setPointSizeF(font.pointSizeF() * 1.3)
        font.setBold(True)
        self.empty_title.setFont(font)
        self.empty_title.setWordWrap(True)
        self.empty_title.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        col.addWidget(self.empty_title)
        hint = _muted(tr("library.empty_hint"))
        hint.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        col.addWidget(hint)
        clear = QPushButton(tr("library.clear_search"))
        clear.clicked.connect(self.reset_settings)
        col.addWidget(clear, 0, Qt.AlignmentFlag.AlignHCenter)
        col.addStretch(2)
        return box

    def _cell_size(self, size):
        """Case d'un modèle : la vignette, deux lignes de titre et la ligne d'infos."""
        return QSize(size + 24, size + 64)

    def _apply_icon_size(self, size):
        self.grid.setIconSize(QSize(size, size))
        self.grid.setGridSize(self._cell_size(size))
        # Chaque case prend la taille de la vignette (sinon la largeur du titre peut écraser l'image).
        for row in range(self.grid.count()):
            self.grid.item(row).setSizeHint(self._cell_size(size))

    def _restore(self, saved):
        for widget in (self.search_edit, self.sort_combo, self.category_list):
            widget.blockSignals(True)
        for row in range(self.category_list.count()):
            if self.category_list.item(row).data(Qt.ItemDataRole.UserRole) == saved.get("category"):
                self.category_list.setCurrentRow(row)
        index = self.sort_combo.findData(saved.get("sort"))
        if index >= 0:
            self.sort_combo.setCurrentIndex(index)
        if isinstance(saved.get("search"), str):
            self.search_edit.setText(saved["search"])
        for widget in (self.search_edit, self.sort_combo, self.category_list):
            widget.blockSignals(False)

    # -- état

    def icon_size(self):
        return self.size_slider.value()

    def current_category(self):
        entry = self.category_list.currentItem()
        return entry.data(Qt.ItemDataRole.UserRole) if entry else ALL_CATEGORIES

    def visible_items(self):
        """Modèles affichés : catégorie choisie, recherche et tri."""
        category = self.current_category()
        items = filter_items(self._categories, None if category == ALL_CATEGORIES else category,
                             self.search_edit.text())
        return sort_items(items, self.sort_combo.currentData())

    def current_item(self):
        entry = self.grid.currentItem()
        return self._items.get(entry.data(Qt.ItemDataRole.UserRole)) if entry else None

    def chosen(self):
        """(modèle, variantes, textes remplacés) choisis par « Importer », ou None."""
        return self._chosen

    def chosen_params(self):
        """{réglage: valeur} de la fiche du modèle choisi ; {} quand il a été importé depuis la grille, ou s'il
        n'est pas paramétrique (réglages par défaut)."""
        return dict(self._chosen_params)

    def chosen_images(self):
        """{zone image: ImageChoice} des images choisies dans la fiche (vide : aucune)."""
        return dict(self._chosen_images)

    def settings(self):
        """Ce que la page retient d'une ouverture à l'autre (gardé par la fenêtre des générateurs)."""
        current = self.details.item if self.details is not None else self.current_item()
        settings = {"category": self.current_category(), "search": self.search_edit.text(),
                    "sort": self.sort_combo.currentData(), "model": current.key if current is not None else ""}
        clearance = self.details.params().get("clearance") if self.details is not None else None
        if clearance is None:
            clearance = self._clearance
        if clearance is not None:
            settings["clearance"] = clearance
        return settings

    @staticmethod
    def _icon_of(image):
        pixmap = QPixmap.fromImage(image)
        icon = QIcon(pixmap)
        icon.addPixmap(pixmap, QIcon.Mode.Selected)     # sinon Qt la teinte de la couleur de sélection
        return icon

    @staticmethod
    def _info_line(item):
        parts = []
        if item.parameters:
            parts.append(tr("library.info_adjustable"))
        if item.preview_path:
            parts.append(tr("library.info_photo"))
        return " · ".join(parts)

    def _refresh_categories(self):
        """Compteurs des catégories d'après la recherche ; une catégorie sans résultat est grisée."""
        counts = category_counts(self._categories, self.search_edit.text())
        titles = {c.key: c.title for c in self._categories}
        current = self.category_list.currentRow()
        for row in range(self.category_list.count()):
            entry = self.category_list.item(row)
            key = entry.data(Qt.ItemDataRole.UserRole)
            count = counts[None if key == ALL_CATEGORIES else key]
            entry.setText(f"{tr('library.all') if key == ALL_CATEGORIES else titles[key]} ({count})")
            enabled = count > 0 or row == current or key == ALL_CATEGORIES
            entry.setFlags(Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled if enabled
                           else Qt.ItemFlag.NoItemFlags)

    def refresh(self, *_args):
        """Remplit la grille d'après la catégorie, la recherche et le tri. Les modèles dont la vignette n'est pas
        encore connue s'affichent sans image, et la reçoivent ensuite d'un fil, l'une après l'autre."""
        current = self.current_item()
        selected = current.key if current is not None else self._last_model
        self._loader.cancel()
        self._refresh_categories()
        self.grid.clear()
        self._entries = {}
        self._pending = []
        items = self.visible_items()
        for item in items:
            image = stored_thumbnail(item)
            info = self._info_line(item)
            entry = QListWidgetItem(self._icon_of(image) if image is not None else QIcon(),
                                    item.title + (f"\n{info}" if info else ""))
            entry.setData(Qt.ItemDataRole.UserRole, item.key)
            entry.setToolTip(item.description or item.title)
            entry.setTextAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
            entry.setSizeHint(self._cell_size(self.icon_size()))
            self.grid.addItem(entry)
            self._entries[item.key] = entry
            if image is None:
                self._pending.append(item.key)
            if item.key == selected:
                self.grid.setCurrentItem(entry)
        if self.grid.currentItem() is None and self.grid.count():
            self.grid.setCurrentRow(0)
        self.grid_stack.setCurrentIndex(0 if items else 1)
        self.empty_title.setText(tr("library.empty_title").format(query=self.search_edit.text().strip()))
        self.count_label.setText(tr("library.count").format(count=len(items)))
        self._update_state()
        if self._pending:
            self._loader.run_now()

    def _next_thumbnail(self):
        """Prochaine vignette à calculer (dans le fil du BackgroundPreview), ou None."""
        while self._pending:
            key = self._pending.pop(0)
            item = self._items.get(key)
            if item is not None and key in self._entries:
                return lambda key=key, item=item: (key, thumbnail(item))
        return None

    def _thumbnail_ready(self, result, error):
        if error is not None:
            log.warning("Bibliothèque : vignette impossible : %s", error)
        else:
            key, image = result
            entry = self._entries.get(key)
            if entry is not None and not image.isNull():
                entry.setIcon(self._icon_of(image))
        if self._pending:
            self._loader.run_now()

    def thumbnails_pending(self):
        """Vrai tant que des vignettes restent à recevoir."""
        return bool(self._pending) or self._loader.busy()

    def finish_thumbnails(self):
        """Calcule tout de suite, dans ce fil, les vignettes qui manquent (tests, ou besoin immédiat). Celle que
        le fil calcule peut-être déjà est attendue, pas refaite (thumbnails.thumbnail)."""
        self._loader.cancel()
        self._pending = []
        for key, entry in self._entries.items():
            if entry.icon().isNull():
                entry.setIcon(self._icon_of(thumbnail(self._items[key])))

    def _update_state(self):
        if self.details is not None:
            return
        item = self.current_item()
        self.details_button.setEnabled(item is not None)
        status = f"{item.title} · {tr('library.enter_to_open')}" if item is not None else ""
        self.page_state.reset_tip = tr("library.reset_tip_grid")
        self.page_state.update(ready=item is not None, status=status, level="")

    # -- fiche

    def show_details(self, item=None):
        """Fiche de `item` (par défaut le modèle sélectionné) à la place de la grille."""
        item = item or self.current_item()
        if item is None or self._chosen is not None:
            return
        self.close_details()
        self.details = LibraryDetails(self, item, self._bed, self._clearance)
        self.details.back_requested.connect(self.show_grid)
        self.details.state_changed.connect(self._details_state)
        self.stack.addWidget(self.details)
        self.stack.setCurrentWidget(self.details)
        self.page_state.reset_tip = tr("library.reset_tip_details")
        self._details_state()

    def close_details(self):
        if self.details is not None:
            clearance = self.details.params().get("clearance")
            if clearance is not None:
                self._clearance = clearance          # jeu des fentes commun à tous les modèles assemblés
            self.details.cancel()
            self.stack.removeWidget(self.details)
            self.details.deleteLater()
            self.details = None

    def show_grid(self):
        """« ‹ Tous les modèles » : retour à la grille, le modèle de la fiche sélectionné."""
        item = self.details.item if self.details is not None else None
        self.close_details()
        self.stack.setCurrentIndex(0)
        if item is not None and item.key in self._entries:
            self.grid.setCurrentItem(self._entries[item.key])
        self.grid.setFocus()
        self._update_state()

    def _details_state(self):
        if self.details is not None:
            ready, status, level = self.details.state()
            self.page_state.update(ready=ready, status=status, level=level)

    # -- actions

    def reset_settings(self):
        """« Réinitialiser » : dans la fiche, les réglages par défaut du modèle ; dans la grille, toutes les
        catégories et la recherche effacée."""
        if self.details is not None:
            self.details.reset()
            return
        self.search_edit.clear()
        self.category_list.setCurrentRow(0)

    def accept(self):
        """« Importer » : le modèle de la fiche avec ses réglages, sinon celui de la grille par défaut."""
        if self._chosen is not None:
            super().accept()
        elif self.details is not None:
            d = self.details
            self._import(d.item, d.variants(), d.texts(), d.params(), d.images())
        else:
            self._import(self.current_item(), None, None)

    def _import(self, item, variants, texts, params=None, images=None):
        if item is None:
            return
        if variants is None:
            try:
                variants = {g.key: g.default for g in find_variant_groups(item.svg_path)}
            except SvgImportError:
                variants = {}
        self._chosen = (item, variants, texts or {})
        self._chosen_params = dict(params or {})
        self._chosen_images = images or {}
        self.accept()


class _ImagePreview(ZoomablePreview):
    """Image cadrée (aperçu, photo ou fichier SVG), zoomée et déplacée comme les aperçus des générateurs."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.image = None
        self.setMinimumSize(280, 240)

    def set_image(self, image):
        self.image = image if image is not None and not image.isNull() else None
        self.update()

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), theme_color("canvas", "#1a1d24"))
        if self.image is None:
            return
        pad = 12
        w, h = self.image.width(), self.image.height()
        scale = min((self.width() - 2 * pad) / w, (self.height() - 2 * pad) / h) * self.zoom
        center = QPointF(self.width() / 2, self.height() / 2) + self.pan
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        painter.drawImage(QRectF(center.x() - w * scale / 2, center.y() - h * scale / 2, w * scale, h * scale),
                          self.image)


class LibraryDetails(QWidget):
    """Fiche d'un modèle, dans la page : réglages à gauche (sections repliables : options du modèle, matière,
    dimensions, décor, prénoms, textes, images, « À propos du modèle »), aperçu à droite (Aperçu, Photo, Fichier
    SVG) avec sa taille et l'alerte « plus grand que le plateau ». L'aperçu est calculé dans un fil
    (BackgroundPreview) ; le fichier SVG seulement s'il est affiché. variants(), texts(), params(), images() :
    les choix en cours ; `clearance` : jeu des fentes retenu d'un modèle à l'autre."""

    back_requested = pyqtSignal()
    state_changed = pyqtSignal()

    def __init__(self, parent, item, bed=None, clearance=None):
        super().__init__(parent)
        self.item = item
        self._bed = bed
        try:
            self._groups = find_variant_groups(item.svg_path)
        except SvgImportError:
            self._groups = []
        self._combos = {}
        self._param_spins = {}     # clé du réglage -> champ (modèle paramétrique)
        self._text_edits = {}      # clé -> (champ, police, taille, TextField d'origine, police et taille de départ)
        self._typed = {}           # saisies (TextChange), gardées quand l'option change
        self._image_files = {}     # zone image -> fichier choisi, gardé quand l'option change
        self._image_views = {}     # zone image -> cadrage (zoom, cx, cy), gardé de même
        self._image_rows = {}      # zone image -> (étiquette du fichier, bouton « Retirer », cadrage)
        self._ready, self._status, self._level = False, tr("library.computing"), "busy"
        self._svg_image = None     # fichier SVG rendu (onglet), refait seulement s'il est affiché
        self._photo = None
        self._preview_image = None
        self.size = None           # (largeur, hauteur) en mm de ce qui sera importé, une fois l'aperçu calculé

        splitter = QSplitter()
        splitter.addWidget(self._side_panel())
        splitter.addWidget(self._preview_area())
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([PANEL_WIDTH, 600])
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(splitter)
        QShortcut(QKeySequence(QKeySequence.StandardKey.Back), self, activated=self.back_requested)

        if clearance is not None and "clearance" in self._param_spins:
            _set_value(self._param_spins["clearance"], clearance)
        self._worker = BackgroundPreview(self._prepare, self._deliver, delay_ms=150, parent=self)
        self.pane.follow(self._worker)
        self._worker.run_now()

    # -- construction

    def _side_panel(self):
        panel = QWidget()
        col = QVBoxLayout(panel)
        col.setContentsMargins(0, 0, 8, 0)
        back = QPushButton("‹  " + tr("library.back"))
        back.setFlat(True)
        back.setToolTip(tr("library.back_tip"))
        back.clicked.connect(self.back_requested)
        col.addWidget(back, 0, Qt.AlignmentFlag.AlignLeft)
        title = QLabel(self.item.title)
        font = QFont(title.font())
        font.setPointSizeF(font.pointSizeF() * 1.35)
        font.setBold(True)
        title.setFont(font)
        title.setWordWrap(True)
        col.addWidget(title)
        if self.item.description:
            col.addWidget(_muted(self.item.description))
        if self._groups:
            section = self._section(tr("library.section.model"))
            for group in self._groups:
                combo = _choice_widget([(self.item.label(name), key) for key, name in group.options])
                combo.setCurrentIndex(max(0, combo.findData(group.default)))
                combo.currentIndexChanged.connect(self._variant_changed)
                self._combos[group.key] = combo
                section.form.addRow(self.item.label(group.label), combo)
            col.addWidget(section)
        for key in SECTIONS:
            parameters = [p for p in self.item.parameters if p.section == key]
            if parameters:
                col.addWidget(self._parameters_section(key, parameters))
        self.texts_box = self._section(tr("library.texts"))
        self._texts_form = self.texts_box.form
        col.addWidget(self.texts_box)
        self.images_box = self._section(tr("library.images"))
        self._images_form = self.images_box.form
        col.addWidget(self.images_box)
        col.addStretch(1)
        self._fill_texts()
        self._fill_images()
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setWidget(panel)
        self._scroll.setMinimumWidth(320)
        return self._scroll

    @staticmethod
    def _section(title, expanded=True):
        section = Section(title, expanded)
        # Libellé long : le champ passe dessous au lieu de sortir de la colonne.
        section.form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        return section

    def _parameters_section(self, key, parameters):
        section = self._section(tr(f"library.section.{key}"))
        for parameter in parameters:
            if parameter.choices:
                names = parameter.choice_labels or tuple(f"{v:g} {parameter.unit}".strip() for v in parameter.choices)
                field = _choice_widget(list(zip(names, parameter.choices)))
                field.setCurrentIndex(max(0, field.findData(parameter.default)))
                field.currentIndexChanged.connect(self._params_changed)
                row = field
            else:
                suffix = f" {parameter.unit}" if parameter.unit else ""
                if parameter.integer:
                    field = int_spin(int(parameter.minimum), int(parameter.maximum), parameter.default, suffix)
                    field.setSingleStep(int(parameter.step))
                    row = with_slider(field, scale=1)
                else:
                    decimals = 2 if parameter.step < 0.1 else 1
                    field = double_spin(parameter.minimum, parameter.maximum, parameter.default, decimals,
                                        parameter.step, suffix)
                    row = with_slider(field, scale=max(1, round(1 / parameter.step)))
                field.valueChanged.connect(self._params_changed)
            field.setAccessibleName(parameter.label)
            self._param_spins[parameter.key] = field
            section.form.addRow(parameter.label, row)
        if key == "material" and any(p.key == "thickness" for p in parameters):
            section.form.addRow("", _muted(tr("library.material_hint")))
        return section

    def _about_page(self):
        """Onglet « À propos » de l'aperçu : auteurs, licence, source, crédits et notice."""
        page = QWidget()
        form = QFormLayout(page)
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        if self.item.authors:
            form.addRow(tr("library.authors"), _wrapped(", ".join(self.item.authors)))
        if self.item.license:
            name, url = license_name(self.item.license)
            phrase = tr(f"library.license_text.{self.item.license}") if url else ""
            label = _wrapped((f'<a href="{url}">{name}</a>' if url else name) + (f"<br>{phrase}" if phrase else ""))
            label.setOpenExternalLinks(True)
            form.addRow(tr("library.license"), label)
        if self.item.source:
            form.addRow(tr("library.source"), _wrapped(self.item.source))
        for credit in self.item.credits:
            name, _url = license_name(credit["license"])
            form.addRow(credit["what"] or tr("library.credits"), _wrapped(f"{credit['author']} ({name})"))
        if self.item.readme:
            notice = _wrapped(self.item.readme)
            notice.setTextFormat(Qt.TextFormat.PlainText)
            notice.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            form.addRow(notice)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(page)
        self.about_box = scroll
        return scroll

    def _preview_area(self):
        self.preview = _ImagePreview()
        self.pane = PreviewPane(self.preview, (), tr("library.zoom_fit"), shortcuts=self)
        self.tabs = QTabBar()
        self.tabs.setDrawBase(False)
        self._tab_kinds = [TAB_PREVIEW]
        self.tabs.addTab(tr("library.preview_tab"))
        photo = photo_image(self.item)
        if not photo.isNull():
            self._photo = photo
            self._tab_kinds.append(TAB_PHOTO)
            self.tabs.addTab(tr("library.photo_tab"))
        self._tab_kinds.append(TAB_SVG)
        self.tabs.addTab(tr("library.drawing_tab"))
        self._tab_kinds.append(TAB_ABOUT)
        self.tabs.addTab(tr("library.about_tab"))
        self.tabs.currentChanged.connect(self._show_tab)
        self.pane.add_tool(self.tabs)
        # L'onglet « À propos » remplace l'image par un texte, à la même place.
        self._stack = QStackedWidget()
        self.pane.layout().replaceWidget(self.preview, self._stack)
        self._stack.addWidget(self.preview)
        self._stack.addWidget(self._about_page())
        self.pane.legend.hide()
        area = QWidget()
        col = QVBoxLayout(area)
        col.setContentsMargins(0, 0, 0, 0)
        col.addWidget(self.pane, 1)
        self.bed_warning = QLabel()
        self.bed_warning.setWordWrap(True)
        self.bed_warning.setStyleSheet("border: 1px solid #d9534f; border-radius: 4px; padding: 4px 8px;")
        self.bed_warning.hide()
        col.addWidget(self.bed_warning)
        return area

    def _show_tab(self, index):
        kind = self._tab_kinds[index] if 0 <= index < len(self._tab_kinds) else TAB_PREVIEW
        self._stack.setCurrentIndex(1 if kind == TAB_ABOUT else 0)
        if kind == TAB_ABOUT:
            return
        if kind == TAB_PHOTO:
            self.preview.set_image(self._photo)
        elif kind == TAB_SVG:
            if self._svg_image is None:
                self._svg_image = self._render_svg()
            self.preview.set_image(self._svg_image)
        else:
            self.preview.set_image(self._preview_image)

    def show_tab(self, kind):
        """Affiche l'onglet `kind` (TAB_PREVIEW, TAB_PHOTO, TAB_SVG, TAB_ABOUT), s'il existe."""
        if kind in self._tab_kinds:
            self.tabs.setCurrentIndex(self._tab_kinds.index(kind))

    def displayed_image(self):
        return self.preview.image

    def _render_svg(self):
        """Le fichier SVG lui-même, avec les options et les textes choisis (onglet « Fichier SVG »)."""
        svg_path = self._svg_path()
        try:
            data = svg_preview(svg_path, self.variants(), self.texts())
        except SvgImportError:
            data = None
        except Exception:  # fichier d'un utilisateur : l'onglet montre alors le SVG brut
            log.warning("Bibliothèque : fichier SVG illisible pour %s", self.item.svg_path, exc_info=True)
            data = None
        return render_svg(data if data is not None else svg_path, PREVIEW_PX)

    # -- choix en cours

    def params(self):
        """{réglage: valeur} d'un modèle paramétrique ({} pour un modèle ordinaire)."""
        return {key: _value(field) for key, field in self._param_spins.items()}

    def variants(self):
        """{groupe de variantes: option choisie}."""
        return {key: combo.currentData() for key, combo in self._combos.items()}

    def texts(self):
        """{texte: TextChange}, pour les textes modifiés seulement (contenu, police ou taille)."""
        changes = {}
        for key, (edit, font, size, field, start_family, start_size) in self._text_edits.items():
            # Comparé à l'état initial des champs : une police absente est affichée par une police de remplacement,
            # et la taille est arrondie au dixième ; tant que l'utilisateur n'y touche pas, rien n'a changé.
            change = TextChange(
                text=edit.text() if edit.text() != field.text else None,
                family=font.currentText() if font.currentText() != start_family else None,
                size_mm=size.value() if abs(size.value() - start_size) > 1e-6 else None,
            )
            if change != TextChange():
                changes[key] = change
        return changes

    def images(self):
        """{zone image: ImageChoice} des images choisies, pour les zones du modèle avec les options choisies."""
        try:
            keys = {slot.key for slot in find_image_slots(self._svg_path(), self.variants())}
        except SvgImportError:
            keys = set()
        return {key: library_image.ImageChoice(path, *self._image_views.get(key, (1.0, 0.5, 0.5)))
                for key, path in self._image_files.items() if key in keys}

    def _svg_path(self):
        """Le SVG de la fiche : celui du modèle, ou calculé d'après les réglages (une fois par jeu de valeurs)."""
        return parametric.svg_path(self.item, self.params())

    def state(self):
        """(Importer possible, état, niveau) pour le pied commun."""
        return self._ready, self._status, self._level

    def _set_state(self, ready, status, level):
        self._ready, self._status, self._level = ready, status, level
        self.state_changed.emit()

    def reset(self):
        """Réglages, options, textes et images par défaut du modèle."""
        for parameter in self.item.parameters:
            _set_value(self._param_spins[parameter.key], parameter.default)
        for group in self._groups:
            self._combos[group.key].setCurrentIndex(max(0, self._combos[group.key].findData(group.default)))
        self._typed = {}
        self._image_files, self._image_views = {}, {}
        self._fill_texts()
        self._fill_images()
        self._schedule()

    def cancel(self):
        self._worker.cancel()

    # -- textes et images

    def _fill_texts(self):
        """Un bloc par texte du modèle : contenu, police, taille (mm)."""
        while self._texts_form.rowCount():
            self._texts_form.removeRow(0)
        self._text_edits = {}
        try:
            fields = find_texts(self._svg_path(), self.variants())
        except SvgImportError:
            fields = []
        for field in fields:
            typed = self._typed.get(field.key) or TextChange()
            edit = QLineEdit(typed.text if typed.text is not None else field.text)
            edit.setAccessibleName(self.item.label(field.label))
            font = FontComboBox()
            font.setToolTip(tr("library.text_font"))
            size = double_spin(0.5, 200.0, field.size_mm, 1, 0.5, " mm")
            size.setToolTip(tr("library.text_size"))
            # État initial (celui du fichier, tel que les champs peuvent l'afficher), puis les saisies gardées.
            font.setCurrentFont(QFont(field.family))
            start_family, start_size = font.currentText(), size.value()
            font.setCurrentFont(QFont(typed.family or field.family))
            size.setValue(typed.size_mm or field.size_mm)
            self._text_edits[field.key] = (edit, font, size, field, start_family, start_size)
            edit.textChanged.connect(lambda _t, key=field.key: self._remember(key))
            font.currentFontChanged.connect(lambda _f, key=field.key: self._remember(key))
            size.valueChanged.connect(lambda _v, key=field.key: self._remember(key))
            block = QWidget()
            col = QVBoxLayout(block)
            col.setContentsMargins(0, 0, 0, 0)
            col.setSpacing(2)
            col.addWidget(edit)
            options = QHBoxLayout()
            options.addWidget(font, 1)
            options.addWidget(size)
            col.addLayout(options)
            self._texts_form.addRow(self.item.label(field.label), block)
        self.texts_box.setVisible(bool(fields))

    def _fill_images(self):
        """Une ligne par zone image du modèle : fichier choisi, « Choisir une image… » et « Retirer »."""
        while self._images_form.rowCount():
            self._images_form.removeRow(0)
        self._image_rows = {}
        try:
            slots = find_image_slots(self._svg_path(), self.variants())
        except SvgImportError:
            slots = []
        for slot in slots:
            name = QLabel()
            name.setWordWrap(True)
            choose = QPushButton(tr("library.image_choose"))
            remove = QPushButton(tr("library.image_remove"))
            choose.clicked.connect(lambda _checked=False, key=slot.key: self._choose_image(key))
            remove.clicked.connect(lambda _checked=False, key=slot.key: self._remove_image(key))
            buttons = QHBoxLayout()
            buttons.addWidget(choose)
            buttons.addWidget(remove)
            framing = ImageFraming()
            box = slot.path.boundingRect()
            framing.set_slot(QTransform(1 / box.width(), 0, 0, 1 / box.height(), -box.left() / box.width(),
                                        -box.top() / box.height()).map(slot.path), box.width() / box.height())
            framing.changed.connect(
                lambda key=slot.key, framing=framing: self._image_views.__setitem__(key, framing.view()))
            framing.committed.connect(self._schedule)
            block = QWidget()
            col = QVBoxLayout(block)
            col.setContentsMargins(0, 0, 0, 0)
            col.addWidget(name)
            col.addLayout(buttons)
            col.addWidget(framing)
            self._images_form.addRow(self.item.label(slot.key), block)
            self._image_rows[slot.key] = (name, remove, framing)
            self._show_image(slot.key)
        self.images_box.setVisible(bool(slots))

    def _show_image(self, key):
        name, remove, framing = self._image_rows[key]
        path = self._image_files.get(key)
        name.setText(os.path.basename(path) if path else tr("library.image_none"))
        remove.setEnabled(bool(path))
        if path:
            framing.set_image(path, self._image_views.get(key))
        else:
            framing.clear()

    def _choose_image(self, key):
        path, _filter = QFileDialog.getOpenFileName(self, tr("library.image_choose"), "", tr("library.image_filter"))
        if not path:
            return
        try:
            from PIL import Image          # à la demande : seulement quand on choisit une image
            with Image.open(path) as picture:
                picture.verify()
        except Exception as error:  # tout fichier illisible : message, rien de changé
            QMessageBox.warning(self, tr("library.image_error_title"), tr("library.image_error").format(error=error))
            return
        self._image_files[key] = path
        self._image_views.pop(key, None)                      # nouvelle image : elle remplit la zone
        self._show_image(key)
        self.refresh_drawing()
        self._scroll.ensureWidgetVisible(self._image_rows[key][2])

    def _remove_image(self, key):
        self._image_files.pop(key, None)
        self._image_views.pop(key, None)
        self._show_image(key)
        self.refresh_drawing()

    # -- recalcul

    def _remember(self, key):
        """Saisie sur un texte : gardée si l'option change, aperçu recalculé."""
        change = self.texts().get(key)
        if change is None:
            self._typed.pop(key, None)
        else:
            self._typed[key] = change
        self._schedule()

    def _params_changed(self, *_args):
        # Textes et zones image peuvent dépendre des réglages (nombre de prénoms) : relus, saisies gardées.
        self._fill_texts()
        self._fill_images()
        self._schedule()

    def _variant_changed(self, *_args):
        self._fill_texts()
        self._fill_images()
        self._schedule()

    def _schedule(self):
        self._svg_image = None
        self._set_state(False, tr("library.computing"), "busy")
        self._worker.schedule()

    def refresh_drawing(self, *_args):
        """Aperçu recalculé sans attendre le délai (dans le fil)."""
        self._svg_image = None
        self._set_state(False, tr("library.computing"), "busy")
        self._worker.run_now()

    def _prepare(self):
        """Lit les choix dans le fil de l'interface ; le calcul (import, dessin, taille) part dans le fil."""
        svg_path, variants, texts, images = self._svg_path(), self.variants(), self.texts(), self.images()
        return lambda: details_preview(svg_path, PREVIEW_PX, variants, texts, images)

    def finish_preview(self):
        """Calcule l'aperçu tout de suite dans ce fil (tests, scripts de mesure)."""
        self._worker.cancel()
        job = self._prepare()
        try:
            result, error = job(), None
        except Exception as e:  # même traitement qu'un calcul fait dans le fil
            result, error = None, e
        self._deliver(result, error)

    def _deliver(self, result, error):
        if error is not None:
            log.warning("Bibliothèque : aperçu impossible pour %s : %s", self.item.svg_path, error)
            self.pane.size_label.setText("")
            self._set_state(False, tr("library.preview_error").format(error=error), "error")
            return
        image, size, pieces = result
        self._preview_image = image
        self.size = size
        self._show_tab(self.tabs.currentIndex())
        parts = [tr("library.size_value").format(w=size[0], h=size[1])] if size else []
        if pieces > 1:
            parts.append(tr("library.pieces").format(count=pieces))
        self.pane.size_label.setText(" · ".join(parts))
        self._show_bed_warning(size)
        self._set_state(True, tr("library.preview_ready"), "")

    def _show_bed_warning(self, size):
        """Avertissement (l'import reste permis) si le modèle dépasse le plateau."""
        if not size or not self._bed or not all(self._bed):
            self.bed_warning.hide()
            return
        (w, h), (bw, bh) = size, self._bed
        if w <= bw + 1e-6 and h <= bh + 1e-6:
            self.bed_warning.hide()
            return
        key = "library.bed_rotate" if w <= bh and h <= bw else "library.bed_too_large"
        self.bed_warning.setText(tr(key).format(bed_w=bw, bed_h=bh, w=w, h=h))
        self.bed_warning.show()
