"""Previews of the Qt page of Stencil Studio.

A computed image (stencil, rendering) in a `ZoomablePreview` of `plugin_ui` (zoom, wheel, drag, double
click), and the conversion of an RGB array to a QImage.

`ResultView` adds what is drawn on the stencil, as in the web page (`MB`, `GV`, `segDist`): hand placed
bridges (short line across a cut to keep; here they can also be moved) and low poly guides (vertices and
edges), as fractions of the image (0..1), as the computation receives them (`mbr`, `lpg`).
"""
import math

import numpy as np
from PyQt6.QtCore import QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QImage, QPainter, QPalette, QPen

from laser_studio.plugin_ui import ZoomablePreview, theme_color


def to_qimage(rgb):
    """Convert an RGB array to a QImage.

    Args:
        rgb: uint8 array (h, w, 3); extra channels are ignored.

    Returns:
        A QImage that does not depend on the array (copy).
    """
    rgb = np.ascontiguousarray(rgb[..., :3])
    h, w = rgb.shape[:2]
    return QImage(rgb.data, w, h, 3 * w, QImage.Format.Format_RGB888).copy()


class ImagePreview(ZoomablePreview):
    """Computed image, fitted in the area (zoom 1) on the preview background; waiting text without image."""

    def __init__(self, placeholder="", parent=None):
        super().__init__(parent)
        self.image = None
        self.placeholder = placeholder
        self.setMinimumSize(240, 200)

    def set_image(self, qimage):
        """Show an image.

        Args:
            qimage: Image to show.
        """
        self.image = qimage
        self.update()

    def clear(self):
        """Remove the image and show the waiting text."""
        self.image = None
        self.update()

    def image_rect(self):
        """Place of the image in the widget, with zoom and pan.

        Returns:
            The rectangle in px; an image must be set.
        """
        w, h = self.image.width(), self.image.height()
        s = min((self.width() - 16) / w, (self.height() - 16) / h) * self.zoom
        return QRectF((self.width() - w * s) / 2 + self.pan.x(), (self.height() - h * s) / 2 + self.pan.y(),
                      w * s, h * s)

    def paintEvent(self, _event):
        """Draw the image, or the waiting text.

        Args:
            _event: Paint event, unused.
        """
        painter = QPainter(self)
        painter.fillRect(self.rect(), theme_color("canvas", "#1a1d24"))
        if self.image is None:
            painter.setPen(self.palette().color(QPalette.ColorRole.PlaceholderText))
            painter.drawText(self.rect().adjusted(20, 20, -20, -20),
                             Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, self.placeholder)
            return
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, self.zoom < 2)
        painter.drawImage(self.image_rect(), self.image)


GUIDE_COLOR, BRIDGE_COLOR = QColor("#35d0ff"), QColor("#d83a3a")
CLICK_PX = 6                      # below this, a drag is a click
NEAR_PX = 10                      # distance (screen px) to grab a bridge or a guide


def segment_distance(p, s, w, h):
    """Distance in screen pixels from a point to a segment (`segDist`).

    Args:
        p: Point (x, y) in fractions of the image.
        s: Segment (x1, y1, x2, y2) in fractions of the image.
        w: Width of the displayed image in px.
        h: Height of the displayed image in px.

    Returns:
        The distance in px.
    """
    ax, ay, bx, by, px, py = s[0] * w, s[1] * h, s[2] * w, s[3] * h, p[0] * w, p[1] * h
    dx, dy = bx - ax, by - ay
    length = dx * dx + dy * dy or 1
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / length))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


class ResultView(ImagePreview):
    """Computed stencil, on which one draws.

    `mode` is "bridge", "guide" or None (zoom and drag only). Bridge: dragging in an empty place adds one;
    dragging a bridge moves it; a click on it removes it. Guide: a click adds a vertex (or removes the vertex or
    edge under the mouse), dragging adds an edge. The signal `edited` is emitted when bridges or guides change.
    """

    edited = pyqtSignal()

    def __init__(self, placeholder="", parent=None):
        super().__init__(placeholder, parent)
        self.mode = None
        self.show_guides = False
        self.bridges = []                # [[x1, y1, x2, y2]]
        self.guides = {"pts": [], "edges": []}
        self._trace = None               # [start, current point, moved bridge or None, bridges before]
        self.setMouseTracking(True)

    def _fraction(self, pos):
        r = self.image_rect()
        return (min(1.0, max(0.0, (pos.x() - r.x()) / r.width())), min(1.0, max(0.0, (pos.y() - r.y()) / r.height())))

    def _nearest_bridge(self, p):
        r = self.image_rect()
        near = [(segment_distance(p, s, r.width(), r.height()), i) for i, s in enumerate(self.bridges)]
        near = [n for n in near if n[0] < NEAR_PX]
        return min(near)[1] if near else None

    def paintEvent(self, event):
        """Draw the stencil, then the bridges, guides and the line being traced.

        Args:
            event: Paint event.
        """
        super().paintEvent(event)
        if self.image is None:
            return
        r = self.image_rect()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        def point(x, y):
            return QPointF(r.x() + x * r.width(), r.y() + y * r.height())
        if self.mode == "bridge":        # placed bridges: visible right away, before the next computation
            painter.setPen(QPen(BRIDGE_COLOR, 3, cap=Qt.PenCapStyle.RoundCap))
            for s in self.bridges:
                painter.drawLine(point(s[0], s[1]), point(s[2], s[3]))
        if self.show_guides:
            painter.setPen(QPen(GUIDE_COLOR, 2.5, cap=Qt.PenCapStyle.RoundCap))
            for s in self.guides["edges"]:
                painter.drawLine(point(s[0], s[1]), point(s[2], s[3]))
            painter.setBrush(GUIDE_COLOR)
            painter.setPen(QPen(Qt.GlobalColor.white, 1.5))
            for q in self.guides["pts"]:
                painter.drawEllipse(point(q[0], q[1]), 5, 5)
        if self._trace and self._trace[2] is None:
            guide = self.mode == "guide"
            painter.setPen(QPen(GUIDE_COLOR if guide else BRIDGE_COLOR, 2.5 if guide else 4,
                                Qt.PenStyle.DashLine if guide else Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            (ax, ay), (bx, by) = self._trace[0], self._trace[1]
            painter.drawLine(point(ax, ay), point(bx, by))

    def mousePressEvent(self, event):
        """Start tracing or moving a bridge or a guide.

        Args:
            event: Mouse event.
        """
        if self.mode is None or self.image is None or event.button() != Qt.MouseButton.LeftButton:
            super().mousePressEvent(event)
            return
        p = self._fraction(event.position())
        moved = self._nearest_bridge(p) if self.mode == "bridge" else None
        self._trace = [p, p, moved, [list(s) for s in self.bridges]]

    def mouseMoveEvent(self, event):
        """Follow the line being traced or the bridge being moved.

        Args:
            event: Mouse event.
        """
        if self._trace is None:
            super().mouseMoveEvent(event)
            self.setCursor(Qt.CursorShape.CrossCursor if self.mode else Qt.CursorShape.ArrowCursor)
            return
        p = self._fraction(event.position())
        self._trace[1] = p
        start, _p, moved, before = self._trace
        if moved is not None:            # moved bridge: it follows the mouse
            dx, dy = p[0] - start[0], p[1] - start[1]
            s = before[moved]
            self.bridges[moved] = [round(min(1.0, max(0.0, v + (dx if i % 2 == 0 else dy))), 4)
                                   for i, v in enumerate(s)]
        self.update()

    def mouseReleaseEvent(self, event):
        """Apply the click or the drag: add, move or remove a bridge, vertex or edge.

        Args:
            event: Mouse event.
        """
        if self._trace is None:
            super().mouseReleaseEvent(event)
            return
        (ax, ay), (bx, by), moved, before = self._trace
        self._trace = None
        r = self.image_rect()
        w, h = r.width(), r.height()
        click = math.hypot((bx - ax) * w, (by - ay) * h) < CLICK_PX
        f = lambda v: round(v, 4)                       # noqa: E731
        if self.mode == "bridge":
            if moved is not None and click:             # click on a bridge: removed
                self.bridges = [s for i, s in enumerate(before) if i != moved]
            elif moved is None and click:               # click in empty space: nothing
                self.update()
                return
            elif moved is None:
                self.bridges.append([f(ax), f(ay), f(bx), f(by)])
        else:
            if click:                                   # click: removes a vertex or an edge, otherwise places a vertex
                pts, edges = self.guides["pts"], self.guides["edges"]
                pi = next((i for i, q in enumerate(pts) if math.hypot((q[0] - ax) * w, (q[1] - ay) * h) < NEAR_PX),
                          None)
                ei = next((i for i, s in enumerate(edges) if segment_distance((ax, ay), s, w, h) < 8), None)
                if pi is not None:
                    del pts[pi]
                elif ei is not None:
                    del edges[ei]
                else:
                    pts.append([f(ax), f(ay)])
            else:
                self.guides["edges"].append([f(ax), f(ay), f(bx), f(by)])
        self.update()
        self.edited.emit()
