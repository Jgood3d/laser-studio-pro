"""Laser view of the canvas: what the machine will do, over the drawing. Nothing is computed here; the controller
(controllers/laser_view.py) gives the sections and the problems, this layer draws them.

- each outline section followed by the laser, as a thin dotted line (compensated kerf, holding tabs removed: the
  tabs show as holes in the line);
- its number in cutting order and a direction arrow at its start;
- the objects with a problem circled in red, with the reason beside.
"""
import math

from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QBrush, QColor, QPainterPath, QPen, QPolygonF, QTransform
from PyQt6.QtWidgets import QGraphicsItem, QGraphicsPathItem, QGraphicsPolygonItem, QGraphicsSimpleTextItem

from laser_studio.i18n import tr

PATH_COLOR = "#ffb347"
ISSUE_COLOR = "#ff4d4d"
MAX_LABELS = 400            # beyond that, no more numbers (unreadable and slow)
ARROW_PX = 7
Z_VALUE = 1400


class LaserView:
    """`canvas`: VectorCanvasView."""

    def __init__(self, canvas):
        self.canvas = canvas
        self.items = []

    def clear(self):
        """Remove the items of the laser view from the scene."""
        scene = self.canvas.scene_obj
        for item in self.items:
            try:
                scene.removeItem(item)
            except RuntimeError:
                pass
        self.items = []

    def _to_scene(self):
        origin, unit = self.canvas.mm_to_scene(0, 0), self.canvas.mm_to_scene(1, 1)
        return QTransform(unit.x() - origin.x(), 0, 0, unit.y() - origin.y(), origin.x(), origin.y())

    def _add(self, item):
        item.setZValue(Z_VALUE)
        item.setAcceptedMouseButtons(Qt.MouseButton.NoButton)    # the mouse goes through: we click the objects
        self.canvas.scene_obj.addItem(item)
        self.items.append(item)
        return item

    def show(self, paths, issues):
        """`paths`: sections [(x, y)…] in mm, in execution order; `issues`: [(world QPainterPath, code)].

        Args:
            paths: sections, each a list of (x, y) points in mm, in execution order.
            issues: list of (QPainterPath in mm, problem code).
        """
        self.clear()
        to_scene = self._to_scene()
        pen = QPen(QColor(PATH_COLOR), 1.2, Qt.PenStyle.DashLine)
        pen.setCosmetic(True)
        outline = QPainterPath()
        for points in paths:
            outline.moveTo(*points[0])
            for x, y in points[1:]:
                outline.lineTo(x, y)
        item = self._add(QGraphicsPathItem(to_scene.map(outline)))
        item.setPen(pen)
        if len(paths) <= MAX_LABELS:
            for number, points in enumerate(paths, start=1):
                self._start_marks(to_scene, points, number)
        issue_pen = QPen(QColor(ISSUE_COLOR), 3)
        issue_pen.setCosmetic(True)
        for path, code in issues:
            mapped = to_scene.map(path)
            item = self._add(QGraphicsPathItem(mapped))
            item.setPen(issue_pen)
            box = mapped.boundingRect()
            self._label(QPointF(box.left(), box.top()), tr(f"check.{code}"), ISSUE_COLOR, above=True)

    def _start_marks(self, to_scene, points, number):
        """Number at the start of the section and arrow in the direction of the first segment."""
        start = to_scene.map(QPointF(*points[0]))
        nxt = next((to_scene.map(QPointF(*p)) for p in points[1:]
                    if math.hypot(p[0] - points[0][0], p[1] - points[0][1]) > 1e-6), None)
        self._label(start, str(number), PATH_COLOR)
        if nxt is None:
            return
        angle = math.degrees(math.atan2(nxt.y() - start.y(), nxt.x() - start.x()))
        arrow = QGraphicsPolygonItem(QPolygonF([QPointF(ARROW_PX, 0), QPointF(-ARROW_PX * 0.6, ARROW_PX * 0.6),
                                                QPointF(-ARROW_PX * 0.6, -ARROW_PX * 0.6)]))
        arrow.setBrush(QBrush(QColor(PATH_COLOR)))
        arrow.setPen(QPen(Qt.PenStyle.NoPen))
        arrow.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIgnoresTransformations)   # same size at any zoom
        arrow.setRotation(angle)
        arrow.setPos(start)
        self._add(arrow)

    def _label(self, pos, text, color, above=False):
        label = QGraphicsSimpleTextItem(text)
        label.setBrush(QBrush(QColor(color)))
        label.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIgnoresTransformations)
        label.setPos(pos)
        if above:
            label.setTransform(QTransform.fromTranslate(0, -label.boundingRect().height()))
        else:
            label.setTransform(QTransform.fromTranslate(4, 2))
        self._add(label)
