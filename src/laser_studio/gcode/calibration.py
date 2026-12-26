"""Calibration pattern for the back and forth shift ("Décalage lignes retour" (return lines shift) setting of the GRBL
configuration).
"""
import math

from laser_studio.core.constants import ORIGIN_CENTER
from laser_studio.gcode.common import LaserMoves, job_duration, power_value
from laser_studio.vector.font import VectorFont


def _text_segments(text, x, y, height_mm):
    """Strokes (x1, y1, x2, y2) in mm of a text in 5x7 vector font (digits and letters of VectorFont), bottom left
    corner at (x, y).

    Args:
        text: digits and letters of `VectorFont`; other characters leave a blank.
        x: left of the text in mm.
        y: bottom of the text in mm.
        height_mm: character height in mm.

    Returns:
        Strokes (x1, y1, x2, y2) in mm.
    """
    scale = height_mm / 7.0
    advance = (5 + 2) * scale
    segments = []
    for i, char in enumerate(str(text).upper()):
        for x1, y1, x2, y2 in VectorFont.FONT_5X7.get(char, []):
            ox = x + i * advance
            segments.append((ox + x1 * scale, y + y1 * scale, ox + x2 * scale, y + y2 * scale))
    return segments


BIDIR_TEST_DEFAULT_OFFSETS = tuple(round(-0.40 + 0.05 * i, 2) for i in range(17))   # -0,40 ... +0,40 mm


def bidir_test_gcode(params):
    """Calibration pattern for the back and forth shift.

    A row of numbered columns; each column is a solid bar engraved in lines alternating forth (left -> right) /
    back (right -> left), exactly like an image engraving. The FORTH lines are engraved without shift, the BACK
    lines with the shift specific to the column (-0.40 ... +0.40 mm in steps of 0.05). On the column whose shift
    compensates that of the machine, the vertical edge of the bar is perfectly straight; on the others it is
    sawtoothed.

    params: origin_pos, offset_x, offset_y, speed_engrave, power_engrave, s_max, laser_cmd, homing, start_gcode,
    end_gcode, overscan_dist (mm, already computed), line_pitch_mm (= 1 / lines per mm), and optionally offsets,
    rows (lines per column, even), bar_w, gap, label_h. Return (gcode, line_count, average_power_%, duration) like
    the generation workers do.

    Args:
        params: dictionary with the keys listed above.

    Returns:
        (gcode, line_count, average_power_%, duration in seconds).
    """
    offsets = [float(o) for o in params.get("offsets", BIDIR_TEST_DEFAULT_OFFSETS)]
    rows = int(params.get("rows", 16))
    rows += rows % 2                                   # paire : autant d'aller que de retour
    bar_w = float(params.get("bar_w", 4.0))
    gap = float(params.get("gap", 2.0))
    label_h = float(params.get("label_h", 2.0))
    pitch = max(float(params.get("line_pitch_mm", 0.1)), 0.02)
    speed = max(int(params["speed_engrave"]), 1)
    power_pct = float(params["power_engrave"])
    s_max = int(params["s_max"])
    s_on = power_value(power_pct, s_max)
    laser_cmd = params["laser_cmd"]
    overscan = max(float(params.get("overscan_dist", 0.0)), 2.5)   # le laser doit être à vitesse avant la barre

    n = len(offsets)
    pitch_x = bar_w + gap
    total_w = n * pitch_x - gap
    bars_h = (rows - 1) * pitch
    label_gap = 2.0
    total_h = bars_h + label_gap + label_h
    if params.get("origin_pos") == ORIGIN_CENTER:
        base_x = params.get("offset_x", 0.0) - total_w / 2.0
        base_y = params.get("offset_y", 0.0) - total_h / 2.0
    else:
        base_x = params.get("offset_x", 0.0)
        base_y = params.get("offset_y", 0.0)

    gcode = ["; --- TEST DE DÉCALAGE ALLER/RETOUR ---",
             f"; {n} colonnes, décalages des lignes retour de {offsets[0]:+.2f} à {offsets[-1]:+.2f} mm",
             "; Grave avec la vitesse et la puissance habituelles, puis repère la colonne au bord le plus droit."]
    if params.get("homing"):
        gcode.append("$H ; Homing initial")
    start = str(params.get("start_gcode", "")).strip()
    if start:
        gcode.append("; --- G-Code de Début ---")
        gcode.append(start)
    moves = LaserMoves(gcode)
    moves.laser(laser_cmd)

    total_time = 0.0
    burn_len = 0.0

    # Numéros de colonnes (au-dessus des barres)
    label_y = base_y + bars_h + label_gap
    for i in range(n):
        text = str(i + 1)
        text_w = len(text) * (5 + 2) * (label_h / 7.0) - 2 * (label_h / 7.0)
        tx = base_x + i * pitch_x + (bar_w - text_w) / 2.0
        for x1, y1, x2, y2 in _text_segments(text, tx, label_y, label_h):
            moves.travel(x1, y1)
            moves.move(x2, y2, s_on, speed)
            seg = math.hypot(x2 - x1, y2 - y1)
            total_time += seg / speed * 60.0
            burn_len += seg

    # Lignes de barres : une passe pleine largeur par ligne, comme une vraie gravure
    for j in range(rows):
        y = base_y + (rows - 1 - j) * pitch
        ltr = (j % 2 == 0)
        if ltr:
            runs = [(base_x + i * pitch_x, base_x + i * pitch_x + bar_w) for i in range(n)]
            start_x, end_x = base_x - overscan, base_x + total_w + overscan
        else:
            runs = [(base_x + i * pitch_x + offsets[i], base_x + i * pitch_x + offsets[i] + bar_w)
                    for i in range(n)][::-1]
            start_x, end_x = base_x + total_w + overscan, base_x - overscan
        moves.travel(start_x, y)
        cursor = start_x
        for a, b in runs:
            first, second = (a, b) if ltr else (b, a)          # entrée puis sortie dans le sens du balayage
            moves.move(first, power=0, feed=speed)              # trajet à puissance nulle jusqu'à la barre
            moves.move(second, power=s_on, feed=speed)          # la barre elle-même
            total_time += (abs(first - cursor) + abs(second - first)) / speed * 60.0
            burn_len += abs(second - first)
            cursor = second
        moves.move(end_x, power=0, feed=speed)
        total_time += abs(end_x - cursor) / speed * 60.0

    end = str(params.get("end_gcode", "")).strip()
    if end:
        gcode.append("; --- G-Code de Fin ---")
        gcode.append(end)
    else:
        gcode.append("M5\nG0 X0 Y0\n; FIN DU TEST")
    avg_power = power_pct if burn_len > 0 else 0.0
    text = "\n".join(gcode)
    return text, len(text.split("\n")), avg_power, job_duration(text, params.get('machine_limits'), total_time)
