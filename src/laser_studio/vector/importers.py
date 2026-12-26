"""Bridge between the computation modules (vector.dxf, jig, plates…) and the objects of the vector editor: creates
SvgPathObjects (fixed paths, like an imported SVG); center_group and svg_file_objects are used for the decoration
of the tools (plugin_api).

Coordinates of the objects: origin at the bottom left of the work area, Y upwards (the local path is Y downwards,
anchored at the bottom left of the object — see vector/path_ops.py).
"""
from PyQt6.QtGui import QPainterPath

from laser_studio.models.vector_objects import IGNORED_LAYER_ID, SvgPathObject, TextObject
from laser_studio.vector.path_ops import world_path_to_svg_object
from laser_studio.vector.svg_tree_import import import_svg_tree


def _path_object(points, closed, tag, layer_id, shift_x, shift_y):
    """A path (points in mm, Y upwards) -> SvgPathObject anchored at the bottom left, or None if degenerate."""
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    min_x, min_y = min(xs), min(ys)
    if max(xs) - min_x <= 0 and max(ys) - min_y <= 0:
        return None
    path = QPainterPath()
    path.moveTo(points[0][0] - min_x, -(points[0][1] - min_y))
    for x, y in points[1:]:
        path.lineTo(x - min_x, -(y - min_y))
    if closed:
        path.closeSubpath()
    return SvgPathObject(local_path_data=path, source_tag=tag, layer_id=layer_id,
                         x_mm=min_x + shift_x, y_mm=min_y + shift_y)


def _compound_path_object(polys, tag, layer_id, shift_x, shift_y, closed=True):
    """Several closed contours (points in mm, Y upwards) -> a single SvgPathObject anchored at the bottom left.
    `closed=False`: open paths (puzzle edges, each cut once).

    Args:
        polys: contours, lists of (x, y) in mm.
        tag: origin of the object.
        layer_id: its layer.
        shift_x: X shift in mm.
        shift_y: Y shift in mm.
        closed: close the contours.

    Returns:
        The `SvgPathObject`, None without points.
    """
    xs = [p[0] for poly in polys for p in poly]
    ys = [p[1] for poly in polys for p in poly]
    if not xs:
        return None
    min_x, min_y = min(xs), min(ys)
    path = QPainterPath()
    for poly in polys:
        path.moveTo(poly[0][0] - min_x, -(poly[0][1] - min_y))
        for x, y in poly[1:]:
            path.lineTo(x - min_x, -(y - min_y))
        if closed:
            path.closeSubpath()
    return SvgPathObject(local_path_data=path, source_tag=tag, layer_id=layer_id,
                         x_mm=min_x + shift_x, y_mm=min_y + shift_y)


def jig_to_objects(jig, layer_id, origin_x_mm, origin_y_mm, with_base=False, base_gap_mm=10.0):
    """Placement jig: the pockets (a single object, cut first) then the contour of the plate, and possibly a solid
    back plate placed to the right. (origin_x_mm, origin_y_mm) = bottom left corner of the plate.

    Args:
        jig: the `Jig`.
        layer_id: layer of the objects.
        origin_x_mm: X of the plate.
        origin_y_mm: Y of the plate.
        with_base: add a solid back plate.
        base_gap_mm: space before the back plate.

    Returns:
        The list of objects.
    """
    objects = [_compound_path_object(jig.pockets, "jig:pockets", layer_id, origin_x_mm, origin_y_mm),
               _path_object(jig.plate, True, "jig:plate", layer_id, origin_x_mm, origin_y_mm)]
    if with_base:
        objects.append(_path_object(jig.plate, True, "jig:base", layer_id,
                                    origin_x_mm + jig.plate_w + base_gap_mm, origin_y_mm))
    return [o for o in objects if o is not None]


def dxf_to_objects(drawing, layer_id, offset_x_mm=10.0, offset_y_mm=10.0, ungroup=False):
    """Convert a DXF into vector objects.

    By default (`ungroup=False`), the paths are grouped **by DXF layer** (one SvgPathObject per layer): a whole
    layer is handled as one block, and the Stencil Studio routing (CUT / FRAME / ENGRAVE) remains possible. With
    `ungroup=True`, one object per path (old behaviour).

    The bottom left corner of the whole drawing is anchored at (offset_x_mm, offset_y_mm), relative positions
    preserved.

    Args:
        drawing: a `DxfDrawing`.
        layer_id: layer of the objects.
        offset_x_mm: X of the bottom left corner.
        offset_y_mm: its Y.
        ungroup: one object per path.

    Returns:
        The list of objects, empty without points.
    """
    from laser_studio.vector.svg_extract import _merge_path_objects

    bounds = drawing.bounds()
    if bounds is None:
        return []
    shift_x, shift_y = offset_x_mm - bounds[0], offset_y_mm - bounds[1]
    objects = []
    for path in drawing.paths:
        obj = _path_object(path.points, path.closed, f"dxf:{path.layer}", layer_id, shift_x, shift_y)
        if obj is not None:
            objects.append(obj)

    if ungroup or len(objects) <= 1:
        return objects

    # Groups by DXF layer (source_tag = "dxf:<name>").
    by_layer = {}
    for obj in objects:
        by_layer.setdefault(obj.source_tag, []).append(obj)
    grouped = []
    for tag, objs in by_layer.items():
        if len(objs) == 1:
            grouped.append(objs[0])
        else:
            merged = _merge_path_objects(objs, source_tag=tag)
            grouped.append(merged if merged is not None else objs[0])
    return grouped


def _group_bounds(objects):
    rects = [o.world_path().boundingRect() for o in objects]
    left = min(r.left() for r in rects)
    right = max(r.right() for r in rects)
    low = min(min(r.top(), r.bottom()) for r in rects)
    high = max(max(r.top(), r.bottom()) for r in rects)
    return left, low, right, high


def center_group(objects, cx, cy, width_mm=0.0):
    """Optionally scale the group to width `width_mm` (proportions preserved), then centre its bounding rectangle on
    (cx, cy). The group is modified in place.

    Args:
        objects: drawing objects, modified in place.
        cx: X of the centre in mm.
        cy: Y of the centre.
        width_mm: width to reach, 0 to keep the size.

    Returns:
        The same list.
    """
    if not objects:
        return objects
    left, low, right, high = _group_bounds(objects)
    if width_mm and width_mm > 0 and right - left > 0:
        s = width_mm / (right - left)
        for o in objects:
            o.x_mm = left + (o.x_mm - left) * s
            o.y_mm = low + (o.y_mm - low) * s
            o.scale_x = getattr(o, "scale_x", 1.0) * s
            o.scale_y = getattr(o, "scale_y", 1.0) * s
        left, low, right, high = _group_bounds(objects)
    dx = cx - (left + right) / 2.0
    dy = cy - (low + high) / 2.0
    for o in objects:
        o.x_mm += dx
        o.y_mm += dy
    return objects


def svg_file_objects(path, layer_id, bed_h_mm):
    """The decoration SVG read according to the specification (vector/svg_tree_import.py: transformations, viewBox,
    hidden elements discarded…), its visible part merged into ONE path on `layer_id`; [] if it is empty.

    Args:
        path: SVG file.
        layer_id: layer of the object.
        bed_h_mm: bed height in mm.

    Returns:
        A list with the merged object, or empty.
    """
    combined = QPainterPath()
    for obj in import_svg_tree(path, lambda _role: layer_id, bed_h_mm):
        for part_layer, part in obj.engraving_parts():
            if part_layer != IGNORED_LAYER_ID:
                combined.addPath(part)
    obj = world_path_to_svg_object(combined, layer_id, source_tag="svg:decor") if not combined.isEmpty() else None
    return [obj] if obj is not None else []


def apriltags_to_objects(targets, layer_id, negative=False):
    """Camera alignment AprilTags -> one engraving object (fill) per tag, at the exact positions of the bed (machine
    mm: the coordinates of the targets are absolute, hence no offset). `negative`: the outline of the tag is
    engraved (white cells and ring) instead of its black cells.

    Args:
        targets: AprilTag targets.
        layer_id: layer of the objects.
        negative: engrave the outline of the tags.

    Returns:
        The list of objects.
    """
    from laser_studio.camera.workspace_alignment import apriltag_engrave_polygons

    objects = []
    for target in targets:
        obj = _compound_path_object(apriltag_engrave_polygons(target, negative), f"apriltag:{target.tag_id}",
                                    layer_id, 0.0, 0.0)
        if obj is not None:
            objects.append(obj)
    return objects


def apriltag_template_to_objects(targets, layer_id, bed_w_mm=None, label_mm=4.0):
    """Laying template of the printed AprilTags: for each tag, a square frame centred on the position of the tag, of
    the size of the tag (40×40 mm for a 40 mm tag), and its number placed beside it. The coordinates are the
    absolute machine coordinates. The laser marks the frames on the bed; all that remains is to cut each tag
    along its dotted line and lay it in its frame, under the right number: its position is then that of the
    computation.

    The number is to the right of the frame, or to the left for the tags of the right half of the bed
    (`bed_w_mm`).

    Args:
        targets: AprilTag targets.
        layer_id: layer of the objects.
        bed_w_mm: bed width, None to number every tag on the right.
        label_mm: height of the numbers in mm.

    Returns:
        The list of objects.
    """
    from laser_studio.camera.workspace_alignment import tag_cut_side_mm

    objects = []
    for target in targets:
        half = tag_cut_side_mm(target.size_mm) / 2.0
        x0, x1 = target.cx_mm - half, target.cx_mm + half
        y0, y1 = target.cy_mm - half, target.cy_mm + half
        frame = _path_object([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], True,
                             f"apriltag_frame:{target.tag_id}", layer_id, 0.0, 0.0)
        if frame is not None:
            objects.append(frame)
        text = str(target.tag_id)
        text_w = label_mm * 0.7 * len(text)            # approximate width of the number
        on_left = bed_w_mm is not None and target.cx_mm > bed_w_mm / 2.0
        label_x = x0 - 1.5 - text_w if on_left else x1 + 1.5
        objects.append(TextObject(text=text, font_family="Arial", size_mm=label_mm, layer_id=layer_id,
                                  x_mm=label_x, y_mm=target.cy_mm - label_mm / 2.0))
    return objects


def group_piece_image(objects, start, raster, only_plate=False):
    """Group the objects of a part (objects[start:]) with its raster image: a group whose cut is the first child (it
    takes its layer and contour), so the part, its engraving and its image move together. `only_plate`: only the
    first plate takes the image (parts in several pieces, which remain separate).

    Args:
        objects: objects of the parts, modified in place.
        start: index of the first object of the part.
        raster: image object of the part, or None.
        only_plate: only the first plate takes the image.
    """
    from laser_studio.models.vector_objects import GroupObject

    piece = objects[start:]
    if raster is None or not piece:
        return
    plates = [o for o in piece if str(getattr(o, "source_tag", "")).endswith(":plate")]
    first = plates[:1] or piece[:1]
    if only_plate:
        index = start + piece.index(first[0])
        objects[index] = GroupObject(first + [raster])
        return
    rest = [o for o in piece if o is not first[0]]
    del objects[start:]
    objects.append(GroupObject(first + rest + [raster]))
