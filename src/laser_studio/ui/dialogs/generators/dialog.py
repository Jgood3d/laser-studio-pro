"""The generators in a single window: on the left, their list in two groups ("Models", "Create"), each with its
short name and a line describing it, reduced to its icons when the window is narrow, and foldable with its arrow or
Ctrl+B (SideDrawer) to leave the whole width to the tool; on the right, the header of
the displayed tool (icon, name, description, help, full screen), its page, then the common footer:
"Réinitialiser" (reset) on the left, the state of the preview or the error in the middle, "Annuler" (cancel) and
"Importer" (import) on the right.

Each tool keeps its own window (BoxGeneratorDialog…), placed here as a plain widget, which follows the page
contract (page_state.PageState, lent by plugin_ui): the page has no buttons; it says whether import is possible,
the text of the button, its state or its error, and maybe has `reset_settings()` (otherwise "Réinitialiser" is
greyed out). A page without `page_state` receives a neutral state: "Importer" always enabled.

Apart from the folded list (kept by the drawer), the window neither reads nor writes any preference: EditorForms
gives it back its size and position (`restore_geometry`), then reads at closing the displayed tool,
`page_settings()` and `geometry_state()`.
"""
from collections.abc import Callable
from dataclasses import dataclass

from PyQt6.QtCore import QByteArray, QSize, Qt
from PyQt6.QtGui import QFont, QIcon, QKeySequence, QPalette, QShortcut
from PyQt6.QtWidgets import (QDialog, QFrame, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QPushButton,
                             QStackedWidget, QToolButton, QVBoxLayout, QWidget)

from laser_studio.core.debug_log import get_logger
from laser_studio.i18n import tr
from laser_studio.ui.dialogs.generators.page_state import PageState
from laser_studio.ui.help import open_documentation
from laser_studio.ui.utils import palette_icon
from laser_studio.ui.widgets.side_drawer import SideDrawer

log = get_logger()

LIST_WIDTH = 244
RAIL_WIDTH = 64
# Window narrower than this (px): the list only shows the icons, the page gets the room of the texts.
RAIL_BELOW = 1400
# Room left to the right of the buttons for the corner resize grip (px).
GRIP_SPACE = 18
# Right margin of the arrow which folds the list (px), and height of the first row of the rail, under this arrow.
FOLD_MARGIN = 6
FOLD_ROW = 30
ICON_PX = 24


@dataclass
class PageEntry:
    """A tool of the window: `make(parent)` builds its page at its first display; `group`: title of its group in the
    list ("": no group); `help_page`: its page of the documentation site (relative link, "aide/outil-boite/"), or
    None.
    """
    key: str
    title: str
    icon: QIcon
    make: Callable
    description: str = ""
    group: str = ""
    help_page: str | None = None


def _muted(text, smaller=False):
    label = QLabel(text)
    label.setForegroundRole(QPalette.ColorRole.PlaceholderText)       # theme grey, light or dark
    if smaller:
        font = label.font()
        font.setPointSizeF(font.pointSizeF() * 0.9)
        label.setFont(font)
    return label


class _ToolRow(QWidget):
    """Row of a tool in the list: icon, name in bold and description in grey; as a rail, the icon alone."""

    def __init__(self, entry):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 6, 8, 6)
        icon = QLabel()
        icon.setPixmap(entry.icon.pixmap(ICON_PX, ICON_PX))
        layout.addWidget(icon)
        self.texts = QWidget()
        texts = QVBoxLayout(self.texts)
        texts.setContentsMargins(4, 0, 0, 0)
        texts.setSpacing(0)
        name = QLabel(entry.title)
        font = name.font()
        font.setWeight(QFont.Weight.DemiBold)
        name.setFont(font)
        texts.addWidget(name)
        if entry.description:
            texts.addWidget(_muted(entry.description, smaller=True))
        layout.addWidget(self.texts, 1)
        self._tip = "\n".join(t for t in (entry.title, entry.description) if t)

    def set_rail(self, rail):
        self.texts.setVisible(not rail)
        self.setToolTip(self._tip if rail else "")        # as a rail, name and description in a tooltip


class GeneratorsDialog(QDialog):
    """`pages`: PageEntry (or tuples (key, title, icon, make)) in the order of the list; each page is only built at
    its first display (the box and its 3D preview, the fonts of the keychain). Validated: `chosen` is the key of
    the validated generator, `page(key)` its window, to read as before. `open_help(page)`: opens a page of the
    online documentation (by default, in the browser).
    """

    def __init__(self, parent, pages, start, open_help=None):
        super().__init__(parent)
        self.setWindowTitle(tr("ui.vector_generators"))
        # Window resizable with the mouse, with a maximize button, and full screen (button or F11): the settings
        # and the preview are more readable.
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint, True)
        self.setSizeGripEnabled(True)
        self.chosen = None
        entries = [entry if isinstance(entry, PageEntry) else PageEntry(*entry) for entry in pages]
        self._entries = {entry.key: entry for entry in entries}
        self._keys = [entry.key for entry in entries]
        self._pages = {}
        self._open_help = open_help
        self._rail = None
        self._current = None                           # key of the displayed tool
        self._build_list(entries)
        self.stack = QStackedWidget()
        for _entry in entries:
            self.stack.addWidget(QLabel())             # replaced by the window on first display

        right = QVBoxLayout()
        right.setContentsMargins(10, 6, 6, 0)
        right.addLayout(self._build_header())
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        right.addWidget(line)
        right.addWidget(self.stack, 1)
        right.addLayout(self._build_footer())
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 8)
        layout.setSpacing(0)
        self.drawer = SideDrawer(self.list, "generators", left=True, margin=FOLD_MARGIN)
        layout.addWidget(self.drawer)
        layout.addLayout(right, 1)

        QShortcut(QKeySequence(Qt.Key.Key_F11), self, activated=self.fullscreen_button.toggle)
        QShortcut(QKeySequence(Qt.Key.Key_F1), self, activated=self._show_help)
        # Next / previous tool, like browser tabs; takes priority on a page that has tabs.
        QShortcut(QKeySequence("Ctrl+PgDown"), self, activated=lambda: self._step(1))
        QShortcut(QKeySequence("Ctrl+PgUp"), self, activated=lambda: self._step(-1))
        self.list.currentRowChanged.connect(self._show_row)
        self.list.setCurrentRow(self._rows[start if start in self._rows else self._keys[0]])
        self._fit_to_screen()

    # -- construction

    def _build_list(self, entries):
        self.list = QListWidget()
        self.list.setProperty("role", "sidebar")          # list of generators: side panel
        # No focus frame around the chosen tool: its highlight and a stroke of the accent colour are enough.
        self.list.setStyleSheet("QListWidget { outline: 0; } QListWidget::item { padding: 0px; }"
                                " QListWidget::item:selected { border-left: 3px solid palette(highlight); }")
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._rows = {}                                    # key -> row of the list
        self._row_keys = {}                                # row -> key (group titles have none)
        self._tool_rows = []
        self._group_items = []
        group = None
        for entry in entries:
            if entry.group and entry.group != group:
                group = entry.group
                item = QListWidgetItem(group.upper(), self.list)
                item.setFlags(Qt.ItemFlag.NoItemFlags)     # neither selected nor reached with the keyboard
                font = QFont(self.list.font())
                font.setPointSizeF(font.pointSizeF() * 0.8)
                font.setWeight(QFont.Weight.Bold)
                item.setFont(font)
                item.setData(Qt.ItemDataRole.UserRole, group.upper())
                self._group_items.append(item)
            item = QListWidgetItem(self.list)
            row = _ToolRow(entry)
            self.list.setItemWidget(item, row)
            self._rows[entry.key] = self.list.row(item)
            self._row_keys[self.list.row(item)] = entry.key
            self._tool_rows.append((item, row))
        self._set_rail(False)

    def _build_header(self):
        header = QHBoxLayout()
        header.setContentsMargins(4, 2, 2, 4)
        self.header_icon = QLabel()
        header.addWidget(self.header_icon)
        header.addSpacing(6)
        self.header_title = QLabel()
        font = self.header_title.font()
        font.setPointSizeF(font.pointSizeF() * 1.35)
        font.setWeight(QFont.Weight.DemiBold)
        self.header_title.setFont(font)
        header.addWidget(self.header_title)
        header.addSpacing(6)
        self.header_description = _muted("")
        header.addWidget(self.header_description, 1)
        # A written "?": the bundled Breeze pack only has an "i" (help-contextual, help-about), which says
        # "information" rather than "help".
        self.help_button = QToolButton()
        self.help_button.setText("?")
        font = self.help_button.font()
        font.setWeight(QFont.Weight.Bold)
        self.help_button.setFont(font)
        self.help_button.setAutoRaise(True)
        self.help_button.clicked.connect(self._show_help)
        header.addWidget(self.help_button)
        self.fullscreen_button = QToolButton()
        self.fullscreen_button.setIcon(palette_icon("view-fullscreen", self.palette()))
        self.fullscreen_button.setToolTip(tr("generators.fullscreen"))
        self.fullscreen_button.setCheckable(True)
        self.fullscreen_button.setAutoRaise(True)
        self.fullscreen_button.toggled.connect(self._set_fullscreen)
        header.addWidget(self.fullscreen_button)
        return header

    def _build_footer(self):
        footer = QHBoxLayout()
        footer.setContentsMargins(4, 6, 0, 0)
        self.reset_button = QPushButton(palette_icon("document-revert", self.palette()), tr("generators.reset"))
        self.reset_button.clicked.connect(self._reset)
        footer.addWidget(self.reset_button)
        footer.addSpacing(12)
        self.status_label = QLabel()
        self.status_label.setWordWrap(True)
        footer.addWidget(self.status_label, 1)
        # "Annuler" (cancel) then "Importer" (import), in this order on all systems (a QDialogButtonBox would follow the
        # desktop's order): the main button stays at the end, as in the mock-ups.
        self.cancel_button = QPushButton(tr("common.cancel"))
        self.cancel_button.clicked.connect(self.reject)
        self.import_button = QPushButton(tr("library.import"))
        self.import_button.setProperty("role", "primary")
        self.import_button.setDefault(True)
        self.import_button.clicked.connect(self._import)
        footer.addWidget(self.cancel_button)
        footer.addWidget(self.import_button)
        footer.addSpacing(GRIP_SPACE)                  # the buttons do not touch the corner grip
        return footer

    # -- pages

    def page(self, key):
        """Window of the generator `key` (built if needed).

        Args:
            key: key of a generator of the list.

        Returns:
            The page of the generator, a dialog turned into a widget.
        """
        if key not in self._pages:
            dialog = self._entries[key].make(self)
            dialog.setWindowFlags(Qt.WindowType.Widget)      # placed in the window, no longer a separate window
            dialog.accepted.connect(lambda k=key: self._accept(k))
            dialog.rejected.connect(self.reject)
            if self._state(dialog) is None:
                dialog.page_state = PageState(dialog)
            dialog.page_state.changed.connect(self._refresh_footer)
            index = self._keys.index(key)
            placeholder = self.stack.widget(index)
            self.stack.insertWidget(index, dialog)
            self.stack.removeWidget(placeholder)
            placeholder.deleteLater()
            # Tab: the list, then the page settings, then the buttons (created before the page, they would otherwise
            # come before its settings).
            self._buttons_after(dialog)
            self._pages[key] = dialog
        return self._pages[key]

    @staticmethod
    def _state(page):
        state = getattr(page, "page_state", None)
        return state if isinstance(state, PageState) else None

    def _buttons_after(self, page):
        """Place the footer buttons then those of the header just after the last widget of `page` in the Tab chain."""
        last = page
        while page.isAncestorOf(last.nextInFocusChain()):
            last = last.nextInFocusChain()
        for button in (self.reset_button, self.cancel_button, self.import_button, self.help_button,
                       self.fullscreen_button):
            QWidget.setTabOrder(last, button)
            last = button

    def _show_row(self, row):
        key = self._row_keys.get(row)
        if key is None:                                # group title (mouse): the displayed tool stays selected
            if self._current is not None:
                self.list.blockSignals(True)
                self.list.setCurrentRow(self._rows[self._current])
                self.list.blockSignals(False)
            return
        self._current = key
        entry = self._entries[key]
        self.page(key)
        self.stack.setCurrentIndex(self._keys.index(key))
        self.header_icon.setPixmap(entry.icon.pixmap(28, 28))
        self.header_title.setText(entry.title)
        self.header_description.setText(entry.description)
        self.help_button.setEnabled(bool(entry.help_page))
        self.help_button.setToolTip(tr("generators.help").format(tool=entry.title))
        self._refresh_footer()

    def current_key(self):
        """Key of the displayed tool.

        Returns:
            The key of the displayed tool.
        """
        return self._current

    def _step(self, step):
        """Ctrl+Page down / up: next or previous tool, going back to the start after the last one."""
        index = (self._keys.index(self.current_key()) + step) % len(self._keys)
        self.list.setCurrentRow(self._rows[self._keys[index]])

    # -- common footer

    def _refresh_footer(self):
        """"Import", "Reset" and the middle state, according to the displayed page."""
        key = self.current_key()
        page = self.page(key)
        state = page.page_state
        can_reset = callable(getattr(page, "reset_settings", None))
        self.import_button.setEnabled(state.ready)
        self.import_button.setText(state.import_text or tr("library.import"))
        self.reset_button.setEnabled(can_reset)
        self.reset_button.setToolTip((state.reset_tip or tr("generators.reset_tip")) if can_reset
                                     else tr("generators.reset_unavailable"))
        self._show_status(state.status, state.level)

    def _show_status(self, text, level):
        if level == "error" and text:
            dark = self.palette().color(QPalette.ColorRole.Window).lightness() < 128
            # Red readable on the background: lighter on a dark theme.
            self.status_label.setStyleSheet(f"color: {'#ef6b6b' if dark else '#c62828'};")
            self.status_label.setText("\u26a0  " + text)
        else:
            self.status_label.setStyleSheet("")
            self.status_label.setForegroundRole(QPalette.ColorRole.PlaceholderText)
            self.status_label.setText(text)

    def _reset(self):
        reset = getattr(self.page(self.current_key()), "reset_settings", None)
        if callable(reset):
            reset()

    def _import(self):
        """"Import": the displayed page validates, if it is ready."""
        page = self.page(self.current_key())
        if page.page_state.ready:
            page.accept()

    def _accept(self, key):
        self.chosen = key
        self.accept()

    # -- header

    def _show_help(self):
        """Help button or F1: the help page of the displayed tool."""
        page = self._entries[self.current_key()].help_page
        if not page:
            return
        if self._open_help is not None:
            self._open_help(page)
        else:
            open_documentation(page, self)

    def _set_fullscreen(self, on):
        if on:
            self.showFullScreen()
        else:
            self.showNormal()

    # -- narrow list (rail)

    def resizeEvent(self, event):
        """Reduce the list to icons when the window is narrow.

        Args:
            event: Qt resize event.
        """
        super().resizeEvent(event)
        self._set_rail(self.width() < RAIL_BELOW)

    def _set_rail(self, rail):
        """List reduced to icons (narrow window) or complete."""
        if rail == self._rail:
            return
        self._rail = rail
        self.list.setFixedWidth(RAIL_WIDTH if rail else LIST_WIDTH)
        for index, item in enumerate(self._group_items):
            # As a rail, a group title becomes a mere space between the groups (the first one holds the fold arrow).
            item.setText("" if rail else item.data(Qt.ItemDataRole.UserRole))
            item.setSizeHint(QSize(RAIL_WIDTH - 8, 10 if index else FOLD_ROW) if rail else QSize(LIST_WIDTH - 8, 30))
        for item, row in self._tool_rows:
            row.set_rail(rail)
            item.setSizeHint(QSize(RAIL_WIDTH - 8, 44) if rail else QSize(LIST_WIDTH - 8, 50))

    def is_rail(self):
        """True if the list is reduced to icons.

        Returns:
            True when the list of tools is reduced to icons.
        """
        return bool(self._rail)

    # -- state kept by EditorForms

    def page_settings(self):
        """Settings ({key: settings()}) of each already built page which has some: kept whatever the closing. A page
        which fails is noted in the log and skipped.

        Returns:
            Dictionary {tool key: its settings()} of the pages built so far.
        """
        found = {}
        for key, page in self._pages.items():
            settings = getattr(page, "settings", None)
            if not callable(settings):
                continue
            try:
                found[key] = settings()
            except Exception:  # a broken tool must not make the others lose their settings
                log.exception("Réglages de l'outil %s illisibles à la fermeture", key)
        return found

    def geometry_state(self):
        """Size, position and full screen of the window (bytes of saveGeometry), to give back to restore_geometry.

        Returns:
            The bytes of saveGeometry().
        """
        return bytes(self.saveGeometry())

    def restore_geometry(self, state):
        """Restore the saved size and position; Qt brings back onto a current screen a window which would be outside
        (unplugged screen). Missing or unreadable value: 90 % × 85 % of the screen, as the first time.

        Args:
            state: bytes given by geometry_state(), or None.

        Returns:
            False if the value was unusable and the window was sized to the screen.
        """
        if not isinstance(state, (bytes, bytearray, QByteArray)) or not self.restoreGeometry(QByteArray(state)):
            self._fit_to_screen()
            return False
        if self.windowState() & Qt.WindowState.WindowFullScreen:
            self.fullscreen_button.blockSignals(True)       # already full screen: button follows, no new toggle
            self.fullscreen_button.setChecked(True)
            self.fullscreen_button.blockSignals(False)
        return True

    def _fit_to_screen(self):
        try:
            area = self.screen().availableGeometry()
            self.resize(int(area.width() * 0.9), int(area.height() * 0.85))
        except AttributeError:          # without a screen (tests)
            self.resize(1300, 800)
