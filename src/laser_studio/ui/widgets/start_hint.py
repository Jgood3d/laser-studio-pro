"""Welcome card placed in the centre of an empty area (canvas, image preview): a title and rows of big buttons to
get started, hidden as soon as the area has content. A row too wide for the area goes over several lines: no
button is cut.

    hint = StartHint(view, tr("img.empty_title"), [(None, [("open", tr("img.empty_open"), "document-open")],
    40)],
                     is_empty=lambda: image is None)
    hint.command.connect(...)                    # name of the clicked button
    hint.refresh()                               # after a change of content
"""
from PyQt6.QtCore import QEvent, QSize, Qt, pyqtSignal
from PyQt6.QtWidgets import QGridLayout, QLabel, QSizePolicy, QToolButton, QVBoxLayout, QWidget

from laser_studio.ui.utils import palette_icon


class StartHint(QWidget):
    """Placed in the centre of `host`, visible while `is_empty()` is true. `rows`: (subtitle or None, [(name, label,
    Breeze icon)], icon size in px); each button emits command(name).
    """

    command = pyqtSignal(str)

    def __init__(self, host, title, rows, is_empty):
        super().__init__(host)
        self.host = host
        self._is_empty = is_empty
        self.setObjectName("start_hint")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(
            "#start_hint { background: palette(window); border: 1px solid palette(mid); border-radius: 14px; }"
            " QToolButton { background: palette(button); border: 1px solid palette(mid); border-radius: 10px;"
            " padding: 12px 20px; min-width: 120px; }"
            " QToolButton:hover { border: 1px solid palette(highlight); }")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 24)
        layout.setSpacing(14)
        layout.addWidget(self._label(title, "font-size: 15px;"))
        self.buttons = {}
        self._rows = []                     # (grille, boutons) : boutons replacés selon la largeur de la zone
        for subtitle, entries, icon_px in rows:
            if subtitle:
                layout.addWidget(self._label(subtitle, ""))
            layout.addLayout(self._row(entries, icon_px))
        host.installEventFilter(self)
        self.refresh()

    @staticmethod
    def _label(text, style):
        label = QLabel(text)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setStyleSheet(f"color: palette(placeholder-text); {style}")
        return label

    def _row(self, entries, icon_px):
        """Row of big buttons (icon above the label), placed by _arrange."""
        row = QGridLayout()
        row.setSpacing(12)
        buttons = []
        for name, text, icon in entries:
            button = QToolButton()
            button.setText(text)
            button.setIcon(palette_icon(icon, self.palette()))
            button.setIconSize(QSize(icon_px, icon_px))
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)   # libellé jamais rogné
            button.clicked.connect(lambda _checked=False, n=name: self.command.emit(n))
            buttons.append(button)
            self.buttons[name] = button
        self._rows.append((row, buttons))
        return row

    def _arrange(self):
        """As many buttons per line as the area shows in full (at least one), balanced lines."""
        margins = self.layout().contentsMargins()
        room = self.host.width() - 32 - margins.left() - margins.right()     # 16 px de marge autour de la carte
        for grid, every in self._rows:
            buttons = [button for button in every if not button.isHidden()] or every   # boutons masqués : hors calcul
            spacing = grid.horizontalSpacing()
            widest = max(button.sizeHint().width() for button in buttons)
            fits = max(1, min(len(buttons), (room + spacing) // (widest + spacing)))
            lines = -(-len(buttons) // fits)
            columns = -(-len(buttons) // lines)
            for button in every:
                grid.removeWidget(button)
            # Un bouton seul (pas encore de projet récent) garde sa largeur au lieu de toute la carte.
            align = Qt.AlignmentFlag.AlignHCenter if len(buttons) == 1 else Qt.AlignmentFlag(0)
            for index, button in enumerate(buttons):
                grid.addWidget(button, index // columns, index % columns, align)

    def refresh(self, *_args):
        """Visible if the area is empty, centred on it.

        Args:
            _args: ignored arguments of the connected signals.
        """
        self.setVisible(self._is_empty())
        self._arrange()
        self.layout().activate()
        self.adjustSize()
        # Zone trop basse pour la carte : collée en haut, son titre et ses premiers boutons restent visibles.
        self.move(max(0, (self.host.width() - self.width()) // 2), max(0, (self.host.height() - self.height()) // 2))
        self.raise_()

    def eventFilter(self, watched, event):
        """Refresh when the host is resized or shown.

        Args:
            watched: the host widget.
            event: Qt event.

        Returns:
            The result of the parent filter.
        """
        if event.type() in (QEvent.Type.Resize, QEvent.Type.Show):
            self.refresh()
        return super().eventFilter(watched, event)
