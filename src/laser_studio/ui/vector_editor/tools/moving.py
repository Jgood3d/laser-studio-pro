"""Moving the view and the objects: panning with the middle button or with Space held, grouped move of the selection
with the mouse (Shift or Ctrl + click adds or removes an object; Shift: along one axis; Alt: leaves a copy; Ctrl:
without the grid), fitted on the magnetic grid if it is active.
"""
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
    """`canvas`: VectorCanvasView (grid: canvas.snap_enabled, canvas.snap_step_mm)."""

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
        """Start panning with the middle button; True if the event is handled.

        Args:
            event: Qt mouse event.

        Returns:
            True if the event is handled.
        """
        if event.button() != Qt.MouseButton.MiddleButton:
            return False
        self.pan_last_pos = event.position().toPoint()
        self.canvas.setCursor(Qt.CursorShape.ClosedHandCursor)
        event.accept()
        return True

    def space_pan(self, held):
        """Space held: the view follows the mouse, without button and without dropping the gesture in progress.

        Args:
            held: True while Space is held.
        """
        self.space_held = held
        self.pan_last_pos = None
        if held:
            self.canvas.setCursor(Qt.CursorShape.OpenHandCursor)
        else:
            self.canvas.setCursor(Qt.CursorShape.CrossCursor if self.canvas.draw_tool else Qt.CursorShape.ArrowCursor)

    def move_pan(self, event):
        """Pan the view; True if the event is handled.

        Args:
            event: Qt mouse event.

        Returns:
            True if the event is handled.
        """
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
        """End the panning of the middle button; True if the event is handled.

        Args:
            event: Qt mouse event.

        Returns:
            True if the event is handled.
        """
        if event.button() != Qt.MouseButton.MiddleButton:
            return False
        self.pan_last_pos = None
        self.canvas.setCursor(Qt.CursorShape.CrossCursor if self.canvas.draw_tool else Qt.CursorShape.ArrowCursor)
        event.accept()
        return True

    # -- déplacement de la sélection

    def press_select(self, event):
        """Left click without tool: selection of the clicked object and start of the grouped move. Return True if
        the event is handled (otherwise: Qt rubber band). Shift or Ctrl + click adds the object to the selection;
        on an already chosen object, it is removed on release, if it was not moved (Shift + drag then moves the
        whole selection along one axis).

        Args:
            event: Qt mouse event.

        Returns:
            True if the event is handled, False to let Qt draw a rubber band.
        """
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
        """Grouped move of the selected objects, from their starting place: Shift along one axis, Alt leaves a copy
        at the starting place, Ctrl without the magnetic grid. Return True if the event is handled.

        Args:
            event: Qt mouse event.

        Returns:
            True if the event is handled.
        """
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
        """Alignment lines: the moved selection is fitted on the edges and centres of the other objects (not with
        Ctrl, nor if "Alignment" is unticked in the snapping menu). Return the fitted move.

        Args:
            dx_mm: move along X in mm.
            dy_mm: move along Y in mm.
            event: Qt mouse event, for the keys held.

        Returns:
            The fitted move (dx, dy) in mm.
        """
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
        """Alt + drag: a copy of each object stays at its starting place, the chosen objects move (same undo step as
        the move).
        """
        self.duplicated = True
        for item in self.drag_items:
            copy = clone_object(item.obj, offset_mm=0.0)
            copy.x_mm, copy.y_mm = self.drag_start[item]
            self.canvas.document.add(copy)

    def _keep_drawings(self, keep):
        """Images of heavy drawings kept during the drag: those moved, and those they fly over."""
        if keep and self.cache_limit is None:
            self.cache_limit = QPixmapCache.cacheLimit()
            QPixmapCache.setCacheLimit(max(DRAG_CACHE_KB, self.cache_limit))
        for item in self.canvas.items.all():
            item.keep_drawing(keep)
        if not keep and self.cache_limit is not None:
            QPixmapCache.setCacheLimit(self.cache_limit)
            self.cache_limit = None

    def release_drag(self, event):
        """End of the move: each moved object is announced (canvas.object_moved). A Shift/Ctrl + click without move
        on an already chosen object removes it from the selection.

        Args:
            event: Qt mouse event.

        Returns:
            True if the event is handled.
        """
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
