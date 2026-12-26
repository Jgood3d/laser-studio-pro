"""Relief engraving: G-Code of a layer map, pass after pass — without Qt.

The diode laser removes about the same thickness of material at each pass (see image/relief.py): pass k engraves,
at constant speed and power, all the points whose depth reaches layer k. Each pass is an image engraving like the
others (gcode.raster.raster_image_gcode: lines scanned back and forth, overscan, shift of the return lines,
inclined scan), with the array of the pass (image.relief.pass_mask). The passes go from the widest (layer 1) to the
narrowest: the material first sinks over the whole surface, and the head only has a small deep area left to redo at
the end. A cut around the relief (rectangle or ellipse) may follow, with the settings of a cutting layer: the part
no longer moves when it is cut.
"""
import dataclasses
import math

import numpy as np

from laser_studio.gcode.common import GcodeResult, job_duration, start_lines
from laser_studio.gcode.raster import image_origin, image_overscan_distance, image_scan_angle, raster_image_gcode
from laser_studio.gcode.vector import build_vector_layers_gcode
from laser_studio.image.relief import max_level, pass_mask

# Passes par couche permises : au-delà, la matière noircit et la profondeur ne suit plus.
PASSES_PER_LEVEL_RANGE = (1, 20)

# Formes de la découpe autour du relief.
CUT_RECT, CUT_ELLIPSE, CUT_SILHOUETTE = "rect", "ellipse", "silhouette"
CUT_SHAPES = (CUT_RECT, CUT_ELLIPSE, CUT_SILHOUETTE)
CUT_MARGIN_RANGE = (0.0, 50.0)
# Côtés de l'ellipse : un par degré, bien assez fin pour un trait de laser.
ELLIPSE_SEGMENTS = 360

# Sens des lignes de chaque passe : toujours le même (« same »), les mêmes lignes mais parcourues dans l'autre sens
# à chaque passe (« reverse »), 0° puis 90° en alternance (hachures croisées, « cross »), ou 0°, 45°, 90°, 135° à
# tour de rôle (« rotate »). Chaque mode : (décalages d'angle, en degrés, ajoutés au sens de balayage du calque passe
# après passe ; le sens de parcours s'inverse-t-il d'une passe à l'autre ?).
HATCH_SAME, HATCH_REVERSE, HATCH_CROSS, HATCH_ROTATE = "same", "reverse", "cross", "rotate"
HATCH_MODES = {
    HATCH_SAME: ((0.0,), False),
    HATCH_REVERSE: ((0.0,), True),
    HATCH_CROSS: ((0.0, 90.0), True),
    HATCH_ROTATE: ((0.0, 45.0, 90.0, 135.0), True),
}


def relief_cut_polygon(shape, x0, y0, width_mm, height_mm, margin_mm=0.0):
    """Closed contour (list of points in mm, bed: origin bottom left) of the cut around a relief whose bottom left
    corner is at (x0, y0): rectangle of the size of the relief, or inscribed ellipse (a circle if the width equals
    the height), enlarged by `margin_mm` on each side. Last point = first.

    Args:
        shape: `CUT_ELLIPSE` or `CUT_RECT`.
        x0: left of the relief in mm.
        y0: bottom of the relief in mm.
        width_mm: width of the relief.
        height_mm: height of the relief.
        margin_mm: margin around it; negative values count as 0.

    Returns:
        The closed list of points.

    Raises:
        ValueError: unknown shape.
    """
    margin = max(float(margin_mm), 0.0)
    if shape == CUT_ELLIPSE:
        cx, cy = x0 + width_mm / 2.0, y0 + height_mm / 2.0
        rx, ry = width_mm / 2.0 + margin, height_mm / 2.0 + margin
        points = [(cx + rx * math.cos(2 * math.pi * i / ELLIPSE_SEGMENTS),
                   cy + ry * math.sin(2 * math.pi * i / ELLIPSE_SEGMENTS)) for i in range(ELLIPSE_SEGMENTS)]
    elif shape == CUT_RECT:
        left, bottom = x0 - margin, y0 - margin
        right, top = x0 + width_mm + margin, y0 + height_mm + margin
        points = [(left, bottom), (right, bottom), (right, top), (left, top)]
    else:
        raise ValueError(f"forme de découpe inconnue : {shape!r}")
    return points + [points[0]]


def relief_gcode(level_map, params, passes_per_level=1, progress=None, cut=None, hatch=HATCH_REVERSE):
    """G-Code of the relief `level_map` (image.relief.to_levels: uint8, 0 = intact surface), at size params.width_mm x
    params.height_mm (JobParams), bottom left corner at gcode.raster.image_origin(params).

    `params`: job settings (see JobController.build_params) whose speed (speed_engrave) and power (power_engrave)
    are those of the relief; the array must have one value per engraved point (width x lines/mm columns).
    `passes_per_level`: each layer is engraved this number of times in a row, to dig deeper without adding layers.
    `progress`: function called with the progress (0 to 100).

    A relief without any point to engrave gives a G-Code without passes (header and end only).

    Return a GcodeResult.

    Args:
        level_map: 2D array of levels, 0 = intact.
        params: `JobParams` of the job.
        passes_per_level: repetitions of each layer.
        progress: progress callback (0 to 100), or None.
        cut: cut around the relief, or None.
        hatch: way of alternating the passes.

    Returns:
        A `GcodeResult`.

    Raises:
        ValueError: empty level map.
    """
    level_map = np.asarray(level_map)
    if level_map.ndim != 2 or level_map.size == 0:
        raise ValueError("carte des couches vide")
    low, high = PASSES_PER_LEVEL_RANGE
    repeat = int(min(max(passes_per_level, low), high))
    levels_present = max_level(level_map)
    total_passes = levels_present * repeat

    gcode = ["; --- GRAVURE EN RELIEF (G-CODE GRBL) ---",
             f"; Couches : {levels_present} | Passes par couche : {repeat} | Passes en tout : {total_passes}"]
    gcode.extend(start_lines(params.homing, params.start_gcode))

    seconds = 0.0
    power_samples = []
    if total_passes and params.image_air:
        gcode.append("M8 ; air assist")
    done = 0
    angles, flip = HATCH_MODES.get(hatch, HATCH_MODES[HATCH_REVERSE])
    base_angle = image_scan_angle(params)
    for level in range(1, levels_present + 1):
        mask = pass_mask(level_map, level)
        for again in range(1, repeat + 1):
            done += 1
            # « GRAVURE EN RELIEF » : repère de l'aperçu 2D (gcode.preview), qui additionne les passes.
            gcode.append(f"; --- GRAVURE EN RELIEF : PASSE {done}/{total_passes}, couche {level}/{levels_present}"
                         + (f", passage {again}/{repeat}" if repeat > 1 else "") + " ---")

            def pass_progress(percent, _done=done):
                # Chaque gravure d'image annonce 0 à 70 % : ramené à sa part du relief.
                if progress is not None:
                    progress(int(((_done - 1) + min(percent, 70) / 70.0) / total_passes * 100))

            pass_params = params
            if len(angles) > 1:
                angle = base_angle + angles[(done - 1) % len(angles)]
                pass_params = dataclasses.replace(params, image_scan_angle=angle)
            lines, pass_seconds, samples = raster_image_gcode(mask, pass_params, progress=pass_progress,
                                                           reverse=flip and done % 2 == 0)
            gcode.extend(lines)
            seconds += pass_seconds
            power_samples.extend(samples)
    if total_passes and params.image_air:
        gcode.append("M9")

    if cut is not None:
        x0, y0 = image_origin(params)
        if cut["shape"] == CUT_SILHOUETTE:
            outline = [(x0 + x, y0 + y) for x, y in cut["outline"]]
        else:
            outline = relief_cut_polygon(cut["shape"], x0, y0, params.width_mm, params.height_mm,
                                         cut.get("margin", 0.0))
        gcode.append("; --- DÉCOUPE AUTOUR DU RELIEF ---")
        cut_lines, cut_seconds, cut_samples = build_vector_layers_gcode(
            {"relief_cut": {"layer": cut["layer"], "polygons": [outline], "polygon_groups": [[outline]]}},
            0.0, 0.0, params.height_mm, params.laser_cmd, params.s_max, safe_cut_order=True)
        gcode.extend(cut_lines)
        seconds += cut_seconds
        power_samples.extend(cut_samples)

    end_gcode = params.end_gcode.strip()
    if end_gcode:
        gcode.append("; --- G-Code de Fin ---")
        gcode.append(end_gcode)
    else:
        if gcode[-1] != "M5":                 # chaque passe se termine déjà laser éteint
            gcode.append("M5")
        gcode.append("G0 X0 Y0\n; FIN DU RELIEF")

    if progress is not None:
        progress(100)
    text = "\n".join(gcode)
    average = float(np.mean(power_samples)) if power_samples else 0.0
    return GcodeResult(text, len(gcode), average, job_duration(text, params.machine_limits, seconds))


def relief_estimate(level_map, params, passes_per_level=1):
    """Quick estimate of the engraving of a relief, without generating the G-Code: (passes, seconds). The time counts
    the engraved length of each pass and the overscan of each line that has something to engrave, but neither
    accelerations nor idle moves: the exact time is that of the generated G-Code. The fractions of engraved points
    and lines do not depend on the resolution: a reduced map (preview) gives the same estimate.

    Args:
        level_map: 2D array of levels, 0 = intact.
        params: `JobParams` of the job.
        passes_per_level: repetitions of each layer.

    Returns:
        (number of passes, seconds).
    """
    level_map = np.asarray(level_map)
    if level_map.ndim != 2 or level_map.size == 0:
        return 0, 0.0
    low, high = PASSES_PER_LEVEL_RANGE
    repeat = int(min(max(passes_per_level, low), high))
    levels_present = max_level(level_map)
    speed = max(float(params.speed_engrave), 1.0)
    rows_total = max(1.0, params.height_mm * params.lines_mm)                     # lignes de la gravure
    overscan = image_overscan_distance(params) if params.image_overscan_enabled else 0.0
    seconds = 0.0
    for level in range(1, levels_present + 1):
        burned = level_map >= level
        burned_length = float(burned.mean()) * params.width_mm * rows_total          # mm gravés par cette passe
        active_rows = float(burned.any(axis=1).mean()) * rows_total
        seconds += repeat * (burned_length + 2.0 * overscan * active_rows) / speed * 60.0
    return levels_present * repeat, seconds
