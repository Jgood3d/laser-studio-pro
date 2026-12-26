"""Arrangement of the drawing objects: bounding box of a group, alignment, distribution, anchor point of a shape.
Computations on paths (QtGui, no widget); nothing is modified here except in move_group_to and resize_shape.

Machine coordinates: X to the right, Y upwards. On the bounding box of a world path (QRectF), box.top() is the
BOTTOM edge of the object in mm and box.bottom() its TOP edge.
"""
from PyQt6.QtCore import QPointF

ALIGN_MODES = ("left", "right", "center_h", "top", "bottom", "middle_v")


def group_bounds(objects):
    """(left, bottom, right, top) in mm of all the objects together.

    Args:
        objects: drawing objects, at least one.

    Returns:
        (left, bottom, right, top) in mm.
    """
    boxes = [obj.world_path().boundingRect() for obj in objects]
    return (min(b.left() for b in boxes), min(b.top() for b in boxes),
            max(b.right() for b in boxes), max(b.bottom() for b in boxes))


def align_offsets(objects, mode, bounds=None):
    """Move (dx, dy) of each object to align them (mode: ALIGN_MODES) on `bounds` (left, bottom, right, top) in mm:
    the first chosen object, the bed; by default the box of the whole set.

    Args:
        objects: drawing objects.
        mode: one of `ALIGN_MODES`.
        bounds: (left, bottom, right, top) in mm to align on, None for the box of the objects.

    Returns:
        One (dx, dy) per object, in mm.
    """
    boxes = [obj.world_path().boundingRect() for obj in objects]
    group_left, group_bottom, group_right, group_top = bounds or group_bounds(objects)
    offsets = []
    for b in boxes:
        dx = dy = 0.0
        if mode == "left":
            dx = group_left - b.left()
        elif mode == "right":
            dx = group_right - b.right()
        elif mode == "center_h":
            dx = (group_left + group_right) / 2.0 - (b.left() + b.right()) / 2.0
        elif mode == "bottom":
            dy = group_bottom - b.top()
        elif mode == "top":
            dy = group_top - b.bottom()
        elif mode == "middle_v":
            dy = (group_bottom + group_top) / 2.0 - (b.top() + b.bottom()) / 2.0
        offsets.append((dx, dy))
    return offsets


def distribute_offsets(objects, axis, gap=None):
    """[(object, move)] to distribute the objects with equal spacing on axis `axis` ("h": move in X, otherwise in
    Y), the two end objects staying in place; with `gap` (mm), this distance between two objects, the first one
    staying in place.

    Args:
        objects: drawing objects.
        axis: "h" for X, otherwise Y.
        gap: distance in mm between two objects, None to keep the end objects in place.

    Returns:
        [(object, move in mm), …].
    """
    boxes = [(obj, obj.world_path().boundingRect()) for obj in objects]
    moves = []
    if axis == "h":
        boxes.sort(key=lambda pair: pair[1].left())
        span = boxes[-1][1].right() - boxes[0][1].left()
        total_size = sum(b.width() for _, b in boxes)
        if gap is None:
            gap = (span - total_size) / (len(boxes) - 1)
        cursor = boxes[0][1].left()
        for obj, b in boxes:
            moves.append((obj, cursor - b.left()))
            cursor += b.width() + gap
    else:
        boxes.sort(key=lambda pair: pair[1].top())  # bas -> haut, en mm
        span = boxes[-1][1].bottom() - boxes[0][1].top()
        total_size = sum(b.height() for _, b in boxes)
        if gap is None:
            gap = (span - total_size) / (len(boxes) - 1)
        cursor = boxes[0][1].top()
        for obj, b in boxes:
            moves.append((obj, cursor - b.top()))
            cursor += b.height() + gap
    return moves


def shape_world_corners(obj):
    """4 corners of the shape in machine coordinates (after local_path + world_transform).

    Args:
        obj: the shape.

    Returns:
        Four `QPointF` in mm.
    """
    br = obj.local_path().boundingRect()
    locals_pts = [
        QPointF(br.left(), br.top()),
        QPointF(br.right(), br.top()),
        QPointF(br.left(), br.bottom()),
        QPointF(br.right(), br.bottom()),
    ]
    wt = obj.world_transform()
    return [wt.map(p) for p in locals_pts]


def shape_world_anchor(obj, anchor_id):
    """Anchor corner in machine mm (Y upwards).

    - origin: placement point (x_mm, y_mm) = 1st point when drawing A→B
    - bl/br/tl/tr: corners of the world bounding box

    Args:
        obj: the shape.
        anchor_id: "origin", "bl", "br", "tl" or "tr".

    Returns:
        The `QPointF` in mm.
    """
    if anchor_id == "origin":
        return QPointF(float(obj.x_mm), float(obj.y_mm))
    corners = shape_world_corners(obj)
    # Machine : Y haut → « bas » = plus petite ordonnée
    if anchor_id == "bl":
        return min(corners, key=lambda p: (p.y(), p.x()))
    if anchor_id == "br":
        return min(corners, key=lambda p: (p.y(), -p.x()))
    if anchor_id == "tl":
        return max(corners, key=lambda p: (p.y(), -p.x()))
    if anchor_id == "tr":
        return max(corners, key=lambda p: (p.y(), p.x()))
    return QPointF(float(obj.x_mm), float(obj.y_mm))


def resize_shape(obj, width_mm, height_mm, anchor_id=None):
    """Change the size of a shape; with `anchor_id`, that corner (or the origin) stays fixed in the machine plane.

    Args:
        obj: the shape, modified in place.
        width_mm: new width.
        height_mm: new height.
        anchor_id: fixed corner, see `shape_world_anchor`; None to fix nothing.
    """
    if anchor_id is None:
        obj.width_mm = width_mm
        obj.height_mm = height_mm
        return
    before = shape_world_anchor(obj, anchor_id)
    obj.width_mm = width_mm
    obj.height_mm = height_mm
    after = shape_world_anchor(obj, anchor_id)
    obj.x_mm += before.x() - after.x()
    obj.y_mm += before.y() - after.y()
