"""Outil « Modifier » (lettre K, comme le menu Modifier de Fusion) : retouches des tracés au clic, l'outil reste
actif. Au survol, ce qui va changer s'affiche en rouge ; le clic l'applique (une étape d'annulation).

- ajuster (« trim ») : retire le morceau de contour entre les deux croisements qui encadrent le clic ;
- prolonger (« extend ») : allonge l'extrémité la plus proche jusqu'au contour suivant ;
- congé (« fillet ») et chanfrein (« chamfer ») : arrondit ou coupe le coin le plus proche (Maj : tous les coins
  du contour), au rayon ou à la distance tapés au clavier ;
- décaler (« offset ») : un clic choisit l'objet, la souris règle la distance (ou on la tape), un second clic
  ou Entrée ajoute le contour décalé ;
- pont (« tab ») : un clic sur un contour fermé y pose un pont de maintien (calque de découpe), un clic sur un
  pont le retire, le glisser le déplace le long du contour (VectorObject.world_tab_points) ;
- région (« region ») : un clic dans une zone fermée par des traits qui se croisent y crée la forme de cette zone
  (vector/region_fill.py), sur le calque des formes dessinées ;
- ciseaux (« scissors ») : coupe un tracé au point cliqué (sans intersection requise) ; un ouvert devient deux
  objets séparés, un fermé s'ouvre en ce point. Après une seconde coupe, le morceau compris entre les deux coupes
  est déjà sélectionné : Suppr pour l'enlever, sans dégrouper. Les trous restent avec leur forme. Maj + clic :
  retire directement le segment cliqué, jusqu'au nœud ou au croisement le plus proche de chaque côté (comme
  Ajuster de Fusion 360).

La géométrie est dans vector/path_edit.py ; l'objet retouché devient un tracé (path_ops.subpaths_object).
"""
import math

from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QColor, QCursor, QPainter, QPainterPath, QPen, QPixmap, QPolygonF, QTransform

from laser_studio.i18n import tr
from laser_studio.models.vector_objects import GroupObject, RasterObject
from laser_studio.ui.vector_editor.tools.base import CanvasTool
from laser_studio.ui.vector_editor.tools.dimensions import DimensionInput, DimensionLabel
from laser_studio.ui.vector_editor.tools.drawing import TOOL_VARIANTS
from laser_studio.vector import bezier_path, path_edit, path_ops
from laser_studio.vector.region_fill import RegionMap
from laser_studio.vector.bezier_nodes import Node, Subpath, point_at

MODIFY_TOOLS = TOOL_VARIANTS["trim"] + ("scissors",)   # les ciseaux ont leur propre bouton (S)
CUT_MATCH_MM = 0.05     # ciseaux : un morceau dont l'extrémité est à moins de cela de la coupe précédente la touche
# Cote tapée de chaque mode, et sa valeur de départ (mm).
FIELDS = {"fillet": "radius", "chamfer": "distance", "offset": "distance"}
DEFAULTS = {"fillet": 2.0, "chamfer": 1.0}
PICK_PX = 10           # distance au curseur (pixels écran) pour viser un contour ou un coin
PREVIEW_COLOR = "#ff4d4d"


def _scissors_cursor():
    """Curseur en forme de ciseaux (aperçu clair du mode actif)."""
    size = 32
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    pen = QPen(QColor("#1a1a1a"), 2.2)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    # Deux lames en X + anneaux
    painter.drawLine(8, 6, 20, 22)
    painter.drawLine(20, 6, 8, 22)
    painter.drawEllipse(4, 20, 8, 8)
    painter.drawEllipse(20, 20, 8, 8)
    painter.setPen(QPen(QColor("#e53935"), 2.0))
    painter.drawLine(14, 2, 14, 12)   # trait de coupe
    painter.end()
    return QCursor(pm, 14, 10)


class ModifyTool(CanvasTool):
    """`canvas` : VectorCanvasView."""

    def __init__(self, canvas):
        super().__init__(canvas)
        self.mode = None
        self.values = dict(DEFAULTS)
        self.fields = DimensionInput()
        self.label = DimensionLabel(canvas)
        self.preview = None
        self._entries = None           # [(objet, sous-tracés monde, polylignes)] des objets visibles
        self.offset_target = None      # décalage : l'objet choisi au premier clic
        self.offset_live = 0.0
        self.cursor = None             # dernier point survolé, en mm
        self.tab_drag = None           # pont : [objet, n° du pont, déplacé ?] pendant un glisser
        self._cursor = None            # curseur des ciseaux, dessiné au premier besoin
        self._last_cut = None          # ciseaux : point (mm) de la dernière coupe (morceau entre deux coupes)
        self._plan_cut = None          # ciseaux : (point, morceaux) de la coupe que plan() vient de calculer
        self._regions = None           # région : image des contours (RegionMap), refaite quand le dessin change

    # -- contrat des outils (tools/base.py)

    def set_mode(self, mode):
        self.cancel()
        self.mode = mode if mode in MODIFY_TOOLS else None
        self.fields.reset([FIELDS[self.mode]] if self.mode in FIELDS else [])

    def tool_cursor(self):
        """Curseur propre au mode actif (ciseaux), ou None : la croix habituelle des outils."""
        if self.mode != "scissors":
            return None
        if self._cursor is None:
            self._cursor = _scissors_cursor()
        return self._cursor

    def in_progress(self):
        return self.offset_target is not None or self.fields.typed() or self.tab_drag is not None

    def cancel(self):
        self._last_cut = None
        self.offset_target = None
        self.tab_drag = None
        self.fields.reset()
        self._clear_preview()
        self.label.hide()

    def commit(self):
        if self.mode == "offset" and self.offset_target is not None:
            return self._apply_offset()
        if self.fields.typed():                 # rayon ou distance tapés : gardés pour les clics suivants
            value = self.fields.value(0)
            if value is not None and value > 0:
                self.values[self.mode] = value
            self.fields.reset()
            self._update(self.cursor)
            return True
        return False

    def undo_step(self):
        if not self.fields.backspace():
            self.cancel()
        self._update(self.cursor)

    def key(self, event):
        if self.mode not in FIELDS or not (event.text() and self.fields.type(event.text())):
            return False
        self._update(self.cursor)
        return True

    def hint(self):
        if self.mode is None:
            return ""
        if self.mode == "offset":
            text = tr("hint.offset_2" if self.offset_target is not None else "hint.offset_1")
        else:
            text = tr(f"hint.{self.mode}")
        if self.mode in DEFAULTS:
            text += "   " + self.fields.display([self.values[self.mode]])
        return text

    def invalidate(self, *_args):
        """Le document a changé : contours à relire au prochain survol."""
        self._entries = None
        self._regions = None

    # -- contours du dessin

    def entries(self):
        if self._entries is None:
            self._entries = []
            for item in self.canvas.items.all():
                if item.inactive or isinstance(item.obj, RasterObject):
                    continue
                try:
                    subs = path_ops.world_subpaths(item.obj)
                except Exception:   # objet sans tracé calculable : ni retouché, ni limite
                    continue
                self._entries.append((item.obj, subs, [path_edit.polyline(sub) for sub in subs]))
        return self._entries

    def _others(self, obj, index):
        """Polylignes de tous les contours, sauf le sous-tracé `index` de `obj`."""
        return [line for other, _subs, lines in self.entries() for k, line in enumerate(lines)
                if not (other is obj and k == index)]

    def _tolerance(self):
        scale = max(abs(self.canvas.transform().m11()), 1e-6)
        return PICK_PX / (self.canvas.px_per_mm * scale)

    def _fixed(self, obj):
        """Verrouillé, ou hors du groupe ouvert : sert de limite, mais ne se retouche pas."""
        return obj.is_locked() or self.canvas.document.is_outside(obj)

    def _nearest(self, pos):
        """(objet, n° du sous-tracé, u, distance) du contour modifiable le plus proche de `pos` (mm), ou None."""
        best = None
        for obj, subs, _lines in self.entries():
            if self._fixed(obj):
                continue
            for k, sub in enumerate(subs):
                u, dist = path_edit.nearest_position(sub, *pos)
                if dist <= self._tolerance() and (best is None or dist < best[3]):
                    best = (obj, k, u, dist)
        return best

    # -- ce que le clic changerait

    def plan(self, pos, all_corners=False):
        """(objet, nouveaux sous-tracés, aperçu [sous-tracés]) du clic en `pos` (mm), ou None."""
        hit = self._nearest(pos)
        if hit is None:
            return None
        obj, k, u, _dist = hit
        subs = next(s for o, s, _l in self.entries() if o is obj)
        sub = subs[k]
        if self.mode == "trim":
            cuts = path_edit.crossings(sub, self._others(obj, k))
            removed = path_edit.removed_piece(sub, u, cuts)
            return obj, subs[:k] + path_edit.trim(sub, u, cuts) + subs[k + 1:], [removed] if removed else []
        if self.mode == "extend":
            at_end = u > sub.segment_count() / 2
            longer = path_edit.extend(sub, at_end, self._others(obj, k))
            if longer is None:
                return None
            old, new = (sub.nodes[-1], longer.nodes[-1]) if at_end else (sub.nodes[0], longer.nodes[0])
            added = Subpath([Node(old.x, old.y), Node(new.x, new.y)])
            return obj, subs[:k] + [longer] + subs[k + 1:], [added]
        if self.mode in ("fillet", "chamfer"):
            operation = path_edit.fillet if self.mode == "fillet" else path_edit.chamfer
            value = self.fields.value(0) or self.values[self.mode]
            if all_corners:
                new = path_edit.corners_applied(sub, operation, value)
            else:
                i = min(range(len(sub.nodes)), key=lambda n: (sub.nodes[n].x - pos[0]) ** 2
                        + (sub.nodes[n].y - pos[1]) ** 2)
                near = ((sub.nodes[i].x - pos[0]) ** 2 + (sub.nodes[i].y - pos[1]) ** 2) ** 0.5
                new = operation(sub, i, value) if near <= self._tolerance() * 2 else None
            if new is None:
                return None
            return obj, subs[:k] + [new] + subs[k + 1:], [new]
        if self.mode == "scissors" and all_corners:     # Maj : retirer le segment entier
            return self._plan_segment_removal(obj, subs, k, sub, u)
        if self.mode == "scissors":
            parts = path_edit.break_at(sub, u)
            if not parts or (len(parts) == 1 and parts[0] is sub):
                return None                     # extrémité d'un ouvert : rien à couper
            # Aperçu : un trait perpendiculaire au point de coupe
            mark = path_edit.break_mark(sub, u, length_mm=max(1.2, self._tolerance() * 3))
            i = min(int(u), sub.segment_count() - 1)
            self._plan_cut = (point_at(sub.segment(i), u - i), parts)
            return obj, subs[:k] + parts + subs[k + 1:], [] if mark is None else [mark]
        return None

    def _plan_segment_removal(self, obj, subs, k, sub, u):
        """Ciseaux + Maj : retire le segment (droite ou courbe) sous u, jusqu'au nœud ou au croisement le plus
        proche de chaque côté, comme « Ajuster » de Fusion 360. Même résultat que plan()."""
        end = sub.segment_count()
        if end < 1:
            return None
        i = min(int(math.floor(u + 1e-9)), end - 1)
        inside = [c for c in path_edit.crossings(sub, self._others(obj, k)) if i < c < i + 1]
        cuts = sorted({float(i), float(i + 1), *inside})
        removed = path_edit.removed_piece(sub, u, cuts)
        return obj, subs[:k] + path_edit.trim(sub, u, cuts) + subs[k + 1:], [] if removed is None else [removed]

    # -- événements

    # -- ponts de maintien

    def _tab_at(self, pos):
        """(objet, n° du pont) du pont posé près de `pos` (mm), ou None."""
        for obj, _subs, _lines in self.entries():
            if self._fixed(obj):
                continue
            for index, (x, y) in enumerate(obj.world_tab_points()):
                if ((x - pos[0]) ** 2 + (y - pos[1]) ** 2) ** 0.5 <= self._tolerance():
                    return obj, index
        return None

    def _tab_spot(self, pos, only=None):
        """(objet, point) du contour fermé le plus proche de `pos` où poser un pont (de `only` s'il est donné)."""
        best = None
        for obj, subs, _lines in self.entries():
            if self._fixed(obj) or (only is not None and obj is not only):
                continue
            for sub in subs:
                if not sub.closed:
                    continue
                u, dist = path_edit.nearest_position(sub, *pos)
                if (only is not None or dist <= self._tolerance()) and (best is None or dist < best[2]):
                    i = min(int(u), sub.segment_count() - 1)
                    best = (obj, point_at(sub.segment(i), u - i), dist)
        return None if best is None else best[:2]

    def _press_tab(self, pos):
        canvas = self.canvas
        hit = self._tab_at(pos)
        if hit is not None:
            canvas.push_undo_snapshot()
            self.tab_drag = [hit[0], hit[1], False]
            return
        spot = self._tab_spot(pos)
        if spot is None:
            return
        obj, point = spot
        canvas.push_undo_snapshot()
        obj.set_world_tab_points(obj.world_tab_points() + [point])
        canvas.document.notify_changed([obj])

    def _drag_tab(self, pos):
        obj, index, _moved = self.tab_drag
        spot = self._tab_spot(pos, only=obj)
        if spot is None:
            return
        points = obj.world_tab_points()
        points[index] = spot[1]
        obj.set_world_tab_points(points)
        self.tab_drag[2] = True
        self.canvas.document.notify_changed([obj])

    def release(self, event):
        """Fin d'un glisser de pont : un simple clic sur un pont le retire. True si l'événement est pris."""
        if self.tab_drag is None or event.button() != Qt.MouseButton.LeftButton:
            return False
        obj, index, moved = self.tab_drag
        self.tab_drag = None
        if not moved:
            points = obj.world_tab_points()
            del points[index]
            obj.set_world_tab_points(points)
            self.canvas.document.notify_changed([obj])
        self._update(self.cursor)
        event.accept()
        return True

    def _preview_tabs(self, pos):
        """Les ponts déjà posés, et l'endroit où un clic en poserait un."""
        radius = self._tolerance() * 0.5
        path = QPainterPath()
        for obj, _subs, _lines in self.entries():
            for x, y in obj.world_tab_points():
                path.addEllipse(QPointF(x, y), radius, radius)
        spot = None if self._tab_at(pos) is not None else self._tab_spot(pos)
        if spot is not None:
            path.addRect(spot[1][0] - radius, spot[1][1] - radius, 2 * radius, 2 * radius)
        self._show_path(path)

    def move(self, event):
        if self.canvas.draw_tool not in MODIFY_TOOLS:
            return False
        pos = self.canvas.scene_to_mm(self.canvas.mapToScene(event.position().toPoint()))
        if self.tab_drag is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self._drag_tab(pos)
        self._update(pos, bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier))
        event.accept()
        return True

    def press(self, event):
        pos = self.canvas.scene_to_mm(self.canvas.mapToScene(event.position().toPoint()))
        shift = bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier)
        event.accept()
        if self.mode == "tab":
            self._press_tab(pos)
            self._update(pos)
            return
        if self.mode == "region":
            self._fill_region(pos)
            self._update(pos)
            return
        if self.mode == "offset":
            if self.offset_target is not None:
                self._apply_offset()
            else:
                hit = self._nearest(pos)
                if hit is not None and path_ops.can_offset(hit[0]):
                    self.offset_target = hit[0]
                    self.fields.reset()
            self._update(pos)
            return
        planned = self.plan(pos, shift)
        if planned is None:
            return
        obj, subs, _preview = planned
        if self.mode == "scissors":
            if shift:                                   # segment retiré : rien à sélectionner ensuite
                self._replace_cut(obj, subs, removal=True)
                self._last_cut = None
            else:
                cut, parts = self._plan_cut if self._plan_cut is not None else (None, ())
                self._replace_cut(obj, subs, parts, self._last_cut)
                self._last_cut = cut
        else:
            self._replace(obj, subs)
        self._update(pos, shift)

    # -- application

    def _replace(self, obj, subs):
        canvas = self.canvas
        canvas.push_undo_snapshot()
        new = path_ops.subpaths_object(subs, obj)
        if new is None:
            canvas.document.remove(obj)
        else:
            canvas.document.replace([obj], [new])
        self.invalidate()

    def _subpath_length(self, sub):
        """Longueur approximative d'un sous-tracé (mm), pour choisir le morceau le plus court."""
        total = 0.0
        for _u0, a, _u1, b in path_edit.pieces(sub):   # (u0, point0, u1, point1)
            total += math.hypot(b[0] - a[0], b[1] - a[1])
        return total

    def _touches(self, sub, point):
        """`sub` (ouvert) a-t-il une extrémité sur `point` (mm) ?"""
        if point is None or not sub.nodes:
            return False
        return any(math.hypot(n.x - point[0], n.y - point[1]) <= CUT_MATCH_MM for n in (sub.nodes[0], sub.nodes[-1]))

    def _released(self, obj, cut):
        """Ciseaux sur un groupe : (objets du groupe rendus à leur place, celui qui porte le contour `cut`, ses
        sous-tracés), pour ne retoucher que cet objet. Un groupe combiné (union…) ou un autre objet reste entier."""
        others = []
        while isinstance(obj, GroupObject) and not obj.is_boolean():
            children, owner = obj.released_children(), None
            for child in children:
                if owner is None and not child.is_ignored() and not isinstance(child, RasterObject) and any(
                        path_edit.same_shape(sub, cut) for sub in path_ops.world_subpaths(child)):
                    owner = child
            if owner is None:
                break
            others += [child for child in children if child is not owner]
            obj = owner
        return others, obj, path_ops.world_subpaths(obj)

    def _replace_cut(self, obj, subs, parts=(), previous_cut=None, removal=False):
        """Remplace `obj` par ce que les ciseaux en laissent. Seul le contour coupé se sépare : ses trous (et le
        contour dont il est lui-même un trou) restent avec lui dans un même objet, et les autres contours de
        l'objet gardent le leur. Un groupe rend ses objets, seul celui qui est coupé change.

        `parts` : les morceaux que la coupe vient de produire. Quand ils sont deux, un seul est sélectionné, à part,
        prêt pour Suppr : celui qui est compris entre la coupe précédente (`previous_cut`) et celle-ci, sinon le plus
        court. `removal` : un segment vient d'être retiré (Maj), l'objet disparaît s'il ne reste rien et rien n'est
        sélectionné.
        """
        canvas = self.canvas
        before = next(s for o, s, _l in self.entries() if o is obj)
        cut = next(sub for sub in before if not any(sub is kept for kept in subs))
        pieces = [sub for sub in subs if not any(sub is old for old in before)]
        canvas.push_undo_snapshot()             # avant de dégrouper : un objet rendu change de place
        released, owner, contours = self._released(obj, cut)
        k = next((i for i, sub in enumerate(contours) if path_edit.same_shape(sub, cut)), 0)
        figure = path_edit.family([path_edit.polyline(sub) for sub in contours], k)
        related = [sub for i, sub in enumerate(contours) if i in figure and i != k]
        apart = [sub for i, sub in enumerate(contours) if i not in figure]
        chosen = None
        if len(parts) == 2:
            between = [sub for sub in parts if self._touches(sub, previous_cut)]
            chosen = min(between if len(between) == 1 else parts, key=self._subpath_length)
        rest = [sub for sub in pieces if sub is not chosen]
        bodies = [rest + related] if related else [[sub] for sub in rest]
        made = [path_ops.subpaths_object(body, owner) for body in ([apart] if apart else []) + bodies]
        alone = None if chosen is None else path_ops.subpaths_object([chosen], owner)
        canvas.document.replace([obj], released + [new for new in (*made, alone) if new is not None])
        picked = [] if removal else [alone] if alone is not None else [made[-1]] if made and made[-1] else []
        canvas.select_objects(picked)
        self.invalidate()

    def _region_path(self, pos):
        """Tracé de la zone fermée sous `pos` (mm), vide hors d'une zone fermée."""
        if self._regions is None:
            self._regions = RegionMap([line for _obj, _subs, lines in self.entries() for line in lines])
        path = QPainterPath()
        path.setFillRule(Qt.FillRule.OddEvenFill)
        for contour in self._regions.region_at(*pos) or ():
            path.addPolygon(QPolygonF([QPointF(x, y) for x, y in contour]))
            path.closeSubpath()
        return path

    def _fill_region(self, pos):
        path = self._region_path(pos)
        if path.isEmpty():
            return False
        obj = path_ops.world_path_to_svg_object(path, self.canvas.drawing.default_layer_id(), source_tag="path")
        self.canvas.push_undo_snapshot()
        self.canvas.document.add(obj)
        self.invalidate()
        return True

    def _offset_distance(self):
        typed = self.fields.value(0)
        return typed if typed is not None else self.offset_live

    def _apply_offset(self):
        obj, distance = self.offset_target, self._offset_distance()
        self.offset_target = None
        self.fields.reset()
        if not distance:
            return False
        shifted, _failed = path_ops.offset_object(obj, distance)
        if shifted is None:                     # détail plus fin que le décalage : l'aperçu était déjà vide
            return False
        self.canvas.push_undo_snapshot()
        self.canvas.document.add(shifted)
        self.invalidate()
        return True

    # -- aperçu

    def _update(self, pos, all_corners=False):
        self.cursor = pos
        if pos is None or self.mode is None:
            self._clear_preview()
            return
        if self.mode == "offset":
            self._preview_offset(pos)
            return
        if self.mode == "tab":
            self._preview_tabs(pos)
            return
        if self.mode == "region":
            self._show_path(self._region_path(pos))
            return
        planned = self.plan(pos, all_corners)
        self._show([] if planned is None else planned[2])

    def _preview_offset(self, pos):
        if self.offset_target is None:
            hit = self._nearest(pos)
            self._show_path(hit[0].world_path() if hit is not None else QPainterPath())
            return
        obj = self.offset_target
        dist = min(path_edit.nearest_position(sub, *pos)[1] for sub in path_ops.world_subpaths(obj))
        self.offset_live = -dist if obj.world_path().contains(QPointF(*pos)) else dist
        distance = self._offset_distance()
        shifted = path_ops.offset_object(obj, distance)[0] if distance else None
        self._show_path(shifted.world_path() if shifted is not None else QPainterPath())
        self.label.show(self.canvas.mm_to_scene(*pos), self.fields.display([self.offset_live]))

    def _show(self, subpaths):
        self._show_path(bezier_path.subpaths_to_path([s for s in subpaths if s is not None]))

    def _show_path(self, world_path):
        canvas = self.canvas
        origin, unit = canvas.mm_to_scene(0, 0), canvas.mm_to_scene(1, 1)
        to_scene = QTransform(unit.x() - origin.x(), 0, 0, unit.y() - origin.y(), origin.x(), origin.y())
        if self.preview is None:
            pen = QPen(QColor(PREVIEW_COLOR), 2.5)
            pen.setCosmetic(True)
            self.preview = canvas.scene_obj.addPath(QPainterPath(), pen)
            self.preview.setZValue(1500)
        self.preview.setPath(to_scene.map(world_path))

    def _clear_preview(self):
        if self.preview is not None:
            try:
                self.canvas.scene_obj.removeItem(self.preview)
            except RuntimeError:
                pass
            self.preview = None
