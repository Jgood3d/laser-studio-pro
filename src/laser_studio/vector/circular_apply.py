"""Circular array, drawing objects side (the pure logic is in vector/circular_array.py).

    copies = circular_copies(objects, count=8, radius_mm=25.0)      # 7 copies, the original stays in place

The copies are not added to the document: the caller adds them (one undo step).
"""
from PyQt6.QtGui import QTransform

from laser_studio.models.vector_objects import RasterObject, ShapeObject, SvgPathObject, TextObject
from laser_studio.vector import circular_array as ca
from laser_studio.vector.path_ops import world_path_to_svg_object
from laser_studio.vector.serial_apply import clone_object, object_bounds
from laser_studio.vector.serial_duplicate import union_bounds


def _has_own_transform(obj):
    """True if the position and angle of the object are enough to move it (x_mm, y_mm, rotation_deg): a shape, a
    path, an image, a straight text. A group, or a text whose points are given in the coordinates of the drawing
    (text along a path), is converted into a path at each copy.

    Args:
        obj: drawing object.

    Returns:
        True if it can be moved and rotated as it is.
    """
    if isinstance(obj, TextObject):
        return not getattr(obj, "follow_points", None)
    return isinstance(obj, (ShapeObject, SvgPathObject, RasterObject))


def _baked_copy(obj, center, angle_deg, rotate_copy, own_center):
    """Copy of `obj` converted into a path, rotated around `center` (or only moved)."""
    transform = QTransform()
    if rotate_copy:
        transform.translate(center[0], center[1])
        transform.rotate(angle_deg)
        transform.translate(-center[0], -center[1])
    else:
        target = ca.rotate_about(own_center, center, angle_deg)
        transform.translate(target[0] - own_center[0], target[1] - own_center[1])
    return world_path_to_svg_object(transform.map(obj.world_path()), obj.layer_id, source_tag="path")


def circular_copies(objects, count, radius_mm=0.0, sweep_deg=ca.FULL_TURN, rotate_copies=True):
    """The copies of `objects` (list of drawing objects) laid on a circle: `count` items in all, the original
    included; the centre of the circle is `radius_mm` below the centre of the selection (see
    vector/circular_array.py). `rotate_copies`: each copy rotates with the circle. Return the new objects, item
    after item; empty if the selection has no path.

    Args:
        objects: drawing objects.
        count: items in all, original included.
        radius_mm: distance from the selection centre to the circle centre.
        sweep_deg: arc covered, in degrees.
        rotate_copies: rotate each copy with the circle.

    Returns:
        The new objects.
    """
    bounds = union_bounds([object_bounds(obj) for obj in objects])
    if bounds is None:
        return []
    center = ca.array_center(bounds, radius_mm)
    copies = []
    for angle in ca.copy_angles(count, sweep_deg):
        for obj in objects:
            own_bounds = object_bounds(obj)
            if own_bounds is None:
                continue
            own_center = ((own_bounds[0] + own_bounds[2]) / 2.0, (own_bounds[1] + own_bounds[3]) / 2.0)
            if _has_own_transform(obj):
                copy = clone_object(obj)
                copy.x_mm, copy.y_mm = ca.moved_anchor((obj.x_mm, obj.y_mm), own_center, center, angle, rotate_copies)
                if rotate_copies:
                    copy.rotation_deg = (obj.rotation_deg + angle) % 360.0
            else:
                copy = _baked_copy(obj, center, angle, rotate_copies, own_center)
            if copy is not None:
                copies.append(copy)
    return copies
