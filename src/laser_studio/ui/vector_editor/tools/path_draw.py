"""Outils Courbe et Trait : un clic pose un point, chaque clic suivant en ajoute un, Entrée termine le tracé
(Retour arrière retire le dernier point, Échap l'abandonne) ; un clic sur le premier point ferme la forme. Les
points posés sont montrés comme dans l'édition des nœuds (et les poignées d'une courbe) ; le premier passe en bleu,
et l'aperçu se ferme, quand le curseur est assez près pour fermer la forme.
Courbe : un tracé de Bézier lissé qui passe par les points ; Trait : des segments droits. L'outil reste actif
pour le tracé suivant ; hors de l'outil, Entrée sur le tracé sélectionné ouvre ses nœuds, pour en tirer les
poignées. Ctrl enfoncé, le segment depuis le point précédent est horizontal ou vertical ; Maj enfoncé, le point
est calé sur la grille (pas de la grille magnétique), les deux ensemble avancent droit, de pas en pas. Le tracé est un
SvgPathObject ; clic droit > « Fermer la forme » relie son dernier point au premier."""
from PyQt6.QtCore import QLineF, QPointF, Qt
from PyQt6.QtGui import QPainterPath, QPolygonF

from laser_studio.i18n import tr
from laser_studio.models.vector_objects import SvgPathObject
from laser_studio.ui.vector_editor.tools.base import CanvasTool
from laser_studio.ui.vector_editor.tools.node_edit import NodeOverlay
from laser_studio.vector import bezier_nodes, bezier_path

# Outils qui tracent point par point (les formes en 2 ou 3 clics sont dans drawing.py).
PATH_TOOLS = ("bezier", "polyline")
MIN_STEP_MM = 0.05          # un clic sur le point précédent (double-clic) n'ajoute rien
CLOSE_PX = 8                # un clic à moins de CLOSE_PX px (écran) du premier point ferme la forme


class PathDrawTool(CanvasTool):
    """`canvas` : VectorCanvasView ; `snap` : EndpointSnap ; `drawing` : DrawingTool (calque et stylo d'aperçu)."""

    FINISH_ON_RIGHT_CLICK = True

    def __init__(self, canvas, snap, drawing):
        super().__init__(canvas)
        self.snap = snap
        self.drawing = drawing
        self.points = []            # points posés, en coordonnées de la scène
        self.preview_item = None
        self.overlay = None         # NodeOverlay : points posés, poignées d'une courbe

    @property
    def smooth(self):
        return self.canvas.draw_tool == "bezier"

    def in_progress(self):
        return bool(self.points)

    def cancel(self):
        if self.preview_item is not None:
            try:
                self.canvas.scene_obj.removeItem(self.preview_item)
            except RuntimeError:
                pass
            self.preview_item = None
        if self.overlay is not None:
            try:
                self.canvas.scene_obj.removeItem(self.overlay)
            except RuntimeError:
                pass
            self.overlay = None
        self.points = []
        self.snap.hide()

    def press(self, event):
        """Clic gauche (ou double-clic) : un point de plus ; sur le premier point (3 points posés au moins), la forme
        est fermée et terminée."""
        if self._near_first(event):
            self.finish(closed=True)
            event.accept()
            return
        pt, snapped = self.snap.snap(self.canvas.mapToScene(event.position().toPoint()))
        if snapped:
            self.snap.show(pt)
        pt = self._constrained(self._on_grid(pt, event), event)
        if not self.points or self._far_enough(self.points[-1], pt):
            self.points.append(pt)
        self._show(self.points)
        event.accept()

    def move(self, event):
        """Aperçu du tracé jusqu'au curseur ; True si l'événement est traité."""
        if not self.points:
            return False
        if self._near_first(event):
            self.snap.hide()
            self._show(self.points, closing=True)
        else:
            pt = self.snap.follow(self.canvas.mapToScene(event.position().toPoint()))
            self._show(self.points + [self._constrained(self._on_grid(pt, event), event)])
        event.accept()
        return True

    # -- contrat des outils (tools/base.py)

    def commit(self):
        """Entrée, clic droit : tracé terminé."""
        if not self.points:
            return False
        self.finish()
        return True

    def undo_step(self):
        """Retour arrière : le dernier point posé."""
        if self.points:
            self.points.pop()
        if self.points:
            self._show(self.points)
        else:
            self.cancel()

    def hint(self):
        return tr("hint.path_2" if self.points else "hint.path_1")

    def finish(self, closed=False):
        """Tracé terminé (fermé si `closed`) : ajouté au document (une étape d'annulation) et sélectionné ; l'outil
        reste actif."""
        canvas = self.canvas
        points = [canvas.scene_to_mm(p) for p in self.points]
        smooth = self.smooth
        self.cancel()
        layer_id = self.drawing.default_layer_id()
        if len(points) < 2 or not layer_id:
            return
        x0, y0 = points[0]
        # Repère local du tracé : origine au 1er point, Y vers le bas (VectorObject.world_transform le retourne).
        sub = bezier_nodes.drawn_subpath([(x - x0, y0 - y) for x, y in points], smooth)
        if closed:
            bezier_nodes.close_subpaths([sub])
        obj = SvgPathObject(bezier_path.subpaths_to_path([sub]), source_tag="path", layer_id=layer_id,
                            x_mm=x0, y_mm=y0)
        canvas.push_undo_snapshot()
        item = canvas.add_object(obj)
        canvas.scene_obj.clearSelection()
        item.setSelected(True)

    def _far_enough(self, a, b):
        (ax, ay), (bx, by) = self.canvas.scene_to_mm(a), self.canvas.scene_to_mm(b)
        return abs(ax - bx) > MIN_STEP_MM or abs(ay - by) > MIN_STEP_MM

    def _on_grid(self, pt, event):
        """Maj enfoncé : `pt` sur le nœud de grille le plus proche (pas de la grille magnétique, en mm)."""
        step = self.canvas.snap_step_mm
        if not event.modifiers() & Qt.KeyboardModifier.ShiftModifier or step <= 0:
            return pt
        x, y = self.canvas.scene_to_mm(pt)
        return self.canvas.mm_to_scene(round(x / step) * step, round(y / step) * step)

    def _constrained(self, pt, event):
        """Ctrl enfoncé : `pt` ramené sur l'horizontale ou la verticale du point précédent (la plus proche)."""
        if not self.points or not event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            return pt
        last = self.points[-1]
        if abs(pt.x() - last.x()) >= abs(pt.y() - last.y()):
            return QPointF(pt.x(), last.y())
        return QPointF(last.x(), pt.y())

    def _near_first(self, event):
        """Le curseur est-il sur le premier point, avec assez de points posés pour fermer la forme ?"""
        if len(self.points) < 3:
            return False
        first = self.canvas.mapFromScene(self.points[0])
        return (event.position().toPoint() - first).manhattanLength() <= CLOSE_PX

    def _show(self, points, closing=False):
        """Aperçu du tracé par `points` (fermé si `closing`), avec les points posés et les poignées d'une courbe."""
        scene = self.canvas.scene_obj
        if self.preview_item is None:
            self.preview_item = scene.addPath(QPainterPath(), self.drawing.preview_pen())
            self.preview_item.setZValue(1000)
            self.overlay = NodeOverlay(None)
            self.overlay.setZValue(1001)
            scene.addItem(self.overlay)
        # Le lissage ne dépend pas de l'échelle : il est calculé directement sur les points de la scène.
        sub = bezier_nodes.drawn_subpath([(p.x(), p.y()) for p in points], self.smooth)
        if closing:
            bezier_nodes.close_subpaths([sub])
        self.preview_item.setPath(bezier_path.subpaths_to_path([sub]))
        placed = sub.nodes[:len(self.points)]           # sans le point qui suit le curseur
        overlay = self.overlay
        overlay.chosen = QPolygonF([QPointF(placed[0].x, placed[0].y)] if closing else [])
        overlay.nodes = QPolygonF([QPointF(n.x, n.y) for n in placed[1 if closing else 0:]])
        handles = [(n, h) for n in placed for h in (n.handle_in, n.handle_out) if h is not None]
        overlay.handles = QPolygonF([QPointF(*h) for _n, h in handles])
        overlay.lines = [QLineF(n.x, n.y, *h) for n, h in handles]
        overlay.update_points()
