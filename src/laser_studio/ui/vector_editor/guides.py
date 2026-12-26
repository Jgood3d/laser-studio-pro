"""Guides of the canvas: vertical or horizontal help lines pulled from a ruler (rulers.py), or tilted (right click >
"Add a guide…"), which snap the drawing (tools/snapping.py). A guide is moved with the mouse; released off the
bed, it is removed; a double click on it lets one type its position and angle. Guides live in the document
(VectorDocument.guides, geometry in vector/guide_lines.py): saved in the project, never engraved.
"""
from PyQt6.QtCore import QLineF, Qt
from PyQt6.QtGui import QColor, QPen
from PyQt6.QtWidgets import QGraphicsLineItem

from laser_studio.vector import guide_lines

GUIDE_COLOR = "#00c8c8"
HIT_PX = 5


class GuideLines:
    """`canvas`: VectorCanvasView (document.guides, scene_to_mm / mm_to_scene)."""

    def __init__(self, canvas):
        self.canvas = canvas
        self.lines = []
        self.preview = None     # guide pulled from a ruler, not yet placed: (orientation, mm)
        self.dragged = None     # n° of the guide moved with the mouse
        canvas.document.guides_changed.connect(self.redraw)

    def _line(self, guide, dashed=False):
        canvas = self.canvas
        rect = canvas.sceneRect()
        if guide[0] == "a":
            left, top = canvas.scene_to_mm(rect.topLeft())
            right, bottom = canvas.scene_to_mm(rect.bottomRight())
            a, b = guide_lines.segment_in(guide, left, bottom, right, top)
            line = QGraphicsLineItem(QLineF(canvas.mm_to_scene(*a), canvas.mm_to_scene(*b)))
        else:
            point = canvas.mm_to_scene(guide[1], guide[1])
            line = QGraphicsLineItem(QLineF(point.x(), rect.top(), point.x(), rect.bottom()) if guide[0] == "v"
                                     else QLineF(rect.left(), point.y(), rect.right(), point.y()))
        pen = QPen(QColor(GUIDE_COLOR), 1, Qt.PenStyle.DashLine if dashed else Qt.PenStyle.SolidLine)
        pen.setCosmetic(True)
        line.setPen(pen)
        line.setZValue(1900)
        line.setAcceptedMouseButtons(Qt.MouseButton.NoButton)
        canvas.scene_obj.addItem(line)
        return line

    def redraw(self):
        """Draw the guide lines again from the document."""
        scene = self.canvas.scene_obj
        for line in self.lines:
            try:
                scene.removeItem(line)
            except RuntimeError:
                pass
        guides = list(self.canvas.document.guides)
        if self.preview is not None:
            guides.append(self.preview)
        self.lines = [self._line(guide, dashed=guide == self.preview) for guide in guides]

    def show_preview(self, orientation, value_mm):
        """Guide pulled from a ruler, followed as a dotted line until release (None: removed).

        Args:
            orientation: kind of guide, "v" or "h".
            value_mm: position of the guide in mm, None removes the preview.
        """
        self.preview = None if value_mm is None else (orientation, value_mm)
        self.redraw()

    def on_plate(self, scene_pos):
        """True if the scene position is on the bed.

        Args:
            scene_pos: point of the Qt scene.

        Returns:
            True if the point is on the bed.
        """
        return self.canvas.grid.bounds().contains(scene_pos)

    def at(self, view_pos):
        """Number of the guide under `view_pos` (view coordinates), or None.

        Args:
            view_pos: QPoint in view coordinates.

        Returns:
            The index of the guide in the document, or None.
        """
        canvas = self.canvas
        pos = canvas.scene_to_mm(canvas.mapToScene(view_pos))
        px_per_mm = canvas.px_per_mm * max(abs(canvas.transform().m11()), 1e-6)
        for index, guide in enumerate(canvas.document.guides):
            if guide_lines.project(guide, pos)[1] * px_per_mm <= HIT_PX:
                return index
        return None

    # -- drag a placed guide

    def press(self, event):
        """Start dragging the guide under the mouse; True if there is one.

        Args:
            event: Qt mouse event.

        Returns:
            True if a guide is now being dragged.
        """
        index = self.at(event.position().toPoint())
        if index is None:
            return False
        self.dragged = index
        event.accept()
        return True

    def move(self, event):
        """Move the dragged guide; True if a guide is being dragged.

        Args:
            event: Qt mouse event.

        Returns:
            True if a guide is being dragged.
        """
        if self.dragged is None:
            return False
        self.canvas.document.move_guide(self.dragged, self.canvas.scene_to_mm(
            self.canvas.mapToScene(event.position().toPoint())))
        event.accept()
        return True

    def release(self, event):
        """Drop the dragged guide (removed if off the bed); True if one was being dragged.

        Args:
            event: Qt mouse event.

        Returns:
            True if a guide was being dragged ; it is removed when dropped off the bed.
        """
        if self.dragged is None:
            return False
        index, self.dragged = self.dragged, None
        if not self.on_plate(self.canvas.mapToScene(event.position().toPoint())):
            self.canvas.document.remove_guide(index)            # given back to the ruler
        event.accept()
        return True

    def hover(self, event):
        """Move cursor above a guide; True if chosen here.

        Args:
            event: Qt mouse event.

        Returns:
            True if a guide is under the mouse and set the cursor.
        """
        index = self.at(event.position().toPoint())
        if index is None:
            return False
        kind = self.canvas.document.guides[index][0]
        self.canvas.viewport().setCursor({"v": Qt.CursorShape.SplitHCursor, "h": Qt.CursorShape.SplitVCursor}.get(
            kind, Qt.CursorShape.SizeAllCursor))
        return True
