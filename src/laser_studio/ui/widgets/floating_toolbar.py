"""Small toolbar placed over an area (preview, canvas, table)."""

from PyQt6.QtCore import QEvent, QPoint, QSize, Qt
from PyQt6.QtWidgets import QSplitter, QToolBar, QWidget

# Espace laissé entre la barre et le bord de la zone. En haut, il laisse
# visibles le titre du cadre ou la barre d'onglets de la zone.
DEFAULT_TOP_MARGIN = 26
DEFAULT_MARGIN = 8

ANCHORS = ("top", "bottom", "left", "right")


class FloatingToolBar(QToolBar):
    """Floating bar above the content of `host`, which follows its moves and size changes.

    `anchor`: "top" (centred at the top, by default), "bottom" (centred at the bottom), "left" or "right"
    (vertical, centred on the left or right edge).

    `items`: existing QActions (same icon, label, tooltip and enabled / checked state as everywhere else),
    widgets (checkboxes…), or None for a separator:

        FloatingToolBar([a.image_rotate_left, a.image_rotate_right, None, a.image_delete], preview)
        FloatingToolBar(align_actions, canvas, anchor="right",
                        button_style=Qt.ToolButtonStyle.ToolButtonTextOnly)

    The bar is a child of the first parent of `host` which is not a QSplitter: a splitter would adopt it as one
    more area.
    """

    def __init__(
        self,
        items,
        host,
        top_margin=DEFAULT_TOP_MARGIN,
        anchor="top",
        button_style=Qt.ToolButtonStyle.ToolButtonIconOnly,
        margin=DEFAULT_MARGIN,
    ):
        if anchor not in ANCHORS:
            raise ValueError(f"anchor : {ANCHORS}, pas {anchor!r}")
        parent = host.parentWidget()
        watched = [host]
        while isinstance(parent, QSplitter):
            watched.append(parent)
            parent = parent.parentWidget()
        super().__init__(parent)
        self._host = host
        self._anchor = anchor
        self._top_margin = top_margin
        self._margin = margin
        self.setObjectName("floating_toolbar")
        self.setOrientation(
            Qt.Orientation.Vertical
            if anchor in ("left", "right")
            else Qt.Orientation.Horizontal
        )
        self.setToolButtonStyle(button_style)
        self.setIconSize(QSize(20, 20))
        self.setMovable(False)
        self.setStyleSheet(
            "QToolBar#floating_toolbar { background: palette(window); "
            "border: 1px solid palette(mid); border-radius: 6px; "
            "padding: 2px; }"
        )
        for item in items:
            if item is None:
                self.addSeparator()
            elif isinstance(item, QWidget):
                self.addWidget(item)
            else:
                self.addAction(item)
        for widget in watched:
            widget.installEventFilter(self)
        self.adjustSize()
        self.place()
        self.raise_()

    def place(self):
        """Place the bar against the chosen edge of the area (coordinates of the parent)."""
        self.adjustSize()
        origin = self._host.mapTo(self.parentWidget(), QPoint(0, 0))
        width, height = self._host.width(), self._host.height()
        if self._anchor in ("left", "right"):
            if self._anchor == "left":
                x = origin.x() + self._margin
            else:
                x = origin.x() + width - self.width() - self._margin
            y = origin.y() + max(0, (height - self.height()) // 2)
        else:
            x = origin.x() + max(0, (width - self.width()) // 2)
            if self._anchor == "top":
                y = origin.y() + self._top_margin
            else:
                y = origin.y() + height - self.height() - self._margin
        self.move(max(origin.x(), x), max(origin.y(), y))
        self.raise_()

    def eventFilter(self, watched, event):
        """Follow the moves and size changes of the host.

        Args:
            watched: the host widget.
            event: Qt event.

        Returns:
            The result of the parent filter.
        """
        if event.type() in (
            QEvent.Type.Resize,
            QEvent.Type.Move,
            QEvent.Type.Show,
            QEvent.Type.LayoutRequest,
        ):
            self.place()
        return super().eventFilter(watched, event)
