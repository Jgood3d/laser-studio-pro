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
Touches de Blender (tools/node_gesture.py) : G déplace, G G glisse le long du tracé, S rapproche ou éloigne, B coupe
un coin, R tourne, O entraîne les nœuds voisins ; X supprime (le tracé s'ouvre), Ctrl+X dissout (il reste fermé),
M réunit deux nœuds, E prolonge une extrémité, F relie deux extrémités, L choisit tout un tracé, P détache les nœuds
choisis en un nouvel objet, Ctrl+R divise un segment.
Les boutons de la barre des nœuds changent le type des nœuds choisis (dur, doux, symétrique, lissage automatique) et
leurs segments (droite, courbe). Une forme ou un texte est converti en tracé, et revient tel quel si
rien n'est modifié (VectorDocument.convert, restore_converted). Les nœuds sont ceux du tracé
(vector/bezier_nodes.py) : une courbe reste une courbe.

Gros tracés (des dizaines de milliers de nœuds) : tous les points sont dessinés par un seul élément (NodeOverlay) et
seuls les sous-tracés touchés sont recalculés pendant un glisser."""
import time

from PyQt6.QtCore import QLineF, QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QCursor, QPainterPath, QPen, QPolygonF, QTransform
from PyQt6.QtWidgets import QGraphicsItem, QGraphicsRectItem

from laser_studio.i18n import tr
from laser_studio.models.vector_objects import SvgPathObject, TextObject
from laser_studio.ui.vector_editor.tools import modifiers
from laser_studio.ui.vector_editor.tools.node_gesture import NodeGesture
from laser_studio.vector import bezier_nodes, bezier_path, path_cleanup, path_edit, path_ops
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
GESTURE_KEYS = {Qt.Key.Key_G: "move", Qt.Key.Key_S: "scale", Qt.Key.Key_R: "rotate", Qt.Key.Key_B: "bevel"}
PROPORTIONAL_RADIUS_MM = 10.0   # rayon de départ du déplacement proportionnel (molette pendant le geste)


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
        self.circle = None              # (centre, rayon) du déplacement proportionnel en cours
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
        if self.circle is not None:
            center, radius = self.circle
            rect = rect.united(QRectF(center.x() - radius, center.y() - radius, 2 * radius, 2 * radius))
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
        if self.circle is not None:
            painter.setPen(QPen(CONTROL_LINE, 0, Qt.PenStyle.DashLine))
            painter.drawEllipse(self.circle[0], self.circle[1], self.circle[1])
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
        self.waiting = False        # outil choisi sans tracé : le prochain tracé cliqué passe en édition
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
        self.gesture = None         # NodeGesture lancé au clavier (G, S, R, B), jusqu'à sa validation
        self.proportional = False   # O : les nœuds voisins suivent G, S et R, jusqu'à la sortie des nœuds
        self.proportional_radius = PROPORTIONAL_RADIUS_MM
        self.hover = None           # dernière position de la souris (scène) : L et Ctrl+R visent dessous
        self.notice = None          # clé du texte qui explique pourquoi la dernière touche n'a rien fait
        self._order = []            # les deux nœuds choisis, dans l'ordre où ils l'ont été (M : premier, dernier)
        # Émis pendant le dessin de la vue : le cadre change juste après, pas au milieu du dessin.
        canvas.document.objects_reset.connect(self._document_reset)
        canvas.view_changed.connect(lambda: QTimer.singleShot(0, self._view_changed))

    def _view_changed(self):
        """Zoom changé : la marge des points (en px à l'écran) change le cadre de NodeOverlay."""
        overlay = self.overlay
        try:
            if overlay is not None and overlay.zoom != abs(self.canvas.transform().m11()):
                overlay.update_points()
        except RuntimeError:                    # supprimé avec l'ancien élément du tracé
            self.overlay = None

    def _document_reset(self):
        """Annuler, refaire, projet ouvert : les objets sont recréés. L'édition reprend sur le même tracé, ou
        s'arrête s'il n'existe plus."""
        if not self.active:
            return
        obj = self.canvas.document.object_by_id(self.target_item.obj.id)
        if not (isinstance(obj, SvgPathObject) and self.enter(self.canvas.item_for(obj))):
            self.exit()

    def enter(self, item=None):
        """Active le mode nœuds sur l'item donné (ou la sélection unique)."""
        canvas = self.canvas
        canvas.set_draw_tool(None)
        if item is None:
            selected = canvas.selected_items_vector()
            if len(selected) != 1:
                return False
            item = selected[0]
        if self.active and item is self.target_item:
            return True
        obj, path = item.obj, None
        if not isinstance(obj, SvgPathObject):
            path = path_ops.as_path(obj)
            if path is None:
                return False
        self._leave()
        if path is not None:                    # forme, texte : son tracé prend sa place (rendue par _leave)
            canvas.document.convert(obj, path)
            item = canvas.item_for(path)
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

    def escape(self):
        """Échap : d'abord un geste ou une division en cours est annulé, puis les nœuds choisis sont désélectionnés,
        ensuite on sort de l'édition."""
        self.notice = None
        if self.cancel_gesture():
            return
        if self.split_count:
            self.cancel_split()
        elif self.selected or self.selected_segments:
            self.selected, self.selected_segments = set(), set()
            self.rebuild_handles()
        else:
            self.exit()

    def exit(self):
        was_active = self.active
        self._leave()
        if was_active:
            self.canvas.nodes_mode_changed.emit(False)

    def _leave(self):
        """Fin de l'édition du tracé, sans prévenir (enter passe ainsi d'un tracé à un autre). Si rien n'a été
        modifié, la forme ou le texte d'origine reprend sa place, choisi s'il l'était."""
        self.notice = None
        try:
            self.cancel_gesture()
        except RuntimeError:                    # élément du tracé déjà supprimé (annulation, projet ouvert)
            pass
        was_selected = False
        if self.target_item is not None:
            try:
                was_selected = self.target_item.isSelected()
                self.target_item.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, True)
            except RuntimeError:
                pass
        self.clear_handles()
        self.target_item = None
        self.subpaths = []
        self._sub_paths = []
        self.selected = set()
        self.selected_segments = set()
        original = self.canvas.document.restore_converted()
        if original is not None and was_selected:
            self.canvas.item_for(original).setSelected(True)
        self.active = False                     # après : l'outil Nœuds ne reprend pas l'objet rendu
        self._last_nudge_time = float("-inf")   # les flèches de la prochaine édition prennent leur étape d'annulation
        self._end_rubber()
        self.drag_index = None
        self.drag_control = None
        self.drag_pushed_undo = False
        self.split_count = 0
        self.proportional = False
        self.hover = None
        if not self.canvas.draw_tool:
            self.canvas.setCursor(Qt.CursorShape.ArrowCursor)

    def _remove(self, items):
        for h in items:
            try:
                if h.scene() is not None:       # None : retiré avec l'élément du tracé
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
        self._order = [] if len(self.selected) > 2 else (
            [key for key in self._order if key in self.selected] + sorted(self.selected - set(self._order)))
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
        overlay.circle = None
        if self.gesture is not None and self.gesture.spreads() and overlay.chosen:
            count = len(overlay.chosen)
            center = QPointF(sum(p.x() for p in overlay.chosen) / count, sum(p.y() for p in overlay.chosen) / count)
            overlay.circle = (center, self.proportional_radius * s)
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
        self.canvas.document.notify_changed([item.obj])     # G-Code à régénérer, liste, vue laser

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
            canvas.document.remove(self.target_item.obj)     # avant de sortir : son groupe se refermerait avec lui
            self.exit()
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
            canvas.document.remove(self.target_item.obj)     # avant de sortir : son groupe se refermerait avec lui
            self.exit()
            return True
        self.apply_subpaths()
        return True

    # -- touches de Blender : gestes (tools/node_gesture.py), supprimer, dissoudre, fusionner

    def hint(self):
        """Indice sous le canevas, selon le geste en cours."""
        if self.gesture is not None:
            return self.gesture.hint()
        if self.split_count:
            return tr("hint.nodes_split").format(count=self.split_count)
        text = tr(self.notice or "hint.nodes")
        if isinstance(self.canvas.document.converted, TextObject):
            text = f"{tr('hint.nodes_text')} {text}"
        if self.proportional:
            text = f"{tr('hint.nodes_proportional').format(radius=round(self.proportional_radius, 1))} {text}"
        return text

    def key(self, event):
        """Touche de l'édition des nœuds ; vrai si elle est prise (les autres lettres choisissent un outil)."""
        if not self.active:
            return False
        self.notice = None
        if self.gesture is not None:
            self.gesture.key(event)
            return True                         # rien d'autre ne doit changer le tracé pendant le geste
        key, modified = event.key(), event.modifiers() & ~Qt.KeyboardModifier.KeypadModifier
        action = {Qt.KeyboardModifier.NoModifier: self._plain_action,
                  Qt.KeyboardModifier.ControlModifier: self._control_action}.get(modified, lambda _key: None)(key)
        if action is None:
            return False
        run, refusal, needs_choice = action
        if event.isAutoRepeat() or self.drag_index is not None or self.drag_control is not None:
            return True
        if needs_choice and not self.selected:
            self.notice = "hint.nodes_none"
        elif not run():
            self.notice = refusal
        return True

    def _plain_action(self, key):
        """(action, texte si elle refuse, faut-il des nœuds choisis) de la lettre `key` seule, ou None."""
        if key in GESTURE_KEYS:
            return lambda: self.start_gesture(GESTURE_KEYS[key]), "hint.nodes_no_bevel", True
        return {Qt.Key.Key_X: (self.delete_chosen, None, True),
                Qt.Key.Key_M: (self._open_merge, "hint.nodes_no_merge", True),
                Qt.Key.Key_E: (self.extrude, "hint.nodes_no_extrude", True),
                Qt.Key.Key_F: (self.link_ends, "hint.nodes_no_link", True),
                Qt.Key.Key_P: (self.separate, "hint.nodes_no_separate", True),
                Qt.Key.Key_L: (self.select_linked, "hint.nodes_no_linked", False),
                Qt.Key.Key_O: (self.toggle_proportional, None, False)}.get(key)

    def _control_action(self, key):
        return {Qt.Key.Key_X: (self.dissolve_chosen, None, True),
                Qt.Key.Key_R: (self._split_hovered, "hint.nodes_no_split", False)}.get(key)

    def _open_merge(self):
        if not self.can_merge():
            return False
        self.canvas.open_merge_menu()
        return True

    def _split_hovered(self):
        """Ctrl+R : divise les segments choisis, sinon celui sous la souris."""
        if not self.selected_segments and self.hover is not None:
            hit = self.hit_segment(self.hover)
            if hit is not None:
                self.selected, self.selected_segments = set(self._segment_ends(*hit[:2])), {hit[:2]}
                self.rebuild_handles()
        return self.start_split()

    def toggle_proportional(self):
        self.proportional = not self.proportional
        return True

    def select_linked(self):
        """L : ajoute au choix tout le tracé sous la souris, sinon ceux des nœuds déjà choisis."""
        hit = None if self.hover is None else self.hit_handle(self.hover) or self.hit_segment(self.hover)
        targets = {hit[0]} if hit is not None else {pi for pi, _vi in self.selected}
        self.selected |= {(pi, vi) for pi in targets for vi in range(len(self.subpaths[pi].nodes))}
        self.rebuild_handles()
        return bool(targets)

    def extrude(self):
        """E : un nouveau nœud part de chaque extrémité choisie d'un tracé ouvert, et suit la souris (comme G)."""
        ends = [(pi, vi) for pi, vi in self.selected
                if not self.subpaths[pi].closed and vi in (0, len(self.subpaths[pi].nodes) - 1)]
        if not ends:
            return False
        before = (list(self.subpaths), set(self.selected), set(self.selected_segments))
        for pi in {pi for pi, _vi in ends}:
            nodes = list(self.subpaths[pi].nodes)
            if (pi, len(nodes) - 1) in ends:
                nodes.append(bezier_nodes.Node(nodes[-1].x, nodes[-1].y))
            if (pi, 0) in ends:
                nodes.insert(0, bezier_nodes.Node(nodes[0].x, nodes[0].y))
            self.subpaths[pi] = bezier_nodes.Subpath(nodes)
        self.selected = {(pi, vi and len(self.subpaths[pi].nodes) - 1) for pi, vi in ends}
        self.selected_segments = set()
        self.start_gesture("move")
        self.gesture.before = before
        self.rebuild_handles()
        return True

    def link_ends(self):
        """F : une droite relie les deux extrémités choisies ; avec un seul nœud choisi, son tracé se ferme."""
        chosen = sorted(self.selected)
        if len(chosen) == 1:
            pi = chosen[0][0]
            chosen = [(pi, 0), (pi, len(self.subpaths[pi].nodes) - 1)]
        linked = path_cleanup.link_ends(self.subpaths, *chosen) if len(chosen) == 2 else None
        if linked is None:
            return False
        self.canvas.push_undo_snapshot()
        self.subpaths, key = linked
        self.selected, self.selected_segments = set(self._segment_ends(*key)), {key}
        self.apply_subpaths()
        return True

    def separate(self):
        """P : les segments entre des nœuds choisis quittent le tracé pour un nouvel objet, sur le même calque."""
        taken, rest = [], []
        for pi, sub in enumerate(self.subpaths):
            count = len(sub.nodes)
            inside = {i for i in range(sub.segment_count()) if {(pi, i), (pi, (i + 1) % count)} <= self.selected}
            every = set(range(sub.segment_count()))
            taken += bezier_nodes.delete_segments(sub, every - inside) if inside else []
            rest += bezier_nodes.delete_segments(sub, inside)
        if not taken or not rest:
            return False
        canvas, obj = self.canvas, self.target_item.obj
        world = obj.world_transform().map(bezier_path.subpaths_to_path(taken))
        world.setFillRule(Qt.FillRule.OddEvenFill)
        canvas.push_undo_snapshot()
        self.subpaths = rest
        self.selected, self.selected_segments = set(), set()
        self.apply_subpaths()
        canvas.document.add(path_ops.world_path_to_svg_object(world, obj.layer_id, source_tag="path"))
        return True

    def start_gesture(self, kind):
        """Lance le geste `kind` ("move", "scale", "rotate" ou "bevel") sur les nœuds choisis. Faux s'il n'y a
        rien à faire."""
        if not self.active or not self.selected:
            return False
        if kind == "bevel" and not any(path_edit.bevel_corners(self.subpaths[pi], [vi]) for pi, vi in self.selected):
            return False
        self.cancel_gesture()
        self.split_count = 0
        self.drag_targets = None
        self.gesture = NodeGesture(self, kind)
        self.rebuild_controls()
        return True

    def show_gesture(self, touched):
        """Le geste vient de bouger les sous-tracés `touched` : le tracé et les points suivent."""
        self._store_subpaths(touched)
        gesture = self.gesture
        if gesture is not None and gesture.kind != "bevel" and not gesture.spreads():
            self.rebuild_controls()
        else:
            self.rebuild_handles()              # biseau, déplacement proportionnel : d'autres nœuds changent

    def _end_gesture(self):
        """Le tracé revient à son départ ; renvoie le geste terminé."""
        gesture, self.gesture = self.gesture, None
        self.drag_targets = None
        self.canvas.snap.hide()
        gesture.restore()
        if gesture.before is not None:          # E : le nœud ajouté disparaît aussi
            self.subpaths, self.selected, self.selected_segments = gesture.before
            self._store_subpaths()
            self.rebuild_handles()
        else:
            self.show_gesture(gesture.start)
        return gesture

    def cancel_gesture(self):
        """Échap ou clic droit : tout revient au départ. Faux sans geste en cours."""
        if self.gesture is None:
            return False
        self._end_gesture()
        return True

    def commit_gesture(self):
        """Clic ou Entrée : le geste est gardé, en une étape d'annulation. Faux sans geste en cours."""
        if self.gesture is None:
            return False
        result = {pi: self.subpaths[pi] for pi in self.gesture.start}
        selected, segments = self.selected, self.selected_segments
        gesture = self._end_gesture()           # l'étape d'annulation garde le tracé de départ
        if result != gesture.start:
            self.canvas.push_undo_snapshot()
            for pi, sub in result.items():
                self.subpaths[pi] = sub
            self.selected, self.selected_segments = selected, segments
            self.apply_subpaths()
        return True

    def wheel(self, delta):
        """Molette : biseau, rayon du déplacement proportionnel ou division en cours. Vrai si elle est traitée."""
        return self.gesture is not None and self.gesture.wheel(delta) or self.split_wheel(delta)

    def delete_chosen(self):
        """X : retire les segments choisis, et les autres nœuds choisis avec les segments qui les touchent : le
        tracé s'ouvre là, comme dans Blender."""
        ends = {end for key in self.selected_segments for end in self._segment_ends(*key)}
        for pi, vi in self.selected - ends:
            sub = self.subpaths[pi]
            around = (vi, (vi - 1) % len(sub.nodes)) if sub.closed else (vi, vi - 1)
            self.selected_segments |= {(pi, i) for i in around if 0 <= i < sub.segment_count()}
        return self.delete_selected_segments()

    def dissolve_chosen(self):
        """Ctrl+X : retire les nœuds choisis (ceux d'un segment choisi compris) en gardant au mieux la forme."""
        self.selected_segments = set()
        return self.delete_selected_node()

    def can_merge(self):
        return len(self.selected) == 2 and path_cleanup.merge_nodes(self.subpaths, *self.selected, (0, 0)) is not None

    def merge(self, where):
        """M : les deux nœuds choisis n'en font plus qu'un, au milieu ("center") ou à la place du premier ("first")
        ou du dernier ("last") choisi. Faux s'ils ne sont ni voisins ni deux bouts de tracés ouverts."""
        if not self.active or not self.can_merge():
            return False
        first, last = (self.subpaths[pi].nodes[vi] for pi, vi in self._order)
        point = {"first": (first.x, first.y), "last": (last.x, last.y)}.get(
            where, ((first.x + last.x) / 2, (first.y + last.y) / 2))
        self.canvas.push_undo_snapshot()
        self.subpaths, key = path_cleanup.merge_nodes(self.subpaths, *self._order, point)
        self.selected, self.selected_segments = {key}, set()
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

    def leaves_on_click(self, event):
        """Clic sur un autre objet, hors des nœuds, poignées et segments du tracé édité (et sans geste en cours) :
        l'édition s'arrête, comme avec Échap, et ce clic choisit l'objet (VectorCanvasView.mousePressEvent)."""
        if self.gesture is not None:
            return False                        # le clic pose les nœuds du geste
        point = event.position().toPoint()
        item = self.canvas.object_at(point)
        if item is None or item is self.target_item:
            return False
        scene_pos = self.canvas.mapToScene(point)
        return self.hit_control(scene_pos) is None and self.hit_handle(scene_pos) is None \
            and self.hit_segment(scene_pos) is None

    def press(self, event):
        """Clic gauche : sur une poignée de courbe, début de son glisser ; sur un nœud, il devient le nœud choisi
        (ses poignées apparaissent ; Maj : ajouté ou retiré du choix) et le glisser des nœuds choisis commence ;
        ailleurs, début d'un cadre de choix (sans Maj, plus de nœud choisi)."""
        scene_pos = self.canvas.mapToScene(event.position().toPoint())
        shift = bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier)
        self.notice = None
        if self.gesture is not None:            # le clic pose les nœuds là
            self.gesture.move(scene_pos, shift)
            self.commit_gesture()
            event.accept()
            return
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

    def snap_targets(self, moved):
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
        """Glisser des nœuds choisis, d'une poignée ou du cadre de choix, ou geste lancé au clavier. Renvoie True
        si l'événement est traité."""
        if self.active:
            self.hover = self.canvas.mapToScene(event.position().toPoint())
        if self.gesture is not None:
            self.gesture.move(self.hover, modifiers.shift(event))
            self.canvas.refresh_hint()
            event.accept()
            return True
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
                target = canvas.snap.follow_with(target, self.snap_targets(moved))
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
            if self.drag_pushed_undo:
                self.canvas.document.notify_changed([self.target_item.obj])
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
