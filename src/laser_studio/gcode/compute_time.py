"""Durée estimée du CALCUL d'un G-Code (pas de la gravure), sans Qt : sert à ne pas lancer tout seul un calcul trop
long (JobController.generate(auto=True)).

    seconds = compute_seconds(layers_data, raster_items, params) * pc_slowness()

Estimation grossière mais immédiate : on compte ce que les boucles du générateur vont parcourir, avec des coûts
mesurés sur un poste rapide (voir les constantes). Le contrôleur la corrige ensuite avec les durées réelles."""
import time

import numpy as np

from laser_studio.gcode.raster import GRAYSCALE_ALGO
from laser_studio.gcode.raster_objects import item_bounds
from laser_studio.models.layer_modes import MODE_CUT, MODE_FILL

# Secondes, mesurées le 2026-12-20 (aperçu et durée de gravure compris).
PER_PIXEL = 4e-8                # tramage et lecture d'un point de l'image
PER_LINE = 7.8e-6               # ligne de G-Code écrite, chronométrée et relue pour l'aperçu
PER_FILL_STEP = 6e-8            # un côté de contour, pour chaque ligne de remplissage
PER_PAIR = 8e-8                 # deux contours de découpe comparés (lequel contient l'autre)
REFERENCE_LOOP = 0.0021         # la boucle de pc_slowness sur le poste des mesures
SAMPLE = 4                      # un point de l'image sur SAMPLE, dans chaque sens, suffit à juger ses tons


def _image_lines(item, pixels, algo):
    """Lignes de G-Code d'une image de `pixels` points : une à chaque changement de puissance."""
    tones = np.where(item.alpha >= 128, item.gray, 255)
    if item.as_is:                                       # déjà tramée : ses changements, comptés sur quelques lignes
        rows = tones[::SAMPLE] > 128
        return pixels * float(np.count_nonzero(rows[:, 1:] != rows[:, :-1])) / max(rows.size, 1)
    dark = 1.0 - tones[::SAMPLE, ::SAMPLE] / 255.0
    if algo == GRAYSCALE_ALGO:
        return pixels * float((dark > 0).mean())
    return pixels * float((2 * np.minimum(dark, 1 - dark)).mean())      # tramage : surtout dans les gris


def compute_seconds(layers_data, raster_items, params):
    """Secondes de calcul sur le poste des mesures. Arguments : ceux de gcode.job.build_job_gcode."""
    seconds = 0.0
    for item in raster_items:
        x0, y0, x1, y1 = item_bounds(item)
        pixels = (x1 - x0) * (y1 - y0) * (item.lines_mm or params.lines_mm) ** 2
        seconds += pixels * PER_PIXEL + _image_lines(item, pixels, item.algo or params.algo) * PER_LINE
    for data in layers_data.values():
        layer, polygons = data["layer"], data["polygons"]
        points = sum(map(len, polygons))
        if not points:
            continue
        if layer["mode"] == MODE_FILL:
            ys = [p[1] for poly in polygons for p in poly]
            rows = (max(ys) - min(ys)) / max(layer["line_interval"], 0.02)
            # Une ligne de remplissage traverse chaque contour qu'elle rencontre : au moins un trait par contour.
            heights = sum(max(p[1] for p in poly) - min(p[1] for p in poly) for poly in polygons)
            strokes = heights / max(layer["line_interval"], 0.02)
            seconds += rows * points * PER_FILL_STEP + 2 * strokes * PER_LINE
        else:
            seconds += points * max(1, int(layer.get("passes") or 1)) * PER_LINE
            if layer["mode"] == MODE_CUT and params.safe_cut_order:
                seconds += len(polygons) ** 2 * PER_PAIR
    return seconds


def pc_slowness():
    """Combien de fois ce poste est plus lent que celui des mesures : une petite boucle chronométrée (2 ms)."""
    best = min(_loop_seconds() for _ in range(3))
    return best / REFERENCE_LOOP


def _loop_seconds():
    start = time.perf_counter()
    sum(i * i for i in range(50_000))
    return time.perf_counter() - start
