"""Window of the action search (F3): a field, and the list of matching actions and settings, with the place where
they are and their shortcut.

    panel = ActionSearchPanel(entries, parent)       # models/action_search.Entry
    panel.chosen.connect(controller.run)             # chosen entry; the window is already closed
    panel.show()

Not modal: the emergency stop of the header remains clickable during an engraving. A click elsewhere closes it.
"""
from PyQt6 import sip
from PyQt6.QtCore import QEvent, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QPalette
from PyQt6.QtWidgets import (QApplication, QDialog, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QTreeWidget,
                             QTreeWidgetItem, QVBoxLayout)

from laser_studio.i18n import tr
from laser_studio.models.action_search import ACTION, SETTING, search

WIDTH, HEIGHT = 760, 440
TOP = 90                          # sous l'en-tête de la fenêtre
ROW_HEIGHT = 30
_ENTER = (Qt.Key.Key_Return, Qt.Key.Key_Enter)
_MOVES = {Qt.Key.Key_Down: 1, Qt.Key.Key_Up: -1, Qt.Key.Key_PageDown: 10, Qt.Key.Key_PageUp: -10}


class ActionSearchPanel(QDialog):
    """`entries`: all entries, in the order to show them as long as nothing is typed."""

    chosen = pyqtSignal(object)

    def __init__(self, entries, parent=None):
        super().__init__(parent, Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setWindowTitle(tr("menu.help.search"))
        self.setObjectName("action_search")
        self.setStyleSheet("#action_search { border: 1px solid palette(mid); }")
        self._entries = entries
        self._rows = []                                   # (ligne, entrée), sans les titres
        self._previous = QApplication.focusWidget()       # rendu à la fermeture
        self._enter_pressed = False
        self.edit = QLineEdit()
        self.edit.setPlaceholderText(tr("search.placeholder"))
        self.edit.setAccessibleName(tr("menu.help.search"))
        self.edit.setMinimumHeight(40)
        self.edit.textChanged.connect(self._fill)
        self.edit.installEventFilter(self)
        self.list = QTreeWidget()
        self.list.setColumnCount(3)
        self.list.setHeaderHidden(True)
        self.list.setRootIsDecorated(False)
        self.list.setIndentation(0)
        self.list.setUniformRowHeights(True)
        self.list.setFocusPolicy(Qt.FocusPolicy.NoFocus)     # le clavier reste au champ
        self.list.setFrameShape(QTreeWidget.Shape.NoFrame)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list.setAccessibleName(tr("search.results"))
        header = self.list.header()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.list.itemClicked.connect(lambda _item, _column: self._choose())
        self.list.currentItemChanged.connect(lambda *_items: self._show_hint())
        self.hint = QLabel()
        keys = QLabel(tr("search.keys"))
        for label in (self.hint, keys):
            label.setStyleSheet("color: palette(placeholder-text);")
        footer = QHBoxLayout()
        footer.addWidget(self.hint, 1)
        footer.addWidget(keys)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 10)
        layout.addWidget(self.edit)
        layout.addWidget(self.list, 1)
        layout.addLayout(footer)
        self._place()
        self._fill()
        self.edit.setFocus()

    def _place(self):
        """At the top middle of the window, never larger than it."""
        window = self.parentWidget().window() if self.parentWidget() is not None else None
        if window is None:
            self.resize(WIDTH, HEIGHT)
            return
        area = window.frameGeometry()
        size = QSize(min(WIDTH, area.width() - 40), min(HEIGHT, area.height() - TOP - 20))
        self.resize(size)
        self.move(area.x() + (area.width() - size.width()) // 2, area.y() + TOP)
        self.list.header().resizeSection(0, size.width() * 45 // 100)

    # -- liste

    def _fill(self, *_args):
        found = search(self._entries, self.edit.text(), tr("search.synonyms"))
        self.list.clear()
        self._rows = []
        for kind, title in ((ACTION, "search.actions"), (SETTING, "search.settings")):
            entries = [entry for entry in found if entry.kind == kind]
            if entries:
                heading = self._row([tr(title)])
                heading.setFlags(Qt.ItemFlag.ItemIsEnabled)
                heading.setFirstColumnSpanned(True)
                heading.setForeground(0, self.palette().brush(QPalette.ColorRole.PlaceholderText))
                self._rows += [(self._entry_row(entry), entry) for entry in entries]
        if self._rows:
            first = next((row for row, entry in self._rows if not entry.reason), self._rows[0][0])
            self.list.setCurrentItem(first)
            self.list.scrollToTop()
            self.list.scrollToItem(first)
        else:
            self._row([tr("search.nothing")]).setFlags(Qt.ItemFlag.NoItemFlags)
        self._show_hint()

    def _row(self, texts):
        item = QTreeWidgetItem(self.list, texts)
        item.setSizeHint(0, QSize(0, ROW_HEIGHT))
        return item

    def _entry_row(self, entry):
        name = f"✓ {entry.label}" if entry.checked else entry.label
        item = self._row([name, f"{entry.place} · {entry.reason}" if entry.reason else entry.place, entry.shortcut])
        item.setTextAlignment(2, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        for column in (0, 1):
            item.setToolTip(column, item.text(column))
        muted = self.palette().brush(QPalette.ColorRole.PlaceholderText)
        item.setForeground(1, muted)
        if entry.reason:
            item.setForeground(0, muted)
            item.setForeground(2, muted)
        else:
            font = item.font(0)
            font.setBold(True)
            item.setFont(0, font)
        return item

    def current(self):
        """Highlighted entry, or None.

        Returns:
            The highlighted search entry, or None.
        """
        item = self.list.currentItem()
        return next((entry for row, entry in self._rows if row is item), None)

    def _show_hint(self):
        """At the bottom: what Enter will do on the highlighted row."""
        entry = self.current()
        if entry is None:
            self.hint.clear()
        elif entry.reason:
            self.hint.setText(tr("search.hint_impossible"))
        else:
            self.hint.setText(tr("search.hint_show" if entry.shows else "search.hint_run"))

    def _move(self, step):
        items = [row for row, _entry in self._rows]
        if items:
            position = items.index(self.list.currentItem()) + step
            self.list.setCurrentItem(items[max(0, min(len(items) - 1, position))])

    # -- clavier, fermeture

    def eventFilter(self, watched, event):
        """Move the highlighted row with the arrow keys typed in the field.

        Args:
            watched: object that receives the event.
            event: Qt event.

        Returns:
            True for the arrow and Enter keys of the search field.
        """
        if watched is self.edit and event.type() == QEvent.Type.KeyPress:
            if event.key() in _MOVES:
                self._move(_MOVES[event.key()])
                return True
            if event.key() in _ENTER:
                self._enter_pressed = self._enter_pressed or not event.isAutoRepeat()
                return True
        # Au relâchement d'Entrée : gardée enfoncée, sa répétition validerait la question que l'action pose.
        if watched is self.edit and event.type() == QEvent.Type.KeyRelease and event.key() in _ENTER:
            if self._enter_pressed and not event.isAutoRepeat():
                self._enter_pressed = False
                self._choose()
            return True
        return super().eventFilter(watched, event)

    def event(self, event):
        """Close the window when it loses the focus.

        Args:
            event: Qt event.

        Returns:
            The result of the Qt handler.
        """
        if event.type() == QEvent.Type.WindowDeactivate and self.isVisible():
            self._previous = None                         # clic ailleurs : le focus reste là où il est allé
            self.reject()
        return super().event(event)

    def _choose(self):
        entry = self.current()
        if entry is None or entry.reason:
            return                                        # titre, ou action impossible : la raison est affichée
        self.accept()
        self.chosen.emit(entry)

    def done(self, result):
        """Close, and give the focus back to the previous window.

        Args:
            result: Qt dialog result code.
        """
        previous, self._previous = self._previous, None
        super().done(result)
        if previous is not None and not sip.isdeleted(previous):
            previous.window().activateWindow()
            previous.setFocus(Qt.FocusReason.PopupFocusReason)
