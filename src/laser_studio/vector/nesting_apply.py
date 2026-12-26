"""Objects of the vector editor <-> nesting algorithm (vector/nesting.py): extracts the contours of the objects,
groups those that go together (a hole or an engraved detail follows its part), then applies the computed
positions and rotations to the objects, keeping each group rigid. Without canvas: the controller
(controllers/layout.py) then updates the view.
"""
from PyQt6.QtGui import QTransform

from laser_studio.vector import nesting as ng
from laser_studio.vector import order as vo


def object_polygons(obj):
    """Contours of the object in mm, world coordinates (origin at the bottom left, Y upwards).

    Args:
        obj: drawing object.

    Returns:
        Contours, lists of (x, y).
    """
    return [[(pt.x(), pt.y()) for pt in poly] for poly in obj.world_path().toSubpathPolygons(QTransform())]


def build_pieces(objects):
    """(pieces, members): `pieces[i]` = all the contours of group i, `members[i]` = its objects.

    Args:
        objects: drawing objects.

    Returns:
        (pieces, members).
    """
    pieces, members, _ = build_pieces_with_flags(objects)
    return pieces, members


def build_pieces_with_flags(objects, is_cut=None):
    """(pieces, members, flags): like `build_pieces`, with for each contour of each part a boolean, true if the
    object carrying it is a cutting one (`is_cut(object)`; None: all). Only these contours make voids for
    nesting: an engraving on the part does not.

    A bound image (`is_attachment`) follows the cutting part it sits on, even if its frame goes beyond the
    contour (a photo wider than the folder): it moves and rotates with it without counting in its footprint
    (outside the part, nothing is engraved). Sitting on no cutting contour, it keeps its old role: its frame is a
    part that receives the objects it contains.

    Args:
        objects: drawing objects.
        is_cut: function telling if an object is cut, None for all.

    Returns:
        (pieces, members, flags).
    """
    hosts = [o for o in objects if not _is_attachment(o)]
    loose = [o for o in objects if _is_attachment(o)]
    shapes = [object_polygons(o) for o in hosts]
    groups = ng.group_by_containment(shapes)
    pieces = [[poly for idx in group for poly in shapes[idx]] for group in groups]
    members = [[hosts[idx] for idx in group] for group in groups]
    flags = [[True if is_cut is None else bool(is_cut(hosts[idx])) for idx in group for _ in shapes[idx]]
             for group in groups]
    orphans = []
    for obj in loose:
        frame = object_polygons(obj)
        owner = _owner_piece(frame, pieces, flags)
        if owner is None:
            orphans.append((obj, frame))
        else:
            members[owner].append(obj)                    # follows its part; its contours do not count in the footprint
    absorbed = set()
    for obj, frame in orphans:
        mine = [k for k in range(len(pieces)) if k not in absorbed and _inside_frame(pieces[k], frame)]
        absorbed.update(mine)
        # The part of the image, with the parts (an engraved text...) its frame contains.
        piece = list(frame) + [poly for k in mine for poly in pieces[k]]
        flag = [bool(is_cut(obj)) if is_cut is not None else True] * len(frame) + [f for k in mine for f in flags[k]]
        pieces.append(piece)
        members.append([obj] + [m for k in mine for m in members[k]])
        flags.append(flag)
    keep = [k for k in range(len(pieces)) if k not in absorbed]
    return [pieces[k] for k in keep], [members[k] for k in keep], [flags[k] for k in keep]


def _is_attachment(obj):
    return bool(getattr(obj, "is_attachment", False))


def _frame_samples(frame, count=9):
    """Points spread in the frame (largest polygon of `frame`): a `count` x `count` grid of its bounding rectangle,
    reduced to what is inside the frame (it may be rotated).

    Args:
        frame: polygons of the image frame.
        count: grid size.

    Returns:
        (points, outline), or ([], None).
    """
    polys = [p for p in frame if len(p) >= 3]
    if not polys:
        return [], None
    outline = max(polys, key=vo.polygon_area)
    x0, y0, x1, y1 = ng.bounds_of([outline])
    points = [(x0 + (x1 - x0) * (i + 0.5) / count, y0 + (y1 - y0) * (j + 0.5) / count)
              for i in range(count) for j in range(count)]
    return [pt for pt in points if vo.point_in_polygon(pt[0], pt[1], outline)], outline


def _owner_piece(frame, pieces, flags):
    """Index of the cutting part carrying the image whose frame is `frame`, or None: the one whose material (its
    cutting contours, even-odd rule: a hole is not material) covers the most points of the frame.

    Args:
        frame: polygons of the image frame.
        pieces: contours of each part.
        flags: cutting flags of each part.

    Returns:
        The part index, or None.
    """
    samples, _ = _frame_samples(frame)
    if not samples:
        return None
    best, best_hits = None, 0
    for k, (piece, piece_flags) in enumerate(zip(pieces, flags)):
        cut = [p for p, f in zip(piece, piece_flags) if f and len(p) >= 3]
        if not cut:
            continue
        x0, y0, x1, y1 = ng.bounds_of(cut)
        hits = sum(1 for x, y in samples if x0 <= x <= x1 and y0 <= y <= y1
                   and sum(1 for poly in cut if vo.point_in_polygon(x, y, poly)) % 2 == 1)
        if hits > best_hits:
            best, best_hits = k, hits
    return best


def _inside_frame(polys, frame):
    """True if all the sample points of `polys` are within the frame of the image."""
    _, outline = _frame_samples(frame)
    if outline is None:
        return False
    points = [pt for poly in polys for pt in vo._samples(poly, 4)][:12]
    return bool(points) and all(vo.point_in_polygon(x, y, outline) for x, y in points)


def apply_result(members, result):
    """Move and rotate each placed group, as one block (positions written into the objects).

    The transformation of an object is: translation (x, y), then rotation, then scale. Rotating a group by
    `angle` around its pivot therefore amounts to rotating the position of each object around the pivot, and
    adding `angle` to its own rotation. Return the list of moved objects.

    Args:
        members: objects of each part.
        result: `NestResult`.

    Returns:
        The moved objects.
    """
    moved = []
    for placement in result.placements:
        for obj in members[placement.index]:
            x, y = placement.apply((obj.x_mm, obj.y_mm))
            obj.x_mm, obj.y_mm = x, y
            obj.rotation_deg = (obj.rotation_deg + placement.angle) % 360.0
            moved.append(obj)
    return moved
