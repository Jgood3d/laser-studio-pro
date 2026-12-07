"""Édition des nœuds d'un tracé (SvgPathObject) : poignées sur chaque nœud, glisser un nœud,
double-clic sur un segment pour en ajouter un, Suppr pour le retirer, Échap pour sortir. Une forme ou
un texte est d'abord converti en tracé. Les nœuds sont ceux du tracé (vector/bezier_nodes.py) : une courbe
reste une courbe, avec ses vrais nœuds, au lieu d'être découpée en petites droites."""
from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QBrush, QColor, QCursor, QPen, QTransform
from PyQt6.QtWidgets import QGraphicsEllipseItem, QGraphicsItem

from laser_studio.models.vector_objects import SvgPathObject
from laser_studio.vector import bezier_nodes, bezier_path, path_ops


class NodeEditor:
    """`canvas` : VectorCanvasView. `active` : mode nœuds en cours, sur `target_item`."""

    def __init__(self, canvas):
        self.canvas = canvas
        self.active = False
        self.target_item = None
        self.handles = []
        self.subpaths = []          # list[bezier_nodes.Subpath] en coordonnées locales objet (mm)
        self.drag_index = None      # (sous-tracé, nœud) pendant un drag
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
        self.drag_index = None
        self.drag_pushed_undo = False
        if not self.canvas.draw_tool:
            self.canvas.setCursor(Qt.CursorShape.ArrowCursor)
        if was_active:
            self.canvas.nodes_mode_changed.emit(False)

    def clear_handles(self):
        for h in self.handles:
            try:
                self.canvas.scene_obj.removeItem(h)
            except RuntimeError:
                pass
        self.handles = []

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

    def _handle_radius(self):
        """Rayon (coords scène) d'une poignée : taille constante à l'écran, quel que soit le zoom."""
        return 5.0 / max(self.canvas.transform().m11(), 0.01)

    def rebuild_handles(self):
        self.clear_handles()
        item = self.target_item
        if item is None or not isinstance(item.obj, SvgPathObject):
            return
        # Nœuds en coords locales (avec scale_x/y déjà appliqué via local_path)
        self.subpaths = bezier_path.path_to_subpaths(item.obj.local_path())
        for pi, sub in enumerate(self.subpaths):
            for vi, node in enumerate(sub.nodes):
                scene_pt = self.local_to_scene(QPointF(node.x, node.y))
                r = self._handle_radius()
                handle = QGraphicsEllipseItem(scene_pt.x() - r, scene_pt.y() - r, 2 * r, 2 * r)
                handle.setBrush(QBrush(QColor("#ffcc00")))
                handle.setPen(QPen(QColor("#222222"), 0))
                handle.setZValue(2000)
                handle.setData(0, ("node", pi, vi))
                handle.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, False)
                handle.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, False)
                self.canvas.scene_obj.addItem(handle)
                self.handles.append(handle)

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

    def hit_handle(self, scene_pos):
        hit_r = 8.0 / max(self.canvas.transform().m11(), 0.01)
        best = None
        best_d = hit_r * hit_r
        for h in self.handles:
            data = h.data(0)
            if not data or data[0] != "node":
                continue
            c = h.rect().center()
            # rect is in item coords = scene for these items
            d = (c.x() - scene_pos.x()) ** 2 + (c.y() - scene_pos.y()) ** 2
            if d <= best_d:
                best_d = d
                best = (data[1], data[2])
        return best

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
        """Supprime le nœud cliqué (drag_index) ; un sous-tracé réduit à un seul nœud disparaît entier, et
        l'objet s'il ne lui reste rien."""
        canvas = self.canvas
        if not self.active or self.drag_index is None:
            return False
        pi, vi = self.drag_index
        if pi >= len(self.subpaths) or vi >= len(self.subpaths[pi].nodes):
            return False
        canvas.push_undo_snapshot()
        self.drag_index = None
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

    # -- événements (mode nœuds actif)

    def press(self, event):
        """Clic gauche : début du glisser d'un sommet (un clic sur un segment ne fait rien)."""
        hit = self.hit_handle(self.canvas.mapToScene(event.position().toPoint()))
        if hit is not None:
            self.drag_index = hit
            self.drag_pushed_undo = False
        event.accept()

    def move(self, event):
        """Glisser d'un sommet. Renvoie True si l'événement est traité."""
        if not (self.active and self.drag_index is not None and event.buttons() & Qt.MouseButton.LeftButton):
            return False
        canvas = self.canvas
        if not self.drag_pushed_undo:
            canvas.push_undo_snapshot()
            self.drag_pushed_undo = True
        local = self.scene_to_local(canvas.mapToScene(event.position().toPoint()))
        pi, vi = self.drag_index
        if pi < len(self.subpaths) and vi < len(self.subpaths[pi].nodes):
            bezier_nodes.move_node(self.subpaths[pi], vi, local.x(), local.y())
            # Mise à jour légère : tracé de l'objet + seule la poignée concernée
            item = self.target_item
            if item is not None and isinstance(item.obj, SvgPathObject):
                self._store_subpaths()
                for h in self.handles:
                    data = h.data(0)
                    if data and data[0] == "node" and data[1] == pi and data[2] == vi:
                        r = self._handle_radius()
                        sp = self.local_to_scene(local)
                        h.setRect(sp.x() - r, sp.y() - r, 2 * r, 2 * r)
                        break
        event.accept()
        return True

    def release(self, event):
        if self.drag_index is not None:
            self.rebuild_handles()
            self.drag_index = None
            self.drag_pushed_undo = False
        event.accept()

    def double_click(self, event):
        """Double-clic sur un segment (pas sur un sommet) : ajoute un sommet. Renvoie True si traité."""
        if not (self.active and event.button() == Qt.MouseButton.LeftButton):
            return False
        scene_pos = self.canvas.mapToScene(event.position().toPoint())
        if self.hit_handle(scene_pos) is not None:
            return False
        hit = self.hit_segment(scene_pos)
        if hit is None:
            return False
        pi, segment, t = hit
        self.canvas.push_undo_snapshot()
        bezier_nodes.split_segment(self.subpaths[pi], segment, t)     # la courbe garde sa forme
        self.apply_subpaths()
        event.accept()
        return True

    def delete_key(self):
        """Suppr / Retour arrière : supprime le sommet en cours de glisser, ou celui sous la souris."""
        if self.drag_index is not None:
            self.delete_selected_node()
            return
        scene_pos = self.canvas.mapToScene(self.canvas.mapFromGlobal(QCursor.pos()))
        hit = self.hit_handle(scene_pos)
        if hit is not None:
            self.drag_index = hit
            self.delete_selected_node()
