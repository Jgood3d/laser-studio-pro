"""Fenêtre « Bibliothèque » : les modèles prêts à graver ou découper, filtrés
par catégorie et par recherche, en grille dont on règle la taille."""
import os

from PyQt6.QtCore import QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont, QIcon, QKeySequence, QPixmap, QShortcut, QTransform
from PyQt6.QtWidgets import (
    QApplication, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFileDialog, QFormLayout,
    QFrame, QGroupBox, QHBoxLayout, QLabel, QLineEdit,
    QListView, QListWidget, QListWidgetItem, QMessageBox, QPushButton, QScrollArea, QSlider, QSplitter,
    QTabWidget, QTextBrowser, QVBoxLayout, QWidget,
)

from laser_studio.plugin_api import get_logger, library_image, svg_import, tr
from laser_studio.plugin_ui import FontComboBox, PageState, ZoomableGraphicsView

from . import parametric
from .image_view import ImageFraming
from .thumbnails import item_image, photo_image, render_svg, stored_thumbnail, thumbnail

SvgImportError, TextChange, document_size_mm, find_image_slots, find_texts, find_variant_groups, svg_preview = (
    svg_import.SvgImportError, svg_import.TextChange, svg_import.document_size_mm, svg_import.find_image_slots,
    svg_import.find_texts, svg_import.find_variant_groups, svg_import.svg_preview)

log = get_logger()

ICON_SIZE_MIN = 80
ICON_SIZE_MAX = 360
ICON_SIZE_DEFAULT = 160
ALL_CATEGORIES = "*"


class LibraryDialog(QDialog):
    """Grille des modèles (LibraryItem) des catégories `categories`.

    - Catégories à gauche (« Toutes » en tête), recherche en haut.
    - Curseur « Taille des aperçus » : les vignettes grandissent et le nombre
      de colonnes suit la largeur de la fenêtre (icon_size_changed(px)).
    - Double-clic ou « Détails » : fiche du modèle (LibraryItemDialog).
    - « Importer » (pied de la fenêtre des générateurs, qui appelle accept(), ou
      dans la fiche) : la fenêtre se ferme acceptée, le
      choix est dans chosen() -> (modèle, {groupe de variantes: option},
      {texte: nouveau contenu}), et chosen_params() -> {dimension: valeur} (modèle paramétrique ; {} sinon).

        dialog = LibraryDialog(self, load_catalog(library_roots()), icon_size=200)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            item, variants, texts = dialog.chosen()
    """

    icon_size_changed = pyqtSignal(int)

    def __init__(self, parent, categories, icon_size=ICON_SIZE_DEFAULT):
        super().__init__(parent)
        self.setWindowTitle(tr("library.title"))
        self.resize(1100, 720)
        self._categories = categories
        self._items = {item.key: item for c in categories for item in c.items}
        self._chosen = None
        self._chosen_params = {}
        self._chosen_images = {}
        self._details_open = False
        self._entries = {}          # clé du modèle -> case de la grille
        self._pending = []          # modèles dont la vignette reste à calculer (clés)
        # Les vignettes manquantes se calculent une par une entre deux passages de la boucle d'événements : la
        # fenêtre s'ouvre tout de suite et se remplit au fur et à mesure.
        self._thumbnail_timer = QTimer(self)
        self._thumbnail_timer.setSingleShot(True)
        self._thumbnail_timer.setInterval(0)
        self._thumbnail_timer.timeout.connect(self._render_next_thumbnail)

        layout = QVBoxLayout(self)
        layout.addLayout(self._header(icon_size))
        splitter = QSplitter()
        splitter.addWidget(self._category_list())
        splitter.addWidget(self._grid(icon_size))
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([220, 880])
        layout.addWidget(splitter, 1)
        self.count_label = QLabel()
        # « Importer » et « Annuler » sont ceux du pied de la fenêtre des générateurs (page_state) ; « Détails » reste
        self.page_state = PageState(self)
        buttons = QDialogButtonBox()
        self.details_button = buttons.addButton(tr("library.details"), QDialogButtonBox.ButtonRole.ActionRole)
        self.details_button.clicked.connect(self.show_details)
        bottom = QHBoxLayout()
        bottom.addWidget(self.count_label, 1)
        bottom.addWidget(buttons)
        layout.addLayout(bottom)
        self.refresh()

    # -- construction

    def _header(self, icon_size):
        row = QHBoxLayout()
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText(tr("library.search"))
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.textChanged.connect(self.refresh)
        row.addWidget(self.search_edit, 1)
        row.addSpacing(16)
        row.addWidget(QLabel(tr("library.icon_size")))
        self.size_slider = QSlider(Qt.Orientation.Horizontal)
        self.size_slider.setRange(ICON_SIZE_MIN, ICON_SIZE_MAX)
        self.size_slider.setSingleStep(10)
        self.size_slider.setPageStep(40)
        self.size_slider.setValue(max(ICON_SIZE_MIN, min(ICON_SIZE_MAX, icon_size)))
        self.size_slider.setFixedWidth(200)
        self.size_slider.valueChanged.connect(self._apply_icon_size)
        self.size_slider.valueChanged.connect(self.icon_size_changed)
        row.addWidget(self.size_slider)
        return row

    def _category_list(self):
        self.category_list = QListWidget()
        total = sum(len(c.items) for c in self._categories)
        entry = QListWidgetItem(f"{tr('library.all')} ({total})")
        entry.setData(Qt.ItemDataRole.UserRole, ALL_CATEGORIES)
        self.category_list.addItem(entry)
        for category in self._categories:
            entry = QListWidgetItem(f"{category.title} ({len(category.items)})")
            entry.setData(Qt.ItemDataRole.UserRole, category.key)
            self.category_list.addItem(entry)
        self.category_list.setCurrentRow(0)
        self.category_list.currentRowChanged.connect(self.refresh)
        return self.category_list

    def _grid(self, icon_size):
        self.grid = QListWidget()
        self.grid.setViewMode(QListView.ViewMode.IconMode)
        # Colonnes recalculées à chaque redimensionnement de la fenêtre.
        self.grid.setResizeMode(QListView.ResizeMode.Adjust)
        self.grid.setMovement(QListView.Movement.Static)
        self.grid.setWrapping(True)
        self.grid.setWordWrap(True)
        self.grid.setSpacing(6)
        # Double-clic ou Entrée. Pas aussi itemDoubleClicked : un double-clic émet les deux
        # signaux, et la fiche s'ouvrait deux fois de suite (la seconde, vierge, après l'import).
        self.grid.itemActivated.connect(lambda _item: self.show_details())
        self.grid.currentItemChanged.connect(lambda *_a: self._update_buttons())
        self._apply_icon_size(icon_size)
        return self.grid

    def _cell_size(self, size):
        """Case d'un modèle : la vignette et deux lignes de titre."""
        return QSize(size + 24, size + 48)

    def _apply_icon_size(self, size):
        self.grid.setIconSize(QSize(size, size))
        self.grid.setGridSize(self._cell_size(size))
        # Chaque case prend la taille de la vignette (sinon la largeur du titre
        # peut l'emporter et écraser l'image).
        for row in range(self.grid.count()):
            self.grid.item(row).setSizeHint(self._cell_size(size))

    # -- état

    def icon_size(self):
        return self.size_slider.value()

    def current_category(self):
        entry = self.category_list.currentItem()
        return entry.data(Qt.ItemDataRole.UserRole) if entry else ALL_CATEGORIES

    def visible_items(self):
        """Modèles affichés : catégorie choisie et recherche."""
        category = self.current_category()
        text = self.search_edit.text().strip()
        return [item for c in self._categories for item in c.items
                if category in (ALL_CATEGORIES, c.key) and (not text or item.matches(text))]

    def current_item(self):
        entry = self.grid.currentItem()
        return self._items.get(entry.data(Qt.ItemDataRole.UserRole)) if entry else None

    def chosen(self):
        """(modèle, variantes, textes remplacés) choisis par « Importer », ou None."""
        return self._chosen

    def chosen_params(self):
        """{dimension: valeur en mm} saisies dans la fiche du modèle choisi ; {} quand il a été importé sans
        passer par la fiche, ou s'il n'est pas paramétrique (dimensions par défaut)."""
        return dict(self._chosen_params)

    def chosen_images(self):
        """{zone image: ImageChoice} des images choisies dans la fiche (vide : aucune)."""
        return dict(self._chosen_images)

    @staticmethod
    def _stored_image(item):
        """Vignette déjà connue (mémoire, puis disque), ou None : rien à calculer."""
        return stored_thumbnail(item)

    @staticmethod
    def _computed_image(item):
        """Vignette de `item`, calculée si besoin (puis gardée en mémoire et sur disque)."""
        return thumbnail(item)

    @staticmethod
    def _icon_of(image):
        pixmap = QPixmap.fromImage(image)
        icon = QIcon(pixmap)
        # Même image une fois sélectionnée (sinon Qt la teinte de la couleur de sélection).
        icon.addPixmap(pixmap, QIcon.Mode.Selected)
        return icon

    def _icon(self, item):
        return self._icon_of(self._computed_image(item))

    def refresh(self, *_args):
        """Remplit la grille d'après la catégorie et la recherche. Les modèles dont la vignette n'est pas encore
        connue s'affichent sans image, et la reçoivent ensuite, l'un après l'autre."""
        current = self.current_item()
        self._thumbnail_timer.stop()
        self.grid.clear()
        self._entries = {}
        self._pending = []
        items = self.visible_items()
        for item in items:
            image = self._stored_image(item)
            entry = QListWidgetItem(self._icon_of(image) if image is not None else QIcon(), item.title)
            entry.setData(Qt.ItemDataRole.UserRole, item.key)
            entry.setToolTip(item.description or item.title)
            entry.setTextAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
            entry.setSizeHint(self._cell_size(self.icon_size()))
            self.grid.addItem(entry)
            self._entries[item.key] = entry
            if image is None:
                self._pending.append(item.key)
            if current is not None and item.key == current.key:
                self.grid.setCurrentItem(entry)
        if self.grid.currentItem() is None and self.grid.count():
            self.grid.setCurrentRow(0)
        self.count_label.setText(tr("library.count").format(count=len(items)))
        self._update_buttons()
        if self._pending:
            self._thumbnail_timer.start()

    def _render_next_thumbnail(self):
        """Calcule la vignette du prochain modèle de la liste, puis rend la main (la fenêtre reste réactive)."""
        while self._pending:
            key = self._pending.pop(0)
            entry, item = self._entries.get(key), self._items.get(key)
            if entry is None or item is None:
                continue
            entry.setIcon(self._icon(item))
            break
        if self._pending:
            self._thumbnail_timer.start()

    def finish_thumbnails(self):
        """Calcule tout de suite les vignettes qui manquent (tests, ou besoin immédiat)."""
        self._thumbnail_timer.stop()
        while self._pending:
            self._render_next_thumbnail()
            self._thumbnail_timer.stop()

    def _update_buttons(self):
        selected = self.current_item() is not None
        self.details_button.setEnabled(selected)
        self.page_state.update(ready=selected)

    # -- actions

    def accept(self):
        """« Importer » : le modèle sélectionné avec ses variantes par défaut (ou celui choisi dans sa fiche)."""
        if self._chosen is None:
            self._import(self.current_item(), None, None, None)     # revient ici, le choix fait
        else:
            super().accept()

    def show_details(self):
        item = self.current_item()
        # Une seule fiche à la fois, et plus aucune une fois le modèle choisi.
        if item is None or self._details_open or self._chosen is not None:
            return
        details = LibraryItemDialog(self, item, self._icon(item))
        self._details_open = True
        try:
            accepted = details.exec() == QDialog.DialogCode.Accepted
        finally:
            self._details_open = False
        if accepted:
            self._import(item, details.variants(), details.texts(), details.params(), details.images())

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


class LibraryItemDialog(QDialog):
    """Fiche d'un modèle : aperçu de la pièce en grand (zoom à la molette),
    dessin du SVG et photo éventuelle, avec la variante choisie, informations, texte d'accompagnement (readme),
    choix des variantes, textes à remplacer (nom de la régate...), dimensions d'un modèle paramétrique.
    « Importer » ferme la fiche acceptée : variants(), texts(), params()."""

    def __init__(self, parent, item, icon=None):
        super().__init__(parent)
        self.item = item
        self.setWindowTitle(item.title)
        screen = (parent.screen() if parent is not None else None) or QApplication.primaryScreen()
        room = screen.availableGeometry() if screen is not None else None
        self.resize(min(1000, room.width() - 40) if room else 1000, min(720, room.height() - 80) if room else 720)
        try:
            self._groups = find_variant_groups(item.svg_path)
        except SvgImportError:
            self._groups = []
        self._combos = {}
        self._param_spins = {}     # clé de la dimension -> champ (modèle paramétrique)
        self.size_label = None
        self._text_edits = {}      # clé -> (champ, police, taille), et le TextField d'origine
        self._typed = {}           # saisies (TextChange), gardées quand l'option change
        self._image_files = {}     # zone image -> fichier choisi, gardé quand l'option change
        self._image_views = {}     # zone image -> cadrage (zoom, cx, cy), gardé de même
        self._image_rows = {}      # zone image -> (étiquette du fichier, bouton « Retirer », cadrage)

        splitter = QSplitter()
        # Aperçu de la pièce (calculé, suit les options et les textes), fichier SVG, et photo
        # fournie avec le modèle s'il y en a une.
        self.views = QTabWidget()
        self.preview_view = ZoomableGraphicsView()
        self.views.addTab(self.preview_view, tr("library.preview_tab"))
        self.drawing_view = ZoomableGraphicsView()
        self.views.addTab(self.drawing_view, tr("library.drawing_tab"))
        self.photo_view = None
        photo = photo_image(item)
        if not photo.isNull():
            self.photo_view = ZoomableGraphicsView()
            self.photo_view.set_image(photo)
            self.views.addTab(self.photo_view, tr("library.photo_tab"))
        # Recalcul des aperçus peu après la dernière frappe (l'import complet prend un instant).
        self._refresh_timer = QTimer(self)
        self._refresh_timer.setSingleShot(True)
        self._refresh_timer.setInterval(250)
        self._refresh_timer.timeout.connect(self.refresh_drawing)
        splitter.addWidget(self.views)
        splitter.addWidget(self._side_panel())
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)

        buttons = QDialogButtonBox()
        import_button = buttons.addButton(tr("library.import_to_vector"), QDialogButtonBox.ButtonRole.AcceptRole)
        import_button.setDefault(True)
        buttons.addButton(tr("library.close"), QDialogButtonBox.ButtonRole.RejectRole)
        self.fullscreen_button = buttons.addButton(tr("library.fullscreen"), QDialogButtonBox.ButtonRole.ActionRole)
        self.fullscreen_button.setAutoDefault(False)
        self.fullscreen_button.clicked.connect(self.toggle_fullscreen)
        QShortcut(QKeySequence("F11"), self).activated.connect(self.toggle_fullscreen)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(splitter, 1)
        layout.addWidget(buttons)

        self.refresh_drawing()

    def toggle_fullscreen(self):
        """Fiche en plein écran (aperçu et réglages en grand) ou de retour à sa taille ; F11 aussi."""
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()
        self.fullscreen_button.setText(tr("library.exit_fullscreen" if self.isFullScreen() else "library.fullscreen"))
        QTimer.singleShot(0, self.fit_views)

    def keyPressEvent(self, event):
        """Échap quitte d'abord le plein écran (il ne ferme pas la fiche)."""
        if event.key() == Qt.Key.Key_Escape and self.isFullScreen():
            self.toggle_fullscreen()
            return
        super().keyPressEvent(event)

    def _side_panel(self):
        """Réglages du modèle, dans une zone défilante : la fiche reste dans l'écran, tout reste atteignable."""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        title = QLabel(self.item.title)
        font = QFont(title.font())
        font.setPointSizeF(font.pointSizeF() * 1.5)
        font.setBold(True)
        title.setFont(font)
        title.setWordWrap(True)
        layout.addWidget(title)
        if self.item.description:
            description = QLabel(self.item.description)
            description.setWordWrap(True)
            layout.addWidget(description)
        form = QFormLayout()
        if self._size() is not None:
            self.size_label = QLabel()
            form.addRow(tr("library.size"), self.size_label)
            self._update_size()
        if self.item.author:
            form.addRow(tr("library.author"), QLabel(self.item.author))
        if self.item.license:
            license_label = QLabel(self.item.license)
            license_label.setWordWrap(True)
            form.addRow(tr("library.license"), license_label)
        for group in self._groups:
            combo = QComboBox()
            for key, name in group.options:
                combo.addItem(name, key)
            combo.setCurrentIndex(max(0, combo.findData(group.default)))
            combo.currentIndexChanged.connect(self._variant_changed)
            self._combos[group.key] = combo
            form.addRow(f"{group.label} :", combo)
        layout.addLayout(form)
        if self.item.parameters:
            layout.addWidget(self._parameters_box())
        # Textes du modèle, remplaçables avant l'import (reconstruits si la variante change).
        self.texts_box = QGroupBox(tr("library.texts"))
        self._texts_form = QFormLayout(self.texts_box)
        layout.addWidget(self.texts_box)
        self._fill_texts()
        # Images : une zone du modèle (data-image) reçoit le fichier choisi ; reconstruites si la variante change.
        self.images_box = QGroupBox(tr("library.images"))
        self._images_form = QFormLayout(self.images_box)
        layout.addWidget(self.images_box)
        self._fill_images()
        if self.item.readme:
            readme = QTextBrowser()
            readme.setPlainText(self.item.readme)
            readme.setFont(QFont("monospace"))
            readme.setLineWrapMode(QTextBrowser.LineWrapMode.NoWrap)
            readme.setMinimumHeight(220)
            layout.addWidget(readme, 1)
        else:
            layout.addStretch(1)
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setWidget(panel)
        return self._scroll

    def _parameters_box(self):
        """Dimensions d'un modèle paramétrique : un champ par dimension, et le retour aux valeurs par défaut."""
        box = QGroupBox(tr("library.parameters"))
        form = QFormLayout(box)
        for parameter in self.item.parameters:
            if parameter.choices:
                spin = QComboBox()
                for value in parameter.choices:
                    spin.addItem(f"{value:g} {parameter.unit}".strip(), value)
                spin.setCurrentIndex(spin.findData(parameter.default))
                spin.currentIndexChanged.connect(self._params_changed)
            else:
                spin = QDoubleSpinBox()
                spin.setRange(parameter.minimum, parameter.maximum)
                spin.setDecimals(1)
                spin.setSingleStep(parameter.step)
                spin.setSuffix(f" {parameter.unit}" if parameter.unit else "")
                spin.setValue(parameter.default)
                spin.valueChanged.connect(self._params_changed)
            self._param_spins[parameter.key] = spin
            form.addRow(f"{parameter.label} :", spin)
        reset = QPushButton(tr("library.reset_parameters"))
        reset.clicked.connect(self.reset_params)
        form.addRow(reset)
        return box

    def params(self):
        """{dimension: valeur en mm} d'un modèle paramétrique ({} pour un modèle ordinaire)."""
        return {key: field.currentData() if isinstance(field, QComboBox) else field.value()
                for key, field in self._param_spins.items()}

    def reset_params(self):
        """Dimensions par défaut du modèle."""
        for parameter in self.item.parameters:
            field = self._param_spins[parameter.key]
            if isinstance(field, QComboBox):
                field.setCurrentIndex(field.findData(parameter.default))
            else:
                field.setValue(parameter.default)

    def _svg_path(self):
        """Le SVG de la fiche : celui du modèle, ou calculé d'après les dimensions saisies."""
        return parametric.svg_path(self.item, self.params())

    def _size(self):
        try:
            return document_size_mm(self._svg_path())
        except SvgImportError:
            return None

    def _update_size(self):
        size = self._size()
        if self.size_label is not None and size:
            self.size_label.setText(tr("library.size_value").format(w=size[0], h=size[1]))

    def _params_changed(self, *_args):
        self._refresh_timer.start()

    def showEvent(self, event):
        """Aperçus affichés en entier à l'ouverture (la taille des vues
        n'est connue qu'une fois la fiche affichée)."""
        super().showEvent(event)
        QTimer.singleShot(0, self.fit_views)

    def fit_views(self):
        for view in (self.preview_view, self.drawing_view, self.photo_view):
            if view is not None:
                view.fitInView(view.pixmap_item, Qt.AspectRatioMode.KeepAspectRatio)

    def variants(self):
        """{groupe de variantes: option choisie}."""
        return {key: combo.currentData() for key, combo in self._combos.items()}

    def texts(self):
        """{texte: TextChange}, pour les textes modifiés seulement (contenu,
        police ou taille ; ce qui n'a pas changé reste à None)."""
        changes = {}
        for key, (edit, font, size, field, start_family, start_size) in self._text_edits.items():
            # Comparé à l'état initial des champs : une police absente de l'ordinateur est
            # affichée par une police de remplacement, et la taille est arrondie au dixième ;
            # tant que l'utilisateur n'y touche pas, ce n'est pas une modification.
            change = TextChange(
                text=edit.text() if edit.text() != field.text else None,
                family=font.currentText() if font.currentText() != start_family else None,
                size_mm=size.value() if abs(size.value() - start_size) > 1e-6 else None,
            )
            if change != TextChange():
                changes[key] = change
        return changes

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
            font = FontComboBox()
            font.setToolTip(tr("library.text_font"))
            size = QDoubleSpinBox()
            size.setRange(0.5, 200.0)
            size.setDecimals(1)
            size.setSingleStep(0.5)
            size.setSuffix(" mm")
            size.setToolTip(tr("library.text_size"))
            # État initial (celui du fichier, tel que les champs peuvent l'afficher), puis
            # les saisies gardées d'une option à l'autre.
            font.setCurrentFont(QFont(field.family))
            size.setValue(field.size_mm)
            # currentText() : la police affichée (currentFont() peut renvoyer le nom demandé
            # alors qu'une police de remplacement est affichée).
            start_family, start_size = font.currentText(), size.value()
            font.setCurrentFont(QFont(typed.family or field.family))
            size.setValue(typed.size_mm or field.size_mm)
            self._text_edits[field.key] = (edit, font, size, field, start_family, start_size)
            edit.textChanged.connect(lambda _t, key=field.key: self._remember(key))
            font.currentFontChanged.connect(lambda _f, key=field.key: self._remember(key))
            size.valueChanged.connect(lambda _v, key=field.key: self._remember(key))
            options = QHBoxLayout()
            options.addWidget(font, 1)
            options.addWidget(size)
            block = QVBoxLayout()
            block.addWidget(edit)
            block.addLayout(options)
            self._texts_form.addRow(f"{field.label} :", block)
        self.texts_box.setVisible(bool(fields))

    def images(self):
        """{zone image: ImageChoice} des images choisies (fichier et cadrage), pour les zones du modèle avec les
        options choisies."""
        try:
            keys = {slot.key for slot in find_image_slots(self._svg_path(), self.variants())}
        except SvgImportError:
            keys = set()
        return {key: library_image.ImageChoice(path, *self._image_views.get(key, (1.0, 0.5, 0.5)))
                for key, path in self._image_files.items() if key in keys}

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
            framing.committed.connect(self._refresh_timer.start)
            block = QVBoxLayout()
            block.addWidget(name)
            block.addLayout(buttons)
            block.addWidget(framing)
            self._images_form.addRow(f"{slot.key} :", block)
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
            from PIL import Image
            with Image.open(path) as picture:
                picture.verify()
        except Exception as error:
            QMessageBox.warning(self, tr("library.image_error_title"), tr("library.image_error").format(error=error))
            return
        self._image_files[key] = path
        self._image_views.pop(key, None)                      # nouvelle image : elle remplit la zone
        self._show_image(key)
        self.refresh_drawing()
        framing = self._image_rows[key][2]
        QTimer.singleShot(0, lambda: self._scroll.ensureWidgetVisible(framing))      # le cadrage est en bas du panneau

    def _remove_image(self, key):
        self._image_files.pop(key, None)
        self._image_views.pop(key, None)
        self._show_image(key)
        self.refresh_drawing()

    def _remember(self, key):
        """Saisie sur un texte : gardée si l'option change, aperçu recalculé."""
        change = self.texts().get(key)
        if change is None:
            self._typed.pop(key, None)
        else:
            self._typed[key] = change
        self._refresh_timer.start()

    def _variant_changed(self, *_args):
        self._fill_texts()
        self._fill_images()
        self.refresh_drawing()

    def refresh_drawing(self, *_args):
        """Aperçu de la pièce et dessin du SVG, avec les options choisies et
        les textes saisis."""
        svg_path = self._svg_path()
        self._update_size()
        preview = item_image(self.item, 1600, self.variants(), self.texts(), svg_path, self.images())
        if not preview.isNull():
            self.preview_view.set_image(preview)
        try:
            data = svg_preview(svg_path, self.variants(), self.texts())
        except SvgImportError:
            return
        except Exception:
            log.warning("Bibliothèque : aperçu impossible pour %s", self.item.svg_path, exc_info=True)
            data = None
        image = render_svg(data if data is not None else svg_path, 1600)
        if not image.isNull():
            self.drawing_view.set_image(image)
