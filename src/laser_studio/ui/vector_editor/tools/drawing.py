"""Outils de dessin à la souris : rectangle (3 points), polygone régulier, cercle, ellipse (les traits et
courbes point par point sont dans path_draw.py).

Rectangle : base en deux clics, puis profondeur tirée (ou saisie) ; Maj : base par pas de 15°, puis un carré.
Cercle et polygone (du centre vers le bord, ou un sommet, qui suit le curseur ; Maj : par pas de 15° ; Alt :
depuis un bord, le diamètre entre les deux points) et ellipse (d'un coin du cadre à l'autre ; Maj : un cercle ;
Alt : depuis le centre) : un seul clic-glisser, ou deux clics. Touches communes : tools/modifiers.py.

Pendant le tracé, la forme finale est montrée (remplie de la couleur du calque, en rouge si elle sort du
plateau) avec ses cotes à côté du curseur. Taper un nombre remplit la cote active (tools/dimensions.py), Tab ou
« x » passe à la suivante, Entrée applique : « 30x20 » puis Entrée après le premier point fait un rectangle ou
une ellipse de 30 × 20 mm ; « 30 » seul, la base d'un rectangle (puis sa profondeur) ou un cercle.
"""
import math

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QBrush, QColor, QPainterPath, QPen, QPolygonF

from laser_studio.i18n import tr
from laser_studio.models.vector_objects import ShapeObject
from laser_studio.ui.vector_editor.tools import modifiers
from laser_studio.ui.vector_editor.tools.base import CanvasTool
from laser_studio.ui.vector_editor.tools.dimensions import DimensionInput, DimensionLabel

# Outils qui tracent une forme (la mesure est à part, voir measure.py).
SHAPE_TOOLS = ("rect", "polygon", "circle", "ellipse")
# Formes d'un seul geste (clic-glisser), et celles tracées depuis leur centre.
ONE_GESTURE = ("polygon", "circle", "ellipse")
CENTERED = ("polygon", "circle")
DEFAULT_SIDES = 6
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
            self._finish_rect(cursor)
        elif self.tool == "rect" and self.fields.value(1) is None:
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

    def _mm(self, point):
        return self.canvas.scene_to_mm(point)

    def _scene(self, x_mm, y_mm):
        return self.canvas.mm_to_scene(x_mm, y_mm)

    def _read_modifiers(self, event):
        self.square = modifiers.shift(event)
        self.from_center = modifiers.alt(event)

    def _points(self, start, end):
        """Les deux points qui définissent une forme d'un seul geste, d'après les touches : (coin, coin opposé)
        pour l'ellipse, (centre, point du bord) pour le cercle et le polygone."""
        if self.tool == "ellipse":
            if self.square:
                end = square_end(start, end)
            if self.from_center:
                start = QPointF(2 * start.x() - end.x(), 2 * start.y() - end.y())
            return start, end
        if self.square and self.tool == "polygon":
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
        if self.tool == "ellipse":
            return self._typed_frame(cursor) or self._points(self.start_scene, cursor)
        a, b = self._points(self.start_scene, cursor)
        radius = self.fields.value(0)
        if radius is None:
            return a, b
        (ax, ay), (bx, by) = self._mm(a), self._mm(b)
        ux, uy = _unit(bx - ax, by - ay, (0.0, 1.0) if self.tool == "polygon" else (1.0, 0.0))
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
        self.fields.reset(["width", "height"] if self.tool in ("rect", "ellipse") else ["radius"])
        self._refresh()

    def _set_base(self, end):
        """Rectangle : la base est posée, la profondeur reste à donner."""
        self.base_p1 = QPointF(self.start_scene)
        self.base_p2 = QPointF(end)
        self.phase = "p2"
        self.depth_pressed = False
        self.fields.reset(["depth"])
        self._refresh()

    def _finish(self, cursor):
        """Forme d'un seul geste terminée (ou rectangle de cotes tapées), au curseur `cursor`."""
        frame = self._typed_frame(cursor) if self.tool == "rect" else None
        start, end = frame or self._shape_points(cursor)
        tool = self.tool
        self.cancel_preview()
        obj = self.create_drawn_object(start, end, tool)
        if obj is not None:
            self._add(obj)

    def _finish_rect(self, cursor):
        obj = self.create_rect_from_base(self.base_p1, self.base_p2, self._depth(cursor))
        self.cancel_preview()
        if obj is not None:
            self._add(obj)

    def _refresh(self, cursor=None):
        """Aperçu et cotes de l'étape en cours, au curseur `cursor` (le dernier connu par défaut)."""
        if cursor is not None:
            self.last_cursor_scene = cursor
        cursor = self.last_cursor_scene
        if self.phase is None or cursor is None:
            return
        tool = self.tool
        if self.phase == "p2":
            depth = self._depth(cursor)
            self._show_preview(self.preview_path_base_depth(self.base_p1, self.base_p2, depth))
            live = [abs(depth)]
        elif tool == "rect":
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
            live = [abs(bx - ax), abs(by - ay)] if tool == "ellipse" else [math.hypot(bx - ax, by - ay)]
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
            self._finish_rect(pt)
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
            if tool == "polygon":
                # Un sommet sur le point du bord : le polygone suit le curseur.
                rotation = math.degrees(math.atan2(y2 - y1, x2 - x1)) - 90.0
                return regular_polygon(x1, y1, radius, layer_id, rotation_deg=rotation)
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
        if tool == "circle":
            path.addEllipse(start_scene, radius, radius)
        elif tool == "polygon":
            first = math.atan2(end_scene.y() - start_scene.y(), end_scene.x() - start_scene.x())
            points = [QPointF(start_scene.x() + radius * math.cos(a), start_scene.y() + radius * math.sin(a))
                      for a in (first + 2 * math.pi * i / DEFAULT_SIDES for i in range(DEFAULT_SIDES))]
            path.addPolygon(QPolygonF(points))
            path.closeSubpath()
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
