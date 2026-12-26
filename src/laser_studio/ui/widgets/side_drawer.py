"""Right column foldable as a drawer (Prepare, Engrave): on a small screen, the canvas or the preview takes the
whole width with a click or a shortcut.

    drawer = SideDrawer(side_scroll, "prepare")
    splitter.addWidget(drawer)            # instead of the column
    drawer.set_folded(True)

Unfolded, a small "»" button at the top right of the column folds it (no room taken: nothing moves on a large
screen); folded, only a strip of STRIP_WIDTH px remains with its "«" button which reopens it. The shortcut
(SHORTCUT) acts on the drawer of the displayed page. The state is kept in the interface preferences
(`drawer/<key>/folded`).
"""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QKeySequence, QShortcut
from PyQt6.QtWidgets import QHBoxLayout, QSplitter, QToolButton, QVBoxLayout, QWidget

from laser_studio.core.preferences import ui_preferences
from laser_studio.i18n import tr

STRIP_WIDTH = 28
SHORTCUT = "Ctrl+B"            # comme la barre latérale de VS Code
_NO_MAXIMUM = 16777215         # QWIDGETSIZE_MAX
BUTTON_RIGHT_MARGIN = 14       # place de la barre de défilement de la colonne


class SideDrawer(QWidget):
    """`content`: the column; `key`: name of its state in the preferences ("prepare", "engrave")."""

    def __init__(self, content, key, parent=None):
        super().__init__(parent)
        self._key = key
        self._open_width = None            # largeur avant le repli, rendue au dépli
        self.content = content
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        self.strip = QWidget()
        self.strip.setFixedWidth(STRIP_WIDTH)
        column = QVBoxLayout(self.strip)
        column.setContentsMargins(0, 4, 0, 0)
        self.button = self._button("«", "drawer.unfold_tip")
        column.addWidget(self.button, 0, Qt.AlignmentFlag.AlignHCenter)
        column.addStretch(1)
        row.addWidget(self.strip)
        row.addWidget(content, 1)
        self.fold_button = self._button("»", "drawer.fold_tip")
        self.fold_button.setParent(self)            # par-dessus la colonne, placé par resizeEvent
        # Raccourci de la fenêtre : seul le tiroir de la page affichée réagit (un widget caché n'en a pas d'actif).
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
        # En haut à droite, au-dessus du premier cadre, à gauche de la barre de défilement.
        size = self.fold_button.sizeHint()
        self.fold_button.setGeometry(self.width() - size.width() - BUTTON_RIGHT_MARGIN, 0, size.width(),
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
            # La place va au voisin de gauche (canevas, aperçu), ou lui est reprise : la colonne retrouve sa largeur
            # d'avant. QSplitter ne relit pas la largeur maximale d'un enfant de lui-même.
            index = splitter.indexOf(self)
            sizes = splitter.sizes()
            width = STRIP_WIDTH if folded else max(self._open_width or 0, self.minimumSizeHint().width())
            sizes[index - 1] = max(0, sizes[index - 1] + sizes[index] - width)
            sizes[index] = width
            splitter.setSizes(sizes)
        if remember:
            ui_preferences().set(f"drawer/{self._key}/folded", bool(folded))
