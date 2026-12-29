"""Selection and stacking of the vector editor: choose similar objects (same layer, same type, same size), invert
the selection, choose open paths (to check before cutting), go from one object to the next, and change the
stacking order (to the top, to the bottom, by one step).

    selection = SelectionActions(editor)        # editor.selection
    selection.select_similar("layer")
"""
from laser_studio.i18n import tr
from laser_studio.vector import group_transform, path_ops

SIZE_TOLERANCE_MM = 0.1
SIMILAR = ("layer", "kind", "size")


def _kind(obj):
    return obj.kind, getattr(obj, "shape_type", None)


def _size(obj):
    try:
        return group_transform.group_bounds([obj])[2:]           # (width, height)
    except Exception:   # object without computable path
        return None


def similar(obj, models, criterion):
    """True if `obj` resembles one of the `models` according to `criterion` (SIMILAR).

    Args:
        obj: object to test.
        models: chosen objects.
        criterion: "layer", "kind" or anything else for the size.

    Returns:
        True if it resembles one of them.
    """
    if criterion == "layer":
        return obj.layer_id in {model.layer_id for model in models}
    if criterion == "kind":
        return _kind(obj) in {_kind(model) for model in models}
    size = _size(obj)
    return size is not None and any(
        (other := _size(model)) is not None and abs(size[0] - other[0]) <= SIZE_TOLERANCE_MM
        and abs(size[1] - other[1]) <= SIZE_TOLERANCE_MM for model in models)


def is_open(obj):
    """True if the object has at least one open outline (a stroke, a badly closed outline of a DXF).

    Args:
        obj: object of the canvas.

    Returns:
        True if an outline is open.
    """
    try:
        return any(not sub.closed for sub in path_ops.world_subpaths(obj))
    except Exception:   # object without path (image): not a contour
        return False


class SelectionActions:
    """`editor`: VectorEditorController (selection, document, canvas)."""

    def __init__(self, editor):
        self.editor = editor

    def _choosable(self):
        """Objects a click could choose: shown, active, not locked, in document order."""
        return [item.obj for item in self.editor.canvas.items.all() if not item.inactive and not item.locked]

    def _select(self, objects):
        self.editor.canvas.select_objects(objects)
        return objects

    def select_similar(self, criterion):
        """Add to the selection the objects similar to the chosen ones. Return the new selection.

        Args:
            criterion: one of `SIMILAR`.

        Returns:
            The new selection.
        """
        models = self.editor.selected_objects()
        if not models:
            return []
        return self._select([obj for obj in self._choosable() if obj in models or similar(obj, models, criterion)])

    def select_invert(self):
        """Choose the objects which were not (Ctrl+I).

        Returns:
            The new selection.
        """
        chosen = {id(obj) for obj in self.editor.selected_objects()}
        return self._select([obj for obj in self._choosable() if id(obj) not in chosen])

    def select_open(self):
        """Choose the objects with an open outline; say how many there are.

        Returns:
            The objects selected.
        """
        found = self._select([obj for obj in self._choosable() if is_open(obj)])
        self.editor.status.emit(tr("vector.open_paths_found").format(count=len(found)))
        return found

    def cycle(self, step):
        """Tab / Shift+Tab: the next (or previous) object in document order, chosen alone.

        Args:
            step: 1 for the next object, -1 for the previous one.

        Returns:
            The object chosen, or None.
        """
        objects = self._choosable()
        if not objects:
            return None
        selected = self.editor.selected_objects()
        index = objects.index(selected[0]) if selected and selected[0] in objects else (-1 if step > 0 else 0)
        target = objects[(index + step) % len(objects)]
        self._select([target])
        return target

    def restack(self, step, to_end=False):
        """Move the selection up (`step` > 0) or down by one step, or all the way to the top / bottom with `to_end`.
        One undo step, none if nothing moves.

        Args:
            step: positive to move up, negative to move down.
            to_end: True to go all the way.

        Returns:
            True if something moved.
        """
        objects = self.editor.selected_objects()
        document = self.editor.document
        if not objects:
            return False
        self.editor.canvas.push_undo_snapshot()
        before = list(document.objects)
        changed = document.move(objects, step)
        while to_end and changed and document.move(objects, step):
            pass
        changed = changed and self.editor.keeps_order(before)
        if not changed:
            document.drop_last_snapshot()
        return changed
