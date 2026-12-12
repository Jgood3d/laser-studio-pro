"""Guides du canevas : lignes d'aide verticales ou horizontales tirées d'une règle (rulers.py), qui accrochent le
dessin (tools/snapping.py). Un guide se déplace à la souris ; relâché hors du plateau, il est retiré. Les guides
vivent dans le document (VectorDocument.guides) : enregistrés dans le projet, jamais gravés."""
from PyQt6.QtCore import QLineF, Qt
from PyQt6.QtGui import QColor, QPen
from PyQt6.QtWidgets import QGraphicsLineItem

GUIDE_COLOR = "#00c8c8"
HIT_PX = 5


class GuideLines:
    """`canvas` : VectorCanvasView (document.guides, scene_to_mm / mm_to_scene)."""

    def __init__(self, canvas):
        self.canvas = canvas
        self.lines = []
        self.preview = None     # guide tiré d'une règle, pas encore posé : (orientation, mm)
        self.dragged = None     # n° du guide déplacé à la souris
        canvas.document.guides_changed.connect(self.redraw)

    def _line(self, orientation, value, dashed=False):
        canvas = self.canvas
        rect = canvas.sceneRect()
        point = canvas.mm_to_scene(value, value)
        line = QGraphicsLineItem(QLineF(point.x(), rect.top(), point.x(), rect.bottom()) if orientation == "v"
                                 else QLineF(rect.left(), point.y(), rect.right(), point.y()))
        pen = QPen(QColor(GUIDE_COLOR), 1, Qt.PenStyle.DashLine if dashed else Qt.PenStyle.SolidLine)
        pen.setCosmetic(True)
        line.setPen(pen)
        line.setZValue(1900)
        line.setAcceptedMouseButtons(Qt.MouseButton.NoButton)
        canvas.scene_obj.addItem(line)
        return line

    def redraw(self):
        scene = self.canvas.scene_obj
        for line in self.lines:
            try:
                scene.removeItem(line)
            except RuntimeError:
                pass
        guides = list(self.canvas.document.guides)
        if self.preview is not None:
            guides.append(self.preview)
        self.lines = [self._line(o, v, dashed=(o, v) == self.preview) for o, v in guides]

    def show_preview(self, orientation, value_mm):
        """Guide tiré d'une règle, suivi en pointillés jusqu'au relâchement (None : retiré)."""
        self.preview = None if value_mm is None else (orientation, value_mm)
        self.redraw()

    def on_plate(self, scene_pos):
        return self.canvas.grid.bounds().contains(scene_pos)

    def at(self, view_pos):
        """N° du guide sous `view_pos` (coordonnées de la vue), ou None."""
        canvas = self.canvas
        for index, (orientation, value) in enumerate(canvas.document.guides):
            point = canvas.mapFromScene(canvas.mm_to_scene(value, value))
            distance = abs(view_pos.x() - point.x()) if orientation == "v" else abs(view_pos.y() - point.y())
            if distance <= HIT_PX:
                return index
        return None

    # -- glisser un guide posé

    def press(self, event):
        index = self.at(event.position().toPoint())
        if index is None:
            return False
        self.dragged = index
        event.accept()
        return True

    def move(self, event):
        if self.dragged is None:
            return False
        orientation, _value = self.canvas.document.guides[self.dragged]
        x, y = self.canvas.scene_to_mm(self.canvas.mapToScene(event.position().toPoint()))
        self.canvas.document.move_guide(self.dragged, x if orientation == "v" else y)
        event.accept()
        return True

    def release(self, event):
        if self.dragged is None:
            return False
        index, self.dragged = self.dragged, None
        if not self.on_plate(self.canvas.mapToScene(event.position().toPoint())):
            self.canvas.document.remove_guide(index)            # rendu à la règle
        event.accept()
        return True

    def hover(self, event):
        """Curseur de déplacement au-dessus d'un guide ; True si choisi ici."""
        index = self.at(event.position().toPoint())
        if index is None:
            return False
        vertical = self.canvas.document.guides[index][0] == "v"
        self.canvas.viewport().setCursor(Qt.CursorShape.SplitHCursor if vertical else Qt.CursorShape.SplitVCursor)
        return True
