"""Cadre de transformation de la sélection, comme dans Inkscape ou LightBurn : un cadre autour des objets
choisis, huit poignées de taille et une poignée de rotation au-dessus.

- Coins : largeur et hauteur ensemble (Maj : proportions gardées) ; milieux : une seule direction. Le côté
  opposé reste en place ; avec Alt, c'est le point d'ancrage.
- Ctrl + milieu d'un côté : inclinaison (le côté opposé reste en place) ; les objets deviennent des tracés.
- Rond du haut : rotation autour du point d'ancrage (Maj : par pas de 15°).
- Point d'ancrage (croix, au centre au départ) : se glisse ailleurs, il revient au centre quand la sélection
  change.
- Taille, angle ou inclinaison s'affichent près du curseur ; pendant le geste, un nombre tapé (unités et
  calculs acceptés, Tab pour la cote suivante) fixe la valeur exacte, Entrée termine. Une étape d'annulation
  par geste.

Les objets verrouillés n'ont pas de cadre : ils ne se transforment qu'en les déverrouillant."""
import math

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QBrush, QColor, QPainterPath, QPen
from PyQt6.QtWidgets import QGraphicsEllipseItem, QGraphicsItem, QGraphicsLineItem, QGraphicsRectItem

from laser_studio.ui.vector_editor.tools import modifiers
from laser_studio.ui.vector_editor.tools.dimensions import DimensionInput, DimensionLabel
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
PIVOT = "pivot"
PIVOT_MIN_FRAME_PX = 40  # sous cette taille de cadre à l'écran, le point d'ancrage ne s'attrape pas
CURSORS = {(-1, 1): Qt.CursorShape.SizeFDiagCursor, (1, -1): Qt.CursorShape.SizeFDiagCursor,
           (1, 1): Qt.CursorShape.SizeBDiagCursor, (-1, -1): Qt.CursorShape.SizeBDiagCursor,
           (0, 1): Qt.CursorShape.SizeVerCursor, (0, -1): Qt.CursorShape.SizeVerCursor,
           (1, 0): Qt.CursorShape.SizeHorCursor, (-1, 0): Qt.CursorShape.SizeHorCursor,
           ROTATE: Qt.CursorShape.CrossCursor, PIVOT: Qt.CursorShape.SizeAllCursor}


def scale_factors(handle, bounds, cursor_mm, proportional=False, from_center=False, anchor=None):
    """(facteur x, facteur y, point fixe) d'un glissé de la poignée `handle` (ix, iy) jusqu'à `cursor_mm`, pour
    un cadre `bounds` (x, y, largeur, hauteur) mm. Le point fixe est le côté opposé, ou avec `from_center` le
    point d'ancrage `anchor` (le centre du cadre s'il n'est pas donné). Sans retournement : la taille reste au
    moins MIN_SIZE_MM."""
    x, y, width, height = bounds
    ix, iy = handle
    cx, cy = x + width / 2, y + height / 2
    ax, ay = anchor if anchor is not None else (cx, cy)
    fixed = (ax if from_center or ix == 0 else cx - ix * width / 2,
             ay if from_center or iy == 0 else cy - iy * height / 2)
    factors = []
    for i, size, center, fixed_c, cursor_c in ((ix, width, cx, fixed[0], cursor_mm[0]),
                                               (iy, height, cy, fixed[1], cursor_mm[1])):
        edge = center + i * size / 2
        if i == 0 or size < 1e-9 or abs(edge - fixed_c) < 1e-9:
            factors.append(None)
            continue
        factors.append(max((cursor_c - fixed_c) / (edge - fixed_c), MIN_SIZE_MM / size))
    fx, fy = factors
    if proportional and ix and iy and fx is not None and fy is not None:
        fx = fy = max(fx, fy)
    return (fx if fx is not None else 1.0), (fy if fy is not None else 1.0), fixed


def skew_angles(handle, bounds, cursor_mm):
    """(inclinaison x, inclinaison y, point fixe) en degrés d'un Ctrl + glissé du milieu d'un côté : le côté opposé
    reste en place, le côté tiré suit le curseur le long de sa direction."""
    x, y, width, height = bounds
    ix, iy = handle
    if ix == 0:                                   # haut ou bas : le côté glisse à l'horizontale
        fixed = (x + width / 2, y + height / 2 - iy * height / 2)
        return math.degrees(math.atan2(cursor_mm[0] - fixed[0], iy * height)), 0.0, fixed
    fixed = (x + width / 2 - ix * width / 2, y + height / 2)
    return 0.0, math.degrees(math.atan2(cursor_mm[1] - fixed[1], ix * width)), fixed


class TransformFrame:
    """`canvas` : VectorCanvasView."""

    def __init__(self, canvas):
        self.canvas = canvas
        self.frame = None       # QGraphicsRectItem du cadre
        self.handles = {}       # {(ix, iy) ou ROTATE : élément de la poignée}
        self.label = DimensionLabel(canvas)
        self.drag = None        # geste en cours : dict (poignée, objets, cadre de départ, état appliqué)
        self.pivot = None       # point d'ancrage (mm) déplacé à la main ; None : centre de la sélection
        self._chosen = ()       # sélection pour laquelle le point d'ancrage a été placé
        self.fields = DimensionInput()

    # -- objets concernés

    def objects(self):
        """Objets transformables : la sélection, si aucun n'est verrouillé, masqué, ignoré ni hors du groupe ouvert."""
        canvas = self.canvas
        if canvas.draw_tool or canvas.nodes.active:
            return []
        items = canvas.selected_items_vector()
        objects = [item.obj for item in items]
        if not objects or any(item.inactive or item.locked for item in items):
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
        for key in SCALE_HANDLES + [ROTATE, PIVOT]:
            if key == ROTATE:
                handle = QGraphicsEllipseItem(-half - 1, -half - 1, HANDLE_PX + 2, HANDLE_PX + 2)
            elif key == PIVOT:
                handle = QGraphicsEllipseItem(-half + 1, -half + 1, HANDLE_PX - 2, HANDLE_PX - 2)
                QGraphicsLineItem(-half - 2, 0, half + 2, 0, handle).setPen(solid)
                QGraphicsLineItem(0, -half - 2, 0, half + 2, handle).setPen(solid)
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
        points[PIVOT] = canvas.mm_to_scene(*self.anchor(bounds))
        return points

    def anchor(self, bounds):
        """Point d'ancrage (mm) : celui placé à la main, sinon le centre du cadre `bounds`."""
        if self.pivot is not None:
            return self.pivot
        x, y, width, height = bounds
        return x + width / 2, y + height / 2

    def sync(self):
        """Cadre et poignées replacés sur la sélection (ou retirés). À appeler quand la sélection ou les objets
        changent, et quand le zoom change (écart de la poignée de rotation)."""
        if self.drag is not None:
            return
        objects = self.objects()
        chosen = tuple(id(obj) for obj in objects)
        if chosen != self._chosen:
            self._chosen, self.pivot = chosen, None       # nouvelle sélection : ancrage au centre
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
        frame = self.canvas.mapFromScene(self.frame.rect()).boundingRect() if self.frame is not None else None
        small = frame is None or min(frame.width(), frame.height()) < PIVOT_MIN_FRAME_PX
        for key, handle in self.handles.items():
            if key == PIVOT and small:
                continue                                  # petit objet : un clic au centre le déplace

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
        bounds = group_transform.group_bounds(objects)
        start = canvas.scene_to_mm(canvas.mapToScene(event.position().toPoint()))
        if key == PIVOT:
            self.drag = {"key": PIVOT, "objects": objects, "bounds": bounds}
            event.accept()
            return True
        canvas.push_undo_snapshot()
        cx, cy = self.anchor(bounds)
        skew = key in SCALE_HANDLES and 0 in key and modifiers.ctrl(event)
        mode = ROTATE if key == ROTATE else "skew" if skew else "scale"
        self.drag = {"key": key, "mode": mode, "objects": objects, "bounds": bounds, "center": (cx, cy),
                     "start_angle": math.degrees(math.atan2(start[1] - cy, start[0] - cx)),
                     "applied": 0.0 if mode == ROTATE else (1.0, 1.0, None), "changed": False,
                     "cursor": start, "scene_pos": canvas.mapToScene(event.position().toPoint()),
                     "shift": False, "alt": False, "skew": None}
        ix, iy = key if key in SCALE_HANDLES else (0, 0)
        self.fields.reset(["angle"] if mode != "scale" else
                          ["width", "height"] if ix and iy else ["width"] if ix else ["height"])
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
        if drag["key"] == PIVOT:
            self.pivot = cursor
            self._place(drag["bounds"])
            event.accept()
            return True
        drag.update(cursor=cursor, scene_pos=scene_pos, shift=modifiers.shift(event), alt=modifiers.alt(event))
        self._apply()
        event.accept()
        return True

    def _apply(self):
        """Objets transformés d'après le curseur du geste, ou les valeurs tapées."""
        canvas, drag = self.canvas, self.drag
        objects, cursor, bounds = drag["objects"], drag["cursor"], drag["bounds"]
        if drag["mode"] == ROTATE:
            cx, cy = drag["center"]
            angle = math.degrees(math.atan2(cursor[1] - cy, cursor[0] - cx)) - drag["start_angle"]
            angle = (angle + 180.0) % 360.0 - 180.0
            if drag["shift"]:
                angle = round(angle / 15.0) * 15.0
            angle, = self.fields.values([angle])
            group_transform.rotate_group(objects, angle - drag["applied"], drag["center"])
            drag["applied"] = angle
            text = self.fields.display([angle])
        elif drag["mode"] == "skew":
            sx, sy, fixed = skew_angles(drag["key"], bounds, cursor)
            horizontal = drag["key"][0] == 0
            angle, = self.fields.values([sx if horizontal else sy])
            drag["skew"] = ((angle, 0.0) if horizontal else (0.0, angle), fixed)
            preview = QPainterPath()
            for obj in group_transform.skewed_objects(objects, *drag["skew"][0], fixed):
                if obj is not None:
                    preview.addPath(obj.world_path())
            canvas.show_overlay(preview)
            text = self.fields.display([angle])
        else:
            fx, fy, fixed = scale_factors(drag["key"], bounds, cursor, proportional=drag["shift"],
                                          from_center=drag["alt"], anchor=drag["center"])
            typed = self.fields.values([bounds[2] * fx, bounds[3] * fy] if len(self.fields.names) == 2 else
                                       [bounds[2] * fx] if drag["key"][0] else [bounds[3] * fy])
            if self.fields.typed():
                if len(typed) == 2:
                    fx, fy = typed[0] / max(bounds[2], 1e-9), typed[1] / max(bounds[3], 1e-9)
                    if drag["shift"] or self.fields.value(1) is None:
                        fy = fx                           # largeur seule tapée sur un coin : proportions gardées
                elif drag["key"][0]:
                    fx = typed[0] / max(bounds[2], 1e-9)
                else:
                    fy = typed[0] / max(bounds[3], 1e-9)
                fx, fy = max(fx, MIN_SIZE_MM / max(bounds[2], 1e-9)), max(fy, MIN_SIZE_MM / max(bounds[3], 1e-9))
            old_fx, old_fy, old_fixed = drag["applied"]
            if old_fixed is not None and old_fixed != fixed:
                # Alt enfoncé ou relâché pendant le geste : on revient à la taille de départ, puis on applique.
                group_transform.scale_group(objects, 1.0 / old_fx, 1.0 / old_fy, old_fixed)
                old_fx, old_fy = 1.0, 1.0
            group_transform.scale_group(objects, fx / old_fx, fy / old_fy, fixed)
            drag["applied"] = (fx, fy, fixed)
            width, height = bounds[2] * fx, bounds[3] * fy
            text = self.fields.display([width, height] if len(self.fields.names) == 2 else
                                       [width] if drag["key"][0] else [height])
        drag["changed"] = True
        for obj in objects:
            item = canvas.item_for(obj)
            if item is not None:
                item.refresh()
        self._place(group_transform.group_bounds(objects))
        self.label.show(drag["scene_pos"], text)

    def key(self, event):
        """Pendant un geste : chiffres, unités, Tab et Retour arrière vont aux valeurs tapées, Entrée termine.
        True si la touche est traitée."""
        if self.drag is None or self.drag["key"] == PIVOT:
            return False
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.finish()
            return True
        if event.key() == Qt.Key.Key_Backspace:
            self.fields.backspace()
        elif event.key() == Qt.Key.Key_Tab:
            self.fields.tab()
        elif not (event.text() and self.fields.type(event.text())):
            return False
        self._apply()
        return True

    def release(self, event):
        """Fin du geste : une étape d'annulation s'il a changé quelque chose. True si l'événement est traité."""
        if self.drag is None or event.button() != Qt.MouseButton.LeftButton:
            return False
        self.finish()
        event.accept()
        return True

    def finish(self):
        drag, self.drag = self.drag, None
        self.label.hide()
        canvas = self.canvas
        if drag["key"] == PIVOT:
            return
        if drag["mode"] == "skew":
            canvas.show_overlay(None)
            if drag["skew"] is not None and any(drag["skew"][0]):
                skewed = [obj for obj in group_transform.skewed_objects(drag["objects"], *drag["skew"][0],
                                                                         drag["skew"][1]) if obj is not None]
                canvas.document.replace(drag["objects"], skewed)
                canvas.select_objects(skewed)
            else:
                canvas.document.drop_last_snapshot()
        elif drag["changed"]:
            canvas.document.notify_changed(drag["objects"])
            for obj in drag["objects"]:
                canvas.object_moved.emit(obj)               # panneau des propriétés à jour
            canvas.objects_moved.emit(drag["objects"])
        else:
            canvas.document.drop_last_snapshot()
        self.sync()

    def cancel(self):
        """Échap pendant un geste : les objets reprennent leur place de départ."""
        if self.drag is None:
            return False
        drag, self.drag = self.drag, None
        self.label.hide()
        if drag["key"] == PIVOT:
            return True
        if drag["mode"] == "skew":
            self.canvas.show_overlay(None)
            self.canvas.document.drop_last_snapshot()        # rien n'a encore changé : seul l'aperçu bougeait
        elif drag["changed"]:
            self.canvas.document.undo()
        else:
            self.canvas.document.drop_last_snapshot()
        self.sync()
        return True
