"""Circular array in the vector editor: pure logic (without Qt), testable alone.

The selection is copied on a circle (rosette, wheel, ring of holes). The original stays at the top of the circle;
the centre of the circle is below the centre of the selection, at `radius_mm` from it (0: the copies turn around
the centre of the selection). "World" coordinates: Y upwards, positive angles counterclockwise, like
QTransform.rotate on the drawing objects.

    angles = copy_angles(count=8, sweep_deg=360)               # 7 angles: 45, 90, … 315
    center = array_center((10, 10, 30, 20), radius_mm=25)      # (20.0, -10.0)
    x, y = rotate_about((20, 15), center, 45)
"""
import math

MIN_COPIES, MAX_COPIES = 2, 360
FULL_TURN = 360.0
_EPS = 1e-9


def clamp_count(count):
    """Number of items (original included) brought into MIN_COPIES..MAX_COPIES.

    Args:
        count: requested number.

    Returns:
        The bounded number.
    """
    return max(MIN_COPIES, min(int(count), MAX_COPIES))


def copy_angles(count, sweep_deg=FULL_TURN):
    """Angles (degrees) of the items OTHER than the original, which is at 0°. Full turn (360°): the items share the
    turn, the last one is not on the original. Less than a turn: the original is at the start of the arc and the
    last item at its end.

    Args:
        count: items in all, original included.
        sweep_deg: arc covered, in degrees.

    Returns:
        `count` − 1 angles.
    """
    count = clamp_count(count)
    sweep = float(sweep_deg)
    if abs(abs(sweep) - FULL_TURN) <= _EPS:
        step = sweep / count
    else:
        step = sweep / (count - 1)
    return [step * k for k in range(1, count)]


def array_center(bounds, radius_mm):
    """Centre of the circle: below the centre of the rectangle (xmin, ymin, xmax, ymax), at `radius_mm`.

    Args:
        bounds: (xmin, ymin, xmax, ymax) in mm.
        radius_mm: radius; negative values count as 0.

    Returns:
        (x, y).
    """
    xmin, ymin, xmax, ymax = bounds
    return (xmin + xmax) / 2.0, (ymin + ymax) / 2.0 - max(0.0, float(radius_mm))


def rotate_about(point, center, angle_deg):
    """`point` rotated by `angle_deg` around `center`.

    Args:
        point: (x, y).
        center: (x, y) of the rotation.
        angle_deg: angle, counterclockwise.

    Returns:
        (x, y).
    """
    a = math.radians(angle_deg)
    cos_a, sin_a = math.cos(a), math.sin(a)
    dx, dy = point[0] - center[0], point[1] - center[1]
    return center[0] + dx * cos_a - dy * sin_a, center[1] + dx * sin_a + dy * cos_a


def moved_anchor(anchor, own_center, center, angle_deg, rotate_copy=True):
    """New anchor point (x_mm, y_mm) of an object copy whose centre `own_center` goes on the circle. With
    `rotate_copy`, the copy rotates with the circle (its anchor turns around `center`, and the angle of the copy
    increases by `angle_deg`); otherwise it keeps its orientation and only its position changes.

    Args:
        anchor: (x_mm, y_mm) of the original.
        own_center: centre of the object.
        center: centre of the circle.
        angle_deg: angle of the copy.
        rotate_copy: the copy rotates with the circle.

    Returns:
        The new (x_mm, y_mm).
    """
    if rotate_copy:
        return rotate_about(anchor, center, angle_deg)
    new_center = rotate_about(own_center, center, angle_deg)
    return anchor[0] + new_center[0] - own_center[0], anchor[1] + new_center[1] - own_center[1]
