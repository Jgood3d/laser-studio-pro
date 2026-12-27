"""Keyboard shortcuts of the canvas, translated into intents: editor command ("undo", "group"…), zoom, fine move
from the keyboard. The canvas asks for the translation, the controller executes (command_requested,
nudge_requested).

    command = key_command(event)            # "copy", "delete"… or None
    list_forwards(event)                    # key the object list leaves to the canvas
    zoom_direction(event)                   # +1, -1 or 0
    arrow_nudge(event)                      # (dx, dy, shift, alt) or None
    command_shortcut("group")               # "Ctrl+G"
    with_shortcut("Grouper", "group")       # "Grouper (Ctrl+G)": tooltip of the button
"""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QKeySequence

from laser_studio.i18n import tr

# Standard shortcuts of the platform (Ctrl+Z, Ctrl+Y or Ctrl+Shift+Z…) and their command.
STANDARD_COMMANDS = (
    (QKeySequence.StandardKey.Undo, "undo"),
    (QKeySequence.StandardKey.Redo, "redo"),
    (QKeySequence.StandardKey.Copy, "copy"),
    (QKeySequence.StandardKey.Paste, "paste"),
)
# Ctrl + key, and key alone.
# Ctrl+L: simplify the path, as in Inkscape.
# Cut is not in STANDARD_COMMANDS: the platform adds Shift+Del to it, which already deletes without copying.
# Ctrl+0 (whole bed): on AZERTY, the 0 key without Shift is "à".
CONTROL_COMMANDS = {Qt.Key.Key_G: "group", Qt.Key.Key_D: "duplicate", Qt.Key.Key_I: "select_invert",
                    Qt.Key.Key_L: "simplify", Qt.Key.Key_X: "cut", Qt.Key.Key_0: "zoom_plate",
                    Qt.Key.Key_Agrave: "zoom_plate"}
# Ctrl+Shift: paste in place; Ctrl+Shift+M and Ctrl+Shift+C (convert to path): Inkscape; Ctrl+Shift+0: the top
# row 0 on AZERTY.
CONTROL_SHIFT_COMMANDS = {Qt.Key.Key_V: "paste_in_place", Qt.Key.Key_M: "transform", Qt.Key.Key_G: "ungroup",
                          Qt.Key.Key_C: "to_path", Qt.Key.Key_0: "zoom_plate"}
# Ctrl+Alt + arrow: align on an edge; Ctrl+Alt+C: centre (Alt + arrow alone stays the small step).
CONTROL_ALT_COMMANDS = {Qt.Key.Key_Left: "align_left", Qt.Key.Key_Right: "align_right", Qt.Key.Key_Up: "align_top",
                        Qt.Key.Key_Down: "align_bottom", Qt.Key.Key_C: "align_center"}
PLAIN_COMMANDS = {Qt.Key.Key_Delete: "delete", Qt.Key.Key_Backspace: "delete"}
# Stacking order, as Inkscape: Home to the very top, End to the very bottom, Page Up / Down one step.
ORDER_COMMANDS = {Qt.Key.Key_Home: "raise_top", Qt.Key.Key_End: "lower_bottom", Qt.Key.Key_PageUp: "raise",
                  Qt.Key.Key_PageDown: "lower"}
# Shift + letter (letters alone choose the tools): mirrors, quarter turn.
SHIFT_COMMANDS = {Qt.Key.Key_H: "mirror_h", Qt.Key.Key_V: "mirror_v", Qt.Key.Key_R: "rotate"}
# Letter alone, outside tools: X switches the selection to construction line (as Fusion).
LETTER_COMMANDS = {Qt.Key.Key_X: "construction"}
# Alt + sign: boolean operations (as LightBurn; Ctrl++ and Ctrl+- stay the zoom). "^" is a dead
# key on AZERTY: the dead key counts too.
ALT_COMMANDS = {Qt.Key.Key_Plus: "union", Qt.Key.Key_Minus: "difference", Qt.Key.Key_Asterisk: "intersection",
                Qt.Key.Key_AsciiCircum: "exclusion", Qt.Key.Key_Dead_Circumflex: "exclusion",
                Qt.Key.Key_Slash: "divide"}
# Ctrl+) and Ctrl+(: grow and shrink the outline (as Inkscape). Shift allowed: "(" and ")" require it on
# QWERTY (Shift+9, Shift+0), not on AZERTY (keys 5 and °); Qt gives the parenthesis in both cases.
PAREN_COMMANDS = {Qt.Key.Key_ParenRight: "outline_grow", Qt.Key.Key_ParenLeft: "outline_shrink"}
# 4: frame all the parts (Inkscape's "Zoom drawing"). On AZERTY, the top row 4 key gives "'" without Shift and
# "4" with it: both count, like the 4 of the numeric keypad.
FIT_KEYS = (Qt.Key.Key_4, Qt.Key.Key_Apostrophe)
# Typed character, whatever the keyboard layout ("[" requires AltGr on AZERTY): rotation by steps.
TEXT_COMMANDS = {"[": "rotate_step_ccw", "]": "rotate_step_cw"}
# Arrows: direction of the fine move (machine frame, Y up).
ARROWS = {Qt.Key.Key_Left: (-1, 0), Qt.Key.Key_Right: (1, 0), Qt.Key.Key_Up: (0, 1), Qt.Key.Key_Down: (0, -1)}
ZOOM_IN_KEYS = (Qt.Key.Key_Plus, Qt.Key.Key_Equal)   # Ctrl+=: "+" is on the "=" key on QWERTY
ZOOM_OUT_KEYS = (Qt.Key.Key_Minus,)
# One letter per tool, without modifier (as Inkscape and Fusion); "select": the arrow.
TOOL_KEYS = {Qt.Key.Key_V: "select", Qt.Key.Key_N: "nodes", Qt.Key.Key_R: "rect", Qt.Key.Key_P: "polygon",
             Qt.Key.Key_C: "circle", Qt.Key.Key_E: "ellipse", Qt.Key.Key_L: "polyline", Qt.Key.Key_B: "bezier",
             Qt.Key.Key_M: "measure", Qt.Key.Key_K: "trim", Qt.Key.Key_S: "scissors"}
TEXT_KEY = Qt.Key.Key_T


def _control(event):
    return bool(event.modifiers() & Qt.KeyboardModifier.ControlModifier)


def is_control(event):
    """True with Ctrl without Alt (AltGr, under Windows, is Ctrl+Alt: it types a character).

    Args:
        event: Qt key event.

    Returns:
        True with Ctrl and without Alt.
    """
    return _control(event) and not event.modifiers() & Qt.KeyboardModifier.AltModifier


def _only(event, *wanted):
    """True if the modifiers of `event` are exactly `wanted` (keypad aside)."""
    expected = Qt.KeyboardModifier.NoModifier
    for modifier in wanted:
        expected |= modifier
    return event.modifiers() & ~Qt.KeyboardModifier.KeypadModifier == expected


def key_command(event):
    """Editor command of a keyboard shortcut, or None.

    Args:
        event: Qt key event.

    Returns:
        The name of the editor command, or None.
    """
    control, alt, shift = (Qt.KeyboardModifier.ControlModifier, Qt.KeyboardModifier.AltModifier,
                           Qt.KeyboardModifier.ShiftModifier)
    if is_control(event) and event.key() in PAREN_COMMANDS:
        return PAREN_COMMANDS[event.key()]
    if event.key() in FIT_KEYS and not event.modifiers() & (control | alt):
        return "zoom_fit"
    if _only(event, control, shift) and event.key() in CONTROL_SHIFT_COMMANDS:
        return CONTROL_SHIFT_COMMANDS[event.key()]
    if _only(event, control, alt) and event.key() in CONTROL_ALT_COMMANDS:
        return CONTROL_ALT_COMMANDS[event.key()]
    if _only(event) and event.key() in ORDER_COMMANDS:
        return ORDER_COMMANDS[event.key()]
    for sequence, command in STANDARD_COMMANDS:
        if event.matches(sequence):
            return command
    if _only(event, control) and event.key() in CONTROL_COMMANDS:     # exactly: Ctrl+Shift+G is not Ctrl+G
        return CONTROL_COMMANDS[event.key()]
    alt = event.modifiers() & Qt.KeyboardModifier.AltModifier
    if alt and not _control(event) and event.key() in ALT_COMMANDS:     # Shift allowed: "+" on AZERTY
        return ALT_COMMANDS[event.key()]
    if event.text() in TEXT_COMMANDS:
        return TEXT_COMMANDS[event.text()]
    plain = event.modifiers() & ~Qt.KeyboardModifier.KeypadModifier == Qt.KeyboardModifier.NoModifier
    if plain and event.key() in LETTER_COMMANDS:
        return LETTER_COMMANDS[event.key()]
    shift_only = event.modifiers() & ~Qt.KeyboardModifier.KeypadModifier == Qt.KeyboardModifier.ShiftModifier
    if shift_only and event.key() in SHIFT_COMMANDS:
        return SHIFT_COMMANDS[event.key()]
    return PLAIN_COMMANDS.get(event.key())


def list_forwards(event):
    """Key the object list leaves to the canvas: a command or a zoom with Ctrl or Alt, and Delete. The others stay
    with it (arrows, Home and End, Ctrl+A, letters searching a name).

    Args:
        event: Qt key event.

    Returns:
        True if the object list leaves the key to the canvas.
    """
    modified = event.modifiers() & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier)
    return bool(event.key() in PLAIN_COMMANDS or modified and (key_command(event) or zoom_direction(event)))


def command_shortcut(command):
    """Shortcut of the command or tool `command` as the platform shows it ("Ctrl+G", "Del"…), or "": the tooltip of
    the button shows it, from the same table as the keyboard.

    Args:
        command: name of a command or tool.

    Returns:
        The shortcut as the platform writes it, or "".
    """
    sequences = [QKeySequence(standard) for standard, name in STANDARD_COMMANDS if name == command]
    sequences += [QKeySequence(Qt.KeyboardModifier.ControlModifier.value | key.value)
                  for key, name in CONTROL_COMMANDS.items() if name == command]
    sequences += [QKeySequence(Qt.KeyboardModifier.ShiftModifier.value | key.value)
                  for key, name in SHIFT_COMMANDS.items() if name == command]
    sequences += [QKeySequence(Qt.KeyboardModifier.AltModifier.value | key.value)
                  for key, name in ALT_COMMANDS.items() if name == command]
    control_shift = Qt.KeyboardModifier.ControlModifier.value | Qt.KeyboardModifier.ShiftModifier.value
    sequences += [QKeySequence(control_shift | key.value) for key, name in CONTROL_SHIFT_COMMANDS.items()
                  if name == command]
    control_alt = Qt.KeyboardModifier.ControlModifier.value | Qt.KeyboardModifier.AltModifier.value
    sequences += [QKeySequence(control_alt | key.value) for key, name in CONTROL_ALT_COMMANDS.items()
                  if name == command]
    sequences += [QKeySequence(Qt.KeyboardModifier.ControlModifier.value | key.value)
                  for key, name in PAREN_COMMANDS.items() if name == command]
    sequences += [QKeySequence(FIT_KEYS[0].value)] if command == "zoom_fit" else []
    sequences += [QKeySequence(key.value) for key, name in ORDER_COMMANDS.items() if name == command]
    sequences += [QKeySequence(text) for text, name in TEXT_COMMANDS.items() if name == command]
    sequences += [QKeySequence(key.value) for key, name in LETTER_COMMANDS.items() if name == command]
    sequences += [QKeySequence(key.value) for key, name in (*TOOL_KEYS.items(), (TEXT_KEY, "text")) if name == command]
    if command in PLAIN_COMMANDS.values():
        return tr("keys.delete")                                  # Qt would write "Del" in all languages
    sequences += {"zoom_in": [QKeySequence(QKeySequence.StandardKey.ZoomIn)],
                  "zoom_out": [QKeySequence(QKeySequence.StandardKey.ZoomOut)]}.get(command, [])
    return sequences[0].toString(QKeySequence.SequenceFormat.NativeText) if sequences else ""


def with_shortcut(tooltip, command):
    """Tooltip `tooltip` followed by the shortcut of `command` in brackets, if it has one and does not already give
    it.

    Args:
        tooltip: text of the tooltip.
        command: command name, or None.

    Returns:
        The tooltip followed by the shortcut in brackets when there is one.
    """
    shortcut = command_shortcut(command) if command else ""
    if shortcut and f"({shortcut})" not in tooltip:
        return f"{tooltip} ({shortcut})"
    return tooltip


def zoom_direction(event):
    """+1 for Ctrl++ (or Ctrl+=), -1 for Ctrl+-, on the top row or the keypad; 0 otherwise.

    Args:
        event: Qt key event.

    Returns:
        +1 to zoom in, -1 to zoom out, 0 for another key.
    """
    if event.matches(QKeySequence.StandardKey.ZoomIn):
        return 1
    if event.matches(QKeySequence.StandardKey.ZoomOut):
        return -1
    if _control(event):
        if event.key() in ZOOM_IN_KEYS:
            return 1
        if event.key() in ZOOM_OUT_KEYS:
            return -1
    return 0


def tool_key(event):
    """Tool chosen by its letter ("select", "rect"…), "text" for T, or None (other key, or with a modifier: Ctrl+C
    stays "copy").

    Args:
        event: Qt key event.

    Returns:
        The name of the tool chosen by the letter, or None.
    """
    if event.modifiers() & ~Qt.KeyboardModifier.KeypadModifier != Qt.KeyboardModifier.NoModifier:
        return None
    if event.key() == TEXT_KEY:
        return "text"
    return TOOL_KEYS.get(event.key())


def arrow_nudge(event):
    """Arrow: (dx, dy, Shift pressed, Alt pressed) of the fine move, or None for another key.

    Args:
        event: Qt key event.

    Returns:
        The tuple (dx, dy, Shift pressed, Alt pressed), or None for another key.
    """
    direction = ARROWS.get(event.key())
    if direction is None:
        return None
    modifiers = event.modifiers()
    return (*direction, bool(modifiers & Qt.KeyboardModifier.ShiftModifier),
            bool(modifiers & Qt.KeyboardModifier.AltModifier))
