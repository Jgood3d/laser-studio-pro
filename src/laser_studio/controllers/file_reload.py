""""Recharger le dernier fichier" (reload the last file): what was imported from a file, and how its new version takes
the place of the old one on the canvas, with the moves, rotations, sizes and layers chosen since.

    trace = ImportTrace(path, raw_positions, objects)       # right after the import
    old = trace.present(document.objects)                   # its objects still on the canvas
    trace = trace.carry_over(old, new_objects)              # new version, set like the old one; its own trace

Nothing is saved in the project: after a restart, the file is imported again like an added file.
"""
from PyQt6.QtCore import QPointF

from laser_studio.models.vector_objects import GroupObject
from laser_studio.vector.group_transform import scale_group

# Settings of an object that the user gives on the canvas and that no file contains.
KEPT_FLAGS = ("hidden", "locked", "construction")


def _leaves(obj):
    """Objects of a group, subgroups included, or the object itself."""
    if not isinstance(obj, GroupObject):
        return [obj]
    return [leaf for child in obj.children for leaf in _leaves(child)]


def _layers(obj):
    return [leaf.layer_id for leaf in _leaves(obj)]


def _local_size(obj):
    box = obj.local_path().boundingRect()
    return box.width(), box.height()


def _ratio(now, before):
    return now / before if before > 1e-6 and now > 1e-6 else 1.0


class _Imported:
    """An object as the import laid it: place, size and layers, compared later with what it has become."""

    def __init__(self, obj, raw):
        self.id = obj.id
        self.shift = obj.x_mm - raw[0], obj.y_mm - raw[1]       # from the coordinates of the file to the bed
        self.transform = obj.world_transform()
        self.rotation = obj.rotation_deg
        self.size = _local_size(obj)
        self.layers = _layers(obj)


class ImportTrace:
    """Objects imported from `path`.

    Args:
        path: imported file.
        raw: (x, y) of each object as read in the file, before its placement on the bed.
        objects: the objects, laid on the canvas.
        file_origin: point of the file the raw coordinates start from (DXF: corner of the drawing).
        mm_per_px: original scale of an image, None for a drawing.
        box: part of the image kept at import (blank margins removed), or None.
    """

    def __init__(self, path, raw, objects, file_origin=(0.0, 0.0), mm_per_px=None, box=None):
        self.path = path
        self.imported = [_Imported(obj, xy) for obj, xy in zip(objects, raw)]
        self.file_origin = file_origin
        self.mm_per_px = mm_per_px
        self.box = box

    def present(self, objects):
        """The imported objects still in `objects`, in the order of the import.

        Args:
            objects: objects of the canvas.

        Returns:
            The list of objects, empty if none is left.
        """
        by_id = {obj.id: obj for obj in objects}
        return [by_id[one.id] for one in self.imported if one.id in by_id]

    def carry_over(self, old_objects, new_objects, file_origin=(0.0, 0.0)):
        """Give `new_objects`, just read in the file, the place, rotation, mirrors, size and layers of the old ones.
        Same number of objects: each takes those of its predecessor; otherwise all follow the first one left.

        Args:
            old_objects: result of `present`, not empty.
            new_objects: objects of the new version, modified in place.
            file_origin: same as at the import, for the new version.

        Returns:
            The `ImportTrace` of the new version, for the next reload.
        """
        known = {one.id: one for one in self.imported}
        paired = len(old_objects) == len(new_objects) == len(self.imported)
        moved = file_origin[0] - self.file_origin[0], file_origin[1] - self.file_origin[1]
        common = self._common_layer(old_objects, known)
        raw = [(new.x_mm, new.y_mm) for new in new_objects]
        predecessors = [old_objects[i] if paired else old_objects[0] for i in range(len(new_objects))]
        for new, old in zip(new_objects, predecessors):         # first where the import would have laid them
            new.x_mm += known[old.id].shift[0] + moved[0]
            new.y_mm += known[old.id].shift[1] + moved[1]
        trace = ImportTrace(self.path, raw, new_objects, file_origin)
        for new, old in zip(new_objects, predecessors):
            before = known[old.id]
            self._place(new, old, before)
            if paired:
                self._take_layers(new, old, before)
                for flag in KEPT_FLAGS:
                    if hasattr(old, flag):
                        setattr(new, flag, getattr(old, flag))
            elif common is not None:
                new.set_layer(common)
        return trace

    @staticmethod
    def _place(new, old, before):
        inverse, _ok = before.transform.inverted()
        local = inverse.map(QPointF(new.x_mm, new.y_mm))
        width, height = _local_size(old)
        fx, fy = _ratio(width, before.size[0]), _ratio(height, before.size[1])
        place = old.world_transform().map(QPointF(local.x() * fx, local.y() * fy))
        new.rotation_deg = (new.rotation_deg - before.rotation + old.rotation_deg) % 360.0
        new.mirror_h, new.mirror_v = old.mirror_h, old.mirror_v
        new.x_mm, new.y_mm = place.x(), place.y()
        if abs(fx - 1.0) > 1e-6 or abs(fy - 1.0) > 1e-6:
            scale_group([new], fx, fy, (new.x_mm, new.y_mm))

    @staticmethod
    def _take_layers(new, old, before):
        """Layers changed since the import: taken again. Otherwise those of the file, which may have changed."""
        layers = _layers(old)
        if layers == before.layers:
            return
        leaves = _leaves(new)
        if len(set(layers)) == 1:
            new.set_layer(layers[0])
        elif len(leaves) == len(layers):
            for leaf, layer_id in zip(leaves, layers):
                leaf.set_layer(layer_id)
            if isinstance(new, GroupObject):
                new.child_ignored_changed()

    @staticmethod
    def _common_layer(old_objects, known):
        """Layer on which the user has put everything since the import, or None."""
        layers = {layer_id for obj in old_objects for layer_id in _layers(obj)}
        changed = any(_layers(obj) != known[obj.id].layers for obj in old_objects)
        return layers.pop() if changed and len(layers) == 1 else None
