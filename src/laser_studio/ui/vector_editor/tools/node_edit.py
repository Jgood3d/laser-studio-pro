"""Édition des nœuds d'un tracé (SvgPathObject), comme dans Inkscape : un point sur chaque nœud ; un clic choisit un
nœud et montre ses poignées de courbe (et celles de ses voisins de son côté), à glisser pour changer la courbe ;
Maj+clic ajoute ou retire un nœud du choix, un cadre tiré dans le vide choisit les nœuds qu'il contient, Ctrl+A les
choisit tous ; glisser un nœud choisi déplace tous les nœuds choisis avec leurs poignées ; double-clic sur un segment
pour ajouter un nœud, Suppr pour retirer les nœuds choisis (la courbe garde sa forme), Échap ou Entrée pour sortir.
Les boutons de la barre des nœuds changent le type des nœuds choisis (dur, doux, symétrique, lissage automatique) et
leurs segments (droite, courbe). Une forme ou un texte est d'abord converti en tracé. Les nœuds sont ceux du tracé
(vector/bezier_nodes.py) : une courbe reste une courbe.

Gros tracés (des dizaines de milliers de nœuds) : tous les points sont dessinés par un seul élément (NodeOverlay) et
seuls les sous-tracés touchés sont recalculés pendant un glisser."""
from PyQt6.QtCore import QLineF, QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QCursor, QPainterPath, QPen, QPolygonF, QTransform
from PyQt6.QtWidgets import QGraphicsItem, QGraphicsRectItem

from laser_studio.models.vector_objects import SvgPathObject
from laser_studio.vector import bezier_nodes, bezier_path, path_cleanup, path_ops

NODE_COLOR = QColor("#ffcc00")
SELECTED_COLOR = QColor("#2a7fff")
CONTROL_COLOR = QColor("#2a7fff")
CONTROL_LINE = QColor(42, 127, 255, 170)
OUTLINE_COLOR = QColor("#222222")
NODE_PX = 10.0              # diamètre à l'écran d'un point de nœud
CONTROL_PX = 8.0            # … d'une poignée de courbe
HIT_PX = 8.0                # distance de clic à l'écran


def _dot_pen(color, size):
    pen = QPen(color, size)
    pen.setCosmetic(True)                       # taille constante à l'écran, quel que soit le zoom
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)    # un point rond
    return pen


class NodeOverlay(QGraphicsItem):
    """Points des nœuds et poignées de courbe du tracé édité, en un seul élément enfant de celui du tracé (dans son
    repère, en px) : un élément Qt par point devenait très lent au-delà de quelques milliers de nœuds."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setAcceptedMouseButtons(Qt.MouseButton.NoButton)
        self.nodes = QPolygonF()        # nœuds non choisis
        self.chosen = QPolygonF()       # nœuds choisis
        self.handles = QPolygonF()      # poignées de courbe montrées
        self.lines = []                 # [QLineF] nœud -> poignée
        self._rect = QRectF()

    def update_points(self):
        self.prepareGeometryChange()
        rect = QRectF()
        for polygon in (self.nodes, self.chosen, self.handles):
            if not polygon.isEmpty():
                rect = rect.united(polygon.boundingRect())
        self._rect = rect
        self.update()

    def boundingRect(self):
        # Les points débordent de leur centre de NODE_PX à l'écran : marge au zoom de la vue.
        views = self.scene().views() if self.scene() is not None else []
        zoom = abs(views[0].transform().m11()) if views else 1.0
        m = (NODE_PX + 2) / max(zoom, 0.01)
        return self._rect.adjusted(-m, -m, m, m)

    def paint(self, painter, option, widget=None):
        if self.lines:
            pen = QPen(CONTROL_LINE, 0)
            painter.setPen(pen)
            painter.drawLines(self.lines)
        for polygon, color, size in ((self.handles, CONTROL_COLOR, CONTROL_PX), (self.nodes, NODE_COLOR, NODE_PX),
                                     (self.chosen, SELECTED_COLOR, NODE_PX)):
            if polygon.isEmpty():
                continue
            painter.setPen(_dot_pen(OUTLINE_COLOR, size + 2))
            painter.drawPoints(polygon)
            painter.setPen(_dot_pen(color, size))
            painter.drawPoints(polygon)


class NodeEditor:
    """`canvas` : VectorCanvasView. `active` : mode nœuds en cours, sur `target_item`."""

    def __init__(self, canvas):
        self.canvas = canvas
        self.active = False
        self.target_item = None
        self.overlay = None         # NodeOverlay : points des nœuds et poignées
        self.controls = []          # (sous-tracé, nœud, côté) des poignées de courbe montrées
        self.subpaths = []          # list[bezier_nodes.Subpath] en coordonnées locales objet (mm)
        self._sub_paths = []        # QPainterPath de chaque sous-tracé (mm), recalculés seulement s'ils changent
        self.selected = set()       # {(sous-tracé, nœud)} choisis
        self.rubber = None          # (point de départ scène, cadre) pendant le cadre de choix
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
        self._sub_paths = []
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

    def escape(self):
        """Échap : d'abord les nœuds choisis sont désélectionnés, ensuite on sort de l'édition."""
        if self.selected:
            self.selected = set()
            self.rebuild_handles()
        else:
            self.exit()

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
        self._sub_paths = []
        self.selected = set()
        self._end_rubber()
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
        if self.overlay is not None:
            self._remove([self.overlay])
            self.overlay = None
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

    def _hit_radius(self):
        """Distance de clic, en mm du repère local (HIT_PX à l'écran, quel que soit le zoom)."""
        return HIT_PX / max(self.canvas.transform().m11(), 0.01) / max(self.canvas.px_per_mm, 1e-6)

    def node_scene_point(self, pi, vi):
        """Position (scène) du nœud vi du sous-tracé pi."""
        node = self.subpaths[pi].nodes[vi]
        return self.local_to_scene(QPointF(node.x, node.y))

    def control_scene_point(self, pi, vi, side):
        """Position (scène) de la poignée `side` ("in" ou "out") du nœud vi du sous-tracé pi."""
        return self.local_to_scene(QPointF(*getattr(self.subpaths[pi].nodes[vi], f"handle_{side}")))

    def _points(self, keys):
        s = self.canvas.px_per_mm
        return QPolygonF([QPointF(self.subpaths[pi].nodes[vi].x * s, self.subpaths[pi].nodes[vi].y * s)
                          for pi, vi in keys])

    def rebuild_handles(self):
        """Tous les points : nœuds choisis ou non, et poignées."""
        item = self.target_item
        if item is None or not isinstance(item.obj, SvgPathObject):
            self.clear_handles()
            return
        try:
            stale = self.overlay is None or self.overlay.parentItem() is not item
        except RuntimeError:                    # supprimé avec l'ancien élément du tracé
            self.overlay, stale = None, True
        if stale:
            self.clear_handles()
            self.overlay = NodeOverlay(item)
        s = self.canvas.px_per_mm
        self.overlay.nodes = QPolygonF([QPointF(node.x * s, node.y * s)
                                        for pi, sub in enumerate(self.subpaths) for vi, node in enumerate(sub.nodes)
                                        if (pi, vi) not in self.selected])
        self.rebuild_controls()

    def visible_controls(self):
        """(sous-tracé, nœud, côté) des poignées montrées : celles des nœuds choisis, et celles de leurs voisins
        tournées vers eux (elles règlent les segments qui les touchent)."""
        shown = {}                  # dict : sans doublon, dans l'ordre
        for pi, vi in sorted(self.selected):
            sub = self.subpaths[pi]
            n = len(sub.nodes)
            around = [(vi, "in"), (vi, "out")]
            if vi > 0 or sub.closed:
                around.append(((vi - 1) % n, "out"))
            if vi < n - 1 or sub.closed:
                around.append(((vi + 1) % n, "in"))
            for j, side in around:
                if getattr(sub.nodes[j], f"handle_{side}") is not None:
                    shown[(pi, j, side)] = None
        return list(shown)

    def rebuild_controls(self):
        """Nœuds choisis, leurs poignées de courbe et leurs traits (seuls redessinés pendant un glisser)."""
        overlay = self.overlay
        if overlay is None:
            return
        s = self.canvas.px_per_mm
        self.controls = self.visible_controls()
        overlay.chosen = self._points(sorted(self.selected))
        handles, lines = QPolygonF(), []
        for pi, j, side in self.controls:
            node = self.subpaths[pi].nodes[j]
            hx, hy = getattr(node, f"handle_{side}")
            handles.append(QPointF(hx * s, hy * s))
            lines.append(QLineF(node.x * s, node.y * s, hx * s, hy * s))
        overlay.handles, overlay.lines = handles, lines
        overlay.update_points()

    def _store_subpaths(self, changed=None):
        """Nœuds -> tracé de l'objet ; `changed` : indices des seuls sous-tracés modifiés (None : tous). Si
        scale_x/y != 1, local_path applique le scale : on stocke le tracé « non scalé »."""
        item = self.target_item
        if changed is None or len(self._sub_paths) != len(self.subpaths):
            self._sub_paths = [bezier_path.subpaths_to_path([sub]) for sub in self.subpaths]
        else:
            for pi in changed:
                self._sub_paths[pi] = bezier_path.subpaths_to_path([self.subpaths[pi]])
        path = QPainterPath()
        for part in self._sub_paths:
            path.addPath(part)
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
        """(sous-tracé, nœud) du point de nœud sous `scene_pos`, ou None."""
        local = self.scene_to_local(scene_pos)
        x, y = local.x(), local.y()
        r = self._hit_radius()
        best, best_d = None, r * r
        for pi, sub in enumerate(self.subpaths):
            for vi, node in enumerate(sub.nodes):
                dx, dy = node.x - x, node.y - y
                if abs(dx) <= r and abs(dy) <= r and dx * dx + dy * dy <= best_d:
                    best, best_d = (pi, vi), dx * dx + dy * dy
        return best

    def hit_control(self, scene_pos):
        """(sous-tracé, nœud, côté) de la poignée de courbe sous `scene_pos`, ou None."""
        local = self.scene_to_local(scene_pos)
        r = self._hit_radius()
        best, best_d = None, r * r
        for pi, j, side in self.controls:
            hx, hy = getattr(self.subpaths[pi].nodes[j], f"handle_{side}")
            d = (hx - local.x()) ** 2 + (hy - local.y()) ** 2
            if d <= best_d:
                best, best_d = (pi, j, side), d
        return best

    def hit_segment(self, scene_pos):
        """Renvoie (sous-tracé, segment, t) du segment (droite ou courbe) proche de `scene_pos`, ou None."""
        max_dist = 8.0 / max(self.canvas.transform().m11(), 0.01) / max(self.canvas.px_per_mm, 1e-6)
        local_pos = self.scene_to_local(scene_pos)
        best, best_d = None, max_dist * max_dist
        x, y = local_pos.x(), local_pos.y()
        for pi, sub in enumerate(self.subpaths):
            for i in range(sub.segment_count()):
                segment = sub.segment(i)
                points = [p for p in segment if p is not None]
                # La courbe reste dans l'enveloppe de ses points de contrôle : on écarte vite les segments loin.
                if (x < min(p[0] for p in points) - max_dist or x > max(p[0] for p in points) + max_dist
                        or y < min(p[1] for p in points) - max_dist or y > max(p[1] for p in points) + max_dist):
                    continue
                t, d = bezier_nodes.nearest_t(segment, x, y)
                if d < best_d:
                    best, best_d = (pi, i, t), d
        return best

    def delete_selected_node(self):
        """Supprime les nœuds choisis (ou celui en cours de glisser) en gardant la forme de la courbe ; un
        sous-tracé réduit à un seul nœud disparaît entier, et l'objet s'il ne lui reste rien."""
        canvas = self.canvas
        targets = set(self.selected)
        if self.drag_index is not None:
            targets.add(self.drag_index)
        targets = [(pi, vi) for pi, vi in targets
                   if pi < len(self.subpaths) and vi < len(self.subpaths[pi].nodes)]
        if not self.active or not targets:
            return False
        canvas.push_undo_snapshot()
        self.drag_index = None
        self.selected = set()
        dead = set()
        # Du dernier au premier : les indices qui restent à traiter ne bougent pas.
        for pi, vi in sorted(targets, reverse=True):
            if pi not in dead and not bezier_nodes.delete_node(self.subpaths[pi], vi):
                dead.add(pi)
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

    def select_all(self):
        """Ctrl+A : tous les nœuds du tracé."""
        self.selected = {(pi, vi) for pi, sub in enumerate(self.subpaths) for vi in range(len(sub.nodes))}
        self.rebuild_handles()

    # -- barre des nœuds (commandes node_cusp, node_smooth…, VectorEditorController)

    def set_node_kind(self, kind):
        """Type des nœuds choisis : "cusp", "smooth", "symmetric" ou "auto". Faux sans nœud choisi."""
        if not self.active or not self.selected:
            return False
        self.canvas.push_undo_snapshot()
        for pi, vi in sorted(self.selected):
            bezier_nodes.set_kind(self.subpaths[pi], vi, kind)
        self.apply_subpaths()
        return True

    def set_start(self, _value=None):
        """Le nœud choisi devient le point de départ de son contour fermé (là où le laser entre). Faux sans un
        seul nœud choisi sur un contour fermé."""
        if not self.active or len(self.selected) != 1:
            return False
        (pi, vi), = self.selected
        if not self.subpaths[pi].closed or vi == 0:
            return vi == 0 and self.subpaths[pi].closed
        self.canvas.push_undo_snapshot()
        self.subpaths[pi] = path_cleanup.set_start(self.subpaths[pi], vi)
        self.selected = {(pi, 0)}
        self.apply_subpaths()
        self.rebuild_controls()
        return True

    def chosen_segments(self):
        """(sous-tracé, segment) visés par les boutons de segment : ceux entre deux nœuds choisis, comme dans
        Inkscape ; à défaut (un seul nœud choisi), ceux qui touchent les nœuds choisis."""
        between, around = set(), set()
        for pi, vi in self.selected:
            sub = self.subpaths[pi]
            n = len(sub.nodes)
            for i in ((vi - 1) % n, vi) if sub.closed else (vi - 1, vi):
                if 0 <= i < sub.segment_count():
                    around.add((pi, i))
                    if {(pi, i), (pi, (i + 1) % n)} <= self.selected:
                        between.add((pi, i))
        return between or around

    def set_segments(self, curve):
        """Les segments choisis (chosen_segments) deviennent des courbes (`curve`) ou des droites. Faux sans
        segment visé."""
        if not self.active:
            return False
        segments = self.chosen_segments()
        if not segments:
            return False
        self.canvas.push_undo_snapshot()
        for pi, i in segments:
            bezier_nodes.set_segment(self.subpaths[pi], i, curve)
        self.apply_subpaths()
        return True

    # -- événements (mode nœuds actif)

    def press(self, event):
        """Clic gauche : sur une poignée de courbe, début de son glisser ; sur un nœud, il devient le nœud choisi
        (ses poignées apparaissent ; Maj : ajouté ou retiré du choix) et le glisser des nœuds choisis commence ;
        ailleurs, début d'un cadre de choix (sans Maj, plus de nœud choisi)."""
        scene_pos = self.canvas.mapToScene(event.position().toPoint())
        shift = bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier)
        control = self.hit_control(scene_pos)
        if control is not None:
            self.drag_control = control
            self.drag_pushed_undo = False
            event.accept()
            return
        hit = self.hit_handle(scene_pos)
        if hit is None:
            if not shift:
                self.selected = set()
            self._start_rubber(scene_pos)
        elif shift:
            self.selected ^= {hit}
        elif hit not in self.selected:
            self.selected = {hit}
        if hit is not None and hit in self.selected:
            self.drag_index = hit
            self.drag_pushed_undo = False
        self.rebuild_handles()
        event.accept()

    def _start_rubber(self, scene_pos):
        self._end_rubber()
        frame = QGraphicsRectItem(QRectF(scene_pos, scene_pos))
        pen = QPen(SELECTED_COLOR, 0)
        pen.setStyle(Qt.PenStyle.DashLine)
        frame.setPen(pen)
        frame.setZValue(2002)
        self.canvas.scene_obj.addItem(frame)
        self.rubber = (scene_pos, frame)

    def _end_rubber(self):
        if self.rubber is not None:
            self._remove([self.rubber[1]])
            self.rubber = None

    def move(self, event):
        """Glisser des nœuds choisis, d'une poignée ou du cadre de choix. Renvoie True si l'événement est
        traité."""
        if self.rubber is not None and event.buttons() & Qt.MouseButton.LeftButton:
            start, frame = self.rubber
            frame.setRect(QRectF(start, self.canvas.mapToScene(event.position().toPoint())).normalized())
            event.accept()
            return True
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
            grabbed = self.subpaths[pi].nodes[vi]
            dx, dy = local.x() - grabbed.x, local.y() - grabbed.y
            moved = self.selected | {(pi, vi)}
            for mi, mv in moved:
                node = self.subpaths[mi].nodes[mv]
                bezier_nodes.move_node(self.subpaths[mi], mv, node.x + dx, node.y + dy)
        item = self.target_item
        if item is not None and isinstance(item.obj, SvgPathObject):
            # Mise à jour légère : seuls les sous-tracés touchés, les nœuds choisis et les poignées.
            touched = {self.drag_control[0]} if self.drag_control is not None else {mi for mi, _mv in moved}
            self._store_subpaths(touched)
            self.rebuild_controls()
        event.accept()
        return True

    def release(self, event):
        if self.rubber is not None:
            rect = self.rubber[1].rect()
            self._end_rubber()
            # Le cadre ramené dans le repère local (il peut y être tourné) : un seul passage de repère.
            frame = QPolygonF([self.scene_to_local(corner) for corner in
                               (rect.topLeft(), rect.topRight(), rect.bottomRight(), rect.bottomLeft())])
            box = frame.boundingRect()
            rule = Qt.FillRule.OddEvenFill
            self.selected |= {(pi, vi) for pi, sub in enumerate(self.subpaths) for vi, node in enumerate(sub.nodes)
                              if box.left() <= node.x <= box.right() and box.top() <= node.y <= box.bottom()
                              and frame.containsPoint(QPointF(node.x, node.y), rule)}
            self.rebuild_handles()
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
        self.selected = {(pi, index)}
        self.apply_subpaths()
        event.accept()
        return True

    def delete_key(self):
        """Suppr / Retour arrière : supprime le nœud en cours de glisser et les nœuds choisis, sinon celui sous la
        souris."""
        if self.drag_index is not None or self.selected:
            self.delete_selected_node()
            return
        scene_pos = self.canvas.mapToScene(self.canvas.mapFromGlobal(QCursor.pos()))
        hit = self.hit_handle(scene_pos)
        if hit is not None:
            self.drag_index = hit
            self.delete_selected_node()
