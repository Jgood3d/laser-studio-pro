"""Cadre de transformation de la sélection, comme dans Inkscape ou LightBurn : un cadre autour des objets
choisis, huit poignées de taille et une poignée de rotation au-dessus.

- Coins : largeur et hauteur ensemble (Maj : proportions gardées) ; milieux : une seule direction. Le côté
  opposé reste en place ; avec Alt, c'est le centre.
- Rond du haut : rotation autour du centre de la sélection (Maj : par pas de 15°).
- Taille et angle s'affichent près du curseur pendant le geste ; une seule étape d'annulation par geste.

Les objets verrouillés n'ont pas de cadre : ils ne se transforment qu'en les déverrouillant."""
import math

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QBrush, QColor, QPen
from PyQt6.QtWidgets import QGraphicsEllipseItem, QGraphicsItem, QGraphicsRectItem

from laser_studio.ui.vector_editor.tools import modifiers
from laser_studio.ui.vector_editor.tools.dimensions import DimensionLabel
from laser_studio.vector import group_transform

HANDLE_PX = 8           # côté d'une poignée de taille, à l'écran
HIT_PX = 7              # distance sous laquelle un clic attrape une poignée
# Poignées de taille posées un peu hors du cadre : un petit objet reste déplaçable en cliquant dessus.
OUTSIDE_PX = 6
ROTATE_OFFSET_PX = 26   # écart entre le haut du cadre et la poignée de rotation
MIN_SIZE_MM = 0.1       # taille minimale pendant un glissé (pas de retournement)
FRAME_COLOR = "#4da3ff"
# Poignées de taille : (ix, iy) dans {-1, 0, 1}, -1 = gauche / bas, 1 = droite / haut (repère machine).
SCALE_HANDLES = [(ix, iy) for iy in (1, 0, -1) for ix in (-1, 0, 1) if (ix, iy) != (0, 0)]
ROTATE = "rotate"
CURSORS = {(-1, 1): Qt.CursorShape.SizeFDiagCursor, (1, -1): Qt.CursorShape.SizeFDiagCursor,
           (1, 1): Qt.CursorShape.SizeBDiagCursor, (-1, -1): Qt.CursorShape.SizeBDiagCursor,
           (0, 1): Qt.CursorShape.SizeVerCursor, (0, -1): Qt.CursorShape.SizeVerCursor,
           (1, 0): Qt.CursorShape.SizeHorCursor, (-1, 0): Qt.CursorShape.SizeHorCursor,
           ROTATE: Qt.CursorShape.CrossCursor}


def scale_factors(handle, bounds, cursor_mm, proportional=False, from_center=False):
    """(facteur x, facteur y, point fixe) d'un glissé de la poignée `handle` (ix, iy) jusqu'à `cursor_mm`, pour
    un cadre `bounds` (x, y, largeur, hauteur) mm. Sans retournement : la taille reste au moins MIN_SIZE_MM."""
    x, y, width, height = bounds
    ix, iy = handle
    cx, cy = x + width / 2, y + height / 2
    fixed = (cx if from_center or ix == 0 else cx - ix * width / 2,
             cy if from_center or iy == 0 else cy - iy * height / 2)
    factors = []
    for i, size, fixed_c, cursor_c in ((ix, width, fixed[0], cursor_mm[0]), (iy, height, fixed[1], cursor_mm[1])):
        if i == 0 or size < 1e-9:
            factors.append(None)
            continue
        new = (cursor_c - fixed_c) * i * (2.0 if from_center else 1.0)
        factors.append(max(new, MIN_SIZE_MM) / size)
    fx, fy = factors
    if proportional and ix and iy:
        fx = fy = max(fx, fy)
    return (fx if fx is not None else 1.0), (fy if fy is not None else 1.0), fixed


class TransformFrame:
    """`canvas` : VectorCanvasView."""

    def __init__(self, canvas):
        self.canvas = canvas
        self.frame = None       # QGraphicsRectItem du cadre
        self.handles = {}       # {(ix, iy) ou ROTATE : élément de la poignée}
        self.label = DimensionLabel(canvas)
        self.drag = None        # geste en cours : dict (poignée, objets, cadre de départ, état appliqué)

    # -- objets concernés

    def objects(self):
        """Objets transformables : la sélection, si aucun n'est verrouillé, masqué ni ignoré."""
        canvas = self.canvas
        if canvas.draw_tool or canvas.nodes.active:
            return []
        items = canvas.selected_items_vector()
        objects = [item.obj for item in items]
        if not objects or any(item.inactive or item.obj.is_locked() for item in items):
            return []
        return objects

    # -- affichage

    def _remove(self):
        for item in [self.frame, *self.handles.values()]:
            if item is not None:
                try:
                    self.canvas.scene_obj.removeItem(item)
                except RuntimeError:
                    pass
        self.frame = None
        self.handles = {}

    def _make(self):
        scene = self.canvas.scene_obj
        pen = QPen(QColor(FRAME_COLOR), 1, Qt.PenStyle.DashLine)
        pen.setCosmetic(True)
        self.frame = QGraphicsRectItem()
        self.frame.setPen(pen)
        self.frame.setZValue(2000)
        scene.addItem(self.frame)
        solid = QPen(QColor(FRAME_COLOR), 1)
        half = HANDLE_PX / 2
        for key in SCALE_HANDLES + [ROTATE]:
            if key == ROTATE:
                handle = QGraphicsEllipseItem(-half - 1, -half - 1, HANDLE_PX + 2, HANDLE_PX + 2)
            else:
                handle = QGraphicsRectItem(-half, -half, HANDLE_PX, HANDLE_PX)
            handle.setPen(solid)
            handle.setBrush(QBrush(QColor("#ffffff")))
            handle.setZValue(2050)
            # Taille constante à l'écran, quel que soit le zoom.
            handle.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIgnoresTransformations, True)
            scene.addItem(handle)
            self.handles[key] = handle

    def _positions(self, bounds):
        """{poignée : point de la scène} pour un cadre `bounds` (x, y, largeur, hauteur) mm."""
        canvas = self.canvas
        x, y, width, height = bounds
        scale = max(abs(canvas.transform().m22()), 0.01)
        out = OUTSIDE_PX / scale
        points = {}
        for ix, iy in SCALE_HANDLES:
            point = canvas.mm_to_scene(x + (ix + 1) / 2 * width, y + (iy + 1) / 2 * height)
            points[(ix, iy)] = QPointF(point.x() + ix * out, point.y() - iy * out)   # scène : Y vers le bas
        top = points[(0, 1)]
        points[ROTATE] = QPointF(top.x(), top.y() - ROTATE_OFFSET_PX / scale)
        return points

    def sync(self):
        """Cadre et poignées replacés sur la sélection (ou retirés). À appeler quand la sélection ou les objets
        changent, et quand le zoom change (écart de la poignée de rotation)."""
        if self.drag is not None:
            return
        objects = self.objects()
        if not objects:
            self._remove()
            return
        if self.frame is None:
            self._make()
        self._place(group_transform.group_bounds(objects))

    def _place(self, bounds):
        canvas = self.canvas
        x, y, width, height = bounds
        self.frame.setRect(QRectF(canvas.mm_to_scene(x, y + height), canvas.mm_to_scene(x + width, y)).normalized())
        for key, point in self._positions(bounds).items():
            self.handles[key].setPos(point)

    def handle_at(self, view_pos):
        """Poignée sous `view_pos` (coordonnées de la vue), ou None."""
        best, best_d = None, HIT_PX + 1
        for key, handle in self.handles.items():
            center = self.canvas.mapFromScene(handle.pos())
            d = max(abs(view_pos.x() - center.x()), abs(view_pos.y() - center.y()))
            if d < best_d:
                best, best_d = key, d
        return best

    def hover(self, event):
        """Curseur adapté au-dessus d'une poignée ; True si le curseur a été choisi ici."""
        if self.drag is not None or not self.handles:
            return False
        key = self.handle_at(event.position().toPoint())
        if key is None:
            return False
        self.canvas.viewport().setCursor(CURSORS[key])
        return True

    # -- glissé

    def press(self, event):
        """Clic gauche sur une poignée : début du geste. True si l'événement est traité."""
        if event.button() != Qt.MouseButton.LeftButton or not self.handles:
            return False
        key = self.handle_at(event.position().toPoint())
        objects = self.objects()
        if key is None or not objects:
            return False
        canvas = self.canvas
        canvas.push_undo_snapshot()
        bounds = group_transform.group_bounds(objects)
        cx, cy = bounds[0] + bounds[2] / 2, bounds[1] + bounds[3] / 2
        start = canvas.scene_to_mm(canvas.mapToScene(event.position().toPoint()))
        self.drag = {"key": key, "objects": objects, "bounds": bounds, "center": (cx, cy),
                     "start_angle": math.degrees(math.atan2(start[1] - cy, start[0] - cx)),
                     "applied": (1.0, 1.0, None) if key != ROTATE else 0.0, "changed": False}
        event.accept()
        return True

    def move(self, event):
        """Glissé d'une poignée : objets transformés en direct. True si l'événement est traité."""
        if self.drag is None:
            return False
        canvas = self.canvas
        drag = self.drag
        scene_pos = canvas.mapToScene(event.position().toPoint())
        cursor = canvas.scene_to_mm(scene_pos)
        objects = drag["objects"]
        if drag["key"] == ROTATE:
            cx, cy = drag["center"]
            angle = math.degrees(math.atan2(cursor[1] - cy, cursor[0] - cx)) - drag["start_angle"]
            angle = (angle + 180.0) % 360.0 - 180.0
            if modifiers.shift(event):
                angle = round(angle / 15.0) * 15.0
            group_transform.rotate_group(objects, angle - drag["applied"], drag["center"])
            drag["applied"] = angle
            text = f"{angle:+.1f}°"
        else:
            fx, fy, fixed = scale_factors(drag["key"], drag["bounds"], cursor, proportional=modifiers.shift(event),
                                          from_center=modifiers.alt(event))
            old_fx, old_fy, old_fixed = drag["applied"]
            if old_fixed is not None and old_fixed != fixed:
                # Alt enfoncé ou relâché pendant le geste : on revient à la taille de départ, puis on applique.
                group_transform.scale_group(objects, 1.0 / old_fx, 1.0 / old_fy, old_fixed)
                old_fx, old_fy = 1.0, 1.0
            group_transform.scale_group(objects, fx / old_fx, fy / old_fy, fixed)
            drag["applied"] = (fx, fy, fixed)
            width, height = drag["bounds"][2] * fx, drag["bounds"][3] * fy
            text = f"{width:.1f} × {height:.1f} mm"
        drag["changed"] = True
        for obj in objects:
            item = canvas.item_for(obj)
            if item is not None:
                item.refresh()
        self._place(group_transform.group_bounds(objects))
        self.label.show(scene_pos, text)
        event.accept()
        return True

    def release(self, event):
        """Fin du geste : une étape d'annulation s'il a changé quelque chose. True si l'événement est traité."""
        if self.drag is None or event.button() != Qt.MouseButton.LeftButton:
            return False
        drag, self.drag = self.drag, None
        self.label.hide()
        canvas = self.canvas
        if drag["changed"]:
            canvas.document.notify_changed(drag["objects"])
            for obj in drag["objects"]:
                canvas.object_moved.emit(obj)               # panneau des propriétés à jour
            canvas.objects_moved.emit(drag["objects"])
        else:
            canvas.document.drop_last_snapshot()
        self.sync()
        event.accept()
        return True

    def cancel(self):
        """Échap pendant un geste : les objets reprennent leur place de départ."""
        if self.drag is None:
            return False
        drag, self.drag = self.drag, None
        self.label.hide()
        if drag["changed"]:
            self.canvas.document.undo()
        else:
            self.canvas.document.drop_last_snapshot()
        self.sync()
        return True
