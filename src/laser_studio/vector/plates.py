"""Spread of the parts of a drawing over several beds ("plates"), when it is larger than the machine bed. Qt only for
the outlines of the objects (nesting_apply); no canvas: controllers/plates.py shows the result.

    plan = plan_plates(objects, bed_w, bed_h, is_cut=..., margin_x=2.5, obstacles=[...])
    plan.plates          # [[objects of the current bed], [objects of the next one], …]
    plan.oversized       # [(width, height)] of the parts larger than the bed: nothing is spread then

The objects given are never modified: the plan works on copies, so that the user can still refuse it. A plain group
(the "Cut" and "Engrave" groups of a library model) is opened; each part (outline, holes and engravings) stays whole
and comes back as one group.
"""
from dataclasses import dataclass, field

from laser_studio.models.vector_objects import GroupObject, VectorObject
from laser_studio.vector import nesting
from laser_studio.vector.nesting_apply import apply_result, build_pieces_with_flags

SPACING_MM = 2.0             # gap between two parts
MAX_CELLS = 600              # grid cells on the long side of the bed: a big bed is computed on a coarser grid
TOUCH_MM = 0.05              # open lines closer than this belong to the same part
_EPS = 1e-6


@dataclass
class PlatePlan:
    """Parts spread over the beds. `plates[0]` goes with the obstacles (objects already on the current bed); it may be
    empty when nothing fits between them.
    """
    plates: list = field(default_factory=list)
    oversized: list = field(default_factory=list)      # (width, height) in mm of the parts larger than the bed
    pieces: int = 0


def _flat_copies(objects):
    """Copies of `objects`, plain groups opened (boolean groups and shapes stay whole)."""
    flat = []
    for obj in objects:
        copy = VectorObject.from_dict(obj.to_dict())
        flat.extend(_opened(copy))
    return flat


def _opened(obj):
    if isinstance(obj, GroupObject) and not obj.is_boolean():
        return [leaf for child in obj.released_children() for leaf in _opened(child)]
    return [obj]


def _is_open(poly):
    return len(poly) < 3 or abs(poly[0][0] - poly[-1][0]) > TOUCH_MM or abs(poly[0][1] - poly[-1][1]) > TOUCH_MM


def _touch(a, b):
    return (a[0] <= b[2] + TOUCH_MM and b[0] <= a[2] + TOUCH_MM
            and a[1] <= b[3] + TOUCH_MM and b[1] <= a[3] + TOUCH_MM)


def _join_open_lines(pieces, members, flags):
    """A part drawn with separate lines (four sides that are not one outline) must not be taken apart: a piece with an
    open line is joined to those its bounding box touches.
    """
    pieces, members, flags = list(pieces), list(members), list(flags)
    index = 0
    while index < len(pieces):
        if any(_is_open(poly) for poly in pieces[index]):
            box = nesting.bounds_of(pieces[index])
            other = next((k for k in range(len(pieces)) if k != index and pieces[k]
                          and _touch(box, nesting.bounds_of(pieces[k]))), None)
            if other is not None:
                low, high = sorted((index, other))
                for rows in (pieces, members, flags):
                    rows[low] = rows[low] + rows[high]
                    del rows[high]
                index = 0
                continue
        index += 1
    return pieces, members, flags


def _alone(index, polygons, origin, room_w, room_h):
    """Placement of a part alone on a bed, straight or turned by 90°, or None: the grid of the nesting is careful and
    refuses a part exactly as large as the bed.
    """
    x0, y0, x1, y1 = nesting.bounds_of(polygons)
    pivot = ((x0 + x1) / 2.0, (y0 + y1) / 2.0)
    for angle, w, h in ((0.0, x1 - x0, y1 - y0), (90.0, y1 - y0, x1 - x0)):
        if w <= room_w + _EPS and h <= room_h + _EPS:
            return nesting.Placement(index, angle, pivot, origin[0] + w / 2.0 - pivot[0],
                                     origin[1] + h / 2.0 - pivot[1])
    return None


def _spread(pieces, origin, room_w, room_h, angles, obstacles):
    """[placements of each bed], or None if a part fits on no bed."""
    cell = max(1.0, max(room_w, room_h) / MAX_CELLS)
    remaining, beds = list(range(len(pieces))), []
    while remaining:
        blocked = obstacles if not beds else None
        result = nesting.nest([pieces[i] for i in remaining], room_w, room_h, spacing=SPACING_MM, angles=angles,
                              cell=cell, origin=origin, obstacles=blocked)
        placed = result.placements
        for placement in placed:
            placement.index = remaining[placement.index]
        if not placed and not blocked:
            single = next((p for p in (_alone(i, pieces[i], origin, room_w, room_h) for i in remaining) if p), None)
            if single is None:
                return None
            placed = [single]
        beds.append(placed)
        done = {placement.index for placement in placed}
        remaining = [i for i in remaining if i not in done]
    return beds


def plan_plates(objects, bed_w, bed_h, *, is_cut=None, margin_x=0.0, obstacles=None):
    """Spread the parts of `objects` over as few beds as possible. A part is only turned (90°) if that saves a bed.

    Args:
        objects: drawing objects, left untouched.
        bed_w: usable width of the bed in mm.
        bed_h: usable height of the bed in mm.
        is_cut: function telling if an object is cut, None for all.
        margin_x: overscan margin in mm, kept on the left and, if everything still fits, on the right.
        obstacles: outlines already on the current bed.

    Returns:
        The `PlatePlan`.
    """
    leaves = [obj for obj in _flat_copies(objects) if not obj.is_ignored()]
    order = {id(obj): rank for rank, obj in enumerate(leaves)}
    pieces, members, flags = _join_open_lines(*build_pieces_with_flags(leaves, is_cut))
    kept = [k for k, polygons in enumerate(pieces) if polygons]
    pieces, members = [pieces[k] for k in kept], [members[k] for k in kept]
    plan = PlatePlan(pieces=len(pieces))
    if not pieces:
        return plan
    beds = None
    for left, right in dict.fromkeys(((margin_x, margin_x), (margin_x, 0.0), (0.0, 0.0))):
        room = bed_w - left - right
        if room <= 0:
            continue
        tries = [_spread(pieces, (left, 0.0), room, bed_h, nesting.ANGLE_SETS[name], obstacles)
                 for name in ("none", "flip")]
        found = [beds for beds in tries if beds is not None]
        if found:
            beds = min(found, key=len)                         # same number: the first, nothing turned
            break
    if beds is None:
        for polygons in pieces:
            if _alone(0, polygons, (0.0, 0.0), bed_w, bed_h) is None:
                x0, y0, x1, y1 = nesting.bounds_of(polygons)
                plan.oversized.append((x1 - x0, y1 - y0))
        return plan
    for placements in beds:
        apply_result(members, nesting.NestResult(placements=placements))
        plate = []
        for placement in sorted(placements, key=lambda p: p.index):
            parts = sorted(members[placement.index], key=lambda obj: order[id(obj)])
            plate.append(parts[0] if len(parts) == 1 else GroupObject(parts, name=getattr(parts[0], "name", "")))
        plan.plates.append(plate)
    return plan
