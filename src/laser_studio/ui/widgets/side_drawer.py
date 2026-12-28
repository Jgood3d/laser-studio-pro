"""Side column foldable as a drawer (Prepare, Engrave, list of the generators): on a small screen, the canvas or the
preview takes the whole width with a click or a shortcut.

    drawer = SideDrawer(side_scroll, "prepare")
    splitter.addWidget(drawer)            # instead of the column
    drawer.set_folded(True)

Unfolded, a small "»" button at the top right of the column folds it (no room taken: nothing moves on a large
screen); folded, only a strip of STRIP_WIDTH px remains with its "«" button which reopens it. The shortcut
(SHORTCUT) acts on the drawer of the displayed page. The state is kept in the interface preferences
(`drawer/<key>/folded`). `left=True`: column on the left of the window, the arrows point the other way.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QKeySequence, QShortcut
from PyQt6.QtWidgets import QHBoxLayout, QSplitter, QToolButton, QVBoxLayout, QWidget

from laser_studio.core.preferences import ui_preferences
from laser_studio.i18n import tr

STRIP_WIDTH = 28
SHORTCUT = "Ctrl+B"            # like the VS Code side bar
_NO_MAXIMUM = 16777215         # QWIDGETSIZE_MAX
BUTTON_RIGHT_MARGIN = 14       # room of the column scroll bar


class SideDrawer(QWidget):
    """`content`: the column; `key`: name of its state in the preferences ("prepare", "engrave"); `left`: column on the
    left; `margin`: room kept to the right of the fold button (scroll bar of the column).
    """

    def __init__(self, content, key, parent=None, left=False, margin=BUTTON_RIGHT_MARGIN):
        super().__init__(parent)
        self._key = key
        self._margin = margin
        self._open_width = None            # width before folding, restored on unfolding
        self.content = content
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        self.strip = QWidget()
        self.strip.setFixedWidth(STRIP_WIDTH)
        column = QVBoxLayout(self.strip)
        column.setContentsMargins(0, 4, 0, 0)
        self.button = self._button("»" if left else "«", "drawer.unfold_left_tip" if left else "drawer.unfold_tip")
        column.addWidget(self.button, 0, Qt.AlignmentFlag.AlignHCenter)
        column.addStretch(1)
        row.addWidget(self.strip)
        row.addWidget(content, 1)
        self.fold_button = self._button("«" if left else "»", "drawer.fold_left_tip" if left else "drawer.fold_tip")
        self.fold_button.setParent(self)            # over the column, placed by resizeEvent
        # Window-level shortcut, only the drawer of the displayed page reacts (a hidden widget has no active one).
        QShortcut(QKeySequence(SHORTCUT), self, self.toggle)
        self.set_folded(ui_preferences().get_bool(f"drawer/{key}/folded", False), remember=False)

    def _button(self, text, tip_key):
        button = QToolButton()
        button.setObjectName("drawer_button")
        button.setText(text)
        button.setAutoRaise(True)
        button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        button.setToolTip(f"{tr(tip_key)} ({SHORTCUT})")
        button.setAccessibleName(tr(tip_key))
        button.clicked.connect(self.toggle)
        return button

    def resizeEvent(self, event):
        """Keep the fold button at the top right.

        Args:
            event: Qt resize event.
        """
        super().resizeEvent(event)
        # Top right, above the first frame, left of the scroll bar.
        size = self.fold_button.sizeHint()
        self.fold_button.setGeometry(self.width() - size.width() - self._margin, 0, size.width(),
                                     size.height())
        self.fold_button.raise_()

    def is_folded(self):
        """True if the column is folded.

        Returns:
            True if the column is folded.
        """
        return self.content.isHidden()

    def toggle(self):
        """Fold or unfold."""
        self.set_folded(not self.is_folded())

    def set_folded(self, folded, remember=True):
        """Fold (`folded`) or unfold the column; `remember`: the state goes into the preferences.

        Args:
            folded: True to fold.
            remember: True to save the state in the preferences.
        """
        if folded and not self.is_folded() and self.width() > STRIP_WIDTH:
            self._open_width = self.width()
        was_folded = self.is_folded()
        self.content.setVisible(not folded)
        self.strip.setVisible(folded)
        self.fold_button.setVisible(not folded)
        self.setMaximumWidth(STRIP_WIDTH if folded else _NO_MAXIMUM)
        splitter = self.parentWidget()
        if was_folded != folded and isinstance(splitter, QSplitter) and splitter.indexOf(self) > 0:
            # The room goes to the left neighbour (canvas, preview), or is taken back from it: the column gets back its
            # previous width. QSplitter does not re-read the maximum width of a child by itself.
            index = splitter.indexOf(self)
            sizes = splitter.sizes()
            width = STRIP_WIDTH if folded else max(self._open_width or 0, self.minimumSizeHint().width())
            sizes[index - 1] = max(0, sizes[index - 1] + sizes[index] - width)
            sizes[index] = width
            splitter.setSizes(sizes)
        if remember:
            ui_preferences().set(f"drawer/{self._key}/folded", bool(folded))
