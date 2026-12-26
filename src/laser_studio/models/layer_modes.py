"""Layer modes: language independent codes, without Qt.

Also the reading, without Qt, of the laser command and overscan of a layer (LaserLayer object or to_dict
dictionary): used by the G-Code generation (gcode/ package).

The codes are saved in projects, machine profiles and G-Code comments ("; --- CALQUE 'Name' [cut] --- "), and
compared by the generation. Only their DISPLAY is translated (LAYER_MODE_TR_KEYS).

Up to version 2.5, modes were saved under their French label ("Gravure Remplie" (filled engraving), "Découpe"
(cutting), "Marquage (Contour)" (marking, contour)): normalize_mode() converts them on reading (projects,
profiles, materials, reloaded G-Code).
"""

MODE_FILL = "engrave_fill"     # gravure remplie (balayage)
MODE_CUT = "cut"               # découpe (contour, passes)
MODE_MARK = "mark"             # marquage (contour)
MODE_PERF = "perforate"        # perforation (contour en pointillé : traits séparés de vides)

LAYER_MODES = (MODE_FILL, MODE_CUT, MODE_MARK, MODE_PERF)
# Modes qui ne tracent que le contour : le pas de remplissage n'y sert pas.
CONTOUR_MODES = (MODE_CUT, MODE_MARK, MODE_PERF)

LAYER_MODE_TR_KEYS = {
    MODE_CUT: "layers.mode.cut",
    MODE_FILL: "layers.mode.fill",
    MODE_MARK: "layers.mode.mark",
    MODE_PERF: "layers.mode.perforate",
}

# Anciens libellés enregistrés -> code.
LEGACY_MODE_CODES = {
    "Gravure Remplie": MODE_FILL,
    "Découpe": MODE_CUT,
    "Marquage (Contour)": MODE_MARK,
}


def normalize_mode(value):
    """Code of mode `value`: a code is returned as is, an old French label is converted; any other value is returned
    unchanged (it will be refused by the validation of the layers).

    Args:
        value: mode code or old French label.

    Returns:
        The code, or `value` unchanged.
    """
    if isinstance(value, str):
        return LEGACY_MODE_CODES.get(value, value)
    return value


# Commande laser propre à un calque : "" = celle de Configuration GRBL (réglage global), sinon "M4"
# (puissance dynamique) ou "M3" (puissance constante) pour ce calque seulement.
LAYER_LASER_CMDS = ("", "M4", "M3")


def _layer_value(layer, key, default):
    """Setting `key` of a layer given as an object (LaserLayer) or as a dictionary (to_dict); `default` if the layer
    does not have it (project saved before the setting was added).

    Args:
        layer: `LaserLayer` or dictionary.
        key: setting name.
        default: value if absent.

    Returns:
        The value.
    """
    if isinstance(layer, dict):
        return layer.get(key, default)
    return getattr(layer, key, default)


def layer_overscan_enabled(layer, global_enabled):
    """True if overscan applies to this layer: enabled in GRBL Configuration (`global_enabled`) AND for the layer. A
    layer without this setting (old project) follows the global setting.

    Args:
        layer: `LaserLayer` or dictionary.
        global_enabled: global setting.

    Returns:
        True if overscan applies.
    """
    return bool(global_enabled) and bool(_layer_value(layer, "overscan", True))


def layer_laser_cmd(layer, global_cmd):
    """Laser command ("M4" or "M3") of this layer: its own, otherwise that of GRBL Configuration.

    Args:
        layer: `LaserLayer` or dictionary.
        global_cmd: global command.

    Returns:
        "M3" or "M4".
    """
    cmd = _layer_value(layer, "laser_cmd", "")
    return cmd if cmd in ("M4", "M3") else global_cmd


# Sens de balayage de la gravure remplie : angle (degrés, sens trigonométrique, depuis l'axe X) des lignes de
# balayage. 0 = horizontal (le comportement historique), 90 = vertical, 45 = diagonale montante.
# Les lignes ne sont pas orientées : l'angle est ramené dans [0, 180[.
SCAN_ANGLE_PRESETS = (0.0, 45.0, 90.0, 135.0)


def normalize_scan_angle(value):
    """Scan angle (degrees) brought into [0, 180[; ValueError if `value` is not a finite number.

    Args:
        value: angle in degrees.

    Returns:
        The angle in [0, 180[.

    Raises:
        ValueError: not a finite number.
    """
    angle = float(value)
    if angle != angle or angle in (float("inf"), float("-inf")):
        raise ValueError(value)
    angle = round(angle % 180.0, 6)
    return 0.0 if angle >= 180.0 else angle


def layer_scan_angle(layer):
    """Scan angle (degrees, [0, 180[) of this layer; 0 if it has none (old project) or if the value is unusable.

    Args:
        layer: `LaserLayer` or dictionary.

    Returns:
        The angle in degrees.
    """
    try:
        return normalize_scan_angle(_layer_value(layer, "scan_angle", 0.0))
    except (TypeError, ValueError):
        return 0.0
