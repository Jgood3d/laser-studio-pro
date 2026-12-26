"""Objects of the vector editor <-> series duplication logic (vector/serial_duplicate.py): cloning of objects,
bounding rectangles and placement of copies (grid or nesting). Without canvas: the controller
(controllers/layout.py) then adds the copies, in a single undoable action (Ctrl+Z).
"""
import copy
import uuid
from dataclasses import dataclass, field

from laser_studio.vector import nesting as ng
from laser_studio.vector import serial_duplicate as sd
from laser_studio.vector.nesting_apply import apply_result, object_polygons
from laser_studio.models.vector_objects import VectorObject


def nested_bounds(obj, parents):
    """World rectangle of an object stored in the `parents` groups (from the highest to the closest), like
    object_bounds.

    Args:
        obj: drawing object.
        parents: groups containing it, highest first.

    Returns:
        (xmin, ymin, xmax, ymax) in mm, or None.
    """
    if getattr(obj, "is_ignored", lambda: False)():
        return None
    path = obj.world_path()
    for group in reversed(parents):
        path = group.placement().map(path)
    if path.isEmpty():
        return None
    r = path.boundingRect()
    return (r.left(), r.top(), r.right(), r.bottom())


def object_bounds(obj):
    """World bounding rectangle (xmin, ymin, xmax, ymax), Y upwards; None if the object has no path or if it is on
    the "Ignoré" (ignored) layer (neither displayed nor engraved).

    Args:
        obj: drawing object.

    Returns:
        (xmin, ymin, xmax, ymax) in mm, or None.
    """
    if getattr(obj, "is_ignored", lambda: False)():
        return None
    path = obj.world_path()
    if path.isEmpty():
        return None
    r = path.boundingRect()
    return (r.left(), r.top(), r.right(), r.bottom())


def clone_object(obj):
    """Independent copy of an object, with a new identifier.

    Args:
        obj: drawing object.

    Returns:
        The copy.
    """
    clone = VectorObject.from_dict(copy.deepcopy(obj.to_dict()))
    clone.id = uuid.uuid4().hex[:8]
    return clone


@dataclass
class SerialResult:
    """Result of a series duplication: the copies, their footprint and those missing."""
    copies: list = field(default_factory=list)          # exemplaires gardés ; copies[0] = les objets d'origine
    extent: tuple = (0.0, 0.0)                          # emprise (largeur, hauteur) en mm
    unplaced: int = 0                                   # exemplaires abandonnés faute de place (mode imbrication)
    overflow: list = field(default_factory=list)        # indices des exemplaires dont le texte dépasse du motif

    @property
    def n_copies(self):
        """Number of copies, the original included."""
        return len(self.copies)


def plan_serial_duplicate(objects, params, obstacles=None, is_cut=None):
    """Copies of `objects` according to `params` (see SerialDuplicateDialog.params()), placed: the original is copy
    1 (modified in place: text, position). `obstacles`: contours to avoid in nesting. `is_cut(object)`: true for
    a cutting object (its inner contours make voids, see nesting.nest).

    Args:
        objects: drawing objects, the original ones modified in place.
        params: settings of the dialog.
        obstacles: contours to avoid, or None.
        is_cut: function telling if an object is cut, or None.

    Returns:
        A `SerialResult`.
    """
    names = params.get("names") or []
    text_index = params.get("text_index")
    copies = sd.build_copies(objects, params["count"], clone=clone_object, bounds=object_bounds,
                             text_index=text_index, names=names, keep_center=params.get("keep_center", True))
    result = SerialResult()
    if text_index is not None and names:
        result.overflow = sd.overflowing(copies, text_index, object_bounds, nested_bounds)
    dropped = set()
    if params["layout"] == "nest":
        opts = params["nest"]
        shapes = [[(obj, object_polygons(obj)) for obj in c] for c in copies]
        pieces = [[poly for _, polys in c for poly in polys] for c in shapes]
        flags = [[True if is_cut is None else bool(is_cut(obj)) for obj, polys in c for _ in polys] for c in shapes]
        nest_result = ng.nest(pieces, opts["sheet_w"], opts["sheet_h"], spacing=opts["spacing"],
                              margin=opts["margin"], angles=opts["angles"], cell=opts["cell"],
                              origin=opts["origin"], obstacles=obstacles,
                              fill_voids=opts.get("fill_voids", False), cut_flags=flags,
                              min_void=opts.get("min_void", ng.MIN_VOID_MM),
                              touch=opts.get("touch", False), touch_gap=opts.get("touch_gap", 0.0))
        apply_result(copies, nest_result)
        dropped = {i for i in nest_result.unplaced if i > 0}            # l'original reste où il est
        result.extent = nest_result.extent
    else:
        result.extent = sd.layout_grid(copies, object_bounds, params["cols"], params["gap_x"],
                                       params["gap_y"], upward=params.get("upward", True))
    result.copies = [c for i, c in enumerate(copies) if i not in dropped]
    result.unplaced = len(dropped)
    return result
