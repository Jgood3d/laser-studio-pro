""""Library" page of the generators window: the grid of models (word search, categories which count the results,
sort, thumbnails computed in a thread) and, in the same page, the sheet of a model (settings in sections on the
left, preview computed in a thread on the right, alert if the model exceeds the bed).

    LibraryDialog       the page: grid / sheet stack, state of the common footer (PageState), kept settings
    LibraryDetails      the sheet of a model (view): options, settings, texts, images, "About the model"
"""
import os
from functools import partial

from PyQt6.QtCore import QPointF, QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QFont, QIcon, QImage, QKeySequence, QPainter, QPalette, QPixmap, QShortcut, QTransform
from PyQt6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QFileDialog, QFormLayout, QFrame, QHBoxLayout, QLabel, QLineEdit, QListView,
    QListWidget, QListWidgetItem, QMessageBox, QPushButton, QScrollArea, QSlider, QSpinBox, QSplitter,
    QStackedWidget, QTabBar, QVBoxLayout, QWidget,
)

from laser_studio.plugin_api import get_current_language, get_logger, library_image, svg_import, tr, update_check
from laser_studio.plugin_ui import (
    BackgroundPreview, ChoiceButtons, FontComboBox, NoticeBar, PageState, PreviewPane, QuietCall, Section,
    ZoomablePreview, double_spin, int_spin, theme_color, with_slider,
)

from . import installed, parametric
from .build import ICON_SIZE_DEFAULT, drawing_message
from .catalog import (
    SECTIONS, SORT_NAME, SORT_RECENT, category_counts, filter_items, library_roots, license_name, load_catalog,
    sort_items,
)
from .drawing import DrawingError
from .image_view import ImageFraming
from .package import LibraryUpdateError
from .thumbnails import (
    clear_cache, details_preview, on_background, photo_image, render_svg, stored_thumbnail, thumbnail,
)
from .update_dialog import UpdateDialog

SvgImportError, TextChange, find_image_slots, find_texts, find_variant_groups, svg_preview = (
    svg_import.SvgImportError, svg_import.TextChange, svg_import.find_image_slots, svg_import.find_texts,
    svg_import.find_variant_groups, svg_import.svg_preview)

log = get_logger()

ICON_SIZE_MIN = 80
ICON_SIZE_MAX = 360
ALL_CATEGORIES = "*"
PREVIEW_PX = 1600                 # side of the sheet preview (px)
CHOICE_BUTTONS_MAX = 3            # above this, a drop-down list
CHOICE_BUTTON_CHARS = 16          # longer option name: a drop-down list
PANEL_WIDTH = 410                 # settings column of the sheet (px)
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
    """Buttons side by side for a few short choices, otherwise a drop-down list; [(name, data)]."""
    short = len(options) <= CHOICE_BUTTONS_MAX and all(len(name) <= CHOICE_BUTTON_CHARS for name, _ in options)
    widget = ChoiceButtons() if short else QComboBox()
    for name, data in options:
        widget.addItem(name, data)
    return widget


def _fail(error):
    raise error


def _value(widget):
    return widget.currentData() if hasattr(widget, "currentData") else float(widget.value())


def _set_value(widget, value):
    if hasattr(widget, "findData"):
        widget.setCurrentIndex(max(0, widget.findData(value)))
    else:
        widget.setValue(int(round(value)) if isinstance(widget, QSpinBox) else value)


class LibraryDialog(QDialog):
    """Library: grid of the models of the categories `categories`, then sheet of the chosen model, in the same page.

    - Word search (each word in the title, the description, the keywords or the category), categories with the
      number of results, sort "recent first" or by name, "Drawings" box (unticked: the simple images are left out,
      with the categories which hold nothing else), size of the thumbnails (icon_size_changed(px)).
    - Double click, Enter or "Details…": the sheet replaces the grid; "‹ All models" goes back to it.
    - "Import" (footer of the generators window, which calls accept()): the model of the sheet with its settings,
      or that of the grid with its default settings. The choice is in chosen() -> (model, {variant group:
      option}, {text: TextChange}), chosen_params() and chosen_images().
    - "Update…": window which downloads a more recent library (UpdateDialog), then grid filled again.
    - settings(): category, search, sort, drawings shown or not, last model and slot clearance, given back by `saved`.
    `bed`: (width, height) of the bed in mm, for the alert of the sheet, or None.
    """

    icon_size_changed = pyqtSignal(int)

    def __init__(self, parent, categories, icon_size=ICON_SIZE_DEFAULT, saved=None, bed=None):
        super().__init__(parent)
        self.setWindowTitle(tr("library.title"))
        saved = saved if isinstance(saved, dict) else {}
        self._categories = categories
        self._items = {item.key: item for c in categories for item in c.items}
        self._bed = bed
        self._clearance = saved.get("clearance") if isinstance(saved.get("clearance"), (int, float)) else None
        self._last_model = saved.get("model") if saved.get("model") in self._items else None
        self._chosen = None
        self._chosen_params = {}
        self._chosen_images = {}
        self._entries = {}          # model key -> grid cell
        self._pending = []          # models whose thumbnail is still to be computed (keys)
        self.details = None
        self.page_state = PageState(self, reset_tip=tr("library.reset_tip_grid"))
        # Missing thumbnails: one by one in a thread, the grid receives them as they come.
        self._loader = BackgroundPreview(self._next_thumbnail, self._thumbnail_ready, delay_ms=0, parent=self)

        self.stack = QStackedWidget()
        self.stack.addWidget(self._grid_page(icon_size))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.stack)
        self.search_edit.setFocus()     # not the button of the message, first in the page
        self._restore(saved)
        self.refresh()
        self._news = None           # Manifest of the library the message tells about
        self._news_call = QuietCall(self)
        self.look_for_news()

    # -- building the grid

    def _grid_page(self, icon_size):
        page = QWidget()
        col = QVBoxLayout(page)
        col.setContentsMargins(0, 0, 0, 0)
        self.news_bar = NoticeBar(tr("library.update"))
        self.news_bar.accepted.connect(self.open_update)
        self.news_bar.closed.connect(
            lambda: update_check.dismiss(update_check.LIBRARY, self._news.sha256))
        col.addWidget(self.news_bar)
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
        self.drawings_box = QCheckBox(tr("library.drawings"))
        self.drawings_box.setToolTip(tr("library.drawings_tip"))
        self.drawings_box.setChecked(True)
        row.addWidget(self.drawings_box)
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
        self.update_button = QPushButton(tr("library.update"))
        self.update_button.setToolTip(tr("library.update_tip"))
        self.update_button.clicked.connect(self.open_update)
        bottom.addWidget(self.update_button)
        self.details_button = QPushButton(tr("library.details"))
        self.details_button.clicked.connect(lambda: self.show_details())
        bottom.addWidget(self.details_button)
        col.addLayout(bottom)
        # Connected once everything is built: refresh() reads the grid and the counters.
        self.search_edit.textChanged.connect(self.refresh)
        self.sort_combo.currentIndexChanged.connect(self.refresh)
        self.drawings_box.toggled.connect(self.refresh)
        self.category_list.currentRowChanged.connect(self.refresh)
        return page

    def _category_list(self):
        self.category_list = QListWidget()
        self.category_list.setAccessibleName(tr("library.categories"))
        self._fill_category_list()
        return self.category_list

    def _fill_category_list(self, selected=ALL_CATEGORIES):
        """One row per category, without its counter (refresh); `selected`: key of the current one, if it exists."""
        self.category_list.clear()
        for key in [ALL_CATEGORIES] + [c.key for c in self._categories]:
            entry = QListWidgetItem()
            entry.setData(Qt.ItemDataRole.UserRole, key)
            self.category_list.addItem(entry)
            if key == selected:
                self.category_list.setCurrentItem(entry)
        if self.category_list.currentRow() < 0:
            self.category_list.setCurrentRow(0)

    def _grid(self, icon_size):
        self.grid = QListWidget()
        self.grid.setAccessibleName(tr("library.title"))
        self.grid.setViewMode(QListView.ViewMode.IconMode)
        self.grid.setResizeMode(QListView.ResizeMode.Adjust)        # columns redone at each resize
        self.grid.setMovement(QListView.Movement.Static)
        self.grid.setWrapping(True)
        self.grid.setWordWrap(True)
        self.grid.setSpacing(6)
        # Double-click or Enter. Not also itemDoubleClicked: a double-click emits both signals.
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
        self.empty_hint = _muted("")
        self.empty_hint.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        col.addWidget(self.empty_hint)
        clear = QPushButton(tr("library.clear_search"))
        clear.clicked.connect(self.reset_settings)
        col.addWidget(clear, 0, Qt.AlignmentFlag.AlignHCenter)
        col.addStretch(2)
        return box

    def _cell_size(self, size):
        """Cell of a model: the thumbnail, two lines of title and the line of information."""
        return QSize(size + 24, size + 64)

    def _apply_icon_size(self, size):
        self.grid.setIconSize(QSize(size, size))
        self.grid.setGridSize(self._cell_size(size))
        # Each cell takes the size of the thumbnail (otherwise the title width may crush the image).
        for row in range(self.grid.count()):
            self.grid.item(row).setSizeHint(self._cell_size(size))

    def _restore(self, saved):
        for widget in (self.search_edit, self.sort_combo, self.category_list, self.drawings_box):
            widget.blockSignals(True)
        for row in range(self.category_list.count()):
            if self.category_list.item(row).data(Qt.ItemDataRole.UserRole) == saved.get("category"):
                self.category_list.setCurrentRow(row)
        index = self.sort_combo.findData(saved.get("sort"))
        if index >= 0:
            self.sort_combo.setCurrentIndex(index)
        if isinstance(saved.get("search"), str):
            self.search_edit.setText(saved["search"])
        self.drawings_box.setChecked(saved.get("drawings") is not False)
        for widget in (self.search_edit, self.sort_combo, self.category_list, self.drawings_box):
            widget.blockSignals(False)

    # -- state

    def icon_size(self):
        """Size of the thumbnails (px).

        Returns:
            The size in px.
        """
        return self.size_slider.value()

    def current_category(self):
        """Key of the selected category.

        Returns:
            The category key, `ALL_CATEGORIES` without selection.
        """
        entry = self.category_list.currentItem()
        return entry.data(Qt.ItemDataRole.UserRole) if entry else ALL_CATEGORIES

    def visible_items(self):
        """Displayed models: chosen category, search, drawings or not, and sort.

        Returns:
            The list of `LibraryItem`.
        """
        category = self.current_category()
        items = filter_items(self._categories, None if category == ALL_CATEGORIES else category,
                             self.search_edit.text(), self.drawings_box.isChecked())
        return sort_items(items, self.sort_combo.currentData())

    def current_item(self):
        """Model selected in the grid, or None.

        Returns:
            The `LibraryItem`, or None.
        """
        entry = self.grid.currentItem()
        return self._items.get(entry.data(Qt.ItemDataRole.UserRole)) if entry else None

    def chosen(self):
        """(model, variants, replaced texts) chosen by "Import", or None.

        Returns:
            The tuple (model, variants, texts), or None.
        """
        return self._chosen

    def chosen_params(self):
        """{setting: value} of the sheet of the chosen model; {} when it was imported from the grid, or if it is not
        parametric (default settings).

        Returns:
            A copy of the dictionary.
        """
        return dict(self._chosen_params)

    def chosen_images(self):
        """{image zone: ImageChoice} of the images chosen in the sheet (empty: none).

        Returns:
            A copy of the dictionary.
        """
        return dict(self._chosen_images)

    def settings(self):
        """What the page keeps from one opening to the next (kept by the generators window).

        Returns:
            A dictionary with `category`, `search`, `sort`, `drawings`, `model` and, if known, `clearance`.
        """
        current = self.details.item if self.details is not None else self.current_item()
        settings = {"category": self.current_category(), "search": self.search_edit.text(),
                    "sort": self.sort_combo.currentData(), "drawings": self.drawings_box.isChecked(),
                    "model": current.key if current is not None else ""}
        clearance = self.details.params().get("clearance") if self.details is not None else None
        if clearance is None:
            clearance = self._clearance
        if clearance is not None:
            settings["clearance"] = clearance
        return settings

    def _icon_of(self, image):
        pixmap = QPixmap.fromImage(on_background(image, self.grid.palette().color(QPalette.ColorRole.Base)))
        icon = QIcon(pixmap)
        icon.addPixmap(pixmap, QIcon.Mode.Selected)     # otherwise Qt tints it with the selection colour
        return icon

    @staticmethod
    def _info_line(item):
        if item.blocked:
            return tr(f"library.info_{item.blocked}")
        parts = []
        if item.parameters:
            parts.append(tr("library.info_adjustable"))
        if item.preview_path:
            parts.append(tr("library.info_photo"))
        return " · ".join(parts)

    def _refresh_categories(self):
        """Counters of the categories according to the search; a category without result is greyed out. Without the
        drawings, a category which holds nothing else disappears (the grid goes back to all the categories if it was
        the current one).
        """
        drawings = self.drawings_box.isChecked()
        counts = category_counts(self._categories, self.search_edit.text(), drawings)
        titles = {c.key: c.title for c in self._categories}
        hidden = set() if drawings else {c.key for c in self._categories if all(i.is_drawing for i in c.items)}
        self.drawings_box.setVisible(any(item.is_drawing for item in self._items.values()))
        if self.current_category() in hidden:
            self.category_list.blockSignals(True)
            self.category_list.setCurrentRow(0)
            self.category_list.blockSignals(False)
        current = self.category_list.currentRow()
        for row in range(self.category_list.count()):
            entry = self.category_list.item(row)
            key = entry.data(Qt.ItemDataRole.UserRole)
            entry.setHidden(key in hidden)
            count = counts[None if key == ALL_CATEGORIES else key]
            entry.setText(f"{tr('library.all') if key == ALL_CATEGORIES else titles[key]} ({count})")
            enabled = count > 0 or row == current or key == ALL_CATEGORIES
            entry.setFlags(Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled if enabled
                           else Qt.ItemFlag.NoItemFlags)

    def refresh(self, *_args):
        """Fill the grid according to the category, the search and the sort. The models whose thumbnail is not yet
        known are shown without image, and receive it then from a thread, one after the other.

        Args:
            _args: signal arguments, unused.
        """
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
        only_drawings = not items and bool(filter_items(self._categories, None, self.search_edit.text()))
        self.empty_hint.setText(tr("library.empty_hint_drawings" if only_drawings and not self.drawings_box.isChecked()
                                   else "library.empty_hint"))
        self.count_label.setText(tr("library.count").format(count=len(items)))
        self._update_state()
        if self._pending:
            self._loader.run_now()

    def _next_thumbnail(self):
        """Next thumbnail to compute (in the BackgroundPreview thread), or None."""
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
        """True while thumbnails remain to be received.

        Returns:
            True while loading.
        """
        return bool(self._pending) or self._loader.busy()

    def finish_thumbnails(self):
        """Compute at once, in this thread, the missing thumbnails (tests, or immediate need). The one the thread
        may already be computing is waited for, not redone (thumbnails.thumbnail).
        """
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
        self.page_state.reset_tip = tr("library.reset_tip_grid")
        if item is not None and item.blocked:
            self.page_state.update(ready=False, status=tr(f"library.{item.blocked}"), level="error")
            return
        status = f"{item.title} · {tr('library.enter_to_open')}" if item is not None else ""
        self.page_state.update(ready=item is not None, status=status, level="")

    # -- sheet

    def show_details(self, item=None):
        """Sheet of `item` (by default the selected model) instead of the grid.

        Args:
            item: `LibraryItem`, None for the selected one.
        """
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
        """Close the sheet, keeping the slot clearance."""
        if self.details is not None:
            clearance = self.details.params().get("clearance")
            if clearance is not None:
                self._clearance = clearance          # slot clearance shared by all assembled models
            self.details.cancel()
            self.stack.removeWidget(self.details)
            self.details.deleteLater()
            self.details = None

    def show_grid(self):
        """"‹ All models": back to the grid, the model of the sheet selected."""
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

    def open_update(self):
        """"Update…": choice and download of a library, then the grid shows it at once."""
        dialog = UpdateDialog(self)
        dialog.exec()
        if dialog.changed:
            self.reload_catalog()
            self.news_bar.hide()
            self.look_for_news()
        dialog.deleteLater()

    def look_for_news(self):
        """Message "new designs are available", without waiting: GitHub is asked at most once a day, in a thread;
        otherwise the last answer is compared again with the library used.
        """
        if not update_check.allowed():
            return
        ask, known = update_check.due(update_check.LIBRARY), update_check.last_answer(update_check.LIBRARY)

        def work():
            data = installed.published() if ask else known
            return data, installed.new_designs(data)

        self._news_call.start(work, lambda result, error: self._news_found(ask, result, error))

    def _news_found(self, asked, result, error):
        if error is not None:          # no connection most of the time: nothing to tell the user
            log.info("Bibliothèque : recherche de nouveautés impossible (%s: %s)", type(error).__name__, error,
                     exc_info=None if isinstance(error, LibraryUpdateError) else error)
            return
        data, manifest = result
        if asked:
            update_check.remember(update_check.LIBRARY, data)
        if manifest is not None and not update_check.dismissed(update_check.LIBRARY, manifest.sha256):
            self._news = manifest
            self.news_bar.show_text(tr("library.news"))

    def reload_catalog(self):
        """Read the library again (downloaded, or the provided one again), keeping the search, the sort and the filter,
        as well as the category and the model if they still exist.
        """
        categories = load_catalog(library_roots(), get_current_language())
        if not categories:
            return
        category, item = self.current_category(), self.current_item()
        self._last_model = item.key if item is not None else None
        self._loader.cancel()
        clear_cache()
        self._categories = categories
        self._items = {item.key: item for c in categories for item in c.items}
        self.category_list.blockSignals(True)
        self._fill_category_list(category)
        self.category_list.blockSignals(False)
        self.refresh()

    def reset_settings(self):
        """"Reset": in the sheet, the default settings of the model; in the grid, all categories, the drawings
        shown and the search cleared.
        """
        if self.details is not None:
            self.details.reset()
            return
        self.search_edit.clear()
        self.drawings_box.setChecked(True)
        self.category_list.setCurrentRow(0)

    def accept(self):
        """"Import": the model of the sheet with its settings, otherwise that of the grid by default."""
        if self._chosen is not None:
            super().accept()
        elif self.details is not None:
            d = self.details
            self._import(d.item, d.variants(), d.texts(), d.params(), d.images())
        else:
            self._import(self.current_item(), None, None)

    def _import(self, item, variants, texts, params=None, images=None):
        if item is None or item.blocked:
            return
        if variants is None:
            try:
                variants = {g.key: g.default for g in find_variant_groups(item.svg_path)}
                texts = {f.key: TextChange(text=item.texts[f.text]) for f in find_texts(item.svg_path, variants)
                         if f.text in item.texts}
            except SvgImportError:
                variants = {}
        self._chosen = (item, variants, texts or {})
        self._chosen_params = dict(params or {})
        self._chosen_images = images or {}
        self.accept()


def _preview_background():
    return theme_color("canvas", "#1a1d24")


class _ImagePreview(ZoomablePreview):
    """Framed image (preview, photo or SVG file), zoomed and moved like the previews of the generators."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.image = None
        self.setMinimumSize(280, 240)

    def set_image(self, image):
        self.image = image if image is not None and not image.isNull() else None
        self.update()

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), _preview_background())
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
    """Sheet of a model, in the page: settings on the left (foldable sections: options of the model, material,
    dimensions, decoration, names, texts, images, "About the model"), preview on the right (Preview, Photo, SVG
    file) with its size and the "larger than the bed" alert. The preview is computed in a thread
    (BackgroundPreview); the SVG file only if it is shown. variants(), texts(), params(), images(): the current
    choices; `clearance`: slot clearance kept from one model to the next.
    """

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
        self._param_spins = {}     # setting key -> field (parametric model)
        self._text_edits = {}      # key -> (field, font, size, original TextField, starting font and size)
        self._typed = {}           # entries (TextChange), kept when the option changes
        self._image_files = {}     # image area -> chosen file, kept when the option changes
        self._image_views = {}     # image area -> framing (zoom, cx, cy), kept likewise
        self._image_rows = {}      # image area -> (file label, "Retirer" (Remove) button, framing)
        self._ready, self._status, self._level = False, tr("library.computing"), "busy"
        self._svg_image = None     # rendered SVG file (tab), only redone if it is shown
        self._photo = None
        self._preview_image = None
        self.size = None           # (width, height) in mm of what will be imported, once the preview is computed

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
        if self.item.blocked:
            hint = tr(f"library.{self.item.blocked}_hint")
            warning = _wrapped(hint.format(error=drawing_message(self.item.problem)) if self.item.problem else hint)
            warning.setProperty("warning", True)
            col.addWidget(warning)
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
        # Long label: the field goes below instead of sticking out of the column.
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
        """"About" tab of the preview: authors, licence, source, credits and notice."""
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
        # The "À propos" (About) tab replaces the image with a text, at the same place.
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
        self.bed_warning.setProperty("warning", True)      # theme amber, like the warnings of the other pages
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
        """Show the tab `kind` (TAB_PREVIEW, TAB_PHOTO, TAB_SVG, TAB_ABOUT), if it exists.

        Args:
            kind: `TAB_PREVIEW`, `TAB_PHOTO`, `TAB_SVG` or `TAB_ABOUT`.
        """
        if kind in self._tab_kinds:
            self.tabs.setCurrentIndex(self._tab_kinds.index(kind))

    def _render_svg(self):
        """The SVG file itself, with the chosen options and texts ("SVG file" tab)."""
        try:
            svg_path = self._svg_path()
        except DrawingError:                     # already said by the preview
            return QImage()
        try:
            data = svg_preview(svg_path, self.variants(), self.texts())
        except SvgImportError:
            data = None
        except Exception:  # a user file: the tab then shows the raw SVG
            log.warning("Bibliothèque : fichier SVG illisible pour %s", self.item.svg_path, exc_info=True)
            data = None
        return render_svg(data if data is not None else svg_path, PREVIEW_PX)

    # -- current choice

    def params(self):
        """{setting: value} of a parametric model ({} for an ordinary model).

        Returns:
            The dictionary {key: value}.
        """
        return {key: _value(field) for key, field in self._param_spins.items()}

    def variants(self):
        """{variant group: chosen option}.

        Returns:
            The dictionary {group: option}.
        """
        return {key: combo.currentData() for key, combo in self._combos.items()}

    def texts(self):
        """{text: TextChange}, for the modified texts only (content, font or size).

        Returns:
            The dictionary {text: `TextChange`}.
        """
        changes = {}
        for key, (edit, font, size, field, start_family, start_size) in self._text_edits.items():
            # Compared with the initial state of the fields: a missing font is displayed with a fallback font,
            # and the size is rounded to the tenth; as long as the user does not touch them, nothing has changed.
            change = TextChange(
                text=edit.text() if edit.text() != field.text else None,
                family=font.currentText() if font.currentText() != start_family else None,
                size_mm=size.value() if abs(size.value() - start_size) > 1e-6 else None,
            )
            if change != TextChange():
                changes[key] = change
        return changes

    def images(self):
        """{image zone: ImageChoice} of the chosen images, for the zones of the model with the chosen options.

        Returns:
            The dictionary {image zone: `ImageChoice`}.
        """
        try:
            keys = {slot.key for slot in find_image_slots(self._svg_path(), self.variants())}
        except (SvgImportError, DrawingError):
            keys = set()
        return {key: library_image.ImageChoice(path, *self._image_views.get(key, (1.0, 0.5, 0.5)))
                for key, path in self._image_files.items() if key in keys}

    def _svg_path(self):
        """The SVG of the sheet: that of the model, or computed from the settings (once per set of values).
        DrawingError if the description of the model gives no drawing with them.
        """
        return parametric.svg_path(self.item, self.params())

    def state(self):
        """(Import possible, state, level) for the common footer.

        Returns:
            The tuple (ready, status text, level).
        """
        return self._ready, self._status, self._level

    def _set_state(self, ready, status, level):
        if self.item.blocked and level != "busy":               # looked at, not imported
            ready, status, level = False, tr(f"library.{self.item.blocked}"), "error"
        self._ready, self._status, self._level = ready, status, level
        self.state_changed.emit()

    def reset(self):
        """Default settings, options, texts and images of the model."""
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
        """Cancel the preview computation."""
        self._worker.cancel()

    # -- texts and images

    def _fill_texts(self):
        """One block per text of the model: content, font, size (mm)."""
        while self._texts_form.rowCount():
            self._texts_form.removeRow(0)
        self._text_edits = {}
        try:
            fields = find_texts(self._svg_path(), self.variants())
        except (SvgImportError, DrawingError):
            fields = []
        for field in fields:
            typed = self._typed.get(field.key) or TextChange()
            edit = QLineEdit(typed.text if typed.text is not None else self.item.texts.get(field.text, field.text))
            edit.setAccessibleName(self.item.label(field.label))
            font = FontComboBox()
            font.setToolTip(tr("library.text_font"))
            size = double_spin(0.5, 200.0, field.size_mm, 1, 0.5, " mm")
            size.setToolTip(tr("library.text_size"))
            # Initial state (that of the file, as the fields can display it), then the kept entries.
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
        """One row per image zone of the model: chosen file, "Choose an image…" and "Remove"."""
        while self._images_form.rowCount():
            self._images_form.removeRow(0)
        self._image_rows = {}
        try:
            slots = find_image_slots(self._svg_path(), self.variants())
        except (SvgImportError, DrawingError):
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
            from PIL import Image          # on demand: only when an image is chosen
            with Image.open(path) as picture:
                picture.verify()
        except Exception as error:  # any unreadable file: message, nothing changed
            QMessageBox.warning(self, tr("library.image_error_title"), tr("library.image_error").format(error=error))
            return
        self._image_files[key] = path
        self._image_views.pop(key, None)                      # new image: it fills the area
        self._show_image(key)
        self.refresh_drawing()
        self._scroll.ensureWidgetVisible(self._image_rows[key][2])

    def _remove_image(self, key):
        self._image_files.pop(key, None)
        self._image_views.pop(key, None)
        self._show_image(key)
        self.refresh_drawing()

    # -- recomputation

    def _remember(self, key):
        """Input on a text: kept if the option changes, preview computed again."""
        change = self.texts().get(key)
        if change is None:
            self._typed.pop(key, None)
        else:
            self._typed[key] = change
        self._schedule()

    def _params_changed(self, *_args):
        # Texts and image areas may depend on the settings (number of names): re-read, entries kept.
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
        """Preview computed again without waiting for the delay (in the thread).

        Args:
            _args: signal arguments, unused.
        """
        self._svg_image = None
        self._set_state(False, tr("library.computing"), "busy")
        self._worker.run_now()

    def _prepare(self):
        """Read the choices in the interface thread; the computation (import, drawing, size) goes to the thread."""
        try:
            svg_path, variants, texts, images = self._svg_path(), self.variants(), self.texts(), self.images()
        except DrawingError as e:
            return partial(_fail, e)               # shown by _deliver, like an error of the computation
        return lambda: details_preview(svg_path, PREVIEW_PX, variants, texts, images)

    def finish_preview(self):
        """Compute the preview at once in this thread (tests, measurement scripts)."""
        self._worker.cancel()
        job = self._prepare()
        try:
            result, error = job(), None
        except Exception as e:  # same handling as a computation done in the thread
            result, error = None, e
        self._deliver(result, error)

    def _deliver(self, result, error):
        if error is not None:
            log.warning("Bibliothèque : aperçu impossible pour %s : %s", self.item.svg_path, error)
            self.pane.size_label.setText("")
            text = drawing_message(error) if isinstance(error, DrawingError) else error
            self._set_state(False, tr("library.preview_error").format(error=text), "error")
            return
        image, size, pieces = result
        self._preview_image = on_background(image, _preview_background())
        self.size = size
        self._show_tab(self.tabs.currentIndex())
        parts = [tr("library.size_value").format(w=size[0], h=size[1])] if size else []
        if pieces > 1:
            parts.append(tr("library.pieces").format(count=pieces))
        self.pane.size_label.setText(" · ".join(parts))
        self._show_bed_warning(size)
        self._set_state(True, tr("library.preview_ready"), "")

    def _show_bed_warning(self, size):
        """Warning (the import remains allowed) if the model exceeds the bed."""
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
