"""Modifier keys, the same for all tools (like Inkscape, Illustrator, Figma):

- Shift constrains: square, circle, angle in ANGLE_STEP steps, move along a single axis;
- Alt starts from the centre (rectangle, ellipse) or an edge (circle, polygon), and duplicates when moving;
- Ctrl cuts snapping (ends and grid) for the time of the gesture; Ctrl or Shift + click adds to the selection.

They are read again at each mouse move: pressing or releasing during a gesture changes the preview.
"""
import math

from PyQt6.QtCore import QPointF, Qt

# shortcut: pas fixe ; à mettre dans les préférences de l'éditeur si on le demande.
ANGLE_STEP = 15.0


def shift(event):
    """True if Shift is held."""
    return bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier)


def alt(event):
    """True if Alt is held."""
    return bool(event.modifiers() & Qt.KeyboardModifier.AltModifier)


def ctrl(event):
    """True if Ctrl is held."""
    return bool(event.modifiers() & Qt.KeyboardModifier.ControlModifier)


def snap_angle(start, end, step_deg=ANGLE_STEP):
    """`end` rotated around `start` to the closest multiple of `step_deg`, at the same distance."""
    dx, dy = end.x() - start.x(), end.y() - start.y()
    length = math.hypot(dx, dy)
    if length == 0:
        return QPointF(end)
    step = math.radians(step_deg)
    angle = round(math.atan2(dy, dx) / step) * step
    return QPointF(start.x() + length * math.cos(angle), start.y() + length * math.sin(angle))


def along_axis(dx, dy):
    """Move (dx, dy) brought back to the axis where it is largest (Shift during a move)."""
    return (dx, 0.0) if abs(dx) >= abs(dy) else (0.0, dy)
