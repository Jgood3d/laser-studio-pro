"""Mouse drawing tools: rectangle, polygon, star, circle, arc, ellipse, slot (lines and curves point by point are in
path_draw.py). Each button has several modes (TOOL_VARIANTS), chosen in its menu or by typing its letter again.

- Rectangle ("rect") and ellipse: from one corner of the frame to the other; Shift: a square, a circle; Alt: from
  the centre. A single click and drag, or two clicks.
- 3 point rectangle ("rect3", tilted): base in two clicks, then pulled (or typed) depth; Shift: base in 15°
  steps, then a square. Slot ("slot"): the two centres, then the width.
- Circle and polygon, star (from the centre to the edge, or a vertex, which follows the cursor; Shift: in 15°
  steps; Alt: from an edge); 2 point circle ("circle2"): the diameter between the two points.
- 3 point circle ("circle3") and 3 point arc ("arc3"): two points, then a third through which the circle or arc
  passes. Common keys: tools/modifiers.py.

While drawing, the final shape is shown (filled with the layer colour, in red if it leaves the bed) with its
dimensions beside the cursor. Typing a number fills the active dimension (tools/dimensions.py), Tab or "x" moves
to the next, Enter applies: "30x20" then Enter after the first point makes a rectangle or ellipse of 30 × 20 mm;
"30" alone, the base of a rectangle (then its depth) or a circle.
"""
import math

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QBrush, QColor, QPainterPath, QPen, QPolygonF, QTransform

from laser_studio.i18n import tr
from laser_studio.models.vector_objects import ShapeObject, SvgPathObject
from laser_studio.ui.vector_editor.tools import modifiers
from laser_studio.ui.vector_editor.tools.base import CanvasTool
from laser_studio.ui.vector_editor.tools.dimensions import DimensionInput, DimensionLabel

# Outils qui tracent une forme (la mesure est à part, voir measure.py).
SHAPE_TOOLS = ("rect", "rect3", "slot", "polygon", "star", "spiral", "circle", "circle2", "circle3", "arc3",
               "ellipse")
# Modes de chaque bouton de la barre : le premier est celui de sa lettre ; la retaper passe au suivant.
TOOL_VARIANTS = {"rect": ("rect", "rect3", "slot"), "polygon": ("polygon", "star", "spiral"),
                 "circle": ("circle", "circle2", "circle3", "arc3"),
                 # retouches : tools/modify.py
                 "trim": ("trim", "extend", "fillet", "chamfer", "offset", "tab", "region")}
# Formes d'un seul geste (clic-glisser), celles d'un cadre (coin à coin), celles tracées depuis leur centre, et
# celles en trois points (deux clics, puis un troisième point).
ONE_GESTURE = ("rect", "polygon", "star", "spiral", "circle", "circle2", "ellipse")
FRAME_TOOLS = ("rect", "ellipse")
CENTERED = ("polygon", "star", "spiral", "circle", "circle2")
THREE_POINTS = ("rect3", "slot", "circle3", "arc3")
DEFAULT_SIDES = 6
DEFAULT_BRANCHES = 5
DEFAULT_TURNS = 4
OUTSIDE_COLOR = QColor("#ff4040")       # aperçu d'une forme qui sort du plateau
PREVIEW_FILL_ALPHA = 60                 # remplissage de l'aperçu, couleur du calque


def regular_polygon(cx, cy, radius, layer_id, sides=DEFAULT_SIDES, rotation_deg=0.0):
    """Regular polygon of centre (cx, cy) mm, inscribed in a circle of radius `radius`; a vertex at the top, rotated
    by `rotation_deg` (trigonometric direction) around the centre.

    Args:
        cx: centre X in mm.
        cy: centre Y in mm.
        radius: radius of the circumscribed circle in mm.
        layer_id: layer of the object.
        sides: number of sides.
        rotation_deg: rotation around the centre in degrees, trigonometric direction.

    Returns:
        The polygon as a ShapeObject.
    """
    angles = [-math.pi / 2 + 2 * math.pi * i / sides for i in range(sides)]
    # Le coin bas-gauche de l'objet est celui de l'encombrement du polygone (voir ShapeObject.local_path).
    left = min(radius * math.cos(a) for a in angles)
    bottom = max(radius * math.sin(a) for a in angles)
    # L'objet tourne autour de son origine (x_mm, y_mm) : elle est placée pour que le centre reste en (cx, cy).
    vx, vy = -left, bottom
    t = math.radians(rotation_deg)
    x0 = cx - (vx * math.cos(t) - vy * math.sin(t))
    y0 = cy - (vx * math.sin(t) + vy * math.cos(t))
    return ShapeObject(shape_type=ShapeObject.POLYGON, width_mm=2 * radius, height_mm=2 * radius, sides=sides,
                       layer_id=layer_id, x_mm=x0, y_mm=y0, rotation_deg=rotation_deg)


def regular_star(cx, cy, radius, layer_id, branches=DEFAULT_BRANCHES, rotation_deg=0.0, inner_ratio=0.5):
    """Star of centre (cx, cy) mm and outer radius `radius`, a point at the top, rotated by `rotation_deg` around
    the centre.

    Args:
        cx: centre X in mm.
        cy: centre Y in mm.
        radius: outer radius in mm.
        layer_id: layer of the object.
        branches: number of points of the star.
        rotation_deg: rotation around the centre in degrees.
        inner_ratio: inner radius divided by the outer one.

    Returns:
        The star as a ShapeObject.
    """
    shape = ShapeObject(shape_type=ShapeObject.STAR, width_mm=2 * radius, height_mm=2 * radius, sides=branches,
                        inner_ratio=inner_ratio, layer_id=layer_id, rotation_deg=rotation_deg)
    _center_on(shape, cx, cy)
    return shape


def spiral(cx, cy, radius, layer_id, turns=DEFAULT_TURNS, rotation_deg=0.0):
    """Archimedean spiral of centre (cx, cy) mm, outer radius `radius`, in `turns` turns.

    Args:
        cx: centre X in mm.
        cy: centre Y in mm.
        radius: outer radius in mm.
        layer_id: layer of the object.
        turns: number of turns.
        rotation_deg: rotation around the centre in degrees.

    Returns:
        The spiral as a ShapeObject.
    """
    shape = ShapeObject(shape_type=ShapeObject.SPIRAL, width_mm=2 * radius, height_mm=2 * radius, sides=turns,
                        layer_id=layer_id, rotation_deg=rotation_deg)
    _center_on(shape, cx, cy)
    return shape


def _center_on(shape, cx, cy):
    """Place `shape` (polygon, star, spiral) so that the point (0, 0) of its vertices (their centre) is at (cx, cy)
    mm, its rotation included: the object turns around its origin, bottom-left corner of the bounding box of its
    vertices.

    Args:
        shape: ShapeObject polygon, star or spiral, moved in place.
        cx: centre X in mm.
        cy: centre Y in mm.
    """
    vertices = shape.vertices()
    vx, vy = -min(x for x, _y in vertices), max(y for _x, y in vertices)
    t = math.radians(shape.rotation_deg)
    shape.x_mm = cx - (vx * math.cos(t) - vy * math.sin(t))
    shape.y_mm = cy - (vx * math.sin(t) + vy * math.cos(t))


def circle_through(a, b, c):
    """(cx, cy, radius) of the circle through the points a, b, c (mm), or None if they are aligned.

    Args:
        a: first point (x, y) in mm.
        b: second point.
        c: third point.

    Returns:
        The tuple (cx, cy, radius) in mm, or None if the points are aligned.
    """
    (ax, ay), (bx, by), (cx, cy) = a, b, c
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-9:
        return None
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    return ux, uy, math.hypot(ax - ux, ay - uy)


def arc_points(start, end, through):
    """Circular arc from `start` to `end` through `through` (mm): [(start, control 1, control 2, end)] as cubic
    Bézier curves of 90° at most, or None if the three points are aligned.

    Args:
        start: start of the arc (x, y) in mm.
        end: end of the arc.
        through: point the arc passes through.

    Returns:
        A list of cubic Bézier curves (start, control 1, control 2, end), or None if the points are
        aligned.
    """
    circle = circle_through(start, end, through)
    if circle is None:
        return None
    cx, cy, r = circle
    a0 = math.atan2(start[1] - cy, start[0] - cx)
    a1 = math.atan2(end[1] - cy, end[0] - cx)
    ap = math.atan2(through[1] - cy, through[0] - cx)
    ccw = (a1 - a0) % (2 * math.pi)
    sweep = ccw if (ap - a0) % (2 * math.pi) < ccw else ccw - 2 * math.pi
    pieces = max(1, math.ceil(abs(sweep) / (math.pi / 2) - 1e-9))
    step = sweep / pieces
    k = 4 / 3 * math.tan(step / 4)
    curves = []
    for i in range(pieces):
        t0, t1 = a0 + step * i, a0 + step * (i + 1)
        p0 = (cx + r * math.cos(t0), cy + r * math.sin(t0))
        p3 = (cx + r * math.cos(t1), cy + r * math.sin(t1))
        c1 = (p0[0] - k * r * math.sin(t0), p0[1] + k * r * math.cos(t0))
        c2 = (p3[0] + k * r * math.sin(t1), p3[1] - k * r * math.cos(t1))
        curves.append((p0, c1, c2, p3))
    return curves


def square_end(start, end):
    """Point `end` brought back so that the frame (start, end) is a square, on the side of the cursor (ellipse +
    Shift).

    Args:
        start: fixed corner, scene point.
        end: cursor, scene point.

    Returns:
        The end point that makes the frame a square.
    """
    dx, dy = end.x() - start.x(), end.y() - start.y()
    side = max(abs(dx), abs(dy))
    return QPointF(start.x() + math.copysign(side, dx), start.y() + math.copysign(side, dy))


def _unit(dx, dy, default=(1.0, 0.0)):
    length = math.hypot(dx, dy)
    return (dx / length, dy / length) if length > 1e-9 else default


class DrawingTool(CanvasTool):
    """`canvas`: VectorCanvasView (its active tool: canvas.draw_tool); `snap`: EndpointSnap."""

    def __init__(self, canvas, snap):
        super().__init__(canvas)
        self.snap = snap
        self.layer_id = None            # calque des formes dessinées (None : calque SVG par défaut)
        self.start_scene = None
        self.preview_item = None
        self.last_cursor_scene = None
        # Étapes : None → "p1" (premier point posé) → "p2" (rectangle : base posée, profondeur à donner).
        self.phase = None
        self.base_p1 = None
        self.base_p2 = None
        self.depth_pressed = False      # rectangle : bouton enfoncé à l'étape de la profondeur
        # Cercle / ellipse d'un seul geste : bouton enfoncé depuis le 1er point (clic-glisser), position du
        # clic à l'écran pour distinguer un simple clic (2 clics) d'un glissé.
        self.pressed = False
        self.press_screen = None
        self.square = False             # Maj : carré, cercle, angle par pas
        self.from_center = False        # Alt : ellipse depuis son centre, cercle et polygone depuis un bord
        self.fields = DimensionInput()
        self.label = DimensionLabel(canvas)

    @property
    def tool(self):
        """Active drawing tool of the canvas."""
        return self.canvas.draw_tool

    # -- contrat des outils (tools/base.py)

    def in_progress(self):
        """True if a shape is started (Esc cancels it instead of leaving the tool).

        Returns:
            True if a shape is started.
        """
        return self.phase is not None

    def cancel(self):
        """Abandon the shape being drawn."""
        self.cancel_preview()

    def commit(self):
        """Enter: the typed dimensions are applied (shape created, or base of the rectangle set); without typed
        dimension, nothing (the gesture goes on).

        Returns:
            True if the typed dimensions were applied, False without gesture or typed dimension.
        """
        if self.phase is None or not self.fields.typed():
            return False
        cursor = self.last_cursor_scene or self.start_scene
        if self.phase == "p2":
            self._finish_three(cursor)
        elif self.tool in THREE_POINTS and self.fields.value(1) is None:
            self._set_base(self._base_end(cursor))
        else:
            self._finish(cursor)
        return True

    def undo_step(self):
        """Backspace: the last typed character; without input, the previous step (the base of a rectangle is to be
        placed again, a first point is abandoned).
        """
        if self.fields.backspace():
            self._refresh()
        elif self.phase == "p2":
            start = self.base_p1
            self.cancel_preview()
            self._start(start)
        else:
            self.cancel_preview()

    def key(self, event):
        """Typed dimensions: digits, units and calculations in the active dimension, Tab (Shift+Tab) to change
        dimension.

        Args:
            event: Qt key event.

        Returns:
            True if the key was used by the dimensions.
        """
        if self.phase is None or self.tool not in SHAPE_TOOLS:
            return False
        if event.key() == Qt.Key.Key_Tab:
            self.fields.tab()
        elif event.key() == Qt.Key.Key_Backtab:
            self.fields.tab(back=True)
        elif not (event.text() and self.fields.type(event.text())):
            return False
        self._refresh()
        return True

    def hint(self):
        """Hint of the shape tool, according to the step.

        Returns:
            The translated hint of the current step, "" without shape tool.
        """
        tool = self.tool
        if tool not in SHAPE_TOOLS:
            return ""
        step = 1 if self.phase is None else 3 if self.phase == "p2" else 2
        text = tr(f"hint.{tool}_{step}")
        return text if self.phase is None else f"{text} {tr('hint.fields')}"

    # -- état

    def cancel_preview(self):
        """Remove the preview of the shape."""
        if self.preview_item is not None:
            try:
                self.canvas.scene_obj.removeItem(self.preview_item)
            except RuntimeError:
                pass
            self.preview_item = None
        self.snap.hide()
        self.label.hide()
        self.start_scene = None
        self.last_cursor_scene = None
        self.base_p1 = None
        self.base_p2 = None
        self.phase = None
        self.depth_pressed = False
        self.pressed = False
        self.press_screen = None
        self.fields.reset([])

    def default_layer_id(self):
        """Layer of the drawn shapes: the chosen one, otherwise the default SVG layer.

        Returns:
            The layer of the drawn shapes, or None if there is no layer.
        """
        if self.layer_id:
            return self.layer_id
        layers = self.canvas.layer_manager
        layer = layers.default_svg_layer()
        return layer.id if layer else (layers.layers[0].id if layers.layers else None)

    def _layer_color(self):
        layer = self.canvas.layer_manager.get(self.default_layer_id())
        return QColor(layer.color) if layer else QColor("#00aaff")

    def preview_pen(self, color=None):
        """Dashed pen of the preview, in `color` or the layer colour.

        Args:
            color: QColor of the pen, None for the layer colour.

        Returns:
            The dashed cosmetic QPen.
        """
        pen = QPen(color or self._layer_color(), 1.5, Qt.PenStyle.DashLine)
        pen.setCosmetic(True)
        return pen

    def _show_preview(self, path, filled=True):
        """Preview of the final shape: dotted line and light fill of the layer colour; in red if it leaves the bed."""
        if self.preview_item is None:
            self.preview_item = self.canvas.scene_obj.addPath(QPainterPath(), self.preview_pen())
            self.preview_item.setZValue(1000)
        outside = not self.canvas.grid.bounds().adjusted(-0.01, -0.01, 0.01, 0.01).contains(path.boundingRect())
        color = OUTSIDE_COLOR if outside else self._layer_color()
        fill = QColor(color)
        fill.setAlpha(PREVIEW_FILL_ALPHA)
        self.preview_item.setPen(self.preview_pen(color))
        self.preview_item.setBrush(QBrush(fill) if filled else QBrush(Qt.BrushStyle.NoBrush))
        self.preview_item.setPath(path)

    def _add(self, obj):
        """Shape finished: one undo step, added to the document and selected (canvas.add_drawn)."""
        self.canvas.add_drawn(obj)

    # -- repères

    def _to_scene(self):
        """Transformation from machine coordinates (mm) to the scene."""
        o, ex, ey = self._scene(0, 0), self._scene(1, 0), self._scene(0, 1)
        return QTransform(ex.x() - o.x(), ex.y() - o.y(), ey.x() - o.x(), ey.y() - o.y(), o.x(), o.y())

    def _mm(self, point):
        return self.canvas.scene_to_mm(point)

    def _scene(self, x_mm, y_mm):
        return self.canvas.mm_to_scene(x_mm, y_mm)

    def _read_modifiers(self, event):
        self.square = modifiers.shift(event)
        # Cercle 2 points : le diamètre entre les deux points, comme le cercle avec Alt (Alt l'inverse).
        self.from_center = modifiers.alt(event) != (self.tool == "circle2")

    def _points(self, start, end):
        """The two points which define a one gesture shape, according to the keys: (corner, opposite corner) for the
        ellipse, (centre, point of the edge) for the circle and polygon.

        Args:
            start: first point of the gesture, scene point.
            end: cursor, scene point.

        Returns:
            The two scene points defining the shape, keys held included.
        """
        if self.tool in FRAME_TOOLS:
            if self.square:
                end = square_end(start, end)
            if self.from_center:
                start = QPointF(2 * start.x() - end.x(), 2 * start.y() - end.y())
            return start, end
        if self.square and self.tool in ("polygon", "star", "spiral"):
            end = modifiers.snap_angle(start, end)
        if self.from_center:
            start = QPointF((start.x() + end.x()) / 2, (start.y() + end.y()) / 2)
        return start, end

    def _typed_frame(self, cursor):
        """Frame (corner, opposite corner) from a typed width and height (only one: a square with Shift), on the
        side of the cursor; from the centre with Alt. None if none is typed.

        Args:
            cursor: cursor, scene point.

        Returns:
            The frame (corner, opposite corner) in the scene, or None if no dimension is typed.
        """
        w, h = self.fields.value(0), self.fields.value(1)
        if w is None and h is None:
            return None
        sx, sy = self._mm(self.start_scene)
        cx, cy = self._mm(cursor)
        a, b = self._points(self.start_scene, cursor)
        (ax, ay), (bx, by) = self._mm(a), self._mm(b)
        if self.square:
            w = h = w if w is not None else h
        w = abs(w) if w is not None else abs(bx - ax)
        h = abs(h) if h is not None else abs(by - ay)
        dx, dy = (1.0 if cx >= sx else -1.0), (1.0 if cy >= sy else -1.0)
        if self.from_center:
            return self._scene(sx - dx * w / 2, sy - dy * h / 2), self._scene(sx + dx * w / 2, sy + dy * h / 2)
        return self.start_scene, self._scene(sx + dx * w, sy + dy * h)

    def _shape_points(self, cursor):
        """(a, b) of the one gesture shape, typed dimensions included: frame of the ellipse, or centre and edge
        point of the circle and polygon.

        Args:
            cursor: cursor, scene point.

        Returns:
            The two scene points of the shape, typed dimensions included.
        """
        if self.tool in FRAME_TOOLS:
            return self._typed_frame(cursor) or self._points(self.start_scene, cursor)
        a, b = self._points(self.start_scene, cursor)
        radius = self.fields.value(0)
        if radius is None:
            return a, b
        if self.tool == "circle2":
            radius /= 2                                 # la cote tapée est le diamètre
        (ax, ay), (bx, by) = self._mm(a), self._mm(b)
        ux, uy = _unit(bx - ax, by - ay, (0.0, 1.0) if self.tool in ("polygon", "star", "spiral") else (1.0, 0.0))
        radius = abs(radius)
        sx, sy = self._mm(self.start_scene)
        cx, cy = (sx + ux * radius, sy + uy * radius) if self.from_center else (sx, sy)
        return self._scene(cx, cy), self._scene(cx + ux * radius, cy + uy * radius)

    def _base_end(self, cursor):
        """End of the base of a rectangle: in 15° steps with Shift, at the typed length."""
        end = modifiers.snap_angle(self.start_scene, cursor) if self.square else cursor
        length = self.fields.value(0)
        if length is None:
            return end
        (sx, sy), (ex, ey) = self._mm(self.start_scene), self._mm(end)
        ux, uy = _unit(ex - sx, ey - sy)
        return self._scene(sx + ux * abs(length), sy + uy * abs(length))

    def _depth(self, cursor):
        """Signed depth of a rectangle: typed, or according to the cursor; Shift: a square, on the side of the
        cursor.

        Args:
            cursor: cursor, scene point.

        Returns:
            The signed depth of the rectangle in mm.
        """
        depth = self.depth_from_cursor(self.base_p1, self.base_p2, cursor)
        typed = self.fields.value(0)
        if typed is not None:
            return math.copysign(abs(typed), depth or 1.0)
        if self.square:
            (x1, y1), (x2, y2) = self._mm(self.base_p1), self._mm(self.base_p2)
            depth = math.copysign(math.hypot(x2 - x1, y2 - y1), depth or 1.0)
        return depth

    # -- étapes

    def _start(self, point):
        self.start_scene = point
        self.phase = "p1"
        self.last_cursor_scene = point
        names = {"slot": ["length"], "circle3": [], "arc3": [], "circle2": ["diameter"]}
        self.fields.reset(names.get(self.tool, ["width", "height"] if self.tool in FRAME_TOOLS + ("rect3",)
                                    else ["radius"]))
        self._refresh()

    def _set_base(self, end):
        """Rectangle: the base is set, the depth remains to be given."""
        self.base_p1 = QPointF(self.start_scene)
        self.base_p2 = QPointF(end)
        self.phase = "p2"
        self.depth_pressed = False
        self.fields.reset({"rect3": ["depth"], "slot": ["width"]}.get(self.tool, []))
        self._refresh()

    def _finish(self, cursor):
        """One gesture shape finished (or rectangle of typed dimensions), at the cursor `cursor`."""
        frame = self._typed_frame(cursor) if self.tool == "rect3" else None
        start, end = frame or self._shape_points(cursor)
        tool = self.tool
        self.cancel_preview()
        obj = self.create_drawn_object(start, end, tool)
        if obj is not None:
            self._add(obj)

    def _finish_three(self, cursor):
        """Third point of a three point shape: depth of the rectangle, width of the slot, point through which the
        circle or arc passes.

        Args:
            cursor: third point, scene point.
        """
        tool = self.tool
        if tool == "rect3":
            obj = self.create_rect_from_base(self.base_p1, self.base_p2, self._depth(cursor))
        elif tool == "slot":
            obj = self.create_slot(self.base_p1, self.base_p2, self._slot_width(cursor))
        else:
            obj = self.create_through(tool, self.base_p1, self.base_p2, cursor)
        self.cancel_preview()
        if obj is not None:
            self._add(obj)

    def _slot_width(self, cursor):
        """Width of the slot: typed, or twice the distance from the cursor to the line of the centres."""
        typed = self.fields.value(0)
        if typed is not None:
            return abs(typed)
        return 2 * abs(self.depth_from_cursor(self.base_p1, self.base_p2, cursor))

    def _refresh(self, cursor=None):
        """Preview and dimensions of the current step, at the cursor `cursor` (the last known by default)."""
        if cursor is not None:
            self.last_cursor_scene = cursor
        cursor = self.last_cursor_scene
        if self.phase is None or cursor is None:
            return
        tool = self.tool
        if self.phase == "p2" and tool == "rect3":
            depth = self._depth(cursor)
            self._show_preview(self.preview_path_base_depth(self.base_p1, self.base_p2, depth))
            live = [abs(depth)]
        elif self.phase == "p2":
            if tool == "slot":
                width = self._slot_width(cursor)
                obj = self.create_slot(self.base_p1, self.base_p2, width, layer_id="preview")
                live = [width]
            else:
                obj = self.create_through(tool, self.base_p1, self.base_p2, cursor, layer_id="preview")
                live = []
            path = self._to_scene().map(obj.world_path()) if obj is not None else QPainterPath()
            self._show_preview(path, filled=tool != "arc3")
        elif tool in THREE_POINTS:
            frame = self._typed_frame(cursor) if self.fields.value(1) is not None else None
            path = QPainterPath()
            if frame:
                path.addRect(QRectF(*frame).normalized())
            else:
                path.moveTo(self.start_scene)
                path.lineTo(self._base_end(cursor))
            self._show_preview(path, filled=bool(frame))
            (sx, sy), (ex, ey) = self._mm(self.start_scene), self._mm(self._base_end(cursor))
            live = [math.hypot(ex - sx, ey - sy), None]
        else:
            a, b = self._shape_points(cursor)
            self._show_preview(self.shape_preview_path(tool, a, b))
            (ax, ay), (bx, by) = self._mm(a), self._mm(b)
            radius = math.hypot(bx - ax, by - ay) * (2 if tool == "circle2" else 1)
            live = [abs(bx - ax), abs(by - ay)] if tool in FRAME_TOOLS else [radius]
        x, y = self._mm(cursor)
        self.label.show(cursor, f"{self.fields.display(live)}\nX {x:.1f}   Y {y:.1f}")

    # -- événements

    def press(self, event):
        """Left click with a shape tool (SHAPE_TOOLS): next point of the shape.

        Args:
            event: Qt mouse event.
        """
        canvas = self.canvas
        if not canvas.layer_manager.layers:
            event.accept()
            return
        pt, snapped = self.snap.snap(canvas.mapToScene(event.position().toPoint()))
        if snapped:
            self.snap.show(pt)
        self._read_modifiers(event)
        if self.phase == "p2":
            self.depth_pressed = True                   # la profondeur est prise au relâchement
        elif self.phase == "p1":
            if self.tool in ONE_GESTURE:
                self._finish(pt)
            elif self.fields.value(0) is not None and self.fields.value(1) is not None:
                self._finish(pt)                        # largeur et hauteur tapées : le rectangle droit
            else:
                self._set_base(self._base_end(pt))
        else:
            self._start(pt)
            self.pressed = self.tool in ONE_GESTURE
            self.press_screen = event.position().toPoint()
        event.accept()

    def move(self, event):
        """Preview of the shape in progress. Return True if the event is handled.

        Args:
            event: Qt mouse event.

        Returns:
            True if the event is handled.
        """
        if self.phase is None or self.tool not in SHAPE_TOOLS:
            return False
        self._read_modifiers(event)
        self._refresh(self.snap.follow(self.canvas.mapToScene(event.position().toPoint())))
        event.accept()
        return True

    def release(self, event):
        """End of a click and drag (circle / ellipse in one gesture, depth of a rectangle). Return True if the event
        is handled.

        Args:
            event: Qt mouse event.

        Returns:
            True if the event is handled.
        """
        if event.button() != Qt.MouseButton.LeftButton or self.phase is None:
            return False
        pt, _ = self.snap.snap(self.canvas.mapToScene(event.position().toPoint()))
        self._read_modifiers(event)
        # Cercle / ellipse : relâchement après un clic-glisser = forme terminée, d'un seul geste. Un simple
        # clic sans glisser laisse l'outil en attente du 2e clic.
        if self.tool in ONE_GESTURE and self.phase == "p1" and self.pressed:
            self.pressed = False
            moved = (event.position().toPoint() - self.press_screen).manhattanLength() if self.press_screen else 0
            if moved >= 4:
                self._finish(pt)
            event.accept()
            return True
        if self.phase == "p2" and self.depth_pressed:
            self._finish_three(pt)
            event.accept()
            return True
        return False

    # -- formes

    def create_drawn_object(self, start_scene, end_scene, tool=None):
        """ShapeObject from two points of the scene: frame (rectangle, ellipse), or centre and edge point (circle,
        polygon).

        Args:
            start_scene: first point, scene point.
            end_scene: second point, scene point.
            tool: shape tool, None for the active one.

        Returns:
            The new object, or None if too small or without layer.
        """
        tool = tool or self.tool
        x1, y1 = self._mm(start_scene)
        x2, y2 = self._mm(end_scene)
        layer_id = self.default_layer_id()
        if not layer_id:
            return None

        if tool in CENTERED:
            radius = math.hypot(x2 - x1, y2 - y1)
            if radius < 0.05:
                return None
            rotation = math.degrees(math.atan2(y2 - y1, x2 - x1)) - 90.0
            if tool == "polygon":
                # Un sommet sur le point du bord : le polygone suit le curseur.
                return regular_polygon(x1, y1, radius, layer_id, rotation_deg=rotation)
            if tool == "star":
                return regular_star(x1, y1, radius, layer_id, rotation_deg=rotation)
            if tool == "spiral":
                return spiral(x1, y1, radius, layer_id, rotation_deg=rotation)
            return ShapeObject(shape_type="Ellipse", width_mm=2 * radius, height_mm=2 * radius, layer_id=layer_id,
                               x_mm=x1 - radius, y_mm=y1 - radius)

        # Rectangle / ellipse : coin bas-gauche + largeur / hauteur positives
        left, right = (x1, x2) if x1 <= x2 else (x2, x1)
        bottom, top = (y1, y2) if y1 <= y2 else (y2, y1)
        w, h = right - left, top - bottom
        if w < 0.05 and h < 0.05:
            return None
        w = max(w, 0.05)
        h = max(h, 0.05)
        shape_type = "Ellipse" if tool == "ellipse" else "Rectangle"
        return ShapeObject(shape_type=shape_type, width_mm=w, height_mm=h, layer_id=layer_id, x_mm=left, y_mm=bottom)

    @staticmethod
    def shape_preview_path(tool, start_scene, end_scene):
        """Scene preview of a circle (centre = 1st point, passes through the cursor), of a polygon (same, a vertex
        on the cursor) or of an ellipse (frame from one corner to the other).

        Args:
            tool: shape tool.
            start_scene: centre or first corner, scene point.
            end_scene: cursor, scene point.

        Returns:
            The preview as a QPainterPath in the scene.
        """
        path = QPainterPath()
        radius = math.hypot(end_scene.x() - start_scene.x(), end_scene.y() - start_scene.y())
        first = math.atan2(end_scene.y() - start_scene.y(), end_scene.x() - start_scene.x())
        if tool in ("circle", "circle2"):
            path.addEllipse(start_scene, radius, radius)
        elif tool in ("polygon", "star"):
            count = DEFAULT_SIDES if tool == "polygon" else 2 * DEFAULT_BRANCHES
            radii = [radius if tool == "polygon" or i % 2 == 0 else radius / 2 for i in range(count)]
            points = [QPointF(start_scene.x() + r * math.cos(first + 2 * math.pi * i / count),
                              start_scene.y() + r * math.sin(first + 2 * math.pi * i / count))
                      for i, r in enumerate(radii)]
            path.addPolygon(QPolygonF(points))
            path.closeSubpath()
        elif tool == "spiral":
            count = DEFAULT_TURNS * 36
            path.moveTo(start_scene)
            for k in range(1, count + 1):
                angle = first + 2 * math.pi * k / 36
                path.lineTo(start_scene.x() + radius * k / count * math.cos(angle),
                            start_scene.y() + radius * k / count * math.sin(angle))
        elif tool == "rect":
            path.addRect(QRectF(start_scene, end_scene).normalized())
        else:
            path.addEllipse(QRectF(start_scene, end_scene).normalized())
        return path

    def depth_from_cursor(self, p1_scene, p2_scene, cursor_scene):
        """Signed distance from the cursor to the line p1→p2, in mm (machine Y).

        Args:
            p1_scene: start of the base, scene point.
            p2_scene: end of the base.
            cursor_scene: cursor.

        Returns:
            The signed distance in mm from the cursor to the line p1-p2.
        """
        x1, y1 = self._mm(p1_scene)
        x2, y2 = self._mm(p2_scene)
        cx, cy = self._mm(cursor_scene)
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy)
        if length < 1e-9:
            return 0.0
        # Normale unitaire à gauche de p1→p2 : (-dy, dx) / length
        nx, ny = -dy / length, dx / length
        return (cx - x1) * nx + (cy - y1) * ny

    def preview_path_base_depth(self, p1_scene, p2_scene, depth_mm):
        """Scene preview of a rectangle defined by base + depth.

        Args:
            p1_scene: start of the base, scene point.
            p2_scene: end of the base.
            depth_mm: signed depth in mm.

        Returns:
            The preview as a QPainterPath, empty if the base has no length.
        """
        x1, y1 = self._mm(p1_scene)
        x2, y2 = self._mm(p2_scene)
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy)
        if length < 1e-9:
            return QPainterPath()
        ux, uy = dx / length, dy / length
        nx, ny = -uy, ux  # normale
        corners = ((x1, y1), (x2, y2), (x2 + nx * depth_mm, y2 + ny * depth_mm),
                   (x1 + nx * depth_mm, y1 + ny * depth_mm))
        s0, s1, s2, s3 = (self._scene(*c) for c in corners)
        path = QPainterPath()
        path.moveTo(s0)
        path.lineTo(s1)
        path.lineTo(s2)
        path.lineTo(s3)
        path.closeSubpath()
        return path

    def create_rect_from_base(self, p1_scene, p2_scene, depth_mm):
        """Rectangle: width = |p1p2|, height = |depth|, orientation = angle p1→p2.

        Args:
            p1_scene: start of the base, scene point, kept as anchor.
            p2_scene: end of the base.
            depth_mm: signed depth in mm.

        Returns:
            The rectangle ShapeObject, or None if too flat or without layer.
        """
        x1, y1 = self._mm(p1_scene)
        x2, y2 = self._mm(p2_scene)
        dx, dy = x2 - x1, y2 - y1
        width = math.hypot(dx, dy)
        # Refuse les « rectangles plats » (souvent un 3e clic trop proche de la base)
        if width < 0.05 or abs(depth_mm) < 0.2:
            return None
        layer_id = self.default_layer_id()
        if not layer_id:
            return None
        angle = math.degrees(math.atan2(dy, dx))
        # Toujours ancrer l'origine (x_mm,y_mm) sur le 1er point p1. Si la profondeur est de l'autre côté
        # de la normale, on inverse le sens local via mirror_v pour que le corps du rectangle suive
        # l'aperçu tout en gardant p1 comme point d'ancrage (1er point).
        return ShapeObject(shape_type="Rectangle", width_mm=width, height_mm=abs(depth_mm), layer_id=layer_id,
                           x_mm=x1, y_mm=y1, rotation_deg=angle, mirror_v=depth_mm < 0)

    def create_slot(self, c1_scene, c2_scene, width_mm, layer_id=None):
        """Slot (oblong): two centres and a width; a rectangle with semicircular ends.

        Args:
            c1_scene: first centre, scene point.
            c2_scene: second centre.
            width_mm: width of the slot in mm.
            layer_id: layer of the object, None for the default one.

        Returns:
            The ShapeObject of the slot, or None if too narrow or without layer.
        """
        (x1, y1), (x2, y2) = self._mm(c1_scene), self._mm(c2_scene)
        layer_id = layer_id or self.default_layer_id()
        length = math.hypot(x2 - x1, y2 - y1)
        if width_mm < 0.1 or not layer_id:
            return None
        ux, uy = _unit(x2 - x1, y2 - y1)
        nx, ny = -uy, ux
        half = width_mm / 2
        # Le coin de départ du rectangle, comme create_rect_from_base : origine, longueur le long de c1→c2.
        x0, y0 = x1 - ux * half - nx * half, y1 - uy * half - ny * half
        return ShapeObject(shape_type="Rectangle", width_mm=length + width_mm, height_mm=width_mm,
                           corner_radius_mm=half, layer_id=layer_id, x_mm=x0, y_mm=y0,
                           rotation_deg=math.degrees(math.atan2(uy, ux)))

    def create_through(self, tool, a_scene, b_scene, c_scene, layer_id=None):
        """Circle through three points ("circle3"), or arc from a to b through c ("arc3"); None if the points are
        aligned.

        Args:
            tool: "circle3" for a circle, otherwise an arc.
            a_scene: first point (start of the arc), scene point.
            b_scene: second point (end of the arc).
            c_scene: third point (through which the arc passes).
            layer_id: layer of the object, None for the default one.

        Returns:
            The circle or path object, or None if the points are aligned or without layer.
        """
        a, b, c = self._mm(a_scene), self._mm(b_scene), self._mm(c_scene)
        layer_id = layer_id or self.default_layer_id()
        if not layer_id:
            return None
        if tool == "circle3":
            circle = circle_through(a, b, c)
            if circle is None or circle[2] < 0.05:
                return None
            cx, cy, r = circle
            return ShapeObject(shape_type="Ellipse", width_mm=2 * r, height_mm=2 * r, layer_id=layer_id,
                               x_mm=cx - r, y_mm=cy - r)
        curves = arc_points(a, b, c)
        if curves is None:
            return None
        # Repère local d'un tracé : origine au premier point, Y vers le bas (voir PathDrawTool.finish).
        x0, y0 = a

        def local(p):
            return QPointF(p[0] - x0, y0 - p[1])

        path = QPainterPath(local(curves[0][0]))
        for _p0, c1, c2, p3 in curves:
            path.cubicTo(local(c1), local(c2), local(p3))
        return SvgPathObject(path, source_tag="path", layer_id=layer_id, x_mm=x0, y_mm=y0)
