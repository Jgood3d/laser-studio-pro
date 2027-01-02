"""Button and panel of the sheet size, next to the zoom of "Préparer" (prepare): usual sizes drawn at the same scale,
landscape or portrait, and a typed size. It opens as a menu: a click elsewhere or Esc closes it.

    button = SheetButton()
    button.sheet_chosen.connect(editor.choose_sheet)      # (width, height) in mm, (0, 0): the whole bed
    button.show_sheet(297.0, 210.0, machine)
"""
from PyQt6.QtCore import QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QPalette, QPen, QPolygonF
from PyQt6.QtWidgets import (QAbstractButton, QButtonGroup, QGridLayout, QHBoxLayout, QLabel, QMenu, QPushButton,
                             QToolButton, QVBoxLayout, QWidget, QWidgetAction)

from laser_studio.i18n import tr
from laser_studio.models.sheet import MAX_SIDE_MM, MIN_SIDE_MM, STANDARD_SHEETS, exceeds_bed, sheet_name
from laser_studio.ui.utils import painted_icon
from laser_studio.ui.widgets.spin_boxes import double_spin

COLUMNS = 4
DRAWING_PX = 42             # longest side of the largest sheet drawn in a tile
WARNING = "⚠"


def sheet_icon(palette):
    """Sheet with a folded corner and its width, in the text colour of the theme.

    Args:
        palette: QPalette giving the colour of the theme.

    Returns:
        The icon.
    """
    def draw(painter, color):
        painter.setPen(QPen(color, 2))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPolygon(QPolygonF([QPointF(x, y) for x, y in ((6, 3), (18, 3), (26, 11), (26, 29), (6, 29))]))
        painter.drawPolyline(QPolygonF([QPointF(18, 3), QPointF(18, 11), QPointF(26, 11)]))
        for x1, y1, x2, y2 in ((10, 22, 22, 22), (10, 19, 10, 25), (22, 19, 22, 25)):
            painter.drawLine(x1, y1, x2, y2)
    return painted_icon(palette, draw)


class SheetTile(QAbstractButton):
    """One size: the sheet drawn to scale, its name and its dimensions."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.warning_source = self                  # widget whose text colour marks a sheet too big
        self.sheet, self.scale, self.dimensions, self.too_big = (0.0, 0.0), 1.0, "", False
        line = self.fontMetrics().height()
        width = self.fontMetrics().horizontalAdvance("30 × 20 cm  ") + 16
        self.setFixedSize(max(96, width), DRAWING_PX + 2 * line + 24)

    def show_size(self, name, width, height, scale, too_big):
        """Describe the tile.

        Args:
            name: name of the sheet.
            width: width in mm.
            height: height in mm.
            scale: pixels per mm, the same for all the tiles.
            too_big: True if the sheet is larger than the bed.
        """
        self.sheet, self.scale, self.too_big = (width, height), scale, too_big
        self.dimensions = f"{width:g} × {height:g}"
        self.setText(name)
        hint = f"{name} ({self.dimensions} mm)"
        self.setAccessibleName(hint)
        self.setToolTip(f"{hint}\n{tr('sheet.too_big')}" if too_big else hint)
        self.update()

    def paintEvent(self, _event):
        """Draw the tile.

        Args:
            _event: Qt event, unused.
        """
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        text, accent = self.palette().color(QPalette.ColorRole.WindowText), self.palette().color(
            QPalette.ColorRole.Highlight)
        marked = self.isChecked()
        edge, fill = QColor(accent if marked else text), QColor(accent if marked else text)
        edge.setAlpha(255 if marked or self.hasFocus() else 110 if self.underMouse() else 45)
        fill.setAlpha(50 if marked else 14)
        painter.setPen(QPen(edge, 2 if marked else 1))
        painter.setBrush(fill)
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 6, 6)
        width, height = (side * self.scale for side in self.sheet)
        paper = QColor(text)
        paper.setAlpha(50)
        painter.setPen(QPen(text, 1.2))
        painter.setBrush(paper)
        painter.drawRect(QRectF((self.width() - width) / 2, 8 + (DRAWING_PX - height) / 2, width, height))
        line, center = self.fontMetrics().height(), Qt.AlignmentFlag.AlignCenter
        font = painter.font()
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(QRectF(0, DRAWING_PX + 13, self.width(), line), center, self.text())
        font.setBold(False)
        painter.setFont(font)
        if self.too_big:
            painter.setPen(self.warning_source.palette().color(QPalette.ColorRole.WindowText))
        painter.drawText(QRectF(0, DRAWING_PX + 15 + line, self.width(), line), center,
                         f"{WARNING} {self.dimensions}" if self.too_big else self.dimensions)
        painter.end()


class SheetPanel(QWidget):
    """Content of the menu. Signal sheet_chosen(width, height) in mm, (0, 0) for the whole bed."""

    sheet_chosen = pyqtSignal(float, float)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._portrait = False
        self._shown = (0.0, 0.0)
        self._machine = None
        column = QVBoxLayout(self)
        column.setContentsMargins(12, 10, 12, 10)
        column.setSpacing(8)
        top = QHBoxLayout()
        title = QLabel(tr("sheet.title"))
        font = title.font()
        font.setBold(True)
        title.setFont(font)
        top.addWidget(title)
        top.addStretch(1)
        self.landscape_button, self.portrait_button = (QPushButton(tr(key)) for key in (
            "sheet.landscape", "sheet.portrait"))
        directions = QButtonGroup(self)
        for button, portrait in ((self.landscape_button, False), (self.portrait_button, True)):
            button.setCheckable(True)
            button.setAutoDefault(False)
            directions.addButton(button)
            button.clicked.connect(lambda _checked=False, portrait=portrait: self._turn(portrait))
            top.addWidget(button)
        column.addLayout(top)
        grid = QGridLayout()
        grid.setSpacing(6)
        self.tiles = []                            # the bed first, then STANDARD_SHEETS
        for index in range(len(STANDARD_SHEETS) + 1):
            tile = SheetTile()
            tile.clicked.connect(lambda _checked=False, index=index: self._choose_tile(index))
            self.tiles.append(tile)
            grid.addWidget(tile, index // COLUMNS, index % COLUMNS)
        column.addLayout(grid)
        typed = QHBoxLayout()
        typed.addWidget(QLabel(tr("sheet.custom")))
        self.width_spin, self.height_spin = (double_spin(MIN_SIDE_MM, MAX_SIDE_MM, 100.0, decimals=1, step=10.0)
                                             for _side in range(2))
        for spin, key in ((self.width_spin, "sheet.width"), (self.height_spin, "sheet.height")):
            spin.setAccessibleName(tr(key))
            spin.setToolTip(tr(key))
            spin.setKeyboardTracking(False)        # the canvas waits for the end of the typing
            spin.valueChanged.connect(lambda _value: self.sheet_chosen.emit(self.width_spin.value(),
                                                                            self.height_spin.value()))
        typed.addWidget(self.width_spin)
        typed.addWidget(QLabel("×"))
        typed.addWidget(self.height_spin)
        typed.addStretch(1)
        column.addLayout(typed)
        self.warning = QLabel(f"{WARNING} {tr('sheet.too_big')}")
        self.warning.setProperty("warning", True)        # theme amber
        for tile in self.tiles:
            tile.warning_source = self.warning
        column.addWidget(self.warning)

    def mousePressEvent(self, event):
        """Keep a click beside the buttons: passed on to the menu, it would close it.

        Args:
            event: Qt event.
        """
        event.accept()

    def mouseReleaseEvent(self, event):
        """See mousePressEvent.

        Args:
            event: Qt event.
        """
        event.accept()

    def _sizes(self):
        """(name, width, height) of each tile, in the chosen direction; the bed never turns."""
        bed = (tr("sheet.bed"), self._machine.bed_w, self._machine.bed_h)
        turned = [(height, width) if self._portrait else (width, height) for _name, width, height in STANDARD_SHEETS]
        return [bed, *((sheet_name(*size), *size) for size in turned)]

    def _turn(self, portrait):
        self._portrait = portrait
        width, height = self._shown
        if width and height and width != height and (height > width) != portrait:
            self.sheet_chosen.emit(height, width)        # show_sheet comes back with the turned sheet
        else:
            self.show_sheet(width, height, self._machine)

    def _choose_tile(self, index):
        _name, width, height = self._sizes()[index]
        self.sheet_chosen.emit(*((width, height) if index else (0.0, 0.0)))
        self.show_sheet(*self._shown, self._machine)     # a click on the chosen tile must not untick it

    def show_sheet(self, width, height, machine):
        """Show the chosen sheet, without emitting.

        Args:
            width: width in mm, 0 for the whole bed.
            height: height in mm, 0 for the whole bed.
            machine: MachineConfig giving the bed.
        """
        self._shown, self._machine = (width, height), machine
        if width != height:
            self._portrait = height > width
        self.landscape_button.setChecked(not self._portrait)
        self.portrait_button.setChecked(self._portrait)
        whole_bed = not (width and height)
        sizes = self._sizes()
        scale = DRAWING_PX / max(max(w, h) for _name, w, h in sizes)
        too_big = not whole_bed and exceeds_bed(width, height, machine)
        for index, (tile, (name, w, h)) in enumerate(zip(self.tiles, sizes)):
            over = exceeds_bed(w, h, machine)
            too_big = too_big or over
            tile.show_size(name, w, h, scale, over)
            tile.setChecked(whole_bed if index == 0 else (w, h) == (width, height))
        for spin, value in ((self.width_spin, width or machine.bed_w), (self.height_spin, height or machine.bed_h)):
            blocked = spin.blockSignals(True)
            spin.setValue(value)
            spin.blockSignals(blocked)
        self.warning.setVisible(too_big)


class SheetButton(QToolButton):
    """Icon that opens the panel; its tooltip gives the current sheet. Signal sheet_chosen: see SheetPanel."""

    sheet_chosen = pyqtSignal(float, float)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setIcon(sheet_icon(self.palette()))
        self.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        # The icon is enough: neither the arrow of a menu button nor the room the theme keeps for it.
        self.setStyleSheet('QToolButton::menu-indicator { image: none; width: 0px; }'
                           'QToolButton[popupMode="2"] { padding-right: 6px; }')
        self.setAccessibleName(tr("sheet.title"))
        menu = QMenu(self)
        self.panel = SheetPanel()
        self.panel.sheet_chosen.connect(self.sheet_chosen)
        action = QWidgetAction(menu)
        action.setDefaultWidget(self.panel)
        menu.addAction(action)
        self.setMenu(menu)

    def show_sheet(self, width, height, machine):
        """Show the chosen sheet in the panel and the tooltip.

        Args:
            width: width in mm, 0 for the whole bed.
            height: height in mm, 0 for the whole bed.
            machine: MachineConfig giving the bed.
        """
        self.panel.show_sheet(width, height, machine)
        name = sheet_name(width, height) if width and height else tr("sheet.bed")
        self.setToolTip(tr("sheet.tip").format(name=name))
