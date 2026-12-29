"""Actions of the object list of the vector editor (ObjectsPanel): move up or down, rename, hide with an eye, lock
with a padlock, ignore, delete, including an object inside a group. Each one is an undo step. The tree of groups
is walked by vector/object_tree.py.

    object_list = ObjectListActions(editor)        # editor.object_list
    panel.visibility_requested.connect(object_list.set_visible)
"""
from laser_studio.vector import object_tree


class ObjectListActions:
    """`editor`: VectorEditorController (document, canvas, layers, properties_changed signal)."""

    def __init__(self, editor):
        self.editor = editor

    def move(self, entries, step):
        """Move objects up (`step` > 0) or down: [(group or None, object)]. An object at the top level of the stack
        changes place in the document; an object of a group, in its group (the order matters for a difference).
        Return True if something moved (otherwise, no undo step).

        Args:
            entries: pairs (group or None, object).
            step: positive to move up, negative to move down.

        Returns:
            True if something moved.
        """
        editor, document = self.editor, self.editor.document
        top = [obj for parent, obj in entries if parent is None]
        inside = [(parent, obj) for parent, obj in entries if parent is not None]
        editor.canvas.push_undo_snapshot()
        before = list(document.objects)
        changed = bool(top) and document.move(top, step) and editor.keeps_order(before)
        tops = []
        # From the highest to the lowest when moving up (and the reverse), so that no object blocks its neighbor.
        for parent, obj in sorted(inside, key=lambda entry: entry[0].children.index(entry[1]), reverse=step > 0):
            if parent.move_child(obj, step):
                changed = True
                container = object_tree.refresh_ancestors(document.objects, obj)
                if container not in tops:
                    tops.append(container)
        if tops:
            document.notify_changed(tops)
            editor.properties_changed.emit(tops[0])
        if not changed:
            document.drop_last_snapshot()
        return changed

    def rename(self, obj, name):
        """Name given in the list (empty: default name).

        Args:
            obj: object to rename.
            name: new name, empty for the default one.
        """
        name = name.strip()
        if name == (getattr(obj, "name", "") or ""):
            return
        with self.editor.changing([obj], show=False):
            obj.name = name

    def set_visible(self, obj, visible):
        """Eye: hide the object from display (it is still engraved), at the top of the stack or in a group (the
        group is drawn again without it).

        Args:
            obj: object concerned.
            visible: False to hide it.
        """
        if obj.is_hidden() == (not visible):
            return
        editor = self.editor
        editor.canvas.push_undo_snapshot()
        obj.hidden = not visible
        editor.document.notify_changed([object_tree.refresh_ancestors(editor.document.objects, obj)])

    def toggle_locked(self, obj):
        """Padlock: lock the object (neither clicked nor transformed on the canvas) or unlock it.

        Args:
            obj: object concerned.
        """
        self.set_locked_objects([obj], not obj.is_locked())

    def set_locked_objects(self, objects, locked):
        """Lock or unlock `objects` (one undo step); a locked object leaves the canvas selection, so as to have no
        transform frame any more.

        Args:
            objects: objects concerned.
            locked: True to lock them.
        """
        objects = [obj for obj in objects if obj.is_locked() != locked]
        if not objects:
            return
        editor = self.editor
        editor.canvas.push_undo_snapshot()
        for obj in objects:
            obj.locked = locked
        editor.document.notify_changed([object_tree.refresh_ancestors(editor.document.objects, obj)
                                        for obj in objects])

    def toggle_ignored(self, obj):
        """Laser head: put the object on the "Ignored" layer (neither shown, engraved nor cut) remembering its
        layer, or give it back. A group ignores or gives back all its objects; the groups containing the object
        are recomputed.

        Args:
            obj: object concerned.
        """
        editor = self.editor
        editor.canvas.push_undo_snapshot()
        fallback = editor.layers.layers[0].id if editor.layers.layers else None
        obj.set_ignored(not obj.is_ignored(), fallback)
        editor.document.notify_changed([object_tree.refresh_ancestors(editor.document.objects, obj)])

    def delete(self, group, obj):
        """Trash: delete `obj` from the drawing (`group` None), or remove it from its group (an emptied group
        disappears in turn).

        Args:
            group: group of the object, or None.
            obj: object to delete.
        """
        self._delete([(group, obj)])

    def delete_rows(self, entries):
        """Delete key in the list: [(group or None, object)], like the trash of each row, in one undo step. An
        object whose group is chosen too goes with it. Nothing is chosen afterwards: a second press does not take
        the group away.

        Args:
            entries: pairs (group or None, object).
        """
        chosen, objects = {id(obj) for _group, obj in entries}, self.editor.document.objects
        self._delete([(group, obj) for group, obj in entries
                      if not any(id(level) in chosen for level in object_tree.ancestors(objects, obj))])
        self.editor.canvas.select_objects([])

    def _delete(self, entries):
        editor, document = self.editor, self.editor.document
        editor.canvas.push_undo_snapshot()
        changed = []
        for group, obj in entries:
            top, removed = (None, obj) if group is None else object_tree.remove_from_group(document.objects, obj)
            if removed is not None:
                document.remove(removed)
            elif top not in changed:
                changed.append(top)
        changed = [top for top in changed if any(obj is top for obj in document.objects)]    # emptied afterwards
        document.notify_changed(changed)
        editor.properties_changed.emit(changed[0] if changed else None)
        editor.canvas.nodes.exit()              # after: leaving closes the group of the edited object
