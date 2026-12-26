"""Keyboard gestures of node editing, as in Blender: a key starts the gesture, the mouse sets it without button
held, click or Enter validates, right click or Esc cancels.

- G ("move"): the chosen nodes follow the mouse; G again ("slide"): they slide along the path;
- S ("scale"): they come closer to or move away from their middle; R ("rotate"): they turn around it;
- X or Y during G or S: a single axis (the same key frees it);
- B ("bevel"): the chosen corners are cut, the wheel sets the number of segments;
- a typed value replaces the mouse: mm (G, B), factor (S: "S X 0" aligns), degrees (R);
- O: proportional editing, the neighbouring nodes follow less and less up to the radius set with the wheel.

Each move starts again from the starting nodes; the undo step is only taken at validation. Keys are read by
NodeEditor.key, the computation is in vector/bezier_nodes.py and vector/path_edit.py.
"""
import math
from dataclasses import replace

from PyQt6.QtCore import QPointF, Qt

from laser_studio.i18n import tr
from laser_studio.ui.vector_editor.tools import modifiers
from laser_studio.ui.vector_editor.tools.dimensions import DimensionInput
from laser_studio.vector import bezier_nodes, path_edit
from laser_studio.vector.bezier_nodes import Subpath

MAX_BEVEL_SEGMENTS = 50
SCALE_FLOOR_PX = 40.0       # S lancé près du milieu des nœuds : un pixel de souris ne doit pas tout agrandir
PROPORTIONAL_KINDS = ("move", "scale", "rotate")
AXES = {Qt.Key.Key_X: "x", Qt.Key.Key_Y: "y"}


def _copy(sub):
    return Subpath([replace(node) for node in sub.nodes], sub.closed)


class NodeGesture:
    """`editor`: NodeEditor, whose chosen nodes are taken at the start; `kind`: "move", "scale", "rotate" or
    "bevel".
    """

    def __init__(self, editor, kind):
        self.editor = editor
        self.kind = kind
        self.axis = None            # "x" ou "y" : déplacement ou échelle sur un seul axe
        self.segments = 1           # biseau : droites par coin
        self.factor = 1.0           # échelle en cours, pour l'indice
        self.turn = 0.0             # rotation menée par la souris (radians, repère de la scène)
        self.fields = DimensionInput(["value"])     # valeur tapée
        self.selected = set(editor.selected)
        self.selected_segments = set(editor.selected_segments)
        self.start = {}
        self._take_start()
        self.before = None          # (sous-tracés, nœuds, segments) d'avant E, qui a ajouté un nœud au départ
        self.origin = None          # souris (scène) au premier mouvement : le geste ne saute pas
        self.mouse = None
        self.shift = False

    def _take_start(self):
        """Copy of the subpaths the gesture may change: all of them with proportional editing."""
        editor = self.editor
        touched = range(len(editor.subpaths)) if editor.proportional else {pi for pi, _vi in self.selected}
        self.start = {pi: _copy(editor.subpaths[pi]) for pi in touched}
        self._distances = None      # {nœud non choisi: distance (mm) au nœud choisi le plus proche}

    def hint(self):
        """Hint of the gesture, with its current value.

        Returns:
            The translated hint with the current value of the gesture.
        """
        degrees = -math.degrees(self.turn) if self.fields.value(0) is None else self.fields.value(0)
        text = tr(f"hint.nodes_{self.kind}").format(
            count=self.segments, percent=round(self.factor * 100), degrees=f"{degrees:.1f}")
        if self.spreads():
            text = f"{tr('hint.nodes_proportional').format(radius=round(self.editor.proportional_radius, 1))} {text}"
        shown = " ".join(part for part in ((self.axis or "").upper(), self.fields.texts[0]) if part)
        return f"[{shown}] {text}" if shown else text

    def spreads(self):
        """Do the neighbouring nodes follow? (proportional editing)

        Returns:
            True if the neighbouring nodes follow (proportional editing).
        """
        return self.editor.proportional and self.kind in PROPORTIONAL_KINDS

    # -- réglages

    def key(self, event):
        """Key during the gesture: axis, typed value, G G, O. The others do nothing.

        Args:
            event: Qt key event.
        """
        key, plain = event.key(), not event.modifiers() & ~(Qt.KeyboardModifier.KeypadModifier
                                                            | Qt.KeyboardModifier.ShiftModifier)
        if not plain or event.isAutoRepeat() and key != Qt.Key.Key_Backspace:
            return
        if key in AXES:
            self.toggle_axis(AXES[key])
        elif key == Qt.Key.Key_G:
            self.toggle_slide()
        elif key == Qt.Key.Key_O:
            self.toggle_proportional()
        elif key == Qt.Key.Key_Backspace:
            self.fields.backspace()
            self.update()
        elif self.kind != "slide" and event.text() and self.fields.type(event.text()):
            self.update()

    def toggle_axis(self, axis):
        """Lock the move or scale on `axis`, or free it.

        Args:
            axis: "x" or "y" ; ignored by other gestures than move and scale.
        """
        if self.kind in ("move", "scale"):
            self.axis = None if self.axis == axis else axis
            self.update()

    def toggle_slide(self):
        """G during G: along the path, or free again."""
        if self.kind in ("move", "slide"):
            self.kind, self.axis = "slide" if self.kind == "move" else "move", None
            self.fields.reset()
            self.editor.canvas.snap.hide()
            self.update()

    def toggle_proportional(self):
        """Switch proportional editing on or off during the gesture."""
        if self.kind in PROPORTIONAL_KINDS:
            self.restore()
            self.editor.show_gesture(self.start)
            self.editor.proportional = not self.editor.proportional
            self._take_start()
            self.update()

    def wheel(self, delta):
        """Wheel: lines per corner of the bevel, or radius of proportional editing. True if handled.

        Args:
            delta: vertical angle delta of the wheel.

        Returns:
            True if handled.
        """
        if not delta:
            return False
        if self.kind == "bevel":
            self.segments = max(1, min(MAX_BEVEL_SEGMENTS, self.segments + (1 if delta > 0 else -1)))
        elif self.spreads():
            radius = self.editor.proportional_radius * (1.1 if delta > 0 else 1 / 1.1)
            self.editor.proportional_radius = max(0.1, min(10000.0, radius))
        else:
            return False
        self.update()
        return True

    def move(self, scene_pos, shift=False):
        """Set the gesture from the mouse position.

        Args:
            scene_pos: mouse position in the scene.
            shift: True if Shift is held.
        """
        if self.origin is None:
            self.origin = self.mouse = scene_pos
        if self.kind == "rotate":
            center = self.pivot()
            before, now = (math.atan2(p.y() - center.y(), p.x() - center.x()) for p in (self.mouse, scene_pos))
            self.turn += math.remainder(now - before, math.tau)     # suivi pas à pas : plus d'un tour est possible
        self.mouse, self.shift = scene_pos, shift
        self.update()

    # -- application

    def restore(self):
        """The nodes and choice of the start, in the editor."""
        editor = self.editor
        for pi, sub in self.start.items():
            editor.subpaths[pi] = _copy(sub)
        editor.selected, editor.selected_segments = set(self.selected), set(self.selected_segments)

    def update(self):
        """Apply the gesture again from the starting nodes."""
        self.restore()
        if self.mouse is not None or self.fields.value(0) is not None:
            getattr(self, f"_{self.kind}")()
        self.editor.show_gesture(self.start)

    def weights(self):
        """{node: share of the move it follows}: 1 for the chosen nodes; with proportional editing, the others
        follow less and less up to the radius (smooth curve, as in Blender).

        Returns:
            A dictionary {(subpath, node): share of the move followed, from 0 to 1}.
        """
        result = dict.fromkeys(self.selected, 1.0)
        if not self.spreads():
            return result
        if self._distances is None:
            def points(keys):
                return [(self.start[pi].nodes[vi].x, self.start[pi].nodes[vi].y) for pi, vi in keys]
            others = [(pi, vi) for pi, sub in self.start.items() for vi in range(len(sub.nodes))
                      if (pi, vi) not in self.selected]
            from scipy.spatial import cKDTree     # import local : 0,12 s au démarrage, pour l'édition proportionnelle
            found = cKDTree(points(self.selected)).query(points(others))[0] if others else ()
            self._distances = dict(zip(others, found))
        radius = self.editor.proportional_radius
        for key, distance in self._distances.items():
            if distance < radius:
                near = 1.0 - distance / radius
                result[key] = near * near * (3.0 - 2.0 * near)
        return result

    def _apply(self, place):
        """Each node, handles included, goes to place(x, y, share) (scene)."""
        editor = self.editor

        def moved(point, part):
            p = editor.local_to_scene(QPointF(*point))
            q = editor.scene_to_local(QPointF(*place(p.x(), p.y(), part)))
            return q.x(), q.y()

        for (pi, vi), part in self.weights().items():
            before, node = self.start[pi].nodes[vi], editor.subpaths[pi].nodes[vi]
            bezier_nodes.move_node(editor.subpaths[pi], vi, *moved((before.x, before.y), part))
            if node.kind != "auto":                 # les poignées suivent aussi, sinon la courbe se pincerait
                node.handle_in = before.handle_in and moved(before.handle_in, part)
                node.handle_out = before.handle_out and moved(before.handle_out, part)

    def pivot(self):
        """Middle of the nodes chosen at the start (scene).

        Returns:
            The middle of the chosen nodes at the start, in the scene.
        """
        points = [self._scene_point(*key) for key in self.selected]
        return QPointF(sum(p.x() for p in points) / len(points), sum(p.y() for p in points) / len(points))

    def _scene_point(self, pi, vi):
        node = self.start[pi].nodes[vi]
        return self.editor.local_to_scene(QPointF(node.x, node.y))

    def _grabbed(self, keys):
        """The node of `keys` closest to the start of the mouse: it is the one the mouse leads."""
        def distance(key):
            p = self._scene_point(*key)
            return math.hypot(p.x() - self.origin.x(), p.y() - self.origin.y())
        return min(sorted(keys), key=distance)

    def _target(self, key):
        """Where the mouse leads the node `key` (scene)."""
        return self._scene_point(*key) + self.mouse - self.origin

    def _move(self):
        editor, canvas, typed = self.editor, self.editor.canvas, self.fields.value(0)
        snap = canvas.snap
        if typed is not None:                       # mm, vers la droite (X, ou sans axe) ou vers le haut (Y)
            zero, end = canvas.mm_to_scene(0, 0), canvas.mm_to_scene(*((0, typed) if self.axis == "y" else (typed, 0)))
            dx, dy = end.x() - zero.x(), end.y() - zero.y()
            snap.hide()
        else:
            key = self._grabbed(self.selected)
            start, target = self._scene_point(*key), self._target(key)
            if not self.axis and not self.shift:
                target = snap.follow_with(target, editor.snap_targets(self.selected))
            dx, dy = target.x() - start.x(), target.y() - start.y()
            if self.axis:
                dx, dy = (dx, 0.0) if self.axis == "x" else (0.0, dy)
            elif self.shift:
                dx, dy = modifiers.along_axis(dx, dy)
            if self.axis or self.shift:
                snap.hide()
        self._apply(lambda x, y, part: (x + dx * part, y + dy * part))

    def _slide(self):
        editor = self.editor
        chosen = {pi: {vi for p, vi in self.selected if p == pi} for pi in self.start}
        sides = {(pi, vi): where for pi, sub in self.start.items()
                 for vi, where in bezier_nodes.slide_sides(sub, chosen[pi]).items() if where}
        if not sides:
            return
        lead = self._grabbed(sides)
        target = editor.scene_to_local(self._target(lead))
        pi, vi = lead
        sub = self.start[pi]
        best = None                                 # (distance², part du segment, côté)
        for side in sides[lead]:
            i = vi if side == "next" else (vi - 1) % len(sub.nodes)
            t, distance = bezier_nodes.nearest_t(sub.segment(i), target.x(), target.y())
            part = t if side == "next" else 1.0 - t
            if best is None or distance < best[0]:
                best = (distance, part, side)
        _distance, part, side = best
        part = min(part, 0.999)                     # jamais tout à fait sur le voisin : M les réunit
        forward = side if len(sides[lead]) == 2 else "next"
        for (pi, vi), where in sides.items():
            if (pi, vi) == lead:
                go = side
            elif len(where) == 2:
                go = forward
            else:
                go = where[0]
            bezier_nodes.slide_node(editor.subpaths[pi], vi, go, part)

    def _scale(self):
        center, typed = self.pivot(), self.fields.value(0)
        if typed is not None:
            self.factor = typed
        else:
            d0, d = (math.hypot(p.x() - center.x(), p.y() - center.y()) for p in (self.origin, self.mouse))
            floor = SCALE_FLOOR_PX / max(abs(self.editor.canvas.transform().m11()), 0.01)
            self.factor = max(0.0, d / d0 if d0 >= floor else 1.0 + (d - d0) / floor)
        fx = 0.0 if self.axis == "y" else self.factor - 1.0
        fy = 0.0 if self.axis == "x" else self.factor - 1.0
        self._apply(lambda x, y, part: (x + (x - center.x()) * fx * part, y + (y - center.y()) * fy * part))

    def _rotate(self):
        center, typed, turn = self.pivot(), self.fields.value(0), self.turn
        if typed is not None:
            turn = -math.radians(typed)             # sens trigonométrique ; l'axe Y de la scène descend
        elif self.shift:
            step = math.radians(modifiers.ANGLE_STEP)
            turn = round(turn / step) * step

        def place(x, y, part):
            c, s = math.cos(turn * part), math.sin(turn * part)
            dx, dy = x - center.x(), y - center.y()
            return center.x() + dx * c - dy * s, center.y() + dx * s + dy * c
        self._apply(place)

    def _bevel(self):
        editor = self.editor
        distance = self.fields.value(0)
        if distance is None:
            a, b = editor.scene_to_local(self.origin), editor.scene_to_local(self.mouse)
            distance = math.hypot(b.x() - a.x(), b.y() - a.y())
        editor.selected, editor.selected_segments = set(), set()
        for pi, sub in self.start.items():
            corners = path_edit.bevel_corners(sub, [vi for p, vi in self.selected if p == pi])
            editor.subpaths[pi], added = path_edit.bevel(_copy(sub), corners, distance, self.segments)
            editor.selected |= {(pi, vi) for vi in added}
