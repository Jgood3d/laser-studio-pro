"""Framing of an image in the image zone of a library model (see vector/library_image.py).

`ImageFraming` shows the zone (its shape, the rest of the image darkened): the image is dragged with the mouse,
zoomed with the wheel (around the pointer) or the slider, a double click recentres. The visible part is exactly
the one which will be engraved: the computation is that of `library_image.crop_window`.
"""
import math
import os

from PyQt6.QtCore import QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen, QTransform
from PyQt6.QtWidgets import QHBoxLayout, QPushButton, QSizePolicy, QSlider, QVBoxLayout, QWidget

from laser_studio.plugin_api import library_image, tr

PREVIEW_MAX_PX = 700          # maximum side of the image kept for framing (import re-reads the file)
CANVAS_MAX = 340              # maximum size of the area shown, in pixels
SLIDER_STEPS = 100            # zoom slider: hundredths of a power of 2 (zoom 1 is at a quarter of the slider)


_REDUCED = {}                  # (file, date) -> (actual size, reduced QImage): a photo is only read once


def _reduced(path):
    """(real size in pixels, gray image reduced to PREVIEW_MAX_PX) of `path`, kept while the application runs:
    cropping again or reopening the sheet does not read a 4000 × 3000 photo again.

    Args:
        path: image file.

    Returns:
        The pair ((width, height) in pixels of the file, grayscale `QImage` reduced).
    """
    try:
        key = (path, os.path.getmtime(path))
    except OSError:
        key = (path, None)
    if key not in _REDUCED:
        picture = library_image.open_image(path)
        small = picture.copy()
        small.thumbnail((PREVIEW_MAX_PX, PREVIEW_MAX_PX))
        image = QImage(small.tobytes(), small.width, small.height, small.width, QImage.Format.Format_Grayscale8)
        _REDUCED.clear()          # a single photo kept: that of the open sheet
        _REDUCED[key] = (picture.size, image.copy())
    return _REDUCED[key]


class _Canvas(QWidget):
    changed = pyqtSignal()        # during a gesture
    committed = pyqtSignal()      # gesture finished (release, wheel, double-click)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._image = None            # QImage in greyscale (reduced)
        self._size = (1, 1)           # actual size of the image, in pixels
        self._shape = QPainterPath()  # shape of the area, in a square of side 1
        self._aspect = 1.0
        self.zoom, self.cx, self.cy = 1.0, 0.5, 0.5
        self._drag = None
        self.setMouseTracking(False)
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setToolTip(tr("library.image_hint"))

    def set_slot(self, shape, aspect):
        self._shape = shape
        self._aspect = aspect if aspect > 0 else 1.0
        self.setFixedHeight(round(CANVAS_MAX / max(1.0, self._aspect)) + 8)
        self.update()

    def set_image(self, path):
        self._size, self._image = _reduced(path)
        self.zoom, self.cx, self.cy = 1.0, 0.5, 0.5
        self.update()

    def clear(self):
        self._image = None
        self.update()

    def view(self):
        return self.zoom, self.cx, self.cy

    def set_view(self, zoom, cx, cy):
        self.zoom, self.cx, self.cy = zoom, cx, cy
        self._normalize()
        self.update()

    # -- geometry
    def _frame(self):
        """Rectangle of the zone in the widget (the proportions of the zone, centred)."""
        room = QRectF(self.rect()).adjusted(4, 4, -4, -4)
        width = min(room.width(), CANVAS_MAX, room.height() * self._aspect)
        height = width / self._aspect
        return QRectF(room.center().x() - width / 2, room.center().y() - height / 2, width, height)

    def _window(self):
        return library_image.crop_window(*self._size, self._aspect, self.zoom, self.cx, self.cy)

    def _normalize(self):
        """Bring the centre back within what the image allows (the window does not leave the image at zoom 1 or
        more).
        """
        self.zoom = min(library_image.MAX_ZOOM, max(library_image.MIN_ZOOM, self.zoom))
        left, top, width, height = self._window()
        self.cx = (left + width / 2) / self._size[0]
        self.cy = (top + height / 2) / self._size[1]

    # -- drawing
    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        frame = self._frame()
        painter.fillRect(self.rect(), self.palette().window())
        painter.fillRect(frame, QColor("white"))
        if self._image is None:
            painter.setPen(self.palette().text().color())
            painter.drawText(frame, Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, tr("library.image_none"))
            return
        left, top, width, height = self._window()
        k = frame.width() / width                                   # widget pixels per image pixel
        painter.save()
        painter.setClipRect(frame)
        painter.drawImage(QRectF(frame.left() - left * k, frame.top() - top * k, self._size[0] * k, self._size[1] * k),
                          self._image)
        painter.restore()
        shape = QTransform(frame.width(), 0, 0, frame.height(), frame.left(), frame.top()).map(self._shape)
        outside = QPainterPath()
        outside.addRect(frame)
        painter.fillPath(outside.subtracted(shape), QColor(0, 0, 0, 120))
        painter.setPen(QPen(QColor(255, 255, 255, 220), 1.5))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(shape)

    # -- gestures
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self._image is not None:
            self._drag = (event.position(), self.cx, self.cy)
            self.setCursor(Qt.CursorShape.ClosedHandCursor)

    def mouseMoveEvent(self, event):
        if self._drag is None:
            return
        start, cx, cy = self._drag
        frame = self._frame()
        _left, _top, width, height = self._window()
        k = frame.width() / width
        delta = event.position() - start
        self.cx = cx - delta.x() / k / self._size[0]               # dragging the image right = window to the left
        self.cy = cy - delta.y() / k / self._size[1]
        self._normalize()
        self.update()
        self.changed.emit()

    def mouseReleaseEvent(self, event):
        if self._drag is not None:
            self._drag = None
            self.setCursor(Qt.CursorShape.OpenHandCursor)
            self.committed.emit()

    def mouseDoubleClickEvent(self, event):
        if self._image is not None:
            self.set_view(1.0, 0.5, 0.5)
            self.changed.emit()
            self.committed.emit()

    def wheelEvent(self, event):
        if self._image is None:
            return
        steps = event.angleDelta().y() / 120.0
        if steps:
            self.zoom_at(self.zoom * 1.15 ** steps, event.position())
            self.committed.emit()
        event.accept()

    def zoom_at(self, zoom, point=None):
        """Zoom by `zoom` keeping the same point of the image under `point` (widget; None: the centre).

        Args:
            zoom: new zoom, kept within the limits of `library_image`.
            point: `QPointF` of the widget, None for the centre.
        """
        frame = self._frame()
        if point is None:
            point = frame.center()
        u = min(1.0, max(0.0, (point.x() - frame.left()) / frame.width()))
        v = min(1.0, max(0.0, (point.y() - frame.top()) / frame.height()))
        left, top, width, height = self._window()
        px, py = left + u * width, top + v * height                  # image point under the pointer
        self.zoom = min(library_image.MAX_ZOOM, max(library_image.MIN_ZOOM, zoom))
        _l, _t, new_w, new_h = self._window()
        self.cx = (px - u * new_w + new_w / 2) / self._size[0]
        self.cy = (py - v * new_h + new_h / 2) / self._size[1]
        self._normalize()
        self.update()
        self.changed.emit()


class ImageFraming(QWidget):
    """The zone and its controls: zoom slider, "Recentre"."""
    changed = pyqtSignal()
    committed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.canvas = _Canvas(self)
        self.slider = QSlider(Qt.Orientation.Horizontal, self)
        self.slider.setRange(round(math.log2(library_image.MIN_ZOOM) * SLIDER_STEPS),
                             round(math.log2(library_image.MAX_ZOOM) * SLIDER_STEPS))
        self.slider.setValue(0)
        self.slider.setToolTip(tr("library.image_zoom"))
        self.reset = QPushButton(tr("library.image_reset"), self)
        controls = QHBoxLayout()
        controls.addWidget(self.slider, 1)
        controls.addWidget(self.reset)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.canvas)
        layout.addLayout(controls)
        self.canvas.changed.connect(self._canvas_changed)
        self.canvas.committed.connect(self.committed)
        self.slider.valueChanged.connect(self._slider_moved)
        self.slider.sliderReleased.connect(self.committed)
        self.reset.clicked.connect(self._reset)

    def set_slot(self, shape, aspect):
        """Shape of the zone (QPainterPath in a square of side 1) and its proportions (width / height).

        Args:
            shape: `QPainterPath` of the zone.
            aspect: width / height of the zone.
        """
        self.canvas.set_slot(shape, aspect)

    def set_image(self, path, view=None):
        """Show `path`; `view`: (zoom, cx, cy) to take back, otherwise image filling the zone.

        Args:
            path: image file.
            view: (zoom, cx, cy) to restore, or None.
        """
        self.canvas.set_image(path)
        if view:
            self.canvas.set_view(*view)
        self._sync_slider()
        self.setVisible(True)

    def clear(self):
        """Remove the image and hide the widget."""
        self.canvas.clear()
        self.setVisible(False)

    def view(self):
        """(zoom, cx, cy) of the current framing.

        Returns:
            The tuple (zoom, cx, cy).
        """
        return self.canvas.view()

    def _sync_slider(self):
        self.slider.blockSignals(True)
        self.slider.setValue(round(math.log2(self.canvas.zoom) * SLIDER_STEPS))
        self.slider.blockSignals(False)

    def _canvas_changed(self):
        self._sync_slider()
        self.changed.emit()

    def _slider_moved(self, value):
        zoom = 2.0 ** (value / SLIDER_STEPS)
        if abs(math.log2(zoom) - math.log2(self.canvas.zoom)) * SLIDER_STEPS >= 0.5:      # not an echo of _sync_slider
            self.canvas.zoom_at(zoom)
            if not self.slider.isSliderDown():
                self.committed.emit()                                 # keyboard or click in the groove

    def _reset(self):
        self.canvas.set_view(1.0, 0.5, 0.5)
        self._sync_slider()
        self.changed.emit()
        self.committed.emit()
