"""Rulers of the canvas, at the top and left, graduated in mm (machine coordinates), with the cursor position
marked. Pulling from a ruler sets a guide (guides.py): vertical from the left ruler, horizontal from the top one,
as in Inkscape.
"""
from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QWidget

THICKNESS = 18
# Pas des graduations principales possibles (mm) : le plus petit qui laisse au moins MAJOR_MIN_PX entre deux.
MAJOR_STEPS = (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000)
MAJOR_MIN_PX = 60
CURSOR_COLOR = "#ff5050"


def major_step(px_per_mm):
    """Step (mm) of the numbered graduations for `px_per_mm` screen pixels per mm.

    Args:
        px_per_mm: screen pixels per mm.

    Returns:
        The step in mm between numbered graduations.
    """
    return next((s for s in MAJOR_STEPS if s * px_per_mm >= MAJOR_MIN_PX), MAJOR_STEPS[-1])


class Ruler(QWidget):
    """`canvas`: VectorCanvasView; `horizontal`: top ruler (X) or left one (Y)."""

    def __init__(self, canvas, horizontal, parent=None):
        super().__init__(parent)
        self.canvas = canvas
        self.horizontal = horizontal
        self.cursor_mm = None
        self._dragging = False
        if horizontal:
            self.setFixedHeight(THICKNESS)
        else:
            self.setFixedWidth(THICKNESS)
        self.setCursor(Qt.CursorShape.SplitVCursor if horizontal else Qt.CursorShape.SplitHCursor)
        canvas.view_changed.connect(self.update)
        canvas.cursor_moved.connect(self.show_cursor)

    def show_cursor(self, x_mm, y_mm):
        """Mark the cursor position on the ruler.

        Args:
            x_mm: X of the cursor in mm.
            y_mm: Y of the cursor in mm.
        """
        self.cursor_mm = x_mm if self.horizontal else y_mm
        self.update()

    def _to_px(self, value_mm):
        """Position (ruler pixels) of `value_mm`."""
        canvas = self.canvas
        origin = self.mapFromGlobal(canvas.viewport().mapToGlobal(QPoint(0, 0)))   # coin du canevas sur la règle
        point = canvas.viewportTransform().map(canvas.mm_to_scene(value_mm, value_mm))
        return point.x() + origin.x() if self.horizontal else point.y() + origin.y()

    def paintEvent(self, _event):
        """Draw the graduations and the cursor mark.

        Args:
            _event: Qt paint event.
        """
        painter = QPainter(self)
        palette = self.palette()
        painter.fillRect(self.rect(), palette.window())
        text = palette.windowText().color()
        painter.setPen(QPen(text, 1))
        length = self.width() if self.horizontal else self.height()
        a, b = self._to_px(0.0), self._to_px(1.0)
        px_per_mm = abs(b - a)
        if px_per_mm < 1e-6:
            return
        major = major_step(px_per_mm)
        minor = major / (4 if str(major)[0] == "2" else 5)
        # Valeurs (mm) visibles aux deux bouts de la règle.
        ends = sorted(((0 - a) / (b - a), (length - a) / (b - a)))
        value = int(ends[0] // minor) * minor
        font = painter.font()
        font.setPointSizeF(max(font.pointSizeF() - 2, 6))
        painter.setFont(font)
        while value <= ends[1]:
            pos = round(self._to_px(value))
            numbered = abs(value / major - round(value / major)) < 1e-6
            tick = THICKNESS * (0.6 if numbered else 0.25)
            if self.horizontal:
                painter.drawLine(pos, THICKNESS, pos, int(THICKNESS - tick))
                if numbered:
                    painter.drawText(pos + 2, 10, f"{value:g}")
            else:
                painter.drawLine(THICKNESS, pos, int(THICKNESS - tick), pos)
                if numbered:
                    painter.save()
                    painter.translate(10, pos - 2)
                    painter.rotate(-90)
                    painter.drawText(0, 0, f"{value:g}")
                    painter.restore()
            value += minor
        if self.cursor_mm is not None:
            pos = round(self._to_px(self.cursor_mm))
            painter.setPen(QPen(QColor(CURSOR_COLOR), 1))
            if self.horizontal:
                painter.drawLine(pos, 0, pos, THICKNESS)
            else:
                painter.drawLine(0, pos, THICKNESS, pos)

    # -- tirer un guide

    def _guide_value(self, global_pos):
        """(guide in mm under `global_pos`, above the canvas?)."""
        canvas = self.canvas
        view_pos = canvas.viewport().mapFromGlobal(global_pos)
        x, y = canvas.scene_to_mm(canvas.mapToScene(view_pos))
        inside = canvas.viewport().rect().contains(view_pos)
        return (y if self.horizontal else x), inside

    def mousePressEvent(self, event):
        """Start pulling a guide.

        Args:
            event: Qt mouse event.
        """
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            event.accept()

    def mouseMoveEvent(self, event):
        """Preview the guide being pulled.

        Args:
            event: Qt mouse event.
        """
        if not self._dragging:
            return
        value, inside = self._guide_value(event.globalPosition().toPoint())
        self.canvas.guides.show_preview("h" if self.horizontal else "v", value if inside else None)

    def mouseReleaseEvent(self, event):
        """Set the guide where it is released, if above the canvas.

        Args:
            event: Qt mouse event.
        """
        if not self._dragging:
            return
        self._dragging = False
        self.canvas.guides.show_preview("h", None)
        value, inside = self._guide_value(event.globalPosition().toPoint())
        if inside:
            self.canvas.document.add_guide("h" if self.horizontal else "v", value)

