"""Déplacement de la vue et des objets : panoramique au bouton du milieu ou avec Espace maintenu, déplacement
groupé de la sélection à la souris (Maj ou Ctrl + clic ajoute ou retire un objet ; Maj : sur un axe ; Alt : laisse
une copie ; Ctrl : sans la grille), calé sur la grille magnétique si elle est active."""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmapCache

from laser_studio.models.vector_document import clone_object
from laser_studio.ui.vector_editor.item import VectorGraphicsItem
from laser_studio.ui.vector_editor.tools import modifiers
from laser_studio.vector import group_transform, snap_targets

# Place pour les images des dessins lourds pendant un glisser (Ko) : les 10 Mo de Qt ne suffisent pas à une fenêtre
# en plein écran sur un écran à forte densité.
DRAG_CACHE_KB = 128 * 1024


class MoveTool:
    """`canvas` : VectorCanvasView (grille : canvas.snap_enabled, canvas.snap_step_mm)."""

    def __init__(self, canvas):
        self.canvas = canvas
        self.pan_last_pos = None
        self.space_held = False
        self.drag_items = []
        self.drag_last_scene_pos = None
        self.drag_anchor_item = None
        self.drag_origin = None
        self.drag_start = {}            # {élément : (x_mm, y_mm) au début du glisser}
        self.pending_toggle = None      # Maj/Ctrl + clic sur un objet choisi : retiré si pas déplacé
        self.alt_current = False        # Alt + clic : l'objet choisi sous le pointeur avant le clic (None : aucun)
        self.duplicated = False
        self.moved = False
        self.cache_limit = None         # limite de QPixmapCache avant le glisser, à rendre ensuite
        self.start_box = None           # encombrement (mm) de la sélection au début du glisser
        self.other_boxes = []           # ceux des autres objets : lignes d'alignement

    # -- panoramique (bouton du milieu)

    def press_pan(self, event):
        if event.button() != Qt.MouseButton.MiddleButton:
            return False
        self.pan_last_pos = event.position().toPoint()
        self.canvas.setCursor(Qt.CursorShape.ClosedHandCursor)
        event.accept()
        return True

    def space_pan(self, held):
        """Espace maintenu : la vue suit la souris, sans bouton et sans lâcher le geste en cours."""
        self.space_held = held
        self.pan_last_pos = None
        if held:
            self.canvas.setCursor(Qt.CursorShape.OpenHandCursor)
        else:
            self.canvas.setCursor(Qt.CursorShape.CrossCursor if self.canvas.draw_tool else Qt.CursorShape.ArrowCursor)

    def move_pan(self, event):
        if self.space_held:
            if self.pan_last_pos is None:
                self.pan_last_pos = event.position().toPoint()
        elif self.pan_last_pos is None or not event.buttons() & Qt.MouseButton.MiddleButton:
            return False
        canvas = self.canvas
        new_pos = event.position().toPoint()
        delta = new_pos - self.pan_last_pos
        self.pan_last_pos = new_pos
        canvas.horizontalScrollBar().setValue(canvas.horizontalScrollBar().value() - delta.x())
        canvas.verticalScrollBar().setValue(canvas.verticalScrollBar().value() - delta.y())
        event.accept()
        return True

    def release_pan(self, event):
        if event.button() != Qt.MouseButton.MiddleButton:
            return False
        self.pan_last_pos = None
        self.canvas.setCursor(Qt.CursorShape.CrossCursor if self.canvas.draw_tool else Qt.CursorShape.ArrowCursor)
        event.accept()
        return True

    # -- déplacement de la sélection

    def press_select(self, event):
        """Clic gauche sans outil : sélection de l'objet cliqué et début du déplacement groupé. Renvoie
        True si l'événement est traité (sinon : cadre de sélection de Qt). Maj ou Ctrl + clic ajoute l'objet à la
        sélection ; sur un objet déjà choisi, il est retiré au relâchement, s'il n'a pas été déplacé (Maj + glisser
        déplace alors toute la sélection sur un axe)."""
        canvas = self.canvas
        item_at = canvas.object_at(event.position().toPoint())
        if item_at is None:
            item_at = canvas.object_enclosing(event.position().toPoint())   # saisi par l'intérieur de son contour
        if not isinstance(item_at, VectorGraphicsItem):
            return False
        self.pending_toggle = None
        # Alt + clic sans déplacement : l'objet du dessous de celui choisi avant le clic (release_drag).
        self.alt_current = canvas.selecting.current_below(event.position().toPoint()) \
            if modifiers.alt(event) else False
        if modifiers.shift(event) or modifiers.ctrl(event):
            if item_at.isSelected():
                self.pending_toggle = item_at
            else:
                item_at.setSelected(True)
        elif not item_at.isSelected():
            canvas.scene_obj.clearSelection()
            item_at.setSelected(True)

        selected = canvas.selected_items_vector()
        if not selected:
            return False
        canvas.push_undo_snapshot()
        self.drag_items = selected
        self.drag_anchor_item = item_at
        self.drag_last_scene_pos = canvas.mapToScene(event.position().toPoint())
        self.drag_origin = self.drag_last_scene_pos
        self.drag_start = {item: (item.obj.x_mm, item.obj.y_mm) for item in selected}
        self.start_box = group_transform.group_bounds([item.obj for item in selected])
        others = [item.obj for item in canvas.items.all() if item not in selected and not item.inactive]
        self.other_boxes = [group_transform.group_bounds([obj]) for obj in others]
        self.duplicated = False
        self.moved = False
        event.accept()
        return True

    def move_drag(self, event):
        """Déplacement groupé des objets sélectionnés, depuis leur place de départ : Maj sur un seul axe, Alt laisse
        une copie à la place de départ, Ctrl sans la grille magnétique. Renvoie True si l'événement est traité."""
        if not (self.drag_items and event.buttons() & Qt.MouseButton.LeftButton
                and self.drag_last_scene_pos is not None):
            return False
        canvas = self.canvas
        current_scene_pos = canvas.mapToScene(event.position().toPoint())
        if current_scene_pos == self.drag_last_scene_pos:
            event.accept()
            return True
        self.drag_last_scene_pos = current_scene_pos
        duplicate = modifiers.alt(event) and not self.duplicated
        if duplicate:
            self._leave_copies()
        if duplicate or not self.moved:
            self._keep_drawings(True)
        self.moved = True
        dx_mm = (current_scene_pos.x() - self.drag_origin.x()) / canvas.px_per_mm
        dy_mm = -(current_scene_pos.y() - self.drag_origin.y()) / canvas.px_per_mm
        if modifiers.shift(event):
            dx_mm, dy_mm = modifiers.along_axis(dx_mm, dy_mm)
        # Accroche à la grille : on ne recale QUE l'objet réellement cliqué (l'ancre) sur le pas de grille, puis
        # le même correctif s'applique au reste de la sélection, pour garder l'agencement relatif.
        step = canvas.snap_step_mm
        anchor = self.drag_anchor_item
        if canvas.snap_enabled and step > 0 and anchor in self.drag_start and not modifiers.ctrl(event):
            ax, ay = self.drag_start[anchor]
            gx, gy = canvas.grid_point(ax + dx_mm, ay + dy_mm)
            dx_mm, dy_mm = gx - ax, gy - ay
            if modifiers.shift(event):
                dx_mm, dy_mm = modifiers.along_axis(dx_mm, dy_mm)
        dx_mm, dy_mm = self._align(dx_mm, dy_mm, event)
        for item in self.drag_items:
            x0, y0 = self.drag_start[item]
            item.obj.x_mm, item.obj.y_mm = x0 + dx_mm, y0 + dy_mm
            item.place()
        event.accept()
        return True

    def _align(self, dx_mm, dy_mm, event):
        """Lignes d'alignement : la sélection déplacée se cale sur les bords et centres des autres objets (pas
        avec Ctrl, ni si « Alignement » est décoché dans l'accroche). Renvoie le déplacement recalé."""
        snap = self.canvas.snap
        if modifiers.ctrl(event) or snap_targets.ALIGN not in snap.kinds or not self.other_boxes:
            snap.hide()
            return dx_mm, dy_mm
        x, y, w, h = self.start_box
        moved = (x + dx_mm, y + dy_mm, w, h)
        ddx, ddy, at_x, at_y = snap_targets.align_box(moved, self.other_boxes, snap.radius_mm())
        if modifiers.shift(event):                      # sur un axe : l'autre reste fixe
            if dy_mm == 0:
                ddy, at_y = 0.0, None
            else:
                ddx, at_x = 0.0, None
        plate_w, plate_h = self.canvas.work_w_mm, self.canvas.work_h_mm
        lines = ([((at_x, 0.0), (at_x, plate_h))] if at_x is not None else []) + \
                ([((0.0, at_y), (plate_w, at_y))] if at_y is not None else [])
        # Espacements égaux, sur l'axe que l'alignement n'a pas recalé.
        placed = (x + dx_mm + ddx, y + dy_mm + ddy, w, h)
        gaps = snap_targets.equal_gap(placed, self.other_boxes, snap.radius_mm())
        if gaps[0] is not None and at_x is None and not (modifiers.shift(event) and dx_mm == 0):
            ddx += gaps[0][0]
            lines += gaps[0][1]
        if gaps[1] is not None and at_y is None and not (modifiers.shift(event) and dy_mm == 0):
            ddy += gaps[1][0]
            lines += gaps[1][1]
        snap.show_lines(lines)
        return dx_mm + ddx, dy_mm + ddy

    def _leave_copies(self):
        """Alt + glisser : une copie de chaque objet reste à sa place de départ, les objets choisis se déplacent
        (même étape d'annulation que le déplacement)."""
        self.duplicated = True
        for item in self.drag_items:
            copy = clone_object(item.obj, offset_mm=0.0)
            copy.x_mm, copy.y_mm = self.drag_start[item]
            self.canvas.document.add(copy)

    def _keep_drawings(self, keep):
        """Images des dessins lourds gardées pendant le glisser : ceux déplacés, et ceux qu'ils survolent."""
        if keep and self.cache_limit is None:
            self.cache_limit = QPixmapCache.cacheLimit()
            QPixmapCache.setCacheLimit(max(DRAG_CACHE_KB, self.cache_limit))
        for item in self.canvas.items.all():
            item.keep_drawing(keep)
        if not keep and self.cache_limit is not None:
            QPixmapCache.setCacheLimit(self.cache_limit)
            self.cache_limit = None

    def release_drag(self, event):
        """Fin du déplacement : chaque objet déplacé est annoncé (canvas.object_moved). Un Maj/Ctrl + clic sans
        déplacement sur un objet déjà choisi le retire de la sélection."""
        if event.button() != Qt.MouseButton.LeftButton or not self.drag_items:
            return False
        moved_items = list(self.drag_items) if self.moved else []
        toggled = self.pending_toggle
        self.drag_items = []
        self.drag_last_scene_pos = None
        self.drag_anchor_item = None
        self.drag_start = {}
        self.pending_toggle = None
        self.other_boxes = []
        self.canvas.snap.hide()
        if self.moved:
            self._keep_drawings(False)
        if toggled is not None and not self.moved:
            toggled.setSelected(False)
        if not self.moved:
            self.canvas.document.drop_last_snapshot()       # un simple clic n'ajoute pas d'étape d'annulation
            if self.alt_current is not False:
                self.canvas.selecting.pick_below(event.position().toPoint(), self.alt_current)
        for item in moved_items:
            self.canvas.object_moved.emit(item.obj)
        event.accept()
        return True
