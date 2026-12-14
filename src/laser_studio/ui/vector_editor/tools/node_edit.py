"""Édition des nœuds d'un tracé (SvgPathObject), comme dans Inkscape : un point sur chaque nœud ; un clic choisit un
nœud et montre ses poignées de courbe (et celles de ses voisins de son côté), à glisser pour changer la courbe ;
Maj+clic ajoute ou retire un nœud du choix, un cadre tiré dans le vide choisit les nœuds qu'il contient, Ctrl+A les
choisit tous ; glisser un nœud choisi déplace tous les nœuds choisis avec leurs poignées. Un clic sur un segment le
choisit avec ses deux nœuds (Maj+clic : plusieurs) : le glisser le déplace, Suppr le retire (le contour s'ouvre là, un
tracé ouvert s'y coupe en deux). Double-clic sur un segment pour ajouter un nœud, Suppr pour retirer les nœuds choisis
(la courbe garde sa forme), Échap ou Entrée pour sortir.
Glisser un nœud l'accroche comme au dessin (autres nœuds, milieux, centres, alignements, guides, grille) ; Maj le
garde sur l'horizontale ou la verticale de son départ, Ctrl coupe l'accroche, Alt sur une poignée la bouge seule
(le nœud devient dur). Les flèches déplacent les nœuds choisis (pas de vector/nudge.py).
Les boutons de la barre des nœuds changent le type des nœuds choisis (dur, doux, symétrique, lissage automatique) et
leurs segments (droite, courbe). Une forme ou un texte est d'abord converti en tracé. Les nœuds sont ceux du tracé
(vector/bezier_nodes.py) : une courbe reste une courbe.

Gros tracés (des dizaines de milliers de nœuds) : tous les points sont dessinés par un seul élément (NodeOverlay) et
seuls les sous-tracés touchés sont recalculés pendant un glisser."""
import time

from PyQt6.QtCore import QLineF, QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QCursor, QPainterPath, QPen, QPolygonF, QTransform
from PyQt6.QtWidgets import QGraphicsItem, QGraphicsRectItem

from laser_studio.models.vector_objects import SvgPathObject
from laser_studio.ui.vector_editor.tools import modifiers
from laser_studio.vector import bezier_nodes, bezier_path, path_cleanup, path_ops
from laser_studio.vector.nudge import NUDGE_UNDO_WINDOW_S, nudge_step
from laser_studio.vector.snap_targets import END, SnapTargets

NODE_COLOR = QColor("#ffcc00")
SELECTED_COLOR = QColor("#2a7fff")
CONTROL_COLOR = QColor("#2a7fff")
PREVIEW_COLOR = QColor("#ffffff")  # nœuds à ajouter par Diviser le segment
MAX_SPLIT_NODES = 50
CONTROL_LINE = QColor(42, 127, 255, 170)
OUTLINE_COLOR = QColor("#222222")
NODE_PX = 10.0              # diamètre à l'écran d'un point de nœud
CONTROL_PX = 8.0            # … d'une poignée de courbe
HIT_PX = 8.0                # distance de clic à l'écran
SEGMENT_PX = 4.0            # épaisseur à l'écran d'un segment choisi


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
        self.segments = QPainterPath()  # segments choisis, surlignés
        self.preview = QPolygonF()      # nœuds à ajouter (Diviser le segment, avant Entrée)
        self._rect = QRectF()
        self.zoom = None                # zoom de la vue au dernier calcul du cadre

    def update_points(self):
        """Cadre recalculé (points changés ou zoom changé). Qt exige prepareGeometryChange avant tout changement
        du cadre : sans lui, l'index de la scène garde l'ancien et plante au dessin une fois l'élément détruit."""
        self.prepareGeometryChange()
        rect = QRectF() if self.segments.isEmpty() else self.segments.boundingRect()
        for polygon in (self.nodes, self.chosen, self.handles, self.preview):
            if not polygon.isEmpty():
                rect = rect.united(polygon.boundingRect())
        # Les points débordent de leur centre de NODE_PX à l'écran : marge au zoom de la vue.
        views = self.scene().views() if self.scene() is not None else []
        self.zoom = abs(views[0].transform().m11()) if views else 1.0
        m = (NODE_PX + 2) / max(self.zoom, 0.01)
        self._rect = rect.adjusted(-m, -m, m, m)
        self.update()

    def boundingRect(self):
        return self._rect

    def paint(self, painter, option, widget=None):
        if not self.segments.isEmpty():
            pen = QPen(SELECTED_COLOR, SEGMENT_PX)
            pen.setCosmetic(True)
            painter.setPen(pen)
            painter.drawPath(self.segments)
        if self.lines:
            pen = QPen(CONTROL_LINE, 0)
            painter.setPen(pen)
            painter.drawLines(self.lines)
        for polygon, color, size in ((self.handles, CONTROL_COLOR, CONTROL_PX), (self.nodes, NODE_COLOR, NODE_PX),
                                     (self.chosen, SELECTED_COLOR, NODE_PX), (self.preview, PREVIEW_COLOR, NODE_PX)):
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
        self.selected_segments = set()  # {(sous-tracé, segment)} choisis ; leurs deux nœuds sont dans `selected`
        self.rubber = None          # (point de départ scène, cadre) pendant le cadre de choix
        self.drag_index = None      # (sous-tracé, nœud) pendant un drag
        self.drag_offset = (0.0, 0.0)   # souris - nœud saisi au clic (mm) : rien ne saute au premier mouvement
        self.drag_control = None    # (sous-tracé, nœud, "in" | "out") pendant le glisser d'une poignée
        self.drag_pushed_undo = False
        self.drag_start = None      # position scène du nœud saisi au clic (Maj : axe de départ)
        self.drag_targets = None    # SnapTargets du glisser : les autres objets et les nœuds qui ne bougent pas
        self._last_nudge_time = 0.0
        self.split_count = 0        # Diviser le segment en cours : nœuds à ajouter dans chaque segment choisi
        # Émis pendant le dessin de la vue : le cadre change juste après, pas au milieu du dessin.
        canvas.view_changed.connect(lambda: QTimer.singleShot(0, self._view_changed))

    def _view_changed(self):
        """Zoom changé : la marge des points (en px à l'écran) change le cadre de NodeOverlay."""
        overlay = self.overlay
        try:
            if overlay is not None and overlay.zoom != abs(self.canvas.transform().m11()):
                overlay.update_points()
        except RuntimeError:                    # supprimé avec l'ancien élément du tracé
            self.overlay = None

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
        """Échap : d'abord une division en cours est annulée, puis les nœuds choisis sont désélectionnés, ensuite on
        sort de l'édition."""
        if self.split_count:
            self.cancel_split()
        elif self.selected or self.selected_segments:
            self.selected, self.selected_segments = set(), set()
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
        self.selected_segments = set()
        self._end_rubber()
        self.drag_index = None
        self.drag_control = None
        self.drag_pushed_undo = False
        self.split_count = 0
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
        overlay.segments = self._segments_path(s)
        overlay.preview = QPolygonF([QPointF(x * s, y * s) for x, y in self._split_points()])
        overlay.update_points()
        self.canvas.nodes_changed.emit()

    def _segments_path(self, s):
        """Segments choisis, en px du repère de l'élément ; ceux qui n'existent plus sont oubliés."""
        self.selected_segments = {(pi, i) for pi, i in self.selected_segments
                                  if pi < len(self.subpaths) and i < self.subpaths[pi].segment_count()
                                  and set(self._segment_ends(pi, i)) <= self.selected}
        path = QPainterPath()
        for pi, i in sorted(self.selected_segments):
            p0, c1, c2, p3 = self.subpaths[pi].segment(i)
            path.moveTo(p0[0] * s, p0[1] * s)
            if c1 is None:
                path.lineTo(p3[0] * s, p3[1] * s)
            else:
                path.cubicTo(c1[0] * s, c1[1] * s, c2[0] * s, c2[1] * s, p3[0] * s, p3[1] * s)
        return path

    def _segment_ends(self, pi, i):
        return (pi, i), (pi, (i + 1) % len(self.subpaths[pi].nodes))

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

    def pick_at(self, scene_pos):
        """Clic droit : le nœud ou le segment sous la souris devient le choix (s'il n'en fait pas déjà partie),
        sans glisser, pour que le menu agisse sur lui. Faux s'il n'y a rien là."""
        if not self.active:
            return False
        node = self.hit_handle(scene_pos)
        if node is not None:
            if node not in self.selected:
                self.selected, self.selected_segments = {node}, set()
                self.rebuild_handles()
            return True
        hit = self.hit_segment(scene_pos)
        if hit is None:
            return False
        if hit[:2] not in self.selected_segments:
            self.selected, self.selected_segments = set(self._segment_ends(*hit[:2])), {hit[:2]}
            self.rebuild_handles()
        return True

    def dissolve_selected_segments(self):
        """Clic droit › Dissoudre : retire les deux nœuds de chaque segment choisi ; un contour reste fermé s'il
        lui reste au moins trois nœuds (la courbe passe au mieux par où ils étaient)."""
        if not self.selected_segments:
            return False
        self.selected = {end for key in self.selected_segments for end in self._segment_ends(*key)}
        self.selected_segments = set()
        return self.delete_selected_node()

    # -- Diviser le segment : la molette choisit le nombre de nœuds ajoutés, Entrée valide, Échap annule

    def start_split(self):
        if not self.active or not self.selected_segments:
            return False
        self.split_count = 1
        self.rebuild_controls()
        return True

    def split_wheel(self, delta):
        """Molette pendant une division : un nœud de plus (vers le haut) ou de moins. Vrai si elle est traitée."""
        if not self.split_count or not delta:
            return False
        self.split_count = max(1, min(MAX_SPLIT_NODES, self.split_count + (1 if delta > 0 else -1)))
        self.rebuild_controls()
        return True

    def cancel_split(self):
        self.split_count = 0
        self.rebuild_controls()

    def _split_points(self):
        """Nœuds à ajouter (mm locaux) : `split_count` par segment choisi, à intervalles égaux du paramètre."""
        n = self.split_count
        points = []
        for pi, i in sorted(self.selected_segments) if n else ():
            if pi < len(self.subpaths) and i < self.subpaths[pi].segment_count():
                segment = self.subpaths[pi].segment(i)
                points += [bezier_nodes.point_at(segment, k / (n + 1)) for k in range(1, n + 1)]
        return points

    def commit_split(self):
        """Entrée : ajoute les nœuds montrés, sans changer la forme ; ils deviennent les nœuds choisis."""
        n = self.split_count
        if not n:
            return False
        self.split_count = 0
        keys = [key for key in sorted(self.selected_segments, reverse=True)   # du dernier : les indices tiennent
                if key[0] < len(self.subpaths) and key[1] < self.subpaths[key[0]].segment_count()]
        if not keys:
            self.rebuild_controls()
            return False
        self.canvas.push_undo_snapshot()
        added = {}
        for pi, i in keys:
            index, new = i, []
            for k in range(n, 0, -1):            # le reste du segment coupé à 1/(k+1) : n parts égales du départ
                index = bezier_nodes.split_segment(self.subpaths[pi], index, 1.0 / (k + 1))
                new.append(index)
            # Les nœuds ajoutés plus loin dans ce sous-tracé décalent ceux déjà notés.
            added = {(p, v + n if p == pi and v > i else v) for p, v in added} | {(pi, v) for v in new}
        self.selected, self.selected_segments = added, set()
        self.apply_subpaths()
        return True

    def delete_selected_segments(self):
        """Retire les segments choisis : un contour fermé s'ouvre, un tracé ouvert se coupe en morceaux ; l'objet
        disparaît s'il ne lui reste rien."""
        if not self.active or not self.selected_segments:
            return False
        canvas = self.canvas
        canvas.push_undo_snapshot()
        by_subpath = {}
        for pi, i in self.selected_segments:
            by_subpath.setdefault(pi, set()).add(i)
        self.subpaths = [piece for pi, sub in enumerate(self.subpaths)
                         for piece in bezier_nodes.delete_segments(sub, by_subpath.get(pi, ()))]
        self.selected, self.selected_segments = set(), set()
        if not self.subpaths:
            item = self.target_item
            self.exit()
            if item is not None:
                canvas.document.remove(item.obj)
            return True
        self.apply_subpaths()
        return True

    def selected_positions(self):
        """(x, y) en mm machine des nœuds choisis, dans l'ordre du tracé."""
        return [self.canvas.scene_to_mm(self.node_scene_point(pi, vi)) for pi, vi in sorted(self.selected)]

    def set_selected_coordinate(self, axis, value):
        """Les nœuds choisis prennent tous la coordonnée `axis` (0 : X, 1 : Y, en mm machine) `value` : un moyen
        rapide de les aligner. Faux sans nœud choisi."""
        if not self.active or not self.selected:
            return False
        self.canvas.push_undo_snapshot()
        self._place_selected(lambda x, y: (value, y) if axis == 0 else (x, value))
        return True

    def nudge(self, dir_x, dir_y, shift=False, alt=False):
        """Flèches : les nœuds choisis bougent du pas des objets (vector/nudge.py), en mm machine. Les pressions
        rapprochées ne comptent que pour un « Annuler ». Faux sans nœud choisi."""
        if not self.active or not self.selected:
            return False
        now = time.monotonic()
        if now - self._last_nudge_time > NUDGE_UNDO_WINDOW_S:
            self.canvas.push_undo_snapshot()
        self._last_nudge_time = now
        step = nudge_step(shift=shift, alt=alt)
        self._place_selected(lambda x, y: (x + dir_x * step, y + dir_y * step))
        return True

    def _place_selected(self, place):
        """Chaque nœud choisi va en place(x, y) (mm machine), poignées comprises."""
        canvas = self.canvas
        for pi, vi in sorted(self.selected):
            local = self.scene_to_local(canvas.mm_to_scene(*place(*canvas.scene_to_mm(self.node_scene_point(pi, vi)))))
            bezier_nodes.move_node(self.subpaths[pi], vi, local.x(), local.y())
        self.apply_subpaths()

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
        if self.split_count:
            self.cancel_split()                 # un clic ailleurs abandonne la division
        control = self.hit_control(scene_pos)
        if control is not None:
            self.drag_control = control
            self.drag_pushed_undo = False
            event.accept()
            return
        hit = self.hit_handle(scene_pos)
        if hit is None:
            segment = self.hit_segment(scene_pos)
            if segment is not None:
                self._pick_segment(segment[:2], shift, scene_pos)
                event.accept()
                return
            if not shift:
                self.selected, self.selected_segments = set(), set()
            self._start_rubber(scene_pos)
        elif shift:
            self.selected ^= {hit}
        elif hit not in self.selected:
            self.selected, self.selected_segments = {hit}, set()
        if hit is not None and hit in self.selected:
            self._start_drag(hit, scene_pos)
        self.rebuild_handles()
        event.accept()

    def _pick_segment(self, key, shift, scene_pos):
        """Clic sur le segment `key` : il est choisi avec ses deux nœuds (Maj : ajouté ou retiré du choix), et
        son glisser commence (glisser ses nœuds le déplace)."""
        ends = set(self._segment_ends(*key))
        if not shift:
            if key not in self.selected_segments:
                self.selected, self.selected_segments = ends, {key}
        elif key in self.selected_segments:
            self.selected_segments.discard(key)
            kept = {end for other in self.selected_segments for end in self._segment_ends(*other)}
            self.selected -= ends - kept
        else:
            self.selected_segments.add(key)
            self.selected |= ends
        if key in self.selected_segments:
            self._start_drag(min(ends), scene_pos)
        self.rebuild_handles()

    def _start_drag(self, key, scene_pos):
        pi, vi = key
        node, local = self.subpaths[pi].nodes[vi], self.scene_to_local(scene_pos)
        self.drag_index = key
        self.drag_offset = (local.x() - node.x, local.y() - node.y)
        self.drag_start = self.node_scene_point(pi, vi)
        self.drag_targets = None
        self.drag_pushed_undo = False

    def _snap_targets(self, moved):
        """Cibles d'accroche du glisser, calculées une fois : les autres objets et les nœuds du tracé qui ne
        bougent pas (les nœuds glissés s'accrocheraient à eux-mêmes)."""
        if self.drag_targets is None:
            canvas = self.canvas
            targets = SnapTargets.build([item.obj for item in canvas.items.all()
                                         if not item.inactive and item is not self.target_item])
            targets.points += [(*canvas.scene_to_mm(self.node_scene_point(pi, vi)), END)
                               for pi, sub in enumerate(self.subpaths) for vi in range(len(sub.nodes))
                               if (pi, vi) not in moved]
            self.drag_targets = targets
        return self.drag_targets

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
            if modifiers.alt(event):
                self.subpaths[pi].nodes[vi].kind = "cusp"      # Alt : la poignée bouge seule
            bezier_nodes.move_handle(self.subpaths[pi], vi, side, local.x(), local.y())
        else:
            pi, vi = self.drag_index
            if pi >= len(self.subpaths) or vi >= len(self.subpaths[pi].nodes):
                event.accept()
                return True
            grabbed = self.subpaths[pi].nodes[vi]
            moved = self.selected | {(pi, vi)}
            target = self.local_to_scene(QPointF(local.x() - self.drag_offset[0], local.y() - self.drag_offset[1]))
            if modifiers.shift(event):
                dx, dy = modifiers.along_axis(target.x() - self.drag_start.x(), target.y() - self.drag_start.y())
                target = QPointF(self.drag_start.x() + dx, self.drag_start.y() + dy)
                canvas.snap.hide()
            else:
                target = canvas.snap.follow_with(target, self._snap_targets(moved))
            aimed = self.scene_to_local(target)
            dx, dy = aimed.x() - grabbed.x, aimed.y() - grabbed.y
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
            self.drag_targets = None
            self.canvas.snap.hide()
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
        if self.selected_segments:
            self.delete_selected_segments()
            return
        if self.drag_index is not None or self.selected:
            self.delete_selected_node()
            return
        scene_pos = self.canvas.mapToScene(self.canvas.mapFromGlobal(QCursor.pos()))
        hit = self.hit_handle(scene_pos)
        if hit is not None:
            self.drag_index = hit
            self.delete_selected_node()
