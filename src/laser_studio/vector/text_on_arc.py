"""Text on a circular arc: position and rotation of each letter (without Qt).

Coordinates: mathematical, Y upwards, centre of the circle at (0, 0). Angles are in degrees, measured from the X
axis counterclockwise (90 = top, 270 = bottom).

Two layouts:
- outside: the text is placed on top of the circle, the top of the letters outwards, read clockwise (top legend
  of a medal);
- inside: the top of the letters is turned towards the centre, read left to right at the bottom of the circle
  (bottom legend of a medal).
In both cases, the baseline of the text follows the circle of radius `radius_mm`.
"""
import math

DEFAULT_CENTER_OUTSIDE = 90.0
DEFAULT_CENTER_INSIDE = 270.0


def _wrap_deg(angle):
    """Bring an angle into ]-180, 180] (a letter at 352° is at -8°)."""
    wrapped = (angle + 180.0) % 360.0 - 180.0
    return 180.0 if wrapped == -180.0 else wrapped


def default_center_deg(inside):
    """Angle where the text is centred by default: at the top (outside) or at the bottom (inside).

    Args:
        inside: text inside the circle.

    Returns:
        The angle in degrees.
    """
    return DEFAULT_CENTER_INSIDE if inside else DEFAULT_CENTER_OUTSIDE


def text_length(advances_mm, spacing_mm=0.0):
    """Length of the text on the baseline: widths of the letters plus the spacing between them.

    Args:
        advances_mm: width of each letter.
        spacing_mm: spacing between letters.

    Returns:
        The length in mm.
    """
    if not advances_mm:
        return 0.0
    return float(sum(advances_mm)) + spacing_mm * (len(advances_mm) - 1)


def arc_placements(advances_mm, radius_mm, center_deg=None, inside=False, spacing_mm=0.0):
    """For each letter: (x, y, rotation_deg).

    (x, y) is the middle of its baseline, placed on the circle; rotation_deg is the rotation to apply to the
    letter (drawn left to right, baseline on the X axis, centred on its origin). The whole text is centred on
    `center_deg`.

    Args:
        advances_mm: width of each letter.
        radius_mm: radius.
        center_deg: angle of the middle, or None.
        inside: text inside the circle.
        spacing_mm: spacing between letters.

    Returns:
        [(x, y, rotation_deg), …].

    Raises:
        ValueError: non positive radius.
    """
    if radius_mm <= 0:
        raise ValueError("radius")
    if center_deg is None:
        center_deg = default_center_deg(inside)
    total = text_length(advances_mm, spacing_mm)
    sign = 1.0 if inside else -1.0
    placements = []
    cursor = 0.0
    for adv in advances_mm:
        s = cursor + adv / 2.0 - total / 2.0
        theta = center_deg + sign * math.degrees(s / radius_mm)
        rad = math.radians(theta)
        rotation = _wrap_deg(theta + 90.0 if inside else theta - 90.0)
        placements.append((radius_mm * math.cos(rad), radius_mm * math.sin(rad), rotation))
        cursor += adv + spacing_mm
    return placements
