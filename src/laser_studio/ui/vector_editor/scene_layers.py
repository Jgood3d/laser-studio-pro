"""Backgrounds of the canvas scene, under the objects: the bed and its graduated grid (WorkAreaLayer), the camera
image laid on the bed (CameraLayer). Each owns its graphics items and knows how to replace or remove them; the
geometry comes from vector.work_area.WorkArea.

    grid = WorkAreaLayer(scene)
    grid.show(WorkArea(300, 200))        # bed, graduations, numbered marks
    camera = CameraLayer(scene)
    camera.show(image_bgr, 300, 200, area)   # rectified photo, at the scale of the bed of the camera
"""
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QImage, QPen, QPixmap, QTransform
from PyQt6.QtWidgets import QGraphicsPixmapItem, QGraphicsRectItem

from laser_studio.ui.app.theme import theme_color

# Stacking of backgrounds (objects are at 0 and above, see DocumentItems): bed, camera, secondary
# grid, main grid, figures.
Z_WORK_AREA = -100
Z_CAMERA = -97
Z_GRID_MINOR = -95
Z_GRID_MAJOR = -90
Z_LABELS = -80


def _cosmetic_pen(color):
    pen = QPen(color, 0)
    pen.setCosmetic(True)                  # same thickness on screen whatever the zoom
    return pen


class WorkAreaLayer:
    """Bed (frame) and graduated grid: secondary graduations, main ones numbered along the bottom and left edges,
    and the origin (bottom-left corner). Theme colours, read again at each show().
    """

    def __init__(self, scene):
        self.scene = scene
        self.items = []
        self.rect_item = None

    def show(self, area):
        """Replace the bed and the grid with those of `area` (WorkArea).

        Args:
            area: WorkArea to draw.
        """
        self.clear()
        rect = QRectF(0, 0, area.width_px, area.height_px)
        self.rect_item = QGraphicsRectItem(rect)
        pen = QPen(theme_color("canvas_edge", "#666666"), 1)
        pen.setCosmetic(True)
        self.rect_item.setPen(pen)
        self.rect_item.setZValue(Z_WORK_AREA)
        self.scene.addItem(self.rect_item)
        self._draw_grid(area)

    def clear(self):
        """Remove the bed and the grid from the scene."""
        for item in self.items + ([self.rect_item] if self.rect_item is not None else []):
            self.scene.removeItem(item)
        self.items, self.rect_item = [], None

    def bounds(self):
        """Rectangle of the bed in the scene, or a null rectangle before the first show().

        Returns:
            The rectangle of the bed in scene coordinates, null before the first `show()`.
        """
        return self.rect_item.sceneBoundingRect() if self.rect_item is not None else QRectF()

    def _draw_grid(self, area):
        grid, s, bottom = area.grid(), area.px_per_mm, area.height_px
        minor_pen = _cosmetic_pen(theme_color("canvas_minor", "#262626"))
        major_pen = _cosmetic_pen(theme_color("canvas_grid", "#333333"))
        label_color = theme_color("canvas_label", "#999999")
        for x in grid.minor_x:
            self._line(x * s, 0, x * s, bottom, minor_pen, Z_GRID_MINOR)
        for y in grid.minor_y:
            self._line(0, bottom - y * s, area.width_px, bottom - y * s, minor_pen, Z_GRID_MINOR)
        for x in grid.major_x:
            self._line(x * s, 0, x * s, bottom, major_pen, Z_GRID_MAJOR)
            self._label(f"{x:g}", label_color, x * s + 2, bottom - 16)
        for y in grid.major_y:
            screen_y = bottom - y * s
            self._line(0, screen_y, area.width_px, screen_y, major_pen, Z_GRID_MAJOR)
            self._label(f"{y:g}", label_color, 2, screen_y - 16)

    def _line(self, x1, y1, x2, y2, pen, z):
        line = self.scene.addLine(x1, y1, x2, y2, pen)
        line.setZValue(z)
        self.items.append(line)

    def _label(self, text, color, x, y):
        label = self.scene.addSimpleText(text)
        label.setBrush(color)
        label.setPos(x, y)
        label.setZValue(Z_LABELS)
        self.items.append(label)


class CameraLayer:
    """Camera image, already rectified on the bed (top of the image = Y max), laid under the grid and under the
    objects at the scale of the bed, to place what is engraved on the real material. The mouse goes through it:
    it hinders neither selection nor tools.
    """

    MIN_OPACITY = 0.05

    def __init__(self, scene):
        self.scene = scene
        self.item = None
        self._bed_h_mm = 0.0
        self.opacity = 0.7

    def show(self, image_bgr, bed_w_mm, bed_h_mm, area):
        """Lay `image_bgr` (BGR or grayscale, numpy) on the bed of `bed_w_mm` × `bed_h_mm` seen by the camera, in
        the coordinates of `area` (WorkArea); an empty image removes the previous one.

        Args:
            image_bgr: numpy image, BGR or grayscale ; None or empty only removes the previous one.
            bed_w_mm: bed width in mm.
            bed_h_mm: bed height in mm.
            area: WorkArea giving the scene coordinates.
        """
        import cv2   # here: OpenCV is only loaded on the first camera background
        import numpy as np
        self.clear()
        if image_bgr is None or getattr(image_bgr, "size", 0) == 0:
            return
        code = cv2.COLOR_GRAY2RGB if image_bgr.ndim == 2 else cv2.COLOR_BGR2RGB
        rgb = np.ascontiguousarray(cv2.cvtColor(image_bgr, code))
        h, w = rgb.shape[:2]
        qimg = QImage(rgb.data, w, h, 3 * w, QImage.Format.Format_RGB888).copy()
        item = QGraphicsPixmapItem(QPixmap.fromImage(qimg))
        item.setTransformationMode(Qt.TransformationMode.SmoothTransformation)
        s = area.px_per_mm
        item.setTransform(QTransform.fromScale(bed_w_mm * s / w, bed_h_mm * s / h))
        item.setZValue(Z_CAMERA)
        item.setOpacity(self.opacity)
        item.setAcceptedMouseButtons(Qt.MouseButton.NoButton)
        self.scene.addItem(item)
        self.item, self._bed_h_mm = item, bed_h_mm
        self.follow(area)

    def follow(self, area):
        """Put the image back on the bed when the canvas changes size: both keep the same lower left corner.

        Args:
            area: WorkArea giving the scene coordinates.
        """
        if self.item is not None:
            self.item.setPos(QPointF(*area.to_scene(0.0, self._bed_h_mm)))   # top left corner of the bed

    def clear(self):
        """Remove the camera image from the scene."""
        item, self.item = self.item, None
        if item is not None:
            try:
                self.scene.removeItem(item)
            except RuntimeError:                       # already destroyed with the scene
                pass

    def set_opacity(self, value):
        """Opacity of the image, from MIN_OPACITY to 1.

        Args:
            value: opacity, kept between `MIN_OPACITY` and 1.
        """
        self.opacity = max(self.MIN_OPACITY, min(1.0, float(value)))
        if self.item is not None:
            try:
                self.item.setOpacity(self.opacity)
            except RuntimeError:
                self.item = None
