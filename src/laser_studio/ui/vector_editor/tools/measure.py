"""Measure tool: distance between two points (two clicks, or a pulled line), shown while pulling then kept as an
annotation (distance, ΔX, ΔY) until erased.
"""
import math

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QBrush, QColor, QPainterPath, QPen
from PyQt6.QtWidgets import QGraphicsSimpleTextItem

from laser_studio.i18n import tr
from laser_studio.ui.vector_editor.tools.base import CanvasTool
from laser_studio.ui.vector_editor.tools.dimensions import DimensionInput, polar_target

# Glissé minimal (pixels écran) pour qu'un relâchement termine la mesure.
DRAG_MIN_PX = 8


class MeasureTool(CanvasTool):
    """`canvas`: VectorCanvasView; `snap`: EndpointSnap; `pen()`: pen of the temporary line."""

    def __init__(self, canvas, snap, pen):
        super().__init__(canvas)
        self.snap = snap
        self._pen = pen
        self.p1 = None
        self.preview = None
        self.labels = []       # annotations persistantes jusqu'à nouvel outil
        self.last_length = None  # longueur (mm) de la dernière mesure : « Mettre à l'échelle d'après la mesure »
        self.text = None       # texte qui suit le trait pendant qu'on le tire
        self.press_px = None   # position écran du premier appui (pour reconnaître un glissé)
        self.fields = DimensionInput(["length", "angle"])   # longueur et angle tapés : le second point
        self.cursor = None

    # -- contrat des outils (tools/base.py)

    def in_progress(self):
        """True if a first point has been set.

        Returns:
            True if a first point has been set.
        """
        return self.p1 is not None

    def cancel(self):
        """Abandon the measure in progress."""
        self.clear_temp()

    def hint(self):
        """Hint of the measure tool.

        Returns:
            The translated hint of the current step.
        """
        return f"{tr('hint.measure_2')} {tr('hint.fields')}" if self.p1 is not None else tr("hint.measure_1")

    def commit(self):
        """Enter: typed length or angle, the measure ends at the point they give.

        Returns:
            True if the measure was ended at the typed length or angle, False otherwise.
        """
        if self.p1 is None or not self.fields.typed() or self.cursor is None:
            return False
        self.end(polar_target(self.canvas, self.p1, self.cursor, self.fields)[0])
        return True

    def undo_step(self):
        """Remove the last typed character, otherwise abandon the measure."""
        if self.fields.backspace():
            self._follow(self.cursor)
        else:
            self.cancel()

    def key(self, event):
        """Typed length and angle; True if the key is taken.

        Args:
            event: Qt key event.

        Returns:
            True if the key is taken.
        """
        if self.p1 is None:
            return False
        if event.key() == Qt.Key.Key_Tab:
            self.fields.tab()
        elif event.key() == Qt.Key.Key_Backtab:
            self.fields.tab(back=True)
        elif not (event.text() and self.fields.type(event.text())):
            return False
        self._follow(self.cursor)
        return True

    def clear_temp(self):
        """Forget the measure in progress."""
        self.p1 = None
        self.press_px = None
        self.cursor = None
        self.fields.reset()
        for attr in ("preview", "text"):
            item = getattr(self, attr)
            if item is not None:
                try:
                    self.canvas.scene_obj.removeItem(item)
                except RuntimeError:
                    pass
                setattr(self, attr, None)

    def clear_labels(self):
        """Remove the measure annotations from the canvas."""
        for it in self.labels:
            try:
                self.canvas.scene_obj.removeItem(it)
            except RuntimeError:
                pass
        self.labels = []
        self.last_length = None

    # -- événements

    def press(self, event):
        """Left click: first point, or end of the measure.

        Args:
            event: Qt mouse event.
        """
        canvas = self.canvas
        pt, snapped = self.snap.snap(canvas.mapToScene(event.position().toPoint()))
        if snapped:
            self.snap.show(pt)
        if self.p1 is None:
            self.p1 = self.cursor = pt
            self.press_px = event.position().toPoint()
            if self.preview is None:
                self.preview = canvas.scene_obj.addPath(QPainterPath(), self._pen())
                self.preview.setZValue(1000)
        else:
            self.end(polar_target(canvas, self.p1, pt, self.fields)[0])
        event.accept()

    def move(self, event):
        """Temporary line and distance to the cursor. Return True if the event is handled.

        Args:
            event: Qt mouse event.

        Returns:
            True if the event is handled.
        """
        if self.canvas.draw_tool != "measure" or self.p1 is None:
            return False
        self._follow(self.snap.follow(self.canvas.mapToScene(event.position().toPoint())))
        event.accept()
        return True

    def _follow(self, cursor):
        """Temporary line to the cursor (or to the point of the typed dimensions), and its measure beside it."""
        self.cursor = cursor
        if self.p1 is None or cursor is None:
            return
        end = polar_target(self.canvas, self.p1, cursor, self.fields)[0]
        if self.preview is not None:
            path = QPainterPath()
            path.moveTo(self.p1)
            path.lineTo(end)
            self.preview.setPath(path)
        self.update_text(self.p1, end)

    def release(self, event):
        """A pulled line (press, drag, release) ends on release. A plain click ends nothing: the second click gives
        the other end. Return True if the event is handled.

        Args:
            event: Qt mouse event.

        Returns:
            True if the event is handled.
        """
        if (event.button() != Qt.MouseButton.LeftButton or self.canvas.draw_tool != "measure"
                or self.p1 is None or self.press_px is None):
            return False
        released = event.position().toPoint()
        if (released - self.press_px).manhattanLength() < DRAG_MIN_PX:
            return False
        pt, _snapped = self.snap.snap(self.canvas.mapToScene(released))
        self.end(pt)
        event.accept()
        return True

    # -- annotations

    def label_text(self, p1_scene, p2_scene):
        """Text of a measure: distance, then ΔX / ΔY.

        Args:
            p1_scene: start of the measure, scene point.
            p2_scene: end of the measure.

        Returns:
            The distance in mm, followed by ΔX and ΔY when not zero.
        """
        x1, y1 = self.canvas.scene_to_mm(p1_scene)
        x2, y2 = self.canvas.scene_to_mm(p2_scene)
        dx, dy = x2 - x1, y2 - y1
        label = f"{math.hypot(dx, dy):.2f} mm"
        if abs(dx) > 0.01 or abs(dy) > 0.01:
            label += f"  (ΔX {dx:+.2f}  ΔY {dy:+.2f})"
        return label

    def place_text(self, text_item, p1_scene, p2_scene):
        """Constant size on screen; centred above the middle of the line, or to the right if it is almost vertical.

        Args:
            text_item: text item to place.
            p1_scene: start of the line, scene point.
            p2_scene: end of the line.
        """
        view_scale = max(abs(self.canvas.transform().m11()), 0.01)
        text_item.setScale(1.0 / view_scale)
        rect = text_item.boundingRect()
        w, h = rect.width() / view_scale, rect.height() / view_scale
        gap = 8.0 / view_scale
        mx, my = (p1_scene.x() + p2_scene.x()) / 2, (p1_scene.y() + p2_scene.y()) / 2
        if abs(p2_scene.y() - p1_scene.y()) > 2.0 * abs(p2_scene.x() - p1_scene.x()):
            text_item.setPos(mx + gap, my - h / 2)
        else:
            text_item.setPos(mx - w / 2, my - h - gap)

    def update_text(self, p1_scene, p2_scene):
        """Update (creating it if needed) the measure text which goes with the current line.

        Args:
            p1_scene: start of the line, scene point.
            p2_scene: end of the line.
        """
        if self.text is None:
            self.text = QGraphicsSimpleTextItem()
            self.text.setBrush(QBrush(QColor("#ffcc66")))
            self.text.setZValue(1501)
            self.canvas.scene_obj.addItem(self.text)
        self.text.setText(self.label_text(p1_scene, p2_scene))
        self.place_text(self.text, p1_scene, p2_scene)

    def end(self, p2_scene):
        """End the measure: the annotation stays shown, the temporary line and text disappear.

        Args:
            p2_scene: end of the measure, scene point.
        """
        p1_scene = self.p1
        self.clear_temp()
        self.snap.hide()
        if p1_scene is not None:
            self.finalize(p1_scene, p2_scene)

    def finalize(self, p1_scene, p2_scene):
        """Add a measure annotation (distance + ΔX / ΔY) on the canvas.

        Args:
            p1_scene: start of the measure, scene point.
            p2_scene: end of the measure.
        """
        scene = self.canvas.scene_obj
        path = QPainterPath()
        path.moveTo(p1_scene)
        path.lineTo(p2_scene)
        pen = QPen(QColor("#ffaa00"), 1.2, Qt.PenStyle.DashLine)
        pen.setCosmetic(True)
        line_item = scene.addPath(path, pen)
        line_item.setZValue(1500)
        text_item = QGraphicsSimpleTextItem(self.label_text(p1_scene, p2_scene))
        text_item.setBrush(QBrush(QColor("#ffcc66")))
        text_item.setZValue(1501)
        scene.addItem(text_item)
        self.place_text(text_item, p1_scene, p2_scene)
        self.labels.extend([line_item, text_item])
        x1, y1 = self.canvas.scene_to_mm(p1_scene)
        x2, y2 = self.canvas.scene_to_mm(p2_scene)
        self.last_length = math.hypot(x2 - x1, y2 - y1) or None
