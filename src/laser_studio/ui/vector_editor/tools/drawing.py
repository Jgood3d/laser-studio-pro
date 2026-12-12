"""Outils de dessin à la souris : rectangle, polygone, étoile, cercle, arc, ellipse, fente (les traits et
courbes point par point sont dans path_draw.py). Chaque bouton a plusieurs modes (TOOL_VARIANTS), choisis dans
son menu ou en tapant à nouveau sa lettre.

- Rectangle (« rect ») et ellipse : d'un coin du cadre à l'autre ; Maj : un carré, un cercle ; Alt : depuis le
  centre. Un seul clic-glisser, ou deux clics.
- Rectangle 3 points (« rect3 », incliné) : base en deux clics, puis profondeur tirée (ou saisie) ; Maj : base
  par pas de 15°, puis un carré. Fente (« slot ») : les deux centres, puis la largeur.
- Cercle et polygone, étoile (du centre vers le bord, ou un sommet, qui suit le curseur ; Maj : par pas de 15° ;
  Alt : depuis un bord) ; cercle 2 points (« circle2 ») : le diamètre entre les deux points.
- Cercle 3 points (« circle3 ») et arc 3 points (« arc3 ») : deux points, puis un troisième par lequel passe le
  cercle ou l'arc. Touches communes : tools/modifiers.py.

Pendant le tracé, la forme finale est montrée (remplie de la couleur du calque, en rouge si elle sort du
plateau) avec ses cotes à côté du curseur. Taper un nombre remplit la cote active (tools/dimensions.py), Tab ou
« x » passe à la suivante, Entrée applique : « 30x20 » puis Entrée après le premier point fait un rectangle ou
une ellipse de 30 × 20 mm ; « 30 » seul, la base d'un rectangle (puis sa profondeur) ou un cercle.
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
    """Polygone régulier de centre (cx, cy) mm, inscrit dans un cercle de rayon `radius` ; un sommet en haut,
    tourné de `rotation_deg` (sens trigonométrique) autour du centre."""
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
    """Étoile de centre (cx, cy) mm et de rayon extérieur `radius`, une branche en haut, tournée de
    `rotation_deg` autour du centre."""
    shape = ShapeObject(shape_type=ShapeObject.STAR, width_mm=2 * radius, height_mm=2 * radius, sides=branches,
                        inner_ratio=inner_ratio, layer_id=layer_id, rotation_deg=rotation_deg)
    _center_on(shape, cx, cy)
    return shape


def spiral(cx, cy, radius, layer_id, turns=DEFAULT_TURNS, rotation_deg=0.0):
    """Spirale d'Archimède de centre (cx, cy) mm, de rayon extérieur `radius`, en `turns` tours."""
    shape = ShapeObject(shape_type=ShapeObject.SPIRAL, width_mm=2 * radius, height_mm=2 * radius, sides=turns,
                        layer_id=layer_id, rotation_deg=rotation_deg)
    _center_on(shape, cx, cy)
    return shape


def _center_on(shape, cx, cy):
    """Place `shape` (polygone, étoile, spirale) pour que le point (0, 0) de ses sommets (leur centre) soit en
    (cx, cy) mm, sa rotation comprise : l'objet tourne autour de son origine, coin bas-gauche de l'encombrement
    de ses sommets."""
    vertices = shape.vertices()
    vx, vy = -min(x for x, _y in vertices), max(y for _x, y in vertices)
    t = math.radians(shape.rotation_deg)
    shape.x_mm = cx - (vx * math.cos(t) - vy * math.sin(t))
    shape.y_mm = cy - (vx * math.sin(t) + vy * math.cos(t))


def circle_through(a, b, c):
    """(cx, cy, rayon) du cercle qui passe par les points a, b, c (mm), ou None s'ils sont alignés."""
    (ax, ay), (bx, by), (cx, cy) = a, b, c
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-9:
        return None
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    return ux, uy, math.hypot(ax - ux, ay - uy)


def arc_points(start, end, through):
    """Arc de cercle de `start` à `end` passant par `through` (mm) : [(début, contrôle 1, contrôle 2, fin)] en
    courbes de Bézier cubiques de 90° au plus, ou None si les trois points sont alignés."""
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
    """Point `end` ramené pour que le cadre (start, end) soit un carré, du côté du curseur (ellipse + Maj)."""
    dx, dy = end.x() - start.x(), end.y() - start.y()
    side = max(abs(dx), abs(dy))
    return QPointF(start.x() + math.copysign(side, dx), start.y() + math.copysign(side, dy))


def _unit(dx, dy, default=(1.0, 0.0)):
    length = math.hypot(dx, dy)
    return (dx / length, dy / length) if length > 1e-9 else default


class DrawingTool(CanvasTool):
    """`canvas` : VectorCanvasView (son outil actif : canvas.draw_tool) ; `snap` : EndpointSnap."""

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
        return self.canvas.draw_tool

    # -- contrat des outils (tools/base.py)

    def in_progress(self):
        """Vrai si une forme est commencée (Échap l'annule au lieu de quitter l'outil)."""
        return self.phase is not None

    def cancel(self):
        self.cancel_preview()

    def commit(self):
        """Entrée : les cotes tapées sont appliquées (forme créée, ou base du rectangle posée) ; sans cote tapée,
        rien (le geste continue)."""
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
        """Retour arrière : le dernier caractère tapé ; sans saisie, l'étape précédente (la base d'un rectangle
        redevient à placer, un premier point est abandonné)."""
        if self.fields.backspace():
            self._refresh()
        elif self.phase == "p2":
            start = self.base_p1
            self.cancel_preview()
            self._start(start)
        else:
            self.cancel_preview()

    def key(self, event):
        """Cotes tapées : chiffres, unités et calculs dans la cote active, Tab (Maj+Tab) pour changer de cote."""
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
        tool = self.tool
        if tool not in SHAPE_TOOLS:
            return ""
        step = 1 if self.phase is None else 3 if self.phase == "p2" else 2
        text = tr(f"hint.{tool}_{step}")
        return text if self.phase is None else f"{text} {tr('hint.fields')}"

    # -- état

    def cancel_preview(self):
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
        if self.layer_id:
            return self.layer_id
        layers = self.canvas.layer_manager
        layer = layers.default_svg_layer()
        return layer.id if layer else (layers.layers[0].id if layers.layers else None)

    def _layer_color(self):
        layer = self.canvas.layer_manager.get(self.default_layer_id())
        return QColor(layer.color) if layer else QColor("#00aaff")

    def preview_pen(self, color=None):
        pen = QPen(color or self._layer_color(), 1.5, Qt.PenStyle.DashLine)
        pen.setCosmetic(True)
        return pen

    def _show_preview(self, path, filled=True):
        """Aperçu de la forme finale : pointillé et remplissage léger de la couleur du calque ; en rouge si elle
        sort du plateau."""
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
        """Forme terminée : une étape d'annulation, ajoutée au document et sélectionnée."""
        canvas = self.canvas
        canvas.push_undo_snapshot()
        item = canvas.add_object(obj)
        canvas.scene_obj.clearSelection()
        item.setSelected(True)

    # -- repères

    def _to_scene(self):
        """Transformation du repère machine (mm) vers la scène."""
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
        """Les deux points qui définissent une forme d'un seul geste, d'après les touches : (coin, coin opposé)
        pour l'ellipse, (centre, point du bord) pour le cercle et le polygone."""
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
        """Cadre (coin, coin opposé) d'après une largeur et une hauteur tapées (une seule : un carré avec Maj),
        du côté du curseur ; depuis le centre avec Alt. None si aucune n'est tapée."""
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
        """(a, b) de la forme d'un seul geste, cotes tapées comprises : cadre de l'ellipse, ou centre et point du
        bord du cercle et du polygone."""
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
        """Fin de la base d'un rectangle : par pas de 15° avec Maj, à la longueur tapée."""
        end = modifiers.snap_angle(self.start_scene, cursor) if self.square else cursor
        length = self.fields.value(0)
        if length is None:
            return end
        (sx, sy), (ex, ey) = self._mm(self.start_scene), self._mm(end)
        ux, uy = _unit(ex - sx, ey - sy)
        return self._scene(sx + ux * abs(length), sy + uy * abs(length))

    def _depth(self, cursor):
        """Profondeur signée d'un rectangle : tapée, ou d'après le curseur ; Maj : un carré, du côté du curseur."""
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
        """Rectangle : la base est posée, la profondeur reste à donner."""
        self.base_p1 = QPointF(self.start_scene)
        self.base_p2 = QPointF(end)
        self.phase = "p2"
        self.depth_pressed = False
        self.fields.reset({"rect3": ["depth"], "slot": ["width"]}.get(self.tool, []))
        self._refresh()

    def _finish(self, cursor):
        """Forme d'un seul geste terminée (ou rectangle de cotes tapées), au curseur `cursor`."""
        frame = self._typed_frame(cursor) if self.tool == "rect3" else None
        start, end = frame or self._shape_points(cursor)
        tool = self.tool
        self.cancel_preview()
        obj = self.create_drawn_object(start, end, tool)
        if obj is not None:
            self._add(obj)

    def _finish_three(self, cursor):
        """Troisième point d'une forme en trois points : profondeur du rectangle, largeur de la fente, point par
        lequel passe le cercle ou l'arc."""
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
        """Largeur de la fente : tapée, ou deux fois la distance du curseur à la ligne des centres."""
        typed = self.fields.value(0)
        if typed is not None:
            return abs(typed)
        return 2 * abs(self.depth_from_cursor(self.base_p1, self.base_p2, cursor))

    def _refresh(self, cursor=None):
        """Aperçu et cotes de l'étape en cours, au curseur `cursor` (le dernier connu par défaut)."""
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
        """Clic gauche avec un outil de forme (SHAPE_TOOLS) : point suivant de la forme."""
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
        """Aperçu de la forme en cours. Renvoie True si l'événement est traité."""
        if self.phase is None or self.tool not in SHAPE_TOOLS:
            return False
        self._read_modifiers(event)
        self._refresh(self.snap.follow(self.canvas.mapToScene(event.position().toPoint())))
        event.accept()
        return True

    def release(self, event):
        """Fin d'un clic-glisser (cercle / ellipse d'un geste, profondeur d'un rectangle). Renvoie True si
        l'événement est traité."""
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
        """ShapeObject d'après deux points de la scène : cadre (rectangle, ellipse), ou centre et point du bord
        (cercle, polygone)."""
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
        """Aperçu scène d'un cercle (centre = 1er point, passe par le curseur), d'un polygone (même chose, un
        sommet sur le curseur) ou d'une ellipse (cadre d'un coin à l'autre)."""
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
        """Distance signée du curseur à la droite p1→p2, en mm (Y machine)."""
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
        """Aperçu scène d'un rectangle défini par base + profondeur."""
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
        """Rectangle : largeur = |p1p2|, hauteur = |depth|, orientation = angle p1→p2."""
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
        """Fente (oblong) : deux centres et une largeur ; un rectangle aux bouts en demi-cercles."""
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
        """Cercle passant par trois points (« circle3 »), ou arc de a à b passant par c (« arc3 ») ; None si les
        points sont alignés."""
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
