"""Editing of a parametric sketch (SketchObject, vector/sketch.py) on the canvas, like node editing: double click on
the sketch to enter, Esc or Enter to leave.

- Free lines are blue; those the constraints hold entirely take the drawing colour (black on light background),
  as in Fusion. Constraints show as small signs (H, V, ∥, ⊥, =, midpoint, fixed point), dimensions in clear
  beside their line.
- A click chooses a point, a line or a circle (Shift: adds); dragging a point, a line or a circle moves it and
  the sketch is recomputed at each move, constraints held. A fixed point does not move.
- Constraints and dimensions are set on the selection from the keyboard (Shift + letter: the letters alone keep
  the drawing tools) or the right click: the view emits the command (canvas.command_requested,
  "sketch_horizontal"…), controllers/sketch_actions.py applies it. Double click on a dimension: modify it
  (canvas.sketch_dimension_requested).
- Drawing inside the sketch: the tools of SKETCH_TOOLS (line, rectangle, polygon, circle) remain usable; the
  drawn shape is not a new object, its lines join the sketch (absorb), attached to the touched points, with
  horizontal, vertical and perpendicular set automatically.
"""
import math

from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QFontMetricsF, QPen
from PyQt6.QtWidgets import QGraphicsItem

from laser_studio.models.vector_objects import ShapeObject, SketchObject
from laser_studio.ui.app.theme import theme_color
from laser_studio.vector import path_ops, sketch as sketch_model

FREE_COLOR = QColor("#3d8bfd")
CHOSEN_COLOR = QColor("#ff8c1a")
GLYPH_COLOR = QColor("#2fbf71")
DIMENSION_COLOR = QColor("#d6336c")
POINT_PX = 7.0
HIT_PX = 7.0
LABEL_OFFSET_PX = 14.0
GLYPHS = {"horizontal": "H", "vertical": "V", "parallel": "∥", "perpendicular": "⊥", "equal": "=",
          "midpoint": "◇", "fix": "⚓"}
# Touches des contraintes et des cotes, pendant l'édition d'un croquis : (touche, Maj enfoncée) -> commande de
# controllers/sketch_actions.py. Les contraintes demandent Maj : les lettres seules restent celles des outils (L trait,
# R rectangle, C cercle, P polygone, V sélection).
SHIFT = True
KEYS = {(Qt.Key.Key_H, SHIFT): "sketch_horizontal", (Qt.Key.Key_V, SHIFT): "sketch_vertical",
        (Qt.Key.Key_P, SHIFT): "sketch_parallel", (Qt.Key.Key_L, SHIFT): "sketch_perpendicular",
        (Qt.Key.Key_E, SHIFT): "sketch_equal", (Qt.Key.Key_M, SHIFT): "sketch_midpoint",
        (Qt.Key.Key_F, SHIFT): "sketch_fix", (Qt.Key.Key_D, False): "sketch_dimension",
        (Qt.Key.Key_Delete, False): "sketch_unconstrain", (Qt.Key.Key_Backspace, False): "sketch_unconstrain"}
# Outils qui dessinent dans le croquis ouvert (traits droits et cercles) ; un autre outil ferme le croquis.
SKETCH_TOOLS = ("polyline", "rect", "rect3", "polygon", "star", "circle", "circle2", "circle3", "measure")


def _pen(color, width):
    pen = QPen(color, width)
    pen.setCosmetic(True)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    return pen


class SketchOverlay(QGraphicsItem):
    """Drawing of the edited sketch, above everything, in scene coordinates; texts of fixed size on screen."""

    def __init__(self, editor):
        super().__init__()
        self.editor = editor
        self.setZValue(2500)
        self.setAcceptedMouseButtons(Qt.MouseButton.NoButton)
        self._rect = QRectF()
        self.zoom = None                # zoom de la vue au dernier calcul du cadre

    def update_shape(self, rect):
        """Frame recomputed (lines or zoom changed). Qt requires prepareGeometryChange before any change of the
        frame: without it, the index of the scene keeps the old one and crashes on drawing once the item is
        destroyed.

        Args:
            rect: QRectF of the lines of the sketch in the scene.
        """
        self.prepareGeometryChange()
        views = self.scene().views() if self.scene() is not None else []
        self.zoom = abs(views[0].transform().m11()) if views else 1.0
        m = 80 / max(self.zoom, 0.01)                # place des signes et des cotes autour des traits
        self._rect = rect.adjusted(-m, -m, m, m)
        self.update()

    def boundingRect(self):
        """Frame computed by update_shape.

        Returns:
            The frame as a QRectF.
        """
        return self._rect

    def paint(self, painter, option, widget=None):
        """Draw the lines, points, constraint signs and dimensions of the sketch.

        Args:
            painter: Qt painter.
            option: Qt style option.
            widget: widget being painted, or None.
        """
        editor = self.editor
        obj = editor.obj
        if obj is None:
            return
        sketch, state = obj.sketch, editor.state
        fixed_color = theme_color("canvas_selection", "#ffffff")      # comme le cadre de sélection (item.py)
        scene = editor.scene_point
        for k, (i, j) in enumerate(sketch["lines"]):
            chosen = ("l", k) in editor.chosen
            color = CHOSEN_COLOR if chosen else fixed_color if state.line_fixed(sketch, k) else FREE_COLOR
            painter.setPen(_pen(color, 3 if chosen else 2))
            painter.drawLine(scene(i), scene(j))
        for k, (center, radius) in enumerate(sketch["circles"]):
            chosen = ("c", k) in editor.chosen
            fixed = center in state.fixed_points and k in state.fixed_circles
            painter.setPen(_pen(CHOSEN_COLOR if chosen else fixed_color if fixed else FREE_COLOR, 3 if chosen else 2))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            c = scene(center)
            r = editor.scene_length(radius)
            painter.drawEllipse(c, r, r)
        for i in range(len(sketch["points"])):
            chosen = ("p", i) in editor.chosen
            color = CHOSEN_COLOR if chosen else fixed_color if i in state.fixed_points else FREE_COLOR
            painter.setPen(_pen(color, POINT_PX + (2 if chosen else 0)))
            painter.drawPoint(scene(i))
        # Signes et cotes : à taille fixe, dans le repère de l'écran.
        to_device = painter.worldTransform()
        painter.save()
        painter.resetTransform()
        font = QFont(painter.font())
        font.setPixelSize(12)
        font.setBold(True)
        painter.setFont(font)
        for text, at, color in editor.labels(to_device):
            painter.setPen(color)
            painter.drawText(at, text)
        painter.restore()


class SketchEditor:
    """`canvas`: VectorCanvasView. `active`: a sketch being edited (`obj_id`)."""

    def __init__(self, canvas):
        self.canvas = canvas
        self.active = False
        self.obj_id = None
        self.overlay = None
        self.chosen = set()             # {("p" | "l" | "c", indice)}
        self.state = sketch_model.Analysis()
        self._drag = None               # (croquis au départ, {point: (x, y) au départ}, point de départ croquis)
        self._moved = False
        canvas.document.objects_reset.connect(self._document_changed)
        canvas.document.objects_changed.connect(lambda _objects: self._document_changed())
        # Zoom changé (signal émis pendant le dessin : le cadre change juste après) : marge des cotes recalculée.
        canvas.view_changed.connect(lambda: QTimer.singleShot(0, self._view_changed))

    def _view_changed(self):
        if self.overlay is not None and self.overlay.zoom != abs(self.canvas.transform().m11()):
            self._update_overlay()

    # -- entrer / sortir

    @property
    def obj(self):
        """Edited sketch object, or None."""
        return self.canvas.document.object_by_id(self.obj_id) if self.active else None

    def enter(self, obj):
        """Start editing the sketch `obj`; False if it is not a sketch.

        Args:
            obj: sketch object to edit.

        Returns:
            False if it is not a sketch.
        """
        if not isinstance(obj, SketchObject):
            return False
        canvas = self.canvas
        canvas.set_draw_tool(None)
        if canvas.nodes.active:
            canvas.nodes.exit()
        self.exit()
        self.active, self.obj_id, self.chosen = True, obj.id, set()
        canvas.scene_obj.clearSelection()
        self.overlay = SketchOverlay(self)
        canvas.scene_obj.addItem(self.overlay)
        self.refresh()
        canvas.sketch_mode_changed.emit(True)
        return True

    def accepts(self, tool):
        """True if the tool `tool` draws inside the open sketch (None: mouse choice).

        Args:
            tool: name of a tool, None for the mouse.

        Returns:
            True if the tool works inside the open sketch.
        """
        return tool in (None, "select") or tool in SKETCH_TOOLS

    def exit(self):
        """Leave the sketch; left empty, it is removed."""
        if not self.active:
            return
        obj = self.obj
        if obj is not None and not obj.sketch["points"]:
            # Croquis neuf resté vide : retiré (sans étape d'annulation : celle de sa création le précède).
            self.canvas.document.remove(obj)
        if self.overlay is not None and self.overlay.scene() is not None:
            self.canvas.scene_obj.removeItem(self.overlay)
        self.overlay, self.active, self.obj_id, self.chosen, self._drag = None, False, None, set(), None
        self.canvas.sketch_mode_changed.emit(False)

    def escape(self):
        """Esc: first the choice is emptied, then the sketch is left."""
        if self.chosen:
            self.chosen = set()
            self.overlay.update()
        else:
            self.exit()

    def _document_changed(self):
        if not self.active or self._drag is not None:
            return
        if self.obj is None:
            self.exit()                  # croquis supprimé (ou annulé jusqu'avant sa création)
        else:
            self.refresh()

    def refresh(self):
        """Recompute the colours (degrees of freedom) and redraw; say the state in the bottom bar."""
        obj = self.obj
        if obj is None:
            return
        self.state = sketch_model.analyse(obj.sketch, self.canvas.document.parameters)
        self.chosen = {ref for ref in self.chosen if ref[1] < len(obj.sketch[{"p": "points", "l": "lines",
                                                                               "c": "circles"}[ref[0]]])}
        self._update_overlay()
        self.canvas.sketch_state_changed.emit(self.state.dof)

    def _update_overlay(self):
        obj = self.obj
        if self.overlay is None or obj is None:
            return
        points = [self.scene_point(i) for i in range(len(obj.sketch["points"]))]
        rect = QRectF()
        for p in points:
            rect = rect.united(QRectF(p, p))
        for center, radius in obj.sketch["circles"]:
            r = self.scene_length(radius)
            c = self.scene_point(center)
            rect = rect.united(QRectF(c.x() - r, c.y() - r, 2 * r, 2 * r))
        self.overlay.update_shape(rect)

    # -- repères

    def scene_point(self, i, sketch=None):
        """Scene position of the point `i` of the sketch.

        Args:
            i: index of the point.
            sketch: sketch data to read, None for that of the edited object.

        Returns:
            The scene position of the point.
        """
        obj = self.obj
        x, y = (sketch or obj.sketch)["points"][i]
        return self.canvas.mm_to_scene(*obj.sketch_to_world(x, y))

    def scene_length(self, mm):
        """Length in scene units of `mm` millimetres.

        Args:
            mm: length in mm.

        Returns:
            The length in scene units.
        """
        return mm * self.canvas.px_per_mm

    def _sketch_at(self, view_pos):
        x, y = self.canvas.scene_to_mm(self.canvas.mapToScene(view_pos))
        return self.obj.world_to_sketch(x, y)

    def labels(self, to_device):
        """[(text, screen position, colour)] of the constraint signs and dimensions; keeps the area of each
        dimension for the double click (`_dimension_boxes`).

        Args:
            to_device: transform from the scene to the screen.

        Returns:
            A list of (text, screen position, colour).
        """
        obj = self.obj
        sketch = obj.sketch
        params = self.canvas.document.parameters
        metrics = QFontMetricsF(QFont("", 12))
        out, self._dimension_boxes, stacked = [], [], {}

        def device(i):
            return to_device.map(self.scene_point(i))

        def beside(a, b, rank):
            """Position beside the middle of [a b], shifted by one notch per sign already set on this line.

            Args:
                a: one end of the line, screen point.
                b: other end.
                rank: number of signs already set on this line.

            Returns:
                The screen position of the sign.
            """
            mid = (a + b) / 2
            dx, dy = b.x() - a.x(), b.y() - a.y()
            length = math.hypot(dx, dy) or 1.0
            normal = QPointF(-dy / length, dx / length)
            return mid + normal * (LABEL_OFFSET_PX * (1 + rank))

        for n, c in enumerate(sketch["constraints"]):
            kind, refs = c["type"], c["refs"]
            if kind in sketch_model.DIMENSIONS:
                try:
                    value = sketch_model.evaluate(c["value"], params)
                    text = f"{value:.4g}" if _is_number(c["value"]) else f"{c['value']} = {value:.4g}"
                except sketch_model.ExpressionError:
                    text = f"{c['value']} ?"
                if kind == "diameter":
                    center, radius = sketch["circles"][refs[0][1]]
                    r = self.scene_length(radius) * abs(to_device.m11()) * 0.71       # en haut à droite du cercle
                    at = device(center) + QPointF(r + 6, -r - 6)
                    text = "⌀ " + text
                else:
                    i, j = sketch["lines"][refs[0][1]] if kind == "length" else (refs[0][1], refs[1][1])
                    key = ("l", refs[0][1]) if kind == "length" else ("d", i, j)
                    rank = stacked.get(key, 0)
                    stacked[key] = rank + 1
                    at = beside(device(i), device(j), -1 - rank)
                width = metrics.horizontalAdvance(text)
                at = at - QPointF(width / 2, -4)
                self._dimension_boxes.append((QRectF(at.x() - 3, at.y() - 14, width + 6, 18), n))
                out.append((text, at, DIMENSION_COLOR))
                continue
            glyph = GLYPHS.get(kind)
            for ref in refs:
                if ref[0] == "l":
                    i, j = sketch["lines"][ref[1]]
                    rank = stacked.get(("l", ref[1]), 0)
                    stacked[("l", ref[1])] = rank + 1
                    out.append((glyph, beside(device(i), device(j), rank) - QPointF(4, -5), GLYPH_COLOR))
                elif ref[0] == "p" and kind == "fix":
                    out.append((glyph, device(ref[1]) + QPointF(5, 14), GLYPH_COLOR))
        return out

    # -- souris

    def hit(self, view_pos):
        """Reference under `view_pos` (view): a point first, then a line, then a circle; None otherwise.

        Args:
            view_pos: QPoint in view coordinates.

        Returns:
            The reference ("p", "l" or "c", index) under the point, or None.
        """
        obj = self.obj
        sketch = obj.sketch
        to_view = self.canvas.mapFromScene
        pos = QPointF(view_pos)

        def view(i):
            return QPointF(to_view(self.scene_point(i)))

        for i in range(len(sketch["points"])):
            p = view(i)
            if math.hypot(p.x() - pos.x(), p.y() - pos.y()) <= HIT_PX:
                return ("p", i)
        for k, (i, j) in enumerate(sketch["lines"]):
            if _segment_distance(pos, view(i), view(j)) <= HIT_PX:
                return ("l", k)
        zoom = abs(self.canvas.transform().m11())
        for k, (center, radius) in enumerate(sketch["circles"]):
            c = view(center)
            if abs(math.hypot(c.x() - pos.x(), c.y() - pos.y()) - self.scene_length(radius) * zoom) <= HIT_PX:
                return ("c", k)
        return None

    def press(self, event):
        """Choose the clicked element (Shift: add) and start its drag.

        Args:
            event: Qt mouse event.
        """
        ref = self.hit(event.position().toPoint())
        shift = bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier)
        if ref is None:
            if not shift:
                self.chosen = set()
            self.overlay.update()
            return
        if shift:
            self.chosen ^= {ref}
        elif ref not in self.chosen:
            self.chosen = {ref}
        self.overlay.update()
        sketch = self.obj.sketch
        if ref[0] == "p":
            moved = [ref[1]]
        elif ref[0] == "l":
            moved = list(sketch["lines"][ref[1]])
        else:
            moved = [sketch["circles"][ref[1]][0]]
        self._drag = (sketch, {i: tuple(sketch["points"][i]) for i in moved},
                      self._sketch_at(event.position().toPoint()))
        self._moved = False
        self.canvas.push_undo_snapshot()

    def move(self, event):
        """Move the dragged element, the constraints held.

        Args:
            event: Qt mouse event.

        Returns:
            True if an element is being dragged.
        """
        if self._drag is None or not (event.buttons() & Qt.MouseButton.LeftButton):
            return False
        start_sketch, start_points, origin = self._drag
        x, y = self._sketch_at(event.position().toPoint())
        dx, dy = x - origin[0], y - origin[1]
        pinned = {i: (px + dx, py + dy) for i, (px, py) in start_points.items()}
        result = sketch_model.solve(start_sketch, self.canvas.document.parameters, pinned=pinned)
        if result.ok:                    # sinon : une contrainte l'interdit, le croquis reste à la dernière place
            obj = self.obj
            obj.sketch = result.sketch
            self._moved = True
            self.canvas.item_for(obj).refresh()
            self._update_overlay()
        return True

    def release(self, event):
        """End the drag.

        Args:
            event: Qt mouse event.
        """
        if self._drag is None:
            return
        self._drag = None
        obj = self.obj
        if self._moved:
            self.canvas.document.notify_changed([obj])
            self.refresh()
        else:
            self.canvas.document.drop_last_snapshot()        # un simple clic : rien à annuler

    def double_click(self, event):
        """Double click on a dimension: modify it. True if the event is taken (always, while editing).

        Args:
            event: Qt mouse event.

        Returns:
            True if the event is taken.
        """
        if not self.active or self.canvas.draw_tool:
            return False
        pos = QPointF(event.position().toPoint())
        for box, index in getattr(self, "_dimension_boxes", []):
            if box.contains(pos):
                self.canvas.sketch_dimension_requested.emit(index)
                break
        return True

    def key(self, event):
        """Constraint keys (KEYS): True if the key is taken.

        Args:
            event: Qt key event.

        Returns:
            True if the key is taken.
        """
        modifiers = event.modifiers() & ~Qt.KeyboardModifier.KeypadModifier
        if modifiers & ~Qt.KeyboardModifier.ShiftModifier:
            return False
        command = KEYS.get((event.key(), bool(modifiers & Qt.KeyboardModifier.ShiftModifier)))
        if command is None:
            return False
        self.canvas.command_requested.emit(command)
        return True

    def absorb(self, obj):
        """Shape `obj` (not in the document yet) drawn during editing: its straight lines and circles join the
        sketch (one undo step). False if it has curves: nothing is added, a message says so.

        Args:
            obj: drawn shape, not yet in the document.

        Returns:
            False if it has curves and was refused.
        """
        target = self.obj
        circle = isinstance(obj, ShapeObject) and obj.shape_type == "Ellipse" \
            and abs(obj.width_mm - obj.height_mm) < 1e-6
        polylines, closed, circles = [], [], []
        if circle:
            c = obj.world_path().boundingRect().center()
            x, y = target.world_to_sketch(c.x(), c.y())
            circles.append((x, y, obj.width_mm / 2))
        else:
            for sub in path_ops.world_subpaths(obj):
                if any(n.handle_in is not None or n.handle_out is not None for n in sub.nodes):
                    self.canvas.command_requested.emit("sketch_curves_refused")    # message du contrôleur
                    return False
                polylines.append([target.world_to_sketch(n.x, n.y) for n in sub.nodes])
                closed.append(sub.closed)
        merged = sketch_model.merge(target.sketch, polylines, closed, circles,
                                    angle_tol=sketch_model.DRAWN_AXIS_TOL_DEG)
        result = sketch_model.solve(merged, self.canvas.document.parameters)
        self.canvas.push_undo_snapshot()
        target.sketch = result.sketch if result.ok else merged
        self.canvas.document.notify_changed([target])
        return True

    def chosen_refs(self):
        """The choice, in a stable order: points, lines, circles.

        Returns:
            The chosen references, points first, then lines, then circles.
        """
        return sorted(self.chosen, key=lambda ref: ("plc".index(ref[0]), ref[1]))


def _is_number(text):
    try:
        float(str(text).replace(",", "."))
        return True
    except ValueError:
        return False


def _segment_distance(p, a, b):
    dx, dy = b.x() - a.x(), b.y() - a.y()
    length2 = dx * dx + dy * dy
    t = 0.0 if length2 == 0 else max(0.0, min(1.0, ((p.x() - a.x()) * dx + (p.y() - a.y()) * dy) / length2))
    return math.hypot(p.x() - (a.x() + t * dx), p.y() - (a.y() + t * dy))
