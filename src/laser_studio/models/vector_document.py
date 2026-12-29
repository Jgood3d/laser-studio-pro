"""Document of the vector editor: the list of objects, the undo history and the clipboard. Without widget: the
canvas (ui/vector_editor/canvas.py) is a view of it, which creates or removes its graphic items when the document
reports it.

    document = VectorDocument()
    document.object_added.connect(view.on_object_added)
    document.push_snapshot()                 # before an undoable change
    document.add(ShapeObject("Rectangle", 30, 20))
    document.undo()

The geometry operations (group, ungroup, explode…) are in vector/path_ops.py: they build the new objects, the
document replaces them (replace).
"""
import uuid

from PyQt6.QtCore import QObject, pyqtSignal

from laser_studio.models.vector_objects import PLACEMENT_FIELDS, GroupObject, VectorObject
from laser_studio.vector import guide_lines
from laser_studio.core.debug_log import get_logger

log = get_logger()

# Number of steps kept for Undo and for Redo.
MAX_UNDO = 30
# What an open group gets back as is when closing (its holding tabs apart: their place is in mm).
_GROUP_FIELDS = ("id", "name", "hidden", "locked", "construction")
# Offset (mm) of a pasted or duplicated copy, to tell it from the original.
PASTE_OFFSET_MM = 5


def clone_object(obj_or_dict, offset_mm=PASTE_OFFSET_MM):
    """Copy of an object (or of a to_dict dictionary), with a new identifier, shifted by `offset_mm` in X and in Y.

    Args:
        obj_or_dict: object or its dictionary.
        offset_mm: shift in mm.

    Returns:
        The copy.
    """
    data = obj_or_dict.to_dict() if isinstance(obj_or_dict, VectorObject) else obj_or_dict
    clone = VectorObject.from_dict(data)
    clone.id = uuid.uuid4().hex[:8]
    clone.x_mm += offset_mm
    clone.y_mm += offset_mm
    return clone


def _regrouped(objects, level):
    """(objects, group): `objects` once the open group `level` is closed again, at the place of the lowest of its
    objects. Fewer than two objects: they stay free, group None.

    Args:
        objects: objects of the document.
        level: description of the open group.

    Returns:
        (objects, group or None).
    """
    members = [obj for obj in objects if obj.id not in level["outside"]]
    if len(members) < 2:
        return list(objects), None
    group = GroupObject(members, operation=level["operation"])
    group.__dict__.update(level["fields"])
    if level["tabs"]:
        group.set_world_tab_points(level["tabs"])
    index = next(i for i, obj in enumerate(objects) if obj is members[0])
    outside = [obj for obj in objects if obj.id in level["outside"]]
    return outside[:index] + [group] + outside[index:], group


class VectorDocument(QObject):
    """Objects of the drawing, in order (the order of the list is the creation order; the layer of the oldest wins
    when grouping).

    Signals, emitted after the change:
    - object_added(obj);
    - object_removed(obj);
    - objects_leaving(list): several objects are about to be removed (emitted before, once);
    - objects_changed(list): these objects changed (position, layer, size…): the views redraw them;
    - objects_reset(): the whole list changed (undo, redo, load);
    - order_changed(): the order changed (raise, lower): from bottom (start of the list) to top;
    - guides_changed(): the guides changed;
    - open_groups_changed(): a group was opened or closed (is_outside changed);
    - plates_changed(): the number of plates or the displayed plate changed.

    `open_groups`: open groups, from the largest to the most nested. Opening a group puts its objects in the
    list; the document keeps the identifiers of the OUTSIDE objects. All the others are therefore part of the
    group, even converted, drawn or pasted meanwhile, or recreated by Undo. An open group is saved and engraved
    closed (closed_objects). `direct`: opened just for editing the nodes of one of its objects.

    `guides`: help lines pulled from the canvas rulers, [("v", x mm) or ("h", y mm)]; saved in the project, never
    engraved, outside undo / redo.

    `plate`, `plate_count`: a drawing larger than the bed is spread over several plates (beds engraved one after the
    other). `objects` are those of plate `plate` (from 0), the only one displayed, engraved and exported; the others
    wait as dictionaries (show_plate). Undo covers all the plates and goes back to the one that changed.

    `objects` is read freely; to modify it, go through add, remove, replace or load, so that the views follow.
    """

    object_added = pyqtSignal(object)
    object_removed = pyqtSignal(object)
    objects_leaving = pyqtSignal(list)
    objects_changed = pyqtSignal(list)
    objects_reset = pyqtSignal()
    order_changed = pyqtSignal()
    guides_changed = pyqtSignal()
    open_groups_changed = pyqtSignal()
    plates_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.objects = []
        self._undo_stack = []
        self._redo_stack = []
        self.max_undo = MAX_UNDO
        # Copied objects (Ctrl+C), as dictionaries: specific to the editor, not the system clipboard.
        self.clipboard = None
        self.guides = []
        self.open_groups = []
        self._before_direct = None        # state before a direct opening, as long as nothing was modified
        self._converted = None            # (object, its path, _before_direct taken for it?): see convert
        # True while nodes open or close without modifying anything: the G-Code stays up to date.
        self.unchanged = False
        # Named parameters of the sketches (vector/sketch.py): {name: expression}, saved with the project.
        # shortcut: outside undo (a changed parameter stays changed), to add to it if asked.
        self.parameters = {}
        # Objects of each plate, as dictionaries; None for the displayed one (its objects are in `objects`).
        self._plates, self.plate = [None], 0

    # -- plates

    @property
    def plate_count(self):
        """Number of plates, at least 1."""
        return len(self._plates)

    def plate_sizes(self):
        """Number of objects on each plate.

        Returns:
            One number per plate.
        """
        return [len(self.objects) if data is None else len(data) for data in self._plates]

    def show_plate(self, index):
        """Display plate `index` in place of the current one, whose open groups are closed. Not an undo step.

        Args:
            index: plate, from 0.
        """
        if index == self.plate or not 0 <= index < len(self._plates):
            return
        self._park()
        self._unpark(index)
        self.objects_reset.emit()
        self.plates_changed.emit()

    def insert_plates(self, plates):
        """Add plates after the displayed one, which stays displayed.

        Args:
            plates: lists of drawing objects, one per plate.
        """
        self._plates[self.plate + 1:self.plate + 1] = [[obj.to_dict() for obj in objects] for objects in plates]
        self.plates_changed.emit()

    def remove_plate(self):
        """Remove the displayed plate with its objects; the previous one is displayed. The only plate stays."""
        if len(self._plates) < 2:
            return
        index = self.plate
        del self._plates[index]
        self._unpark(max(0, index - 1))
        self.objects_reset.emit()
        self.plates_changed.emit()

    def clear_plate(self):
        """Remove all the objects of the displayed plate; the other plates stay."""
        self._set_objects([])
        self.objects_reset.emit()

    def _set_objects(self, objects):
        self.objects, self.open_groups, self._before_direct, self._converted = objects, [], None, None

    def _park(self):
        self._plates[self.plate] = [obj.to_dict() for obj in self.closed_objects()]

    def _unpark(self, index):
        self._set_objects([VectorObject.from_dict(d) for d in self._plates[index] or []])
        self._plates[index], self.plate = None, index

    # -- list

    def add(self, obj):
        """Add `obj` on top and return it.

        Args:
            obj: drawing object.

        Returns:
            `obj`.
        """
        self.objects.append(obj)
        self.object_added.emit(obj)
        return obj

    def remove(self, obj):
        """Remove `obj`. False if it was not in the document.

        Args:
            obj: drawing object.

        Returns:
            False if it was not there.
        """
        try:
            self.objects.remove(obj)
        except ValueError:
            return False
        self.object_removed.emit(obj)
        return True

    def remove_all(self, objects):
        """Remove `objects`, announced all together first (objects_leaving).

        Args:
            objects: drawing objects.
        """
        objects = list(objects)
        if len(objects) > 1:
            self.objects_leaving.emit(objects)
        for obj in objects:
            self.remove(obj)

    def replace(self, old_objects, new_objects):
        """Remove `old_objects` then add `new_objects` (group, explode…). Objects outside the open group remain so.

        Args:
            old_objects: objects to remove.
            new_objects: objects to add.
        """
        for level in self.open_groups:
            if old_objects and all(obj.id in level["outside"] for obj in old_objects):
                level["outside"] |= {obj.id for obj in new_objects}
        self.remove_all(old_objects)
        for obj in new_objects:
            self.add(obj)

    def move(self, objects, step):
        """Raise (`step` > 0, towards the top) or lower `objects` by one notch, keeping their order among
        themselves; an object already at the very top (or bottom) stays where it is. True if the order changed.

        Args:
            objects: drawing objects.
            step: positive to raise, negative to lower.

        Returns:
            True if the order changed.
        """
        moving = {id(o) for o in objects}
        order = list(self.objects)
        indices = range(len(order) - 1, -1, -1) if step > 0 else range(len(order))
        changed = False
        for index in indices:
            target = index + (1 if step > 0 else -1)
            if id(order[index]) not in moving or not 0 <= target < len(order) or id(order[target]) in moving:
                continue
            order[index], order[target] = order[target], order[index]
            changed = True
        if changed:
            self.objects[:] = order
            self.order_changed.emit()
        return changed

    def restore_order(self, order):
        """Put the objects back in an earlier order (a move refused by the user).

        Args:
            order: the same objects, in the order to restore.
        """
        self.objects[:] = order
        self.order_changed.emit()

    # -- open group

    def is_outside(self, obj):
        """True if a group is open and `obj` is not part of it.

        Args:
            obj: drawing object.

        Returns:
            True if outside the open group.
        """
        return bool(self.open_groups) and obj.id in self.open_groups[-1]["outside"]

    def open_group(self, group, direct=False):
        """Replace `group` (of the list) with its objects, at its place, until close_group. Return its objects.

        Args:
            group: group of the document.
            direct: opened just to edit nodes.

        Returns:
            The objects of the group.
        """
        if direct and self._before_direct is None and not self.in_direct_edit():
            self._before_direct = self._state()
        self.unchanged = direct
        index = next(i for i, obj in enumerate(self.objects) if obj is group)
        level = {"operation": group.operation, "direct": direct, "tabs": group.world_tab_points(),
                 "fields": {name: group.__dict__[name] for name in _GROUP_FIELDS if name in group.__dict__},
                 "outside": frozenset(obj.id for obj in self.objects if obj is not group)}
        children = group.released_children()
        for child in children:
            if child.id in level["outside"]:            # copy of a group: its objects have the same identifiers
                child.id = uuid.uuid4().hex[:8]
        order = self.objects[:index] + children + self.objects[index + 1:]
        self.replace([group], children)
        self.open_groups.append(level)
        self._reorder(order)
        self.unchanged = False
        return children

    def close_group(self):
        """Close the most nested open group. Return the group, or None (fewer than two objects left).

        Returns:
            The group, or None.
        """
        level = self.open_groups.pop()
        order, group = _regrouped(self.objects, level)
        if group is not None:
            self.replace(group.children, [group])
        self._reorder(order)
        return group

    def _reorder(self, order):
        self.objects[:] = order
        self.order_changed.emit()
        self.open_groups_changed.emit()

    def in_direct_edit(self):
        """True if the innermost open group was opened just to edit nodes.

        Returns:
            True for a direct opening.
        """
        return bool(self.open_groups) and self.open_groups[-1]["direct"]

    def cancel_direct_edit(self):
        """Direct opening without change: everything returns as before (a shape remains a shape). False if something
        was modified: it is to be closed.

        Returns:
            False if something was modified.
        """
        if self._before_direct is None:
            return False
        self.unchanged = True
        self._restore(self._before_direct)
        self.unchanged = False
        return True

    # -- object turned into a path while its nodes are edited

    @property
    def converted(self):
        """The original object whose nodes are being edited, as long as its path is not modified; otherwise None."""
        if self._converted is None:
            return None
        obj, path, _alone = self._converted
        if not any(current is path for current in self.objects):        # deleted, grouped
            return None
        # Without an undo step, nothing changed. Otherwise it may be another object, or its layer: the path
        # decides.
        return obj if self._before_direct is not None or path.local_path() == obj.local_path() else None

    def _with_original(self):
        """The objects, the one whose nodes are being edited as before the edit if it is not modified."""
        original = self.converted
        if original is None:
            return list(self.objects)
        path = self._converted[1]
        # Its layer, its name… may have changed during editing.
        original.__dict__.update({name: path.__dict__[name] for name in PLACEMENT_FIELDS if name in path.__dict__})
        return [original if obj is path else obj for obj in self.objects]

    def convert(self, obj, path):
        """`obj` gives way to its path `path`, to edit its nodes. The first undo step keeps the original object;
        without change, restore_converted puts it back.

        Args:
            obj: drawing object.
            path: path replacing it.
        """
        alone = self._before_direct is None
        if alone:
            self._before_direct = self._state()
        self._converted = (obj, path, alone)
        self._swap(obj, path)

    def restore_converted(self):
        """Nodes left: the original object takes its place back if nothing was modified. Returns it, or None.

        Returns:
            The original object, or None.
        """
        obj = self.converted
        if obj is not None:
            _obj, path, alone = self._converted
            self._with_original()               # takes back the layer, the name… changed during editing
            self._swap(path, obj)
            if alone:
                self._before_direct = None
        self._converted = None
        return obj

    def replace_in_place(self, old, new):
        """Replace `old` with `new` at its rank in the stack (replace puts it on top): a white object above keeps
        hollowing it, and in an open combined group the bottom object stays at the bottom.

        Args:
            old: drawing object of the document.
            new: object taking its place.
        """
        order = [new if obj is old else obj for obj in self.objects]
        self.replace([old], [new])
        self.objects[:] = order
        self.order_changed.emit()

    def _swap(self, old, new):
        self.unchanged = True
        self.replace_in_place(old, new)
        self.unchanged = False

    def closed_objects(self):
        """The objects as if every open group were closed again: what is saved, engraved and exported.

        Returns:
            The list of objects.
        """
        objects = self._with_original()
        for level in reversed(self.open_groups):
            objects, _group = _regrouped(objects, level)
        return objects

    def set_parameters(self, parameters):
        """Replace the named parameters (opened project); an entry that is not "name: text" is ignored.

        Args:
            parameters: {name: expression}, or None.
        """
        self.parameters = {str(k): str(v) for k, v in dict(parameters or {}).items() if str(k).isidentifier()}

    # -- guides

    def set_guides(self, guides):
        """Replace the guides (opened project); an unreadable entry is ignored (vector/guide_lines.py).

        Args:
            guides: saved guides, or None.
        """
        self.guides = [guide for guide in map(guide_lines.normalized, guides or []) if guide is not None]
        self.guides_changed.emit()

    def add_guide(self, orientation, value_mm):
        """Add a horizontal ("h") or vertical ("v") guide at `value_mm`.

        Args:
            orientation: "h" or "v".
            value_mm: position in mm.
        """
        self.guides.append((orientation, float(value_mm)))
        self.guides_changed.emit()

    def set_guide(self, index, guide):
        """Replace guide `index` (-1: add one) with `guide`, ("h", y), ("v", x) or ("a", x, y, angle).

        Args:
            index: guide to replace, negative to add.
            guide: guide tuple.
        """
        guide = guide_lines.normalized(guide)
        if guide is None:
            return
        if index < 0:
            self.guides.append(guide)
        else:
            self.guides[index] = guide
        self.guides_changed.emit()

    def move_guide(self, index, value_mm):
        """Move a guide parallel to itself: `value_mm` is its new position (x or y), or an (x, y) point.

        Args:
            index: guide index.
            value_mm: new position, or an (x, y) point.
        """
        guide = self.guides[index]
        if isinstance(value_mm, tuple):
            self.guides[index] = guide_lines.moved_to(guide, value_mm)
        else:
            self.guides[index] = (guide[0], float(value_mm))
        self.guides_changed.emit()

    def remove_guide(self, index):
        """Remove guide `index`.

        Args:
            index: guide index.
        """
        del self.guides[index]
        self.guides_changed.emit()

    def notify_changed(self, objects):
        """Report that `objects` were modified (the views redraw them).

        Args:
            objects: modified objects.
        """
        objects = list(objects)
        if objects:
            self.objects_changed.emit(objects)

    def object_by_id(self, obj_id):
        """Object of identifier `obj_id`, or None.

        Args:
            obj_id: object identifier.

        Returns:
            The object, or None.
        """
        for obj in self.objects:
            if obj.id == obj_id:
                return obj
        return None

    # -- saving

    def serialize(self, deferred=False):
        """Objects to save; `deferred`: long computations are left to the writing thread
        (VectorObject.deferred_dict).

        Args:
            deferred: leave long computations to the writing thread.

        Returns:
            One dictionary per object of the first plate (the only one, most often).
        """
        return self._serialized_plates(deferred)[0]

    def serialize_plates(self, deferred=False):
        """Following plates to save, in the format of serialize. Every plate is saved in its place, the displayed one
        included; only which plate is displayed is not: the project opens on the first.

        Args:
            deferred: leave long computations to the writing thread.

        Returns:
            One list of dictionaries per plate after the first, empty for an ordinary drawing.
        """
        return self._serialized_plates(deferred)[1:]

    def _serialized_plates(self, deferred):
        return [[o.deferred_dict() if deferred else o.to_dict() for o in self.closed_objects()] if data is None
                else data for data in self._plates]

    def _state(self):
        """Snapshot for Undo: the objects, the open groups and the plates."""
        return ([o.to_dict() for o in self._with_original()], [dict(level) for level in self.open_groups],
                (list(self._plates), self.plate))

    def _take_state(self):
        """Snapshot to store in the history: during a direct opening, the first step is the state before the
        opening.

        Returns:
            The snapshot.
        """
        state, self._before_direct = self._before_direct or self._state(), None
        return state

    def load(self, data, plates=None):
        """Replace all objects, on every plate (opened project, "Nouveau" (new)). An unreadable object: the error
        propagates, and the current drawing has not changed.

        Args:
            data: object dictionaries of the first plate, or None.
            plates: following plates (serialize_plates), or None.
        """
        objects = [VectorObject.from_dict(d) for d in (data or [])]
        others = [[VectorObject.from_dict(d).to_dict() for d in plate] for plate in (plates or [])]
        self._set_objects(objects)
        self._plates, self.plate = [None, *others], 0
        self.objects_reset.emit()
        self.plates_changed.emit()

    def _restore(self, snapshot):
        """Replace all objects with a snapshot; an unreadable object is ignored."""
        dicts, levels, (plates, plate) = snapshot
        self._plates, self.plate = list(plates), plate
        self.objects, self.open_groups, self._before_direct = [], [dict(level) for level in levels], None
        self._converted = None
        for d in dicts:
            try:
                self.objects.append(VectorObject.from_dict(d))
            except Exception:
                log.warning("Annuler / refaire : objet illisible ignoré : %r", d, exc_info=True)
                continue
        self.objects_reset.emit()
        self.plates_changed.emit()

    # -- undo / redo

    def push_snapshot(self):
        """To call BEFORE any action that modifies the objects (add, delete, move, resize...), to be able to go back
        with Undo. Every new action empties Redo.
        """
        try:
            snapshot = self._take_state()
        except Exception:
            log.exception("Annuler : instantané impossible, étape non mémorisée")
            return
        self._undo_stack.append(snapshot)
        if len(self._undo_stack) > self.max_undo:
            self._undo_stack.pop(0)
        self._redo_stack.clear()

    def drop_last_snapshot(self):
        """Forget the last undo step (abandoned action, e.g. dialog cancelled after a preview)."""
        if self._undo_stack:
            self._undo_stack.pop()

    def clear_history(self):
        """Another project (opened, or "Nouveau" (new)): Undo does not bring back the drawing of the previous one."""
        self._undo_stack.clear()
        self._redo_stack.clear()

    def can_undo(self):
        """True if there is a step to undo.

        Returns:
            True if possible.
        """
        return bool(self._undo_stack)

    def can_redo(self):
        """True if there is a step to redo.

        Returns:
            True if possible.
        """
        return bool(self._redo_stack)

    def undo(self):
        """Go back one step; False if there is none.

        Returns:
            False if there was nothing to undo.
        """
        if not self._undo_stack:
            return False
        current = self._take_state()
        snapshot = self._undo_stack.pop()
        self._redo_stack.append(current)
        if len(self._redo_stack) > self.max_undo:
            self._redo_stack.pop(0)
        self._restore(snapshot)
        return True

    def redo(self):
        """Redo the last undone step; False if there is none.

        Returns:
            False if there was nothing to redo.
        """
        if not self._redo_stack:
            return False
        current = self._take_state()
        snapshot = self._redo_stack.pop()
        self._undo_stack.append(current)
        if len(self._undo_stack) > self.max_undo:
            self._undo_stack.pop(0)
        self._restore(snapshot)
        return True

    # -- copy / paste / duplicate

    def copy(self, objects):
        """Copy the objects to the editor clipboard (nothing if empty).

        Args:
            objects: drawing objects.
        """
        if objects:
            self.clipboard = [o.to_dict() for o in objects]

    def has_clipboard(self):
        """True if something was copied.

        Returns:
            True if the clipboard is filled.
        """
        return bool(self.clipboard)

    def paste(self, offset_mm=PASTE_OFFSET_MM):
        """Add a copy of each copied object, shifted by `offset_mm` (0: in place); returns the added objects (an
        unreadable object is ignored).

        Args:
            offset_mm: shift in mm.

        Returns:
            The added objects.
        """
        pasted = []
        for d in self.clipboard or []:
            try:
                clone = clone_object(d, offset_mm)
            except Exception:
                log.warning("Coller : objet illisible ignoré : %r", d, exc_info=True)
                continue
            pasted.append(self.add(clone))
        return pasted

    def duplicate(self, objects):
        """Add a shifted copy of each object; returns the copies.

        Args:
            objects: drawing objects.

        Returns:
            The copies.
        """
        return [self.add(clone_object(obj)) for obj in objects]
