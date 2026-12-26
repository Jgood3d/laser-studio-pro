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

# Raccourcis standard de la plateforme (Ctrl+Z, Ctrl+Y ou Ctrl+Maj+Z…) et leur commande.
STANDARD_COMMANDS = (
    (QKeySequence.StandardKey.Undo, "undo"),
    (QKeySequence.StandardKey.Redo, "redo"),
    (QKeySequence.StandardKey.Copy, "copy"),
    (QKeySequence.StandardKey.Paste, "paste"),
)
# Ctrl + touche, et touche seule.
# Ctrl+L : simplifier le tracé, comme dans Inkscape.
# Couper n'est pas dans STANDARD_COMMANDS : la plateforme y ajoute Maj+Suppr, qui supprime déjà sans rien copier.
# Ctrl+0 (tout le plateau) : en AZERTY, la touche 0 sans Maj est « à ».
CONTROL_COMMANDS = {Qt.Key.Key_G: "group", Qt.Key.Key_D: "duplicate", Qt.Key.Key_I: "select_invert",
                    Qt.Key.Key_L: "simplify", Qt.Key.Key_X: "cut", Qt.Key.Key_0: "zoom_plate",
                    Qt.Key.Key_Agrave: "zoom_plate"}
# Ctrl+Maj : coller sur place ; Ctrl+Maj+M : Inkscape ; Ctrl+Maj+0 : le 0 du haut en AZERTY.
CONTROL_SHIFT_COMMANDS = {Qt.Key.Key_V: "paste_in_place", Qt.Key.Key_M: "transform", Qt.Key.Key_G: "ungroup",
                          Qt.Key.Key_0: "zoom_plate"}
# Ctrl+Alt + flèche : aligner sur un bord ; Ctrl+Alt+C : centrer (Alt + flèche seul reste le petit pas).
CONTROL_ALT_COMMANDS = {Qt.Key.Key_Left: "align_left", Qt.Key.Key_Right: "align_right", Qt.Key.Key_Up: "align_top",
                        Qt.Key.Key_Down: "align_bottom", Qt.Key.Key_C: "align_center"}
PLAIN_COMMANDS = {Qt.Key.Key_Delete: "delete", Qt.Key.Key_Backspace: "delete"}
# Ordre d'empilement, comme Inkscape : Origine tout dessus, Fin tout dessous, Page préc. / suiv. d'un cran.
ORDER_COMMANDS = {Qt.Key.Key_Home: "raise_top", Qt.Key.Key_End: "lower_bottom", Qt.Key.Key_PageUp: "raise",
                  Qt.Key.Key_PageDown: "lower"}
# Maj + lettre (les lettres seules choisissent les outils) : miroirs, quart de tour.
SHIFT_COMMANDS = {Qt.Key.Key_H: "mirror_h", Qt.Key.Key_V: "mirror_v", Qt.Key.Key_R: "rotate"}
# Lettre seule, hors outils : X bascule la sélection en ligne de construction (comme Fusion).
LETTER_COMMANDS = {Qt.Key.Key_X: "construction"}
# Alt + signe : opérations booléennes (comme LightBurn ; Ctrl++ et Ctrl+- restent le zoom). « ^ » est une touche
# morte en AZERTY : la touche morte compte aussi.
ALT_COMMANDS = {Qt.Key.Key_Plus: "union", Qt.Key.Key_Minus: "difference", Qt.Key.Key_Asterisk: "intersection",
                Qt.Key.Key_AsciiCircum: "exclusion", Qt.Key.Key_Dead_Circumflex: "exclusion",
                Qt.Key.Key_Slash: "divide"}
# Ctrl+) et Ctrl+( : agrandir et rétrécir le contour (comme Inkscape). Maj permise : « ( » et « ) » la demandent en
# QWERTY (Maj+9, Maj+0), pas en AZERTY (touches 5 et °) ; Qt donne la parenthèse dans les deux cas.
PAREN_COMMANDS = {Qt.Key.Key_ParenRight: "outline_grow", Qt.Key.Key_ParenLeft: "outline_shrink"}
# 4 : cadrer toutes les pièces (« Zoom dessin » d'Inkscape). En AZERTY, la touche 4 du haut donne « ' » sans Maj et
# « 4 » avec : les deux comptent, comme le 4 du pavé numérique.
FIT_KEYS = (Qt.Key.Key_4, Qt.Key.Key_Apostrophe)
# Caractère tapé, quelle que soit la disposition du clavier (« [ » demande AltGr en AZERTY) : rotation par pas.
TEXT_COMMANDS = {"[": "rotate_step_ccw", "]": "rotate_step_cw"}
# Flèches : direction du déplacement fin (repère machine, Y vers le haut).
ARROWS = {Qt.Key.Key_Left: (-1, 0), Qt.Key.Key_Right: (1, 0), Qt.Key.Key_Up: (0, 1), Qt.Key.Key_Down: (0, -1)}
ZOOM_IN_KEYS = (Qt.Key.Key_Plus, Qt.Key.Key_Equal)   # Ctrl+= : « + » est sur la touche « = » en QWERTY
ZOOM_OUT_KEYS = (Qt.Key.Key_Minus,)
# Une lettre par outil, sans modificateur (comme Inkscape et Fusion) ; « select » : la flèche.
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
    if _only(event, control) and event.key() in CONTROL_COMMANDS:     # exactement : Ctrl+Maj+G n'est pas Ctrl+G
        return CONTROL_COMMANDS[event.key()]
    alt = event.modifiers() & Qt.KeyboardModifier.AltModifier
    if alt and not _control(event) and event.key() in ALT_COMMANDS:     # Maj permise : « + » en AZERTY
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
        return tr("keys.delete")                                  # Qt écrirait « Del » dans toutes les langues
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
