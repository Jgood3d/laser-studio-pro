"""Édition d'un croquis paramétrique (SketchObject, vector/sketch.py) sur le canevas, comme l'édition des nœuds :
double-clic sur le croquis pour y entrer, Échap ou Entrée pour en sortir.

- Les traits libres sont bleus ; ceux que les contraintes tiennent entièrement prennent la couleur du dessin (noir sur
  fond clair), comme dans Fusion. Les contraintes s'affichent en petits signes (H, V, ∥, ⊥, =, milieu, point fixé),
  les cotes en clair à côté de leur trait.
- Un clic choisit un point, un trait ou un cercle (Maj : en ajoute) ; glisser un point, un trait ou un cercle le
  déplace et le croquis se recalcule à chaque mouvement, contraintes tenues. Un point fixé ne bouge pas.
- Les contraintes et les cotes se posent sur le choix depuis le clavier (Maj + lettre : les lettres seules gardent
  les outils de dessin) ou le clic droit : la vue émet la commande (canvas.command_requested, « sketch_horizontal »…),
  controllers/sketch_actions.py l'applique. Double-clic sur une cote : la modifier (canvas.sketch_dimension_requested).
- Dessiner dans le croquis : les outils de SKETCH_TOOLS (trait, rectangle, polygone, cercle) restent utilisables ; la
  forme tracée n'est pas un nouvel objet, ses traits rejoignent le croquis (absorb), raccrochés aux points touchés,
  avec horizontal, vertical et perpendiculaire posés d'office.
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
    """Dessin du croquis édité, par-dessus tout, en coordonnées de la scène ; textes à taille fixe à l'écran."""

    def __init__(self, editor):
        super().__init__()
        self.editor = editor
        self.setZValue(2500)
        self.setAcceptedMouseButtons(Qt.MouseButton.NoButton)
        self._rect = QRectF()
        self.zoom = None                # zoom de la vue au dernier calcul du cadre

    def update_shape(self, rect):
        """Cadre recalculé (traits ou zoom changés). Qt exige prepareGeometryChange avant tout changement du
        cadre : sans lui, l'index de la scène garde l'ancien et plante au dessin une fois l'élément détruit."""
        self.prepareGeometryChange()
        views = self.scene().views() if self.scene() is not None else []
        self.zoom = abs(views[0].transform().m11()) if views else 1.0
        m = 80 / max(self.zoom, 0.01)                # place des signes et des cotes autour des traits
        self._rect = rect.adjusted(-m, -m, m, m)
        self.update()

    def boundingRect(self):
        return self._rect

    def paint(self, painter, option, widget=None):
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
    """`canvas` : VectorCanvasView. `active` : un croquis en cours d'édition (`obj_id`)."""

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
        return self.canvas.document.object_by_id(self.obj_id) if self.active else None

    def enter(self, obj):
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
        """Vrai si l'outil `tool` dessine dans le croquis ouvert (None : le choix à la souris)."""
        return tool in (None, "select") or tool in SKETCH_TOOLS

    def exit(self):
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
        """Échap : d'abord le choix est vidé, ensuite on sort du croquis."""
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
        """Recalcule les couleurs (degrés de liberté) et redessine ; dit l'état dans la barre du bas."""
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
        obj = self.obj
        x, y = (sketch or obj.sketch)["points"][i]
        return self.canvas.mm_to_scene(*obj.sketch_to_world(x, y))

    def scene_length(self, mm):
        return mm * self.canvas.px_per_mm

    def _sketch_at(self, view_pos):
        x, y = self.canvas.scene_to_mm(self.canvas.mapToScene(view_pos))
        return self.obj.world_to_sketch(x, y)

    def labels(self, to_device):
        """[(texte, position à l'écran, couleur)] des signes de contraintes et des cotes ; garde la zone de chaque
        cote pour le double-clic (`_dimension_boxes`)."""
        obj = self.obj
        sketch = obj.sketch
        params = self.canvas.document.parameters
        metrics = QFontMetricsF(QFont("", 12))
        out, self._dimension_boxes, stacked = [], [], {}

        def device(i):
            return to_device.map(self.scene_point(i))

        def beside(a, b, rank):
            """Position à côté du milieu de [a b], décalée d'un cran par signe déjà posé sur ce trait."""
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
        """Référence sous `view_pos` (vue) : un point d'abord, puis un trait, puis un cercle ; None sinon."""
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
        """Double-clic sur une cote : la modifier. True si l'événement est pris (en édition, toujours)."""
        if not self.active or self.canvas.draw_tool:
            return False
        pos = QPointF(event.position().toPoint())
        for box, index in getattr(self, "_dimension_boxes", []):
            if box.contains(pos):
                self.canvas.sketch_dimension_requested.emit(index)
                break
        return True

    def key(self, event):
        """Touches des contraintes (KEYS) : True si la touche est prise."""
        modifiers = event.modifiers() & ~Qt.KeyboardModifier.KeypadModifier
        if modifiers & ~Qt.KeyboardModifier.ShiftModifier:
            return False
        command = KEYS.get((event.key(), bool(modifiers & Qt.KeyboardModifier.ShiftModifier)))
        if command is None:
            return False
        self.canvas.command_requested.emit(command)
        return True

    def absorb(self, obj):
        """Forme `obj` (pas encore dans le document) tracée pendant l'édition : ses traits droits et cercles rejoignent
        le croquis (une étape d'annulation). False si elle a des courbes : rien n'est ajouté, un message le dit."""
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
        """Le choix, dans un ordre stable : points, traits, cercles."""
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
