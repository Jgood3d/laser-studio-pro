"""Geometry operations on drawing objects: split a path into subpaths, explode into segments, convert into a path
(group: GroupObject, models/vector_objects.py). They build new objects without touching the document: the caller
replaces them (VectorDocument.replace) and takes the undo step.

Paths are QPainterPaths (QtGui, without widget). "World" coordinates: origin bottom left, Y upwards; local
coordinates of a SvgPathObject: anchored on the bottom left corner of its bounding box, Y downwards (like
vector/svg_tree_import.py).
"""
import copy

import numpy as np
from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QColor, QImage, QPainter, QPainterPath, QPainterPathStroker, QPolygonF, QTransform

from laser_studio.models.vector_objects import (
    PLACEMENT_FIELDS, GroupObject, RasterObject, ShapeObject, SketchObject, SvgPathObject, TextObject)
from laser_studio.vector import bezier_path, fill_rule, path_edit
from laser_studio.vector.contour import is_closed
from laser_studio.vector.svg_extract import _qpainterpath_to_subpaths

# Qt flattens curves to about one unit: paths in mm are scaled up by as much before being flattened,
# otherwise a 10 mm "o" becomes a hexagon (precision here: 0.05 mm, like keychains).
FLATTEN_SCALE = 20.0
# Contour offset: the shape is drawn on an image of at most OFFSET_MAX_PX per side, at OFFSET_MIN_PX_MM mm
# per pixel at best; the contour follows the edge to within half a pixel.
OFFSET_MAX_PX = 4000
OFFSET_MIN_PX_MM = 0.02


def path_to_polylines(path):
    """Convert a QPainterPath (mm) into polylines (list of lists of QPointF), curves flattened within 0.05 mm.

    Args:
        path: `QPainterPath` in mm.

    Returns:
        Lists of `QPointF`.
    """
    polylines = []
    for poly in path.toSubpathPolygons(QTransform.fromScale(FLATTEN_SCALE, FLATTEN_SCALE)):
        pts = [QPointF(p) / FLATTEN_SCALE for p in poly]
        if len(pts) >= 2:
            polylines.append(pts)
    return polylines


def world_path_to_svg_object(world_path, layer_id, source_tag="segment"):
    """Create a SvgPathObject anchored on the world bbox of a small path.

    Args:
        world_path: path in mm.
        layer_id: layer of the object.
        source_tag: origin of the object.

    Returns:
        The `SvgPathObject`, or None.
    """
    bbox = world_path.boundingRect()
    # Purely horizontal/vertical segment: the bbox may have a zero dimension.
    if bbox.width() <= 0 and bbox.height() <= 0 and world_path.elementCount() == 0:
        return None
    x0, y0 = bbox.left(), bbox.top()
    # Same convention as group/ungroup: world Y up -> local with flip
    to_local = QTransform(1, 0, 0, -1, -x0, y0)
    local = to_local.map(world_path)
    return SvgPathObject(
        local_path_data=local,
        source_tag=source_tag,
        layer_id=layer_id,
        x_mm=x0,
        y_mm=y0,
    )


def can_ungroup(obj):
    """True if the object is a SvgPathObject with at least 2 subpaths.

    Args:
        obj: drawing object.

    Returns:
        True if it can be separated.
    """
    if not isinstance(obj, SvgPathObject):
        return False
    return len(_qpainterpath_to_subpaths(obj.local_path())) >= 2


def ungroup_object(obj):
    """One independent object per subpath of `obj` (same layer), or an empty list if there is nothing useful to
    separate (fewer than 2 pieces).

    Args:
        obj: drawing object.

    Returns:
        The new objects, or an empty list.
    """
    subs = _qpainterpath_to_subpaths(obj.local_path())
    # Turns each local subpath into an independent world object.
    # world_transform maps the local frame of the parent object.
    wt = obj.world_transform()
    children = []
    for sub in subs:
        if sub.elementCount() == 0:
            continue
        world_sub = wt.map(sub)
        bbox = world_sub.boundingRect()
        if bbox.width() <= 0 and bbox.height() <= 0:
            continue
        x0, y0 = bbox.left(), bbox.top()
        to_local = QTransform(1, 0, 0, -1, -x0, y0)
        local = to_local.map(world_sub)
        children.append(SvgPathObject(
            local_path_data=local,
            source_tag=getattr(obj, "source_tag", "path") or "path",
            layer_id=obj.layer_id,
            x_mm=x0,
            y_mm=y0,
        ))
    return children if len(children) >= 2 else []


def can_explode(obj):
    """True if the object has at least one edge (shape, path, text).

    Args:
        obj: drawing object.

    Returns:
        True if it has an edge.
    """
    polys = path_to_polylines(obj.world_path())
    return sum(max(0, len(pts) - 1) for pts in polys) >= 1


def explode_object(obj):
    """One object per segment of `obj` (one line = one object), same layer.

    Args:
        obj: drawing object.

    Returns:
        One object per segment.
    """
    segments = []
    for pts in path_to_polylines(obj.world_path()):
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            if (a - b).manhattanLength() < 1e-6:
                continue
            seg = QPainterPath()
            seg.moveTo(a)
            seg.lineTo(b)
            child = world_path_to_svg_object(seg, obj.layer_id, source_tag="segment")
            if child is not None:
                segments.append(child)
    return segments


def can_retouch(obj):
    """Objects whose whole path can be edited (simplify, smooth…): not an image, nor a text (it stays editable), nor
    an ignored object.

    Args:
        obj: drawing object.

    Returns:
        True if its path can be edited.
    """
    return not isinstance(obj, (RasterObject, TextObject)) and not obj.is_ignored()


def can_offset(obj):
    """True if the object has at least one closed contour to offset (shape, closed path, text); neither an image,
    nor an object on the "Ignoré" (ignored) layer.

    Args:
        obj: drawing object.

    Returns:
        True if it can be offset.
    """
    if isinstance(obj, RasterObject) or obj.is_ignored():
        return False
    return any(is_closed(pts) for pts in _tuples(obj.world_path()))


def can_cut_around(obj):
    """True for what can be surrounded with a cut: an object with a closed contour (see can_offset) or an image (not
    that of the "Ignoré" (ignored) layer).

    Args:
        obj: drawing object.

    Returns:
        True if a cut can surround it.
    """
    if isinstance(obj, RasterObject):
        return not obj.is_ignored()
    return can_offset(obj)


def _tuples(path):
    return [[(p.x(), p.y()) for p in pts] for pts in path_to_polylines(path)]


def offset_path(world_path, distance, outer=False):
    """Area of `world_path` (filled even-odd, like the editor) enlarged by `distance` mm (negative: shrunk), rounded
    corners, like the base of a keychain: letters that join make only one contour and holes shrink. `outer`: only
    the outer contours, holes filled. Empty path if nothing remains (detail finer than the inset).

    Computed on an image: the shape is drawn on it, then kept where the distance to the edge exceeds (or not) the
    offset. A union of Qt strokes took several minutes on an imported path of 10,000 points; here, a few
    hundredths of a second, whatever the shape, within 0.02 mm for an 80 mm object.

    Args:
        world_path: path in mm.
        distance: offset in mm, negative to shrink.
        outer: outer contours only.

    Returns:
        The offset path, possibly empty.
    """
    import cv2      # heavy to load: only when a contour is offset
    box = world_path.boundingRect()
    grow = max(distance, 0.0)
    mm = max(OFFSET_MIN_PX_MM, (max(box.width(), box.height()) + 2 * grow) / OFFSET_MAX_PX)     # mm per pixel
    margin = grow / mm + 4
    width, height = int(box.width() / mm + 2 * margin) + 1, int(box.height() / mm + 2 * margin) + 1
    to_px = QTransform.fromTranslate(margin, margin).scale(1 / mm, 1 / mm).translate(-box.left(), -box.top())
    image = QImage(width, height, QImage.Format.Format_Grayscale8)
    image.fill(0)
    painter = QPainter(image)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(255, 255, 255))
    shape = QPainterPath(world_path)
    shape.setFillRule(Qt.FillRule.OddEvenFill)
    painter.drawPath(to_px.map(shape))
    painter.end()
    rows = np.frombuffer(image.constBits().asstring(image.sizeInBytes()), np.uint8)
    mask = rows.reshape(height, image.bytesPerLine())[:, :width].copy()
    if distance > 0:          # distance from each empty pixel to the shape
        kept = cv2.distanceTransform(255 - mask, cv2.DIST_L2, cv2.DIST_MASK_PRECISE) <= distance / mm
    else:                     # distance from each pixel of the shape to the void
        kept = cv2.distanceTransform(mask, cv2.DIST_L2, cv2.DIST_MASK_PRECISE) > -distance / mm
    contours, _hierarchy = cv2.findContours(kept.astype(np.uint8) * 255, cv2.RETR_EXTERNAL if outer else cv2.RETR_LIST,
                                            cv2.CHAIN_APPROX_NONE)
    to_mm, _invertible = to_px.inverted()
    result = QPainterPath()
    for contour in contours:
        points = cv2.approxPolyDP(contour, 0.5, True)[:, 0]          # pixel staircase steps erased
        if len(points) >= 3:
            result.addPolygon(to_mm.map(QPolygonF([QPointF(x + 0.5, y + 0.5) for x, y in points.tolist()])))
            result.closeSubpath()
    result.setFillRule(Qt.FillRule.OddEvenFill)
    return result


def offset_object(obj, distance, outer=False):
    """Contour of `obj` offset by `distance` mm (offset_path), on the same layer, as a single object; None if
    nothing remains. `obj` is not modified.

    Args:
        obj: drawing object.
        distance: offset in mm.
        outer: outer contours only.

    Returns:
        The new object, or None.
    """
    path = offset_path(obj.world_path(), distance, outer)
    return None if path.isEmpty() else world_path_to_svg_object(path, obj.layer_id, source_tag="path")


def stroke_outline(obj, width):
    """"Contour du trait" (stroke outline): the area taken by the stroke of `obj` at width `width` mm (round ends
    and corners), as a closed path to engrave filled or to cut; None if the path is empty.

    Args:
        obj: drawing object.
        width: stroke width in mm.

    Returns:
        The new object, or None.
    """
    stroker = QPainterPathStroker()
    stroker.setWidth(width)
    stroker.setCapStyle(Qt.PenCapStyle.RoundCap)
    stroker.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    outline = fill_rule.even_odd_equivalent(stroker.createStroke(obj.world_path()), "nonzero")
    return None if outline.isEmpty() else world_path_to_svg_object(outline, obj.layer_id, source_tag="path")


def world_subpaths(obj):
    """Subpaths (vector/bezier_nodes.py) of the object in world coordinates, curves included.

    Args:
        obj: drawing object.

    Returns:
        The `Subpath` list.
    """
    return bezier_path.path_to_subpaths(obj.world_path(), kinds=False)


def subpaths_object(subpaths, like):
    """Path (SvgPathObject) made of the world subpaths `subpaths`, on the layer of `like`; None if nothing remains.
    Used by the edits of vector/path_edit.py, which replace the edited object.

    Args:
        subpaths: world `Subpath` list.
        like: object giving the layer.

    Returns:
        The `SvgPathObject`, or None.
    """
    path = bezier_path.subpaths_to_path(subpaths)
    if path.isEmpty():
        return None
    path.setFillRule(Qt.FillRule.OddEvenFill)
    return world_path_to_svg_object(path, like.layer_id, source_tag="path")


def opens_directly(obj):
    """Do the Nodes button and Enter open the nodes of `obj`? A path, or a shape, changed into a path; a text stays
    an editable text (right click › Éditer les nœuds (edit nodes) converts it, on request), and a group stays a
    group: you click the one of its objects to edit (GroupingActions.edit_nodes_at).

    Args:
        obj: drawing object.

    Returns:
        True for a path or a shape.
    """
    return isinstance(obj, (SvgPathObject, ShapeObject))


def nearest_in_group(group, x_mm, y_mm):
    """Object of the group (subgroups included) whose stroke passes closest to the point: [rank in the group, rank
    in the subgroup…, object], or None. Hidden or ignored objects and images do not count.

    Args:
        group: the group.
        x_mm: X of the point.
        y_mm: its Y.

    Returns:
        [rank, …, object], or None.
    """
    def search(level, point):
        best = (float("inf"), None)
        inverse, _ok = level.placement().inverted()
        point = inverse.map(point)
        for index, child in enumerate(level.children):
            if child.is_hidden() or child.is_ignored() or isinstance(child, RasterObject):
                continue
            if isinstance(child, GroupObject):
                distance, chain = search(child, point)
            else:
                chain = [child]
                distance = min((path_edit.nearest_position(sub, point.x(), point.y())[1]
                                for sub in world_subpaths(child)), default=float("inf"))
            if distance < best[0]:
                best = (distance, [index, *chain])
        return best
    return search(group, QPointF(x_mm, y_mm))[1]


def bake_object(obj):
    """The object converted into a SvgPathObject at the same place (shape or text to edit node by node), or None if
    its path is empty.

    Args:
        obj: drawing object.

    Returns:
        The `SvgPathObject`, or None.
    """
    return world_path_to_svg_object(obj.world_path(), obj.layer_id, source_tag=getattr(obj, "kind", "path"))


def as_path(obj):
    """`obj` as a path, to edit its nodes: same place, same identifier, same name, same layer, same tabs…; or None
    if its path is empty.

    Args:
        obj: drawing object.

    Returns:
        The `SvgPathObject`, or None.
    """
    outline = obj.local_path()
    if outline.isEmpty():
        return None
    path = SvgPathObject(outline, source_tag=obj.kind)
    path.__dict__.update({name: value for name, value in obj.__dict__.items() if name in PLACEMENT_FIELDS})
    return path


# Objects rebuilt from parameters: "Convertir en tracé" (convert to path) freezes them into editable nodes.
CONVERTIBLE_TO_PATH = (TextObject, ShapeObject, SketchObject)


def can_convert_to_path(obj):
    """True if "Convertir en tracé" (convert to path) changes `obj`: a text, a shape or a sketch with an outline, or
    a group holding one (subgroups included). Paths and images are left as they are.

    Args:
        obj: drawing object.

    Returns:
        True if the object can be converted.
    """
    if isinstance(obj, GroupObject):
        return any(can_convert_to_path(child) for child in obj.children)
    return isinstance(obj, CONVERTIBLE_TO_PATH) and not obj.local_path().isEmpty()


def converted_to_path(obj):
    """`obj` converted to a path at the same place (as_path); a group stays a group (same operation, same layers)
    whose texts, shapes and sketches become paths, subgroups included: "Aplatir" (flatten) is what merges a
    combined group into a single path.

    Args:
        obj: drawing object.

    Returns:
        The new object, or None if there is nothing to convert.
    """
    if not can_convert_to_path(obj):
        return None
    if not isinstance(obj, GroupObject):
        return as_path(obj)
    group = copy.copy(obj)
    group.children = [converted_to_path(child) or child for child in obj.children]
    group.invalidate()
    return group


def polygon_path(points):
    """Closed path of the polygon, always counterclockwise: with the "winding" fill, two shapes overlapping in
    opposite directions would cancel out instead of merging.

    Args:
        points: (x, y) vertices.

    Returns:
        The `QPainterPath`.
    """
    area = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(points, list(points[1:]) + [points[0]]))
    if area < 0:
        points = list(reversed(points))
    path = QPainterPath()
    path.moveTo(*points[0])
    for x, y in points[1:]:
        path.lineTo(x, y)
    path.closeSubpath()
    path.setFillRule(Qt.FillRule.WindingFill)
    return path


def _segment_gap(points, ring):
    """(distance, point of `points`, point of `ring`): the shortest stroke from one of the `points` to the closed
    contour `ring` (N×2 numpy arrays).

    Args:
        points: array (N, 2).
        ring: closed contour array.

    Returns:
        (distance², point of `points`, point of `ring`).
    """
    a, b = ring, np.roll(ring, -1, axis=0)
    ab = b - a
    length2 = np.maximum((ab * ab).sum(axis=1), 1e-12)
    best = (np.inf, None, None)
    for start in range(0, len(points), 256):            # in batches: never more than 256 × N values at once
        p = points[start:start + 256, None, :]
        t = np.clip(((p - a) * ab).sum(axis=2) / length2, 0.0, 1.0)
        foot = a + t[..., None] * ab
        d2 = ((p - foot) ** 2).sum(axis=2)
        i, j = np.unravel_index(int(d2.argmin()), d2.shape)
        if d2[i, j] < best[0]:
            best = (float(d2[i, j]), points[start + i], foot[i, j])
    return best


def bridge_islands(path, width):
    """Connect to the rest of the part each detached piece of `path` (dot of an i, accent, hyphen, apostrophe, bar
    of an "="): otherwise it would fall off when cutting. Each outer contour other than the largest is connected
    to the largest (to its edge or to that of its holes) by the shortest stroke, of width `width`, round ends, in
    the unit of the path. To call on the whole part, before adding ears, holes or notches to it.

    Args:
        path: `QPainterPath` of the part.
        width: bridge width.

    Returns:
        The connected path.
    """
    rings = [np.array([(p.x(), p.y()) for p in poly]) for poly in path.toSubpathPolygons(QTransform())]
    rings = [r for r in rings if len(r) >= 3]
    polys = [QPolygonF([QPointF(x, y) for x, y in r]) for r in rings]

    def inside(i, j):                                   # is contour i inside contour j?
        return polys[j].containsPoint(QPointF(*rings[i][0]), Qt.FillRule.OddEvenFill)

    depth = [sum(inside(i, j) for j in range(len(rings)) if j != i) for i in range(len(rings))]
    outers = [i for i in range(len(rings)) if depth[i] % 2 == 0]
    if len(outers) < 2:
        return path
    main = max(outers, key=lambda i: abs(float((rings[i][:, 0] * np.roll(rings[i][:, 1], -1)
                                                - np.roll(rings[i][:, 0], -1) * rings[i][:, 1]).sum())))
    targets = [main] + [i for i in range(len(rings)) if depth[i] == depth[main] + 1 and inside(i, main)]
    bridges = QPainterPath()
    bridges.setFillRule(Qt.FillRule.WindingFill)
    stroker = QPainterPathStroker()
    stroker.setWidth(width)
    stroker.setCapStyle(Qt.PenCapStyle.RoundCap)
    for part in outers:
        if part == main:
            continue
        gaps = []
        for t in targets:                               # in both directions: one vertex on each side
            d2, src, dst = _segment_gap(rings[part], rings[t])
            gaps.append((d2, src, dst))
            d2, dst, src = _segment_gap(rings[t], rings[part])
            gaps.append((d2, src, dst))
        _d2, src, dst = min(gaps, key=lambda g: g[0])
        line = QPainterPath(QPointF(*src))
        line.lineTo(QPointF(*dst))
        bridges.addPath(stroker.createStroke(line))
    return path.united(bridges).simplified()
