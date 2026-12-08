"""Gravure en relief : G-Code d'une carte de couches, passe après passe — sans Qt.

Le laser diode retire à chaque passage environ la même épaisseur de matière (voir image/relief.py) : la passe k
grave, à vitesse et puissance constantes, tous les points dont la profondeur atteint la couche k. Chaque passe est
une gravure d'image comme les autres (gcode.raster.raster_image_gcode : lignes balayées aller / retour,
surbalayage, décalage des lignes retour, balayage incliné), avec le tableau de la passe (image.relief.pass_mask).
Les passes vont de la plus large (couche 1) à la plus étroite : la matière s'enfonce d'abord sur toute la surface,
et la tête n'a plus qu'une petite zone profonde à reprendre à la fin. Une découpe autour du relief (rectangle ou
ellipse) peut suivre, avec les réglages d'un calque de découpe : la pièce ne bouge plus quand elle est coupée.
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


def relief_pass_count(level_map, passes_per_level=1):
    """Nombre total de passes du relief `level_map` : une par couche présente, répétée `passes_per_level` fois."""
    low, high = PASSES_PER_LEVEL_RANGE
    return max_level(level_map) * int(min(max(passes_per_level, low), high))


def relief_cut_polygon(shape, x0, y0, width_mm, height_mm, margin_mm=0.0):
    """Contour fermé (liste de points en mm, plateau : origine bas-gauche) de la découpe autour d'un relief dont le
    coin bas-gauche est en (x0, y0) : rectangle de la taille du relief, ou ellipse inscrite (un cercle si la largeur
    égale la hauteur), agrandi de `margin_mm` de chaque côté. Dernier point = premier."""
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
    """G-Code du relief `level_map` (image.relief.to_levels : uint8, 0 = surface intacte), à la taille
    params.width_mm x params.height_mm (JobParams), coin bas-gauche en gcode.raster.image_origin(params).

    `params` : réglages du job (voir JobController.build_params) dont la vitesse (speed_engrave) et la puissance
    (power_engrave) sont celles du relief ; le tableau doit avoir une valeur par point gravé (largeur x
    lignes/mm colonnes). `passes_per_level` : chaque couche est gravée ce nombre de fois de suite, pour creuser
    plus profond sans ajouter de couches. `progress` : fonction appelée avec l'avancement (0 à 100).

    Un relief sans aucun point à graver donne un G-Code sans passe (en-tête et fin seulement).

    Renvoie un GcodeResult."""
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
    """Estimation rapide de la gravure d'un relief, sans générer le G-Code : (passes, secondes). Le temps compte la
    longueur gravée de chaque passe et le surbalayage de chaque ligne qui a quelque chose à graver, mais ni les
    accélérations ni les déplacements à vide : le temps exact est celui du G-Code généré. Les fractions de points et de
    lignes gravés ne dépendent pas de la résolution : une carte réduite (aperçu) donne la même estimation."""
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
