"""Correspondence between the objects of a VectorDocument and their graphics items in a Qt scene: one item per
object, created, redrawn or removed when the document reports it, stacked in document order (the last object on
top), and the selection expressed in objects. Without view: testable with a plain scene.

    items = DocumentItems(document, scene, make_item=lambda obj: VectorGraphicsItem(obj, layers, canvas))
    document.add(obj)
    items.item_for(obj)          # its VectorGraphicsItem
    items.select([obj])          # exact selection, without signal of the scene
"""
from laser_studio.ui.vector_editor.item import VectorGraphicsItem


class DocumentItems:
    """Graphics items of the objects of `document` in `scene`; `make_item(object)` creates the item of an object (it
    is not in the scene yet).
    """

    def __init__(self, document, scene, make_item):
        self.document = document
        self.scene = scene
        self._make_item = make_item
        self._items = {}                  # id(objet) -> élément : un objet n'est pas forcément hachable
        document.object_added.connect(self._add)
        document.object_removed.connect(self._remove)
        document.objects_leaving.connect(self._deselect)
        document.objects_changed.connect(self.refresh)
        document.objects_reset.connect(self._reset)
        document.order_changed.connect(self._apply_order)
        document.open_groups_changed.connect(self._apply_outside)

    # -- lecture

    def item_for(self, obj):
        """Graphics item of `obj`, or None.

        Args:
            obj: object of the document.

        Returns:
            Its graphics item, or None.
        """
        return self._items.get(id(obj))

    def all(self):
        """Items of all objects, in document order.

        Returns:
            The list of items of all objects, in document order.
        """
        return [self._items[id(obj)] for obj in self.document.objects if id(obj) in self._items]

    def selected(self):
        """Selected items (the backgrounds of the scene do not count).

        Returns:
            The list of selected object items.
        """
        return [item for item in self.scene.selectedItems() if isinstance(item, VectorGraphicsItem)]

    def selected_object(self):
        """(item, object) of the first selected item, or (None, None).

        Returns:
            The pair (item, object) of the first selected item, or (None, None).
        """
        selected = self.selected()
        return (selected[0], selected[0].obj) if selected else (None, None)

    # -- sélection et affichage

    def select(self, objects):
        """Select exactly `objects`, without the scene emitting selectionChanged at each item (the caller notifies
        once). Return the selected objects, in document order.

        Args:
            objects: objects to select, all others are deselected.

        Returns:
            The selected objects, in document order.
        """
        wanted = {id(obj) for obj in objects}
        blocked = self.scene.blockSignals(True)
        try:
            for item in self.selected():
                item.setSelected(False)
            for obj in objects:
                item = self.item_for(obj)
                if item is not None:
                    item.setSelected(True)
        finally:
            self.scene.blockSignals(blocked)
        return [obj for obj in self.document.objects if id(obj) in wanted]

    def select_all_active(self):
        """Ctrl+A: all objects, except hidden or ignored ones (they are selected from the list), and those outside
        the open group. The scene notifies once, not at each object.
        """
        self._set_selected([item for item in self.all() if not (item.inactive or item.outside)], True)

    def _deselect(self, objects):
        """Objects are about to be removed at once: deselected first, in one go; otherwise each removal would
        rebuild the frame, the panel and the list.

        Args:
            objects: objects about to be removed from the document.
        """
        self._set_selected([item for item in map(self.item_for, objects) if item is not None], False)

    def _set_selected(self, items, selected):
        items = [item for item in items if item.isSelected() != selected]
        blocked = self.scene.blockSignals(True)
        try:
            for item in items:
                item.setSelected(selected)
        finally:
            self.scene.blockSignals(blocked)
        if items:
            self.scene.selectionChanged.emit()

    def refresh(self, objects=None):
        """Redraw the items of `objects` (all by default): modified objects, recoloured layer.

        Args:
            objects: objects to redraw, None for all of them.
        """
        for obj in self.document.objects if objects is None else objects:
            item = self.item_for(obj)
            if item is not None:
                item.refresh()

    # -- suivi du document

    def _add(self, obj, reorder=True):
        item = self._make_item(obj)
        self.scene.addItem(item)
        self._items[id(obj)] = item
        item.set_outside(self.document.is_outside(obj))
        if reorder:
            if self.document.objects[-1] is obj:
                item.setZValue(len(self.document.objects) - 1)       # au-dessus : les autres ne bougent pas
            else:
                self._apply_order()

    def _remove(self, obj):
        item = self._items.pop(id(obj), None)
        if item is not None:
            try:
                self.scene.removeItem(item)
            except RuntimeError:                       # déjà détruit avec la scène
                pass

    def _reset(self):
        """The whole document changed (undo, redo, load): new items."""
        for item in list(self._items.values()):
            self.scene.removeItem(item)
        self._items = {}
        for obj in self.document.objects:
            self._add(obj, reorder=False)
        self._apply_order()                            # une fois, pas après chaque objet

    def _apply_outside(self):
        for item in self.all():
            item.set_outside(self.document.is_outside(item.obj))

    def _apply_order(self):
        for index, obj in enumerate(self.document.objects):
            item = self.item_for(obj)
            if item is not None:
                item.setZValue(index)
