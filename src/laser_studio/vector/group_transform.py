"""Transformations of a set of objects treated as a group (context menu of the vector editor, transformation frame
of the canvas): bounding box, scaling that keeps relative positions, rotation around a point, mirror, layer. Acts
on the document objects; the canvas then refreshes their items.
"""
import math

from PyQt6.QtGui import QTransform

from laser_studio.models.vector_objects import (GroupObject, RasterObject, ShapeObject, SketchObject, SvgPathObject,
                                                TextObject)
from laser_studio.vector import sketch as sketch_model
from laser_studio.vector.text_on_path import scaled_points


def is_straight_text(obj):
    """Straight text (neither on a circle nor along a path, vertical included): the only one that stretches in
    width.

    Args:
        obj: drawing object.

    Returns:
        True for a straight text.
    """
    return isinstance(obj, TextObject) and (obj.vertical or not (getattr(obj, "follow_points", None)
                                                                or getattr(obj, "arc_radius_mm", 0.0) > 0))


def group_bounds(objects):
    """(x_min, y_min, width, height) in mm of the common bounding box of the objects (world coordinates).

    Args:
        objects: drawing objects, at least one.

    Returns:
        (x_min, y_min, width, height) in mm.
    """
    boxes = [obj.world_path().boundingRect() for obj in objects]
    x_min = min(b.left() for b in boxes)
    y_min = min(b.top() for b in boxes)
    width = max(b.right() for b in boxes) - x_min
    height = max(b.bottom() for b in boxes) - y_min
    return x_min, y_min, width, height


def scale_group(objects, factor_x, factor_y, origin):
    """Scale the objects as a single group, around `origin` (x, y) mm: relative positions and proportions preserved.
    Each type keeps its own settings (font size, path scale).

    Args:
        objects: drawing objects, modified in place.
        factor_x: horizontal factor.
        factor_y: vertical factor.
        origin: fixed point (x, y) in mm.
    """
    x0, y0 = origin
    for obj in objects:
        obj.x_mm = x0 + (obj.x_mm - x0) * factor_x
        obj.y_mm = y0 + (obj.y_mm - y0) * factor_y
        if isinstance(obj, (ShapeObject, RasterObject)):
            obj.width_mm *= factor_x
            obj.height_mm *= factor_y
        elif isinstance(obj, TextObject):
            obj.size_mm *= factor_y
            obj.letter_spacing_mm *= factor_x
            if is_straight_text(obj):              # étiré en largeur ; sur un cercle ou un tracé, l'espacement suit
                obj.stretch_x = getattr(obj, "stretch_x", 1.0) * factor_x / max(factor_y, 1e-6)
            obj.arc_radius_mm = getattr(obj, "arc_radius_mm", 0.0) * factor_y
            if getattr(obj, "follow_points", None):
                obj.follow_points = scaled_points(obj.follow_points, factor_x, factor_y)
                obj.follow_gap_mm = getattr(obj, "follow_gap_mm", 0.0) * factor_y
        elif isinstance(obj, SvgPathObject):
            obj.scale_x = getattr(obj, "scale_x", 1.0) * factor_x
            obj.scale_y = getattr(obj, "scale_y", 1.0) * factor_y
        elif isinstance(obj, SketchObject):
            obj.sketch = sketch_model.scaled(obj.sketch, factor_x, factor_y)
        elif isinstance(obj, GroupObject):
            # Les objets du groupe, à leur place au groupement, mis à l'échelle autour de son origine.
            scale_group(obj.children, factor_x, factor_y, obj.origin)
            obj.invalidate()


def resize_group(objects, width_mm, height_mm):
    """Give the group the size `width_mm` × `height_mm`, bottom left corner fixed.

    Args:
        objects: drawing objects, modified in place.
        width_mm: new width.
        height_mm: new height.
    """
    x_min, y_min, width, height = group_bounds(objects)
    scale_group(objects, width_mm / max(width, 1e-6), height_mm / max(height, 1e-6), (x_min, y_min))


def rotate_quarter(objects):
    """Rotate each object by 90° on itself.

    Args:
        objects: drawing objects, modified in place.
    """
    for obj in objects:
        obj.rotation_deg = (obj.rotation_deg + 90.0) % 360.0


def group_center(objects):
    """Centre (x, y) mm of the common bounding box.

    Args:
        objects: drawing objects.

    Returns:
        (x, y) in mm.
    """
    x, y, width, height = group_bounds(objects)
    return x + width / 2, y + height / 2


def rotate_group(objects, angle_deg, pivot):
    """Rotate the objects together by `angle_deg` (counterclockwise, world coordinates Y upwards) around `pivot` (x,
    y) mm: each object rotates on itself and its position turns around the pivot.

    Args:
        objects: drawing objects, modified in place.
        angle_deg: angle, counterclockwise.
        pivot: (x, y) in mm.
    """
    px, py = pivot
    c, s = math.cos(math.radians(angle_deg)), math.sin(math.radians(angle_deg))
    for obj in objects:
        dx, dy = obj.x_mm - px, obj.y_mm - py
        obj.x_mm, obj.y_mm = px + dx * c - dy * s, py + dx * s + dy * c
        obj.rotation_deg = (obj.rotation_deg + angle_deg) % 360.0


def mirror_group(objects, axis, pivot):
    """Mirror the objects together: `axis` "h" flips left to right around the vertical through `pivot`, "v" top to
    bottom. A mirror changes the direction of rotation of each object.

    Args:
        objects: drawing objects, modified in place.
        axis: "h" or "v".
        pivot: (x, y) in mm.
    """
    px, py = pivot
    for obj in objects:
        if axis == "h":
            obj.x_mm = 2 * px - obj.x_mm
            obj.mirror_h = not obj.mirror_h
        else:
            obj.y_mm = 2 * py - obj.y_mm
            obj.mirror_v = not obj.mirror_v
        obj.rotation_deg = (-obj.rotation_deg) % 360.0


def skewed_objects(objects, angle_x_deg, angle_y_deg, pivot):
    """The objects skewed around `pivot` (x, y) mm: `angle_x_deg` leans the verticals (the top goes to the right for
    a positive angle), `angle_y_deg` the horizontals. An object has no skew of its own: each becomes a skewed
    path, on its layer (new objects, those received do not change).

    Args:
        objects: drawing objects.
        angle_x_deg: lean of the verticals.
        angle_y_deg: lean of the horizontals.
        pivot: (x, y) in mm.

    Returns:
        New path objects.
    """
    from laser_studio.vector import path_ops     # path_ops importe les objets : import ici, pas de boucle
    px, py = pivot
    kx, ky = math.tan(math.radians(angle_x_deg)), math.tan(math.radians(angle_y_deg))
    shear = QTransform(1, ky, kx, 1, -kx * py, -ky * px)    # x' = x + kx·(y - py), y' = y + ky·(x - px)
    return [path_ops.world_path_to_svg_object(shear.map(obj.world_path()), obj.layer_id, source_tag="path")
            for obj in objects]


def assign_layer(objects, layer_id):
    """Put all the objects on layer `layer_id`.

    Args:
        objects: drawing objects, modified in place.
        layer_id: layer identifier.
    """
    for obj in objects:
        obj.set_layer(layer_id)
