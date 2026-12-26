"""Curve and Line tools: a click sets a point, each following click adds one, Enter finishes the path (Backspace
removes the last point, Esc abandons it); a click on the first point closes the shape. The set points are shown
as in node editing (and the handles of a curve); the first turns blue, and the preview closes, when the cursor is
close enough to close the shape. Curve: a smoothed Bézier path passing through the points; Line: straight
segments. The tool stays active for the next path; outside the tool, Enter on the selected path opens its nodes,
to pull the handles. With Shift held, the segment from the previous point follows an angle multiple of 15°
(horizontal, vertical, 45°…); the magnetic grid and end snapping apply to the points, Ctrl cuts them. In the Line
tool, the A key switches between line and arc tangent to the previous segment for the next segments (like the
polylines of Fusion or AutoCAD). The path is an SvgPathObject; right click > "Fermer la forme" (close the shape)
links its last point to the first.
"""
from PyQt6.QtCore import QLineF, QPointF, Qt
from PyQt6.QtGui import QPainterPath, QPolygonF

from laser_studio.i18n import tr
from laser_studio.models.vector_objects import SvgPathObject
from laser_studio.ui.vector_editor.tools import modifiers
from laser_studio.ui.vector_editor.tools.base import CanvasTool
from laser_studio.ui.vector_editor.tools.dimensions import DimensionInput, DimensionLabel, polar_target
from laser_studio.ui.vector_editor.tools.node_edit import NodeOverlay
from laser_studio.vector import bezier_nodes, bezier_path

# Outils qui tracent point par point (les formes en 2 ou 3 clics sont dans drawing.py).
PATH_TOOLS = ("bezier", "polyline")
MIN_STEP_MM = 0.05          # un clic sur le point précédent (double-clic) n'ajoute rien
CLOSE_PX = 8                # un clic à moins de CLOSE_PX px (écran) du premier point ferme la forme


class PathDrawTool(CanvasTool):
    """`canvas`: VectorCanvasView; `snap`: EndpointSnap; `drawing`: DrawingTool (layer and preview pen)."""

    FINISH_ON_RIGHT_CLICK = True

    def __init__(self, canvas, snap, drawing):
        super().__init__(canvas)
        self.snap = snap
        self.drawing = drawing
        self.points = []            # points posés, en coordonnées de la scène
        self.preview_item = None
        self.overlay = None         # NodeOverlay : points posés, poignées d'une courbe
        self.fields = DimensionInput(["length", "angle"])   # longueur et angle tapés du segment suivant
        self.label = DimensionLabel(canvas)
        self.cursor = None          # dernier point visé (scène), accroche et Maj compris
        self.arc_mode = False       # Trait : les segments suivants sont des arcs tangents (touche A)
        self.arcs = set()           # indices des points atteints par un arc tangent

    @property
    def smooth(self):
        """True for the Curve tool, False for the Line tool."""
        return self.canvas.draw_tool == "bezier"

    def in_progress(self):
        """True if a point has been set.

        Returns:
            True if a point has been set.
        """
        return bool(self.points)

    def cancel(self):
        """Abandon the path being drawn."""
        if self.preview_item is not None:
            try:
                self.canvas.scene_obj.removeItem(self.preview_item)
            except RuntimeError:
                pass
            self.preview_item = None
        if self.overlay is not None:
            try:
                self.canvas.scene_obj.removeItem(self.overlay)
            except RuntimeError:
                pass
            self.overlay = None
        self.points = []
        self.arcs = set()
        self.arc_mode = False
        self.snap.hide()
        self.label.hide()
        self.fields.reset()
        self.cursor = None

    def press(self, event):
        """Left click (or double click): one more point; on the first point (at least 3 points set), the shape is
        closed and finished.

        Args:
            event: Qt mouse event.
        """
        if self._near_first(event):
            self.finish(closed=True)
            event.accept()
            return
        pt, snapped = self.snap.snap(self.canvas.mapToScene(event.position().toPoint()))
        if snapped:
            self.snap.show(pt)
        self._add_point(self._target(self._constrained(pt, event)))
        event.accept()

    def _target(self, cursor):
        """Targeted point: the cursor, or the end of the segment of typed length and angle."""
        if not self.points:
            return cursor
        return polar_target(self.canvas, self.points[-1], cursor, self.fields)[0]

    def _add_point(self, pt):
        if not self.points or self._far_enough(self.points[-1], pt):
            self.points.append(pt)
            if self.arc_mode and not self.smooth:
                self.arcs.add(len(self.points) - 1)
        self.fields.reset()
        self._show(self.points)
        self._show_label(pt)

    def _show_label(self, cursor):
        self.cursor = cursor
        if not self.points:
            return
        target, live = polar_target(self.canvas, self.points[-1], cursor, self.fields)
        x, y = self.canvas.scene_to_mm(target)
        self.label.show(cursor, f"{self.fields.display(live)}\nX {x:.1f}   Y {y:.1f}")

    def move(self, event):
        """Preview of the path up to the cursor; True if the event is handled.

        Args:
            event: Qt mouse event.

        Returns:
            True if the event is handled.
        """
        if not self.points:
            return False
        if self._near_first(event):
            self.snap.hide()
            self._show(self.points, closing=True)
        else:
            pt = self._constrained(self.snap.follow(self.canvas.mapToScene(event.position().toPoint())), event)
            self._show(self.points + [self._target(pt)])
            self._show_label(pt)
        event.accept()
        return True

    # -- contrat des outils (tools/base.py)

    def commit(self):
        """Enter: with a typed length or angle, the next point is set; otherwise (and on right click), the path is
        finished.

        Returns:
            False without any point, True otherwise.
        """
        if not self.points:
            return False
        if self.fields.typed() and self.cursor is not None:
            self._add_point(self._target(self.cursor))
            return True
        self.finish()
        return True

    def key(self, event):
        """Typed length and angle of the next segment; Tab goes from one to the other.

        Args:
            event: Qt key event.

        Returns:
            True if the key is taken.
        """
        if not self.points:
            return False
        if event.key() == Qt.Key.Key_A and not self.smooth and not event.modifiers():
            self.arc_mode = not self.arc_mode
            self.canvas.refresh_hint()
        elif event.key() == Qt.Key.Key_Tab:
            self.fields.tab()
        elif event.key() == Qt.Key.Key_Backtab:
            self.fields.tab(back=True)
        elif not (event.text() and self.fields.type(event.text())):
            return False
        self._refresh()
        return True

    def _refresh(self):
        if self.cursor is not None:
            self._show(self.points + [self._target(self.cursor)])
            self._show_label(self.cursor)

    def undo_step(self):
        """Backspace: the last typed character, otherwise the last set point."""
        if self.fields.backspace():
            self._refresh()
            return
        if self.points:
            self.points.pop()
            self.arcs.discard(len(self.points))
        if self.points:
            self._show(self.points)
        else:
            self.cancel()

    def hint(self):
        """Hint of the Curve or Line tool.

        Returns:
            The translated hint of the Curve or Line tool.
        """
        if not self.points:
            return tr("hint.path_1")
        arc = "" if self.smooth else " " + tr("hint.path_arc_on" if self.arc_mode else "hint.path_arc_off")
        return f"{tr('hint.path_2')} {tr('hint.fields')}{arc}"

    def _subpath(self, points, closing=False):
        """Subpath through `points` (x, y): smoothed curve, or lines and tangent arcs (Line); the point following
        the cursor, beyond the set points, takes the current mode.

        Args:
            points: list of (x, y) points.
            closing: True closes the subpath.

        Returns:
            The `bezier_nodes.Subpath`.
        """
        if self.smooth:
            sub = bezier_nodes.drawn_subpath(points, True)
        else:
            arcs = set(self.arcs)
            if self.arc_mode and len(points) > len(self.points):
                arcs.add(len(points) - 1)
            sub = bezier_nodes.polyline_with_arcs(points, arcs)
        if closing:
            bezier_nodes.close_subpaths([sub])
        return sub

    def finish(self, closed=False):
        """Path finished (closed if `closed`): added to the document (one undo step) and selected; the tool stays
        active.

        Args:
            closed: True closes the path.
        """
        canvas = self.canvas
        points = [canvas.scene_to_mm(p) for p in self.points]
        layer_id = self.drawing.default_layer_id()
        x0, y0 = points[0] if points else (0.0, 0.0)
        # Repère local du tracé : origine au 1er point, Y vers le bas (VectorObject.world_transform le retourne).
        sub = self._subpath([(x - x0, y0 - y) for x, y in points], closing=closed) if len(points) >= 2 else None
        self.cancel()
        if sub is None or not layer_id:
            return
        obj = SvgPathObject(bezier_path.subpaths_to_path([sub]), source_tag="path", layer_id=layer_id,
                            x_mm=x0, y_mm=y0)
        canvas.add_drawn(obj)

    def _far_enough(self, a, b):
        (ax, ay), (bx, by) = self.canvas.scene_to_mm(a), self.canvas.scene_to_mm(b)
        return abs(ax - bx) > MIN_STEP_MM or abs(ay - by) > MIN_STEP_MM

    def _constrained(self, pt, event):
        """Shift held: `pt` rotated around the previous point to the closest multiple of 15°."""
        if not self.points or not modifiers.shift(event):
            return pt
        return modifiers.snap_angle(self.points[-1], pt)

    def _near_first(self, event):
        """Is the cursor on the first point, with enough points set to close the shape?"""
        if len(self.points) < 3:
            return False
        first = self.canvas.mapFromScene(self.points[0])
        return (event.position().toPoint() - first).manhattanLength() <= CLOSE_PX

    def _show(self, points, closing=False):
        """Preview of the path through `points` (closed if `closing`), with the set points and the handles of a
        curve.

        Args:
            points: scene points of the preview.
            closing: True shows it closed.
        """
        scene = self.canvas.scene_obj
        if self.preview_item is None:
            self.preview_item = scene.addPath(QPainterPath(), self.drawing.preview_pen())
            self.preview_item.setZValue(1000)
            self.overlay = NodeOverlay(None)
            self.overlay.setZValue(1001)
            scene.addItem(self.overlay)
        # Le lissage ne dépend pas de l'échelle : il est calculé directement sur les points de la scène.
        sub = self._subpath([(p.x(), p.y()) for p in points], closing)
        self.preview_item.setPath(bezier_path.subpaths_to_path([sub]))
        # Points posés, sans celui qui suit le curseur (un arc ajoute des nœuds entre deux points posés).
        placed = (sub.nodes[:len(self.points)] if self.smooth else
                  [bezier_nodes.Node(p.x(), p.y()) for p in self.points])
        overlay = self.overlay
        overlay.chosen = QPolygonF([QPointF(placed[0].x, placed[0].y)] if closing else [])
        overlay.nodes = QPolygonF([QPointF(n.x, n.y) for n in placed[1 if closing else 0:]])
        handles = [(n, h) for n in placed for h in (n.handle_in, n.handle_out) if h is not None]
        overlay.handles = QPolygonF([QPointF(*h) for _n, h in handles])
        overlay.lines = [QLineF(n.x, n.y, *h) for n, h in handles]
        overlay.update_points()
