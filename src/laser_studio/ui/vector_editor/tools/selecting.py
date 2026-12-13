"""Sélection à la souris, dans le vide, sans outil : cadre et lasso.

- Cadre tiré de gauche à droite : les objets entièrement dedans (cadre bleu) ; de droite à gauche : ceux qu'il
  touche (cadre vert), comme dans Fusion et AutoCAD. Le cadre lui-même est celui de QGraphicsView.
- Alt + glisser dans le vide : lasso à main levée, les objets entièrement dedans ; Maj l'ajoute à la sélection.
- Alt + clic sur un objet, sans le déplacer : choisit celui du dessous (puis le suivant à chaque clic, en boucle) ;
  Alt + glisser reste la copie (tools/moving.py, qui appelle pick_below au relâchement).
"""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QBrush, QColor, QPainterPath, QPalette, QPen, QPolygonF
from PyQt6.QtWidgets import QGraphicsView

WINDOW_COLOR = "#3d8bfd"      # cadre de gauche à droite : objets contenus
CROSSING_COLOR = "#2fbf71"    # de droite à gauche : objets touchés


class SelectionGestures:
    """`canvas` : VectorCanvasView."""

    def __init__(self, canvas):
        self.canvas = canvas
        self.lasso = None             # QGraphicsPathItem du lasso en cours
        self.points = []              # ses points, en coordonnées de la scène
        canvas.rubberBandChanged.connect(self._band_changed)

    # -- cadre

    def _band_changed(self, rect, start, end):
        if rect.isNull():
            return                    # cadre fini
        crossing = end.x() < start.x()
        mode = (Qt.ItemSelectionMode.IntersectsItemShape if crossing
                else Qt.ItemSelectionMode.ContainsItemShape)
        if mode == self.canvas.rubberBandSelectionMode():
            return
        self.canvas.setRubberBandSelectionMode(mode)
        viewport = self.canvas.viewport()
        palette = viewport.palette()
        palette.setColor(QPalette.ColorRole.Highlight, QColor(CROSSING_COLOR if crossing else WINDOW_COLOR))
        viewport.setPalette(palette)

    # -- lasso

    def press(self, event):
        """Alt + clic gauche dans le vide : début du lasso. True si l'événement est pris."""
        canvas = self.canvas
        if not (event.modifiers() & Qt.KeyboardModifier.AltModifier) \
                or canvas.object_at(event.position().toPoint()) is not None:
            return False
        self.points = [canvas.mapToScene(event.position().toPoint())]
        color = QColor(WINDOW_COLOR)
        pen = QPen(color, 1.5, Qt.PenStyle.DashLine)
        pen.setCosmetic(True)
        color.setAlphaF(0.12)
        self.lasso = canvas.scene_obj.addPath(QPainterPath(), pen, QBrush(color))
        self.lasso.setZValue(1500)
        canvas.setDragMode(QGraphicsView.DragMode.NoDrag)
        event.accept()
        return True

    def current_below(self, view_pos):
        """Élément choisi le plus haut sous `view_pos`, ou None : à noter avant que le clic change la sélection."""
        return next((item for item in self.canvas.objects_at(view_pos) if item.isSelected()), None)

    def pick_below(self, view_pos, current=None):
        """Choisit seul, parmi les objets empilés sous `view_pos`, celui sous `current` (le premier sous le pointeur
        si `current` n'y est pas, en boucle). Renvoie son élément, ou None sans objet."""
        stack = self.canvas.objects_at(view_pos)
        if not stack:
            return None
        item = stack[(stack.index(current) + 1) % len(stack)] if current in stack else stack[0]
        self.canvas.scene_obj.clearSelection()
        item.setSelected(True)
        return item

    def move(self, event):
        if self.lasso is None:
            return False
        self.points.append(self.canvas.mapToScene(event.position().toPoint()))
        self.lasso.setPath(self._path())
        event.accept()
        return True

    def _path(self):
        """Le lasso fermé, en coordonnées de la scène (garder les points : un QPainterPath réduit à son départ
        est rendu vide par le QGraphicsPathItem)."""
        path = QPainterPath()
        path.addPolygon(QPolygonF(self.points))
        path.closeSubpath()
        return path

    def release(self, event):
        if self.lasso is None:
            return False
        canvas = self.canvas
        path = self._path()
        canvas.scene_obj.removeItem(self.lasso)
        self.lasso = None
        canvas.setDragMode(QGraphicsView.DragMode.RubberBandDrag)
        operation = (Qt.ItemSelectionOperation.AddToSelection if event.modifiers() & Qt.KeyboardModifier.ShiftModifier
                     else Qt.ItemSelectionOperation.ReplaceSelection)
        canvas.scene_obj.setSelectionArea(path, operation, Qt.ItemSelectionMode.ContainsItemShape,
                                          canvas.viewportTransform())
        event.accept()
        return True
