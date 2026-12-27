"""Geometry of the canvas guides, without Qt. A guide is ("h", y), ("v", x) (format of saved projects) or ("a", x,
y, angle°): an inclined line through (x, y) mm. Guides live in VectorDocument.guides; the canvas draws them
(ui/vector_editor/guides.py) and snaps the drawing to them.
"""
import math


def normalized(entry):
    """Readable guide taken from a project or an input, or None. A guide inclined at 0° or 90° becomes horizontal or
    vertical again.

    Args:
        entry: sequence such as ("h", y), ("v", x) or ("a", x, y, angle).

    Returns:
        The guide tuple, or None.
    """
    try:
        kind = str(entry[0])
        if kind in ("h", "v") and len(entry) == 2:
            return kind, float(entry[1])
        if kind == "a" and len(entry) == 4:
            return from_angle(float(entry[1]), float(entry[2]), float(entry[3]))
    except (TypeError, ValueError, IndexError):
        pass
    return None


def from_angle(x, y, angle_deg):
    """Guide through (x, y) mm at `angle_deg` (0: horizontal, 90: vertical, counterclockwise).

    Args:
        x: X of a point of the guide in mm.
        y: its Y.
        angle_deg: angle in degrees.

    Returns:
        ("h", y), ("v", x) or ("a", x, y, angle).
    """
    angle = angle_deg % 180.0
    if abs(angle) < 1e-9:
        return "h", y
    if abs(angle - 90.0) < 1e-9:
        return "v", x
    return "a", x, y, angle


def as_angle(guide):
    """(x, y, angle°) of a guide, for the input window (a horizontal or vertical guide passes through 0 on the other
    axis).

    Args:
        guide: guide tuple.

    Returns:
        (x, y, angle).
    """
    if guide[0] == "h":
        return 0.0, guide[1], 0.0
    if guide[0] == "v":
        return guide[1], 0.0, 90.0
    return guide[1], guide[2], guide[3]


def _point_direction(guide):
    if guide[0] == "h":
        return (0.0, guide[1]), (1.0, 0.0)
    if guide[0] == "v":
        return (guide[1], 0.0), (0.0, 1.0)
    angle = math.radians(guide[3])
    return (guide[1], guide[2]), (math.cos(angle), math.sin(angle))


def project(guide, pos):
    """(point of the guide closest to `pos` (mm), distance in mm).

    Args:
        guide: guide tuple.
        pos: (x, y) in mm.

    Returns:
        ((x, y), distance).
    """
    (px, py), (dx, dy) = _point_direction(guide)
    t = (pos[0] - px) * dx + (pos[1] - py) * dy
    foot = (px + t * dx, py + t * dy)
    return foot, math.hypot(pos[0] - foot[0], pos[1] - foot[1])


def moved_to(guide, pos):
    """The guide moved parallel to itself to go through `pos` (mm).

    Args:
        guide: guide tuple.
        pos: (x, y) in mm.

    Returns:
        The new guide.
    """
    if guide[0] == "h":
        return "h", pos[1]
    if guide[0] == "v":
        return "v", pos[0]
    return "a", pos[0], pos[1], guide[3]


def segment_in(guide, left, bottom, right, top):
    """Ends ((x1, y1), (x2, y2)) mm of the guide within the given rectangle (mm, Y upwards), or None.

    Args:
        guide: guide tuple.
        left: left of the rectangle.
        bottom: its bottom.
        right: its right.
        top: its top.

    Returns:
        ((x1, y1), (x2, y2)), long enough to cross the rectangle.
    """
    _point, (dx, dy) = _point_direction(guide)
    span = math.hypot(right - left, top - bottom) * 2
    # Centered on the foot of the rectangle center: the segment covers the whole rectangle.
    (cx, cy), _d = project(guide, ((left + right) / 2, (bottom + top) / 2))
    return (cx - dx * span, cy - dy * span), (cx + dx * span, cy + dy * span)
