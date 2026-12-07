"""Édition des nœuds d'un tracé (SvgPathObject), comme dans Inkscape : un point sur chaque nœud ; un clic choisit un
nœud et montre ses poignées de courbe (et celles de ses voisins de son côté), à glisser pour changer la courbe ;
glisser un nœud le déplace avec ses poignées ; double-clic sur un segment pour ajouter un nœud, Suppr pour retirer
le nœud choisi (la courbe garde sa forme), Échap ou Entrée pour sortir. Les boutons de la barre des nœuds changent le
type du nœud choisi (dur, doux, symétrique) et ses segments (droite, courbe). Une forme ou un texte est d'abord
converti en tracé. Les nœuds sont ceux du tracé (vector/bezier_nodes.py) : une courbe reste une courbe."""
from PyQt6.QtCore import QLineF, QPointF, Qt
from PyQt6.QtGui import QBrush, QColor, QCursor, QPen, QTransform
from PyQt6.QtWidgets import QGraphicsEllipseItem, QGraphicsItem, QGraphicsLineItem

from laser_studio.models.vector_objects import SvgPathObject
from laser_studio.vector import bezier_nodes, bezier_path, path_ops

NODE_COLOR = QColor("#ffcc00")
SELECTED_COLOR = QColor("#2a7fff")
CONTROL_COLOR = QColor("#2a7fff")
CONTROL_LINE = QColor(42, 127, 255, 170)


class NodeEditor:
    """`canvas` : VectorCanvasView. `active` : mode nœuds en cours, sur `target_item`."""

    def __init__(self, canvas):
        self.canvas = canvas
        self.active = False
        self.target_item = None
        self.handles = []           # points des nœuds
        self.controls = []          # poignées de courbe du nœud choisi et leurs traits
        self.subpaths = []          # list[bezier_nodes.Subpath] en coordonnées locales objet (mm)
        self.selected = None        # (sous-tracé, nœud) choisi d'un clic
        self.drag_index = None      # (sous-tracé, nœud) pendant un drag
        self.drag_control = None    # (sous-tracé, nœud, "in" | "out") pendant le glisser d'une poignée
        self.drag_pushed_undo = False

    def enter(self, item=None):
        """Active le mode nœuds sur l'item donné (ou la sélection unique)."""
        canvas = self.canvas
        canvas.set_draw_tool(None)
        if item is None:
            selected = canvas.selected_items_vector()
            if len(selected) != 1:
                return False
            item = selected[0]
        item = self._as_path_item(item)
        if item is None or not isinstance(item.obj, SvgPathObject):
            return False

        self.exit()
        self.active = True
        self.target_item = item
        canvas.scene_obj.clearSelection()
        item.setSelected(True)
        # Désactive le déplacement de l'objet pendant l'édition de nœuds
        item.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, False)
        # Nœuds en coords locales (avec scale_x/y déjà appliqué via local_path) ; gardés pendant toute l'édition,
        # avec leur type (dur, doux, symétrique), que le tracé ne garde pas.
        self.subpaths = bezier_path.path_to_subpaths(item.obj.local_path())
        self.rebuild_handles()
        canvas.setCursor(Qt.CursorShape.CrossCursor)
        canvas.nodes_mode_changed.emit(True)
        return True

    def _as_path_item(self, item):
        """Élément d'un tracé (SvgPathObject) pour `item` : une forme ou un texte est d'abord converti en tracé à la
        même place, dans le document (une étape remplacée) ; None si l'objet n'a pas de tracé."""
        obj = item.obj
        if isinstance(obj, SvgPathObject):
            return item
        baked = path_ops.bake_object(obj)
        if baked is None:
            return None
        self.canvas.document.replace([obj], [baked])
        return self.canvas.item_for(baked)

    def exit(self):
        was_active = self.active
        if self.target_item is not None:
            try:
                self.target_item.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, True)
            except RuntimeError:
                pass
        self.clear_handles()
        self.active = False
        self.target_item = None
        self.subpaths = []
        self.selected = None
        self.drag_index = None
        self.drag_control = None
        self.drag_pushed_undo = False
        if not self.canvas.draw_tool:
            self.canvas.setCursor(Qt.CursorShape.ArrowCursor)
        if was_active:
            self.canvas.nodes_mode_changed.emit(False)

    def _remove(self, items):
        for h in items:
            try:
                self.canvas.scene_obj.removeItem(h)
            except RuntimeError:
                pass

    def clear_handles(self):
        self._remove(self.handles + self.controls)
        self.handles = []
        self.controls = []

    def local_to_scene(self, local_pt: QPointF):
        """Point local objet (Y Qt descendant dans local_path) -> scène."""
        item = self.target_item
        if item is None:
            return local_pt
        s = self.canvas.px_per_mm
        # Même pipeline que VectorGraphicsItem.refresh : scale mm->px puis transform item
        return item.mapToScene(QPointF(local_pt.x() * s, local_pt.y() * s))

    def scene_to_local(self, scene_pt: QPointF):
        item = self.target_item
        if item is None:
            return scene_pt
        s = self.canvas.px_per_mm
        p_item = item.mapFromScene(scene_pt)
        return QPointF(p_item.x() / s, p_item.y() / s)

    def _handle_radius(self, pixels=5.0):
        """Rayon (coords scène) d'une poignée : taille constante à l'écran, quel que soit le zoom."""
        return pixels / max(self.canvas.transform().m11(), 0.01)

    def _dot(self, x, y, radius, color, data, z):
        centre = self.local_to_scene(QPointF(x, y))
        dot = QGraphicsEllipseItem(centre.x() - radius, centre.y() - radius, 2 * radius, 2 * radius)
        dot.setBrush(QBrush(color))
        dot.setPen(QPen(QColor("#222222"), 0))
        dot.setZValue(z)
        dot.setData(0, data)
        dot.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, False)
        dot.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, False)
        self.canvas.scene_obj.addItem(dot)
        return dot

    def rebuild_handles(self):
        self.clear_handles()
        item = self.target_item
        if item is None or not isinstance(item.obj, SvgPathObject):
            return
        r = self._handle_radius()
        for pi, sub in enumerate(self.subpaths):
            for vi, node in enumerate(sub.nodes):
                color = SELECTED_COLOR if self.selected == (pi, vi) else NODE_COLOR
                self.handles.append(self._dot(node.x, node.y, r, color, ("node", pi, vi), 2000))
        self.rebuild_controls()

    def visible_controls(self):
        """(sous-tracé, nœud, côté) des poignées montrées : celles du nœud choisi, et celles de ses voisins
        tournées vers lui (elles règlent les deux segments qui le touchent)."""
        if self.selected is None:
            return []
        pi, vi = self.selected
        sub = self.subpaths[pi]
        n = len(sub.nodes)
        shown = [(vi, "in"), (vi, "out")]
        if vi > 0 or sub.closed:
            shown.append(((vi - 1) % n, "out"))
        if vi < n - 1 or sub.closed:
            shown.append(((vi + 1) % n, "in"))
        return [(pi, j, side) for j, side in shown if getattr(sub.nodes[j], f"handle_{side}") is not None]

    def rebuild_controls(self):
        """Poignées de courbe du nœud choisi et leurs traits (seuls redessinés pendant un glisser)."""
        self._remove(self.controls)
        self.controls = []
        r = self._handle_radius(4.0)
        pen = QPen(CONTROL_LINE, 0)
        for pi, j, side in self.visible_controls():
            node = self.subpaths[pi].nodes[j]
            hx, hy = getattr(node, f"handle_{side}")
            line = QGraphicsLineItem(QLineF(self.local_to_scene(QPointF(node.x, node.y)),
                                            self.local_to_scene(QPointF(hx, hy))))
            line.setPen(pen)
            line.setZValue(1999)
            self.canvas.scene_obj.addItem(line)
            self.controls.append(line)
            self.controls.append(self._dot(hx, hy, r, CONTROL_COLOR, ("ctrl", pi, j, side), 2001))

    def _store_subpaths(self):
        """Nœuds -> tracé de l'objet. Si scale_x/y != 1, local_path applique le scale : on stocke le
        tracé « non scalé »."""
        item = self.target_item
        path = bezier_path.subpaths_to_path(self.subpaths)
        sx = getattr(item.obj, "scale_x", 1.0) or 1.0
        sy = getattr(item.obj, "scale_y", 1.0) or 1.0
        if abs(sx - 1.0) > 1e-9 or abs(sy - 1.0) > 1e-9:
            t = QTransform()
            t.scale(1.0 / sx, 1.0 / sy)
            path = t.map(path)
        item.obj._local_path_data = path
        item.refresh()

    def apply_subpaths(self):
        item = self.target_item
        if item is None or not isinstance(item.obj, SvgPathObject):
            return
        self._store_subpaths()
        self.rebuild_handles()

    def _hit(self, scene_pos, kind):
        hit_r = 8.0 / max(self.canvas.transform().m11(), 0.01)
        best = None
        best_d = hit_r * hit_r
        for h in (self.controls if kind == "ctrl" else self.handles):
            data = h.data(0)
            if not data or data[0] != kind:
                continue
            c = h.rect().center()
            # rect is in item coords = scene for these items
            d = (c.x() - scene_pos.x()) ** 2 + (c.y() - scene_pos.y()) ** 2
            if d <= best_d:
                best_d = d
                best = tuple(data[1:])
        return best

    def hit_handle(self, scene_pos):
        """(sous-tracé, nœud) du point de nœud sous `scene_pos`, ou None."""
        return self._hit(scene_pos, "node")

    def hit_control(self, scene_pos):
        """(sous-tracé, nœud, côté) de la poignée de courbe sous `scene_pos`, ou None."""
        return self._hit(scene_pos, "ctrl")

    def hit_segment(self, scene_pos):
        """Renvoie (sous-tracé, segment, t) du segment (droite ou courbe) proche de `scene_pos`, ou None."""
        max_dist = 8.0 / max(self.canvas.transform().m11(), 0.01) / max(self.canvas.px_per_mm, 1e-6)
        local_pos = self.scene_to_local(scene_pos)
        best, best_d = None, max_dist * max_dist
        for pi, sub in enumerate(self.subpaths):
            for i in range(sub.segment_count()):
                t, d = bezier_nodes.nearest_t(sub.segment(i), local_pos.x(), local_pos.y())
                if d < best_d:
                    best, best_d = (pi, i, t), d
        return best

    def delete_selected_node(self):
        """Supprime le nœud en cours de glisser, sinon le nœud choisi, en gardant la forme de la courbe ; un
        sous-tracé réduit à un seul nœud disparaît entier, et l'objet s'il ne lui reste rien."""
        canvas = self.canvas
        target = self.drag_index or self.selected
        if not self.active or target is None:
            return False
        pi, vi = target
        if pi >= len(self.subpaths) or vi >= len(self.subpaths[pi].nodes):
            return False
        canvas.push_undo_snapshot()
        self.drag_index = self.selected = None
        if not bezier_nodes.delete_node(self.subpaths[pi], vi):
            self.subpaths.pop(pi)
            if not self.subpaths:
                # Plus rien : supprimer l'objet
                item = self.target_item
                self.exit()
                if item is not None:
                    canvas.document.remove(item.obj)
                return True
        self.apply_subpaths()
        return True

    # -- barre des nœuds (commandes node_cusp, node_smooth…, VectorEditorController)

    def set_node_kind(self, kind):
        """Type du nœud choisi : "cusp", "smooth" ou "symmetric". Faux sans nœud choisi."""
        if not self.active or self.selected is None:
            return False
        pi, vi = self.selected
        self.canvas.push_undo_snapshot()
        bezier_nodes.set_kind(self.subpaths[pi], vi, kind)
        self.apply_subpaths()
        return True

    def set_segments(self, curve):
        """Les segments qui touchent le nœud choisi deviennent des courbes (`curve`) ou des droites. Faux sans
        nœud choisi."""
        if not self.active or self.selected is None:
            return False
        pi, vi = self.selected
        sub = self.subpaths[pi]
        n = len(sub.nodes)
        if sub.closed:
            segments = {(vi - 1) % n, vi}
        else:
            segments = {i for i in (vi - 1, vi) if 0 <= i < n - 1}
        if not segments:
            return False
        self.canvas.push_undo_snapshot()
        for i in segments:
            bezier_nodes.set_segment(sub, i, curve)
        self.apply_subpaths()
        return True

    # -- événements (mode nœuds actif)

    def press(self, event):
        """Clic gauche : sur une poignée de courbe, début de son glisser ; sur un nœud, il devient le nœud choisi
        (ses poignées apparaissent) et son glisser commence ; ailleurs, plus de nœud choisi."""
        scene_pos = self.canvas.mapToScene(event.position().toPoint())
        control = self.hit_control(scene_pos)
        if control is not None:
            self.drag_control = control
            self.drag_pushed_undo = False
            event.accept()
            return
        hit = self.hit_handle(scene_pos)
        if hit is not None:
            self.drag_index = hit
            self.drag_pushed_undo = False
        if hit != self.selected:
            self.selected = hit
            self.rebuild_handles()
        event.accept()

    def move(self, event):
        """Glisser d'un nœud ou d'une poignée. Renvoie True si l'événement est traité."""
        dragging = self.drag_index is not None or self.drag_control is not None
        if not (self.active and dragging and event.buttons() & Qt.MouseButton.LeftButton):
            return False
        canvas = self.canvas
        if not self.drag_pushed_undo:
            canvas.push_undo_snapshot()
            self.drag_pushed_undo = True
        local = self.scene_to_local(canvas.mapToScene(event.position().toPoint()))
        if self.drag_control is not None:
            pi, vi, side = self.drag_control
            bezier_nodes.move_handle(self.subpaths[pi], vi, side, local.x(), local.y())
        else:
            pi, vi = self.drag_index
            if pi >= len(self.subpaths) or vi >= len(self.subpaths[pi].nodes):
                event.accept()
                return True
            bezier_nodes.move_node(self.subpaths[pi], vi, local.x(), local.y())
            # Mise à jour légère : seule la poignée du nœud déplacé
            for h in self.handles:
                if h.data(0) == ("node", pi, vi):
                    r = self._handle_radius()
                    sp = self.local_to_scene(local)
                    h.setRect(sp.x() - r, sp.y() - r, 2 * r, 2 * r)
                    break
        item = self.target_item
        if item is not None and isinstance(item.obj, SvgPathObject):
            self._store_subpaths()
            self.rebuild_controls()
        event.accept()
        return True

    def release(self, event):
        if self.drag_index is not None or self.drag_control is not None:
            self.rebuild_handles()
            self.drag_index = None
            self.drag_control = None
            self.drag_pushed_undo = False
        event.accept()

    def double_click(self, event):
        """Double-clic sur un segment (pas sur un nœud) : ajoute un nœud, qui devient le nœud choisi. Renvoie True
        si traité."""
        if not (self.active and event.button() == Qt.MouseButton.LeftButton):
            return False
        scene_pos = self.canvas.mapToScene(event.position().toPoint())
        if self.hit_handle(scene_pos) is not None or self.hit_control(scene_pos) is not None:
            return False
        hit = self.hit_segment(scene_pos)
        if hit is None:
            return False
        pi, segment, t = hit
        self.canvas.push_undo_snapshot()
        index = bezier_nodes.split_segment(self.subpaths[pi], segment, t)     # la courbe garde sa forme
        self.selected = (pi, index)
        self.apply_subpaths()
        event.accept()
        return True

    def delete_key(self):
        """Suppr / Retour arrière : supprime le nœud en cours de glisser, sinon le nœud choisi, sinon celui sous la
        souris."""
        if self.drag_index is not None or self.selected is not None:
            self.delete_selected_node()
            return
        scene_pos = self.canvas.mapToScene(self.canvas.mapFromGlobal(QCursor.pos()))
        hit = self.hit_handle(scene_pos)
        if hit is not None:
            self.drag_index = hit
            self.delete_selected_node()
