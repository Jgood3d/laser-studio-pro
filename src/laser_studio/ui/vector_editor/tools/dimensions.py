"""Dimensions typed while drawing, as in Fusion: after the first point, typing a number fills the active dimension,
Tab (or "x") moves to the next, Enter applies. A typed dimension is locked: the mouse only changes the others.
Values accept units ("2.5cm", "1in", "30°") and calculations ("30/2", "10+3"); the comma counts as the dot.

    field = DimensionInput(["width", "height"])
    field.type("3"); field.type("0"); field.tab()
    field.values([12.0, 8.0])          # [30.0, 8.0]: the typed width, the height of the cursor

DimensionLabel shows the dimensions beside the cursor, at a constant size on screen.
"""
import ast
import math
import operator
import re

from PyQt6.QtGui import QBrush, QColor
from PyQt6.QtWidgets import QGraphicsSimpleTextItem

from laser_studio.i18n import tr

UNITS = {"mm": 1.0, "cm": 10.0, "m": 1000.0, "in": 25.4, "°": 1.0}
_NUMBER = re.compile(r"(\d+(?:\.\d*)?|\.\d+)\s*(mm|cm|in|m|°)?")
_ALLOWED = set("0123456789.,+-*/() cmin°")
_OPERATORS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}
# Unité affichée de chaque cote.
ANGLES = ("angle",)


def _evaluate(node):
    if isinstance(node, ast.Expression):
        return _evaluate(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.BinOp) and type(node.op) in _OPERATORS:
        return _OPERATORS[type(node.op)](_evaluate(node.left), _evaluate(node.right))
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        value = _evaluate(node.operand)
        return -value if isinstance(node.op, ast.USub) else value
    raise ValueError("expression refusée")


def parse_value(text):
    """Value of a typed dimension, in mm (or in degrees), or None if it cannot be read yet ("30/").

    Args:
        text: typed expression, with units and calculations ; decimal comma accepted.

    Returns:
        The value in mm (or degrees), or None if it cannot be read yet.
    """
    text = (text or "").strip().lower().replace(",", ".")
    if not text or not set(text) <= _ALLOWED:
        return None
    expression = _NUMBER.sub(lambda m: f"({m.group(1)}*{UNITS[m.group(2) or 'mm']})", text)
    if re.search(r"[a-z°]", expression):
        return None                                      # une unité inconnue, ou des lettres seules
    try:
        return _evaluate(ast.parse(expression, mode="eval"))
    except (SyntaxError, ValueError, ZeroDivisionError):
        return None


class DimensionInput:
    """The dimensions of a step of a drawing: `names` ("width", "height", "radius", "length", "angle", "depth"), the
    typed text of each and the active dimension.
    """

    def __init__(self, names=()):
        self.reset(names)

    def reset(self, names=None):
        """Forget the typed texts, with new dimension names if given.

        Args:
            names: new dimension names, None to keep them.
        """
        if names is not None:
            self.names = list(names)
        self.texts = [""] * len(self.names)
        self.active = 0

    def typed(self):
        """True if something has been typed.

        Returns:
            True if something has been typed in any dimension.
        """
        return any(self.texts)

    def type(self, char):
        """A typed character; "x" or Tab move to the next dimension. False if it is of no use for a dimension.

        Args:
            char: typed character ; "x" or Tab move to the next dimension.

        Returns:
            False if the character is of no use for a dimension.
        """
        if not self.names:
            return False
        if char in ("x", "X", "\t"):
            self.tab()
            return True
        if char not in _ALLOWED or char == " ":
            return False
        self.texts[self.active] += char
        return True

    def tab(self, back=False):
        """Make the next dimension active (the previous one with `back`).

        Args:
            back: True goes to the previous dimension.
        """
        if self.names:
            self.active = (self.active + (-1 if back else 1)) % len(self.names)

    def backspace(self):
        """Remove the last typed character (of the active dimension, otherwise of the previous one). False if there
        is nothing.

        Returns:
            False if there was nothing to remove.
        """
        if not self.typed():
            return False
        if not self.texts[self.active]:
            self.active = max(i for i, text in enumerate(self.texts) if text)
        self.texts[self.active] = self.texts[self.active][:-1]
        return True

    def value(self, index):
        """Typed value of the dimension `index`, or None (nothing typed, or unreadable).

        Args:
            index: index of the dimension.

        Returns:
            The typed value, or None if nothing typed or unreadable.
        """
        return parse_value(self.texts[index]) if index < len(self.texts) else None

    def values(self, live):
        """The dimensions to apply: each typed value, otherwise that of the cursor (`live`).

        Args:
            live: values given by the cursor, one per dimension.

        Returns:
            The list of values to apply, the typed ones taking precedence.
        """
        result = []
        for i, current in enumerate(live):
            typed = self.value(i)
            result.append(current if typed is None else typed)
        return result

    def display(self, live):
        """Text of the dimensions: "Width 30 mm   [Height 12.5▏] mm", the active one between square brackets.

        Args:
            live: values given by the cursor, shown where nothing is typed.

        Returns:
            The text of the dimensions, the active one between square brackets.
        """
        parts = []
        for i, name in enumerate(self.names):
            unit = "°" if name in ANGLES else " mm"
            shown = self.texts[i] or (f"{live[i]:.1f}" if i < len(live) and live[i] is not None else "")
            part = f"{tr('cote.' + name)} {shown}{unit}"
            parts.append(f"[{part}]" if i == self.active else part)
        return "   ".join(parts)


def polar_target(canvas, start, cursor, fields):
    """Point at the end of a segment from `start` (scene): length and angle typed in `fields` ("length", "angle", in
    mm and degrees, trigonometric direction), otherwise those of the cursor. Return (point, [length, angle] of
    the cursor).

    Args:
        canvas: vector canvas.
        start: start of the segment, scene point.
        cursor: cursor, scene point.
        fields: DimensionInput with "length" and "angle".

    Returns:
        The pair (end point in the scene, [length in mm, angle in degrees] of the cursor).
    """
    sx, sy = canvas.scene_to_mm(start)
    cx, cy = canvas.scene_to_mm(cursor)
    live = [math.hypot(cx - sx, cy - sy), math.degrees(math.atan2(cy - sy, cx - sx))]
    if not fields.typed():
        return cursor, live
    length, angle = fields.values(live)
    t = math.radians(angle)
    return canvas.mm_to_scene(sx + abs(length) * math.cos(t), sy + abs(length) * math.sin(t)), live


class DimensionLabel:
    """Text of the dimensions shown beside the cursor, at a constant size on screen. `canvas`: VectorCanvasView."""

    OFFSET_PX = 16

    def __init__(self, canvas):
        self.canvas = canvas
        self.item = None

    def show(self, scene_pos, text):
        """Show `text` beside `scene_pos`.

        Args:
            scene_pos: scene point beside which the label goes.
            text: text to show.
        """
        if self.item is None:
            self.item = QGraphicsSimpleTextItem()
            self.item.setBrush(QBrush(QColor("#ffcc66")))
            self.item.setZValue(1600)
            self.canvas.scene_obj.addItem(self.item)
        scale = max(abs(self.canvas.transform().m11()), 0.01)
        self.item.setScale(1.0 / scale)
        self.item.setText(text)
        offset = self.OFFSET_PX / scale
        self.item.setPos(scene_pos.x() + offset, scene_pos.y() + offset)
        self.item.setVisible(True)

    def hide(self):
        """Remove the label."""
        if self.item is not None:
            try:
                self.canvas.scene_obj.removeItem(self.item)
            except RuntimeError:
                pass
            self.item = None
