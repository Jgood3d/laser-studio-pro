"""Mouse selection, in empty space, without tool: rubber band and lasso.

- Frame pulled from left to right: the objects entirely inside (blue frame); from right to left: those it touches
  (green frame), as in Fusion and AutoCAD. The frame itself is that of QGraphicsView.
- Alt + drag in empty space: freehand lasso, the objects entirely inside; Shift adds to the selection.
- Alt + click on an object, without moving it: choose the one below (then the next at each click, in a loop); Alt
  + drag stays the copy (tools/moving.py, which calls pick_below on release).
"""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QBrush, QColor, QPainterPath, QPalette, QPen, QPolygonF
from PyQt6.QtWidgets import QGraphicsView

WINDOW_COLOR = "#3d8bfd"      # cadre de gauche à droite : objets contenus
CROSSING_COLOR = "#2fbf71"    # de droite à gauche : objets touchés


class SelectionGestures:
    """`canvas`: VectorCanvasView."""

    def __init__(self, canvas):
        self.canvas = canvas
        self.lasso = None             # QGraphicsPathItem du lasso en cours
        self.points = []              # ses points, en coordonnées de la scène
        canvas.rubberBandChanged.connect(self._band_changed)

    # -- cadre

    def _band_changed(self, rect, start, end):
        if rect.isNull():
            return                    # cadre fini
        crossing = end.x() < start.x()
        mode = (Qt.ItemSelectionMode.IntersectsItemShape if crossing
                else Qt.ItemSelectionMode.ContainsItemShape)
        if mode == self.canvas.rubberBandSelectionMode():
            return
        self.canvas.setRubberBandSelectionMode(mode)
        viewport = self.canvas.viewport()
        palette = viewport.palette()
        palette.setColor(QPalette.ColorRole.Highlight, QColor(CROSSING_COLOR if crossing else WINDOW_COLOR))
        viewport.setPalette(palette)

    # -- lasso

    def press(self, event):
        """Alt + left click in empty space: start of the lasso. True if the event is taken.

        Args:
            event: Qt mouse event.

        Returns:
            True if the event is taken.
        """
        canvas = self.canvas
        if not (event.modifiers() & Qt.KeyboardModifier.AltModifier) \
                or canvas.object_at(event.position().toPoint()) is not None:
            return False
        self.points = [canvas.mapToScene(event.position().toPoint())]
        color = QColor(WINDOW_COLOR)
        pen = QPen(color, 1.5, Qt.PenStyle.DashLine)
        pen.setCosmetic(True)
        color.setAlphaF(0.12)
        self.lasso = canvas.scene_obj.addPath(QPainterPath(), pen, QBrush(color))
        self.lasso.setZValue(1500)
        canvas.setDragMode(QGraphicsView.DragMode.NoDrag)
        event.accept()
        return True

    def current_below(self, view_pos):
        """Topmost chosen item under `view_pos`, or None: to note before the click changes the selection.

        Args:
            view_pos: QPoint in view coordinates.

        Returns:
            The topmost selected item there, or None.
        """
        return next((item for item in self.canvas.objects_at(view_pos) if item.isSelected()), None)

    def pick_below(self, view_pos, current=None):
        """Choose alone, among the objects stacked under `view_pos`, the one below `current` (the first under the
        pointer if `current` is not there, in a loop). Return its item, or None without object.

        Args:
            view_pos: QPoint in view coordinates.
            current: item whose lower neighbour is wanted, None for the topmost.

        Returns:
            The newly selected item, or None without object there.
        """
        stack = self.canvas.objects_at(view_pos)
        if not stack:
            return None
        item = stack[(stack.index(current) + 1) % len(stack)] if current in stack else stack[0]
        self.canvas.scene_obj.clearSelection()
        item.setSelected(True)
        return item

    def move(self, event):
        """Extend the lasso; True if one is being drawn.

        Args:
            event: Qt mouse event.

        Returns:
            True if a lasso is being drawn.
        """
        if self.lasso is None:
            return False
        self.points.append(self.canvas.mapToScene(event.position().toPoint()))
        self.lasso.setPath(self._path())
        event.accept()
        return True

    def _path(self):
        """The closed lasso, in scene coordinates (keep the points: a QPainterPath reduced to its start is returned
        empty by the QGraphicsPathItem).

        Returns:
            The closed lasso as a QPainterPath in the scene.
        """
        path = QPainterPath()
        path.addPolygon(QPolygonF(self.points))
        path.closeSubpath()
        return path

    def release(self, event):
        """Finish the lasso and select the objects inside; True if one was being drawn.

        Args:
            event: Qt mouse event.

        Returns:
            True if a lasso was being drawn.
        """
        if self.lasso is None:
            return False
        canvas = self.canvas
        path = self._path()
        canvas.scene_obj.removeItem(self.lasso)
        self.lasso = None
        canvas.setDragMode(QGraphicsView.DragMode.RubberBandDrag)
        operation = (Qt.ItemSelectionOperation.AddToSelection if event.modifiers() & Qt.KeyboardModifier.ShiftModifier
                     else Qt.ItemSelectionOperation.ReplaceSelection)
        canvas.scene_obj.setSelectionArea(path, operation, Qt.ItemSelectionMode.ContainsItemShape,
                                          canvas.viewportTransform())
        event.accept()
        return True
