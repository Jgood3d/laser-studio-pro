"""Ready made shapes of the editor, without Qt: clearance holes for metric screws, concentric circles, contour of a
notched rectangle (assembly fingers of a box). Coordinates in mm.

    SCREW_HOLES["M3"]                        # 3.4: clearance hole, medium series (ISO 273)
    notched_rectangle(80, 50, 10, 3)        # [(x, y)…] of the closed contour
"""
import math

# Trous de passage, série moyenne (ISO 273) : la vis passe sans forcer.
SCREW_HOLES = {"M2": 2.4, "M2.5": 2.9, "M3": 3.4, "M4": 4.5, "M5": 5.5, "M6": 6.6, "M8": 9.0}
POINT_DIAMETER_MM = 0.5        # « point » : un petit cercle, un repère de perçage brûlé d'un coup


def concentric_sizes(width, height, count, gap):
    """Sizes (width, height) of `count` circles (or ellipses) concentric around a `width` × `height` shape, spaced
    by `gap` mm (positive: outwards); those that would vanish are omitted.

    Args:
        width: width in mm.
        height: height in mm.
        count: number of circles.
        gap: spacing in mm, positive outwards.

    Returns:
        [(width, height), …].
    """
    sizes = []
    for k in range(1, int(count) + 1):
        w, h = width + 2 * gap * k, height + 2 * gap * k
        if w > 0 and h > 0:
            sizes.append((w, h))
    return sizes


def _edge(start, direction, length, finger, depth, inward):
    """Points of a notched side, from `start` along `direction`: an odd number of fingers of a width close to
    `finger`, the hollows sunk by `depth` towards `inward` (the side starts and ends solid).

    Args:
        start: (x, y) of the side.
        direction: unit vector of the side.
        length: length of the side.
        finger: wanted finger width.
        depth: notch depth.
        inward: unit vector towards the inside.

    Returns:
        The points of the side.
    """
    count = max(1, int(length / finger))
    if count % 2 == 0:
        count -= 1
    if count < 3:
        return [start]
    step = length / count
    (x, y), (dx, dy), (nx, ny) = start, direction, inward
    points = [start]
    for k in range(count):
        a, b = (x + dx * step * k, y + dy * step * k), (x + dx * step * (k + 1), y + dy * step * (k + 1))
        if k % 2:                                    # creux : on descend, on longe, on remonte
            points += [(a[0] + nx * depth, a[1] + ny * depth), (b[0] + nx * depth, b[1] + ny * depth), b]
        elif k < count - 1:
            points.append(b)
    return points


def notched_rectangle(width, height, finger, depth):
    """Closed contour [(x, y)…] of a `width` × `height` rectangle (bottom left corner at 0, 0) each side of which
    carries notches of `depth` mm (the thickness of the material) about every `finger` mm, to interlock with a
    neighbouring panel. A side too short for three fingers stays straight.

    Args:
        width: width in mm.
        height: height in mm.
        finger: wanted finger width.
        depth: notch depth in mm.

    Returns:
        The list of points.
    """
    finger = max(finger, depth, 0.5)
    sides = (((0.0, 0.0), (1.0, 0.0), (0.0, 1.0), width), ((width, 0.0), (0.0, 1.0), (-1.0, 0.0), height),
             ((width, height), (-1.0, 0.0), (0.0, -1.0), width), ((0.0, height), (0.0, -1.0), (1.0, 0.0), height))
    points = []
    for start, direction, inward, length in sides:
        points += _edge(start, direction, length, finger, depth, inward)
    clean = []
    for p in points:
        if not clean or math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 1e-9:
            clean.append(p)
    return clean
