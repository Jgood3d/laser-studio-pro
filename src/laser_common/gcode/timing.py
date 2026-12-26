"""Durée d'un G-Code sur une machine GRBL, calculée comme GRBL planifie ses déplacements (sans Qt).

Ce qui compte, et que la somme « distance ÷ vitesse » ignorait :
- les déplacements rapides G0, à la vitesse maximale de la machine ;
- l'accélération : chaque déplacement suit un trapèze (accélère, palier, freine) ;
- la vitesse de passage d'un segment au suivant, d'après l'angle entre les deux (« déviation de
  jonction » de GRBL, $11) : un demi-tour en bout de ligne s'arrête complètement, une ligne droite
  découpée en morceaux (changements de puissance d'une image) ne ralentit pas ;
- le tampon de GRBL, qui ne prévoit que quelques déplacements à l'avance : sur une image très fine,
  la machine doit toujours pouvoir freiner avant la fin de ce qu'elle voit, et n'atteint pas sa vitesse ;
- les vitesses et accélérations propres à X et à Y ($110, $111, $120, $121) ;
- les pauses G4.

    limits = MachineLimits.from_grbl_settings(parse_grbl_settings(texte_de_$$), max_speed, accel)
    secondes = estimate_seconds(gcode_text, limits)
"""
import math
import re
from dataclasses import dataclass

import numpy as np

from laser_common.cancel import checked, checkpoint

_WORD_RE = re.compile(r"([A-Z])\s*([-+]?\d*\.?\d+)")
# Déplacements plus courts : négligés (pas de bloc dans GRBL).
_MIN_LENGTH_MM = 1e-6


@dataclass
class MachineLimits:
    """Vitesses maximales (mm/min) et accélérations (mm/s²) par axe, déviation de jonction (mm) et nombre
    de déplacements que GRBL prévoit à l'avance (taille utile de son tampon de planification)."""
    max_rate_x: float = 6000.0
    max_rate_y: float = 6000.0
    accel_x: float = 500.0
    accel_y: float = 500.0
    junction_deviation: float = 0.01
    planner_blocks: int = 15

    @classmethod
    def from_grbl_settings(cls, settings, max_speed=None, accel=None):
        """Réglages lus avec « $$ » ({"$110": "6000", ...}) ; à défaut, `max_speed` (mm/min) et `accel`
        (mm/s²) de « Paramètres du graveur » ; à défaut, les valeurs par défaut."""
        def value(key, fallback):
            try:
                number = float((settings or {}).get(key, ""))
            except (TypeError, ValueError):
                return fallback
            return number if number > 0 else fallback

        base = cls()
        rate = float(max_speed) if max_speed and max_speed > 0 else base.max_rate_x
        acc = float(accel) if accel and accel > 0 else base.accel_x
        return cls(max_rate_x=value("$110", rate), max_rate_y=value("$111", rate),
                   accel_x=value("$120", acc), accel_y=value("$121", acc),
                   junction_deviation=value("$11", base.junction_deviation))

    def to_dict(self):
        """Les limites sous forme de dictionnaire {champ: valeur}."""
        return dict(self.__dict__)


def _segments(gcode_text, limits):
    """Déplacements du G-Code, en tableaux NumPy : (longueurs mm, vitesses de croisière mm/s, accélérations mm/s²,
    composantes X et Y du vecteur unitaire, total des pauses G4 en s). Les déplacements plus courts que
    _MIN_LENGTH_MM sont écartés."""
    x = y = 0.0
    absolute = True
    motion = 0
    feed = None
    dwell_total = 0.0
    lengths, speeds, accels, uxs, uys = [], [], [], [], []
    # Une photo donne des millions de lignes : le plus courant (ligne horizontale ou verticale) évite min() et
    # les divisions, et le retrait des commentaires entre parenthèses n'est fait que s'il y en a.
    rate_x, rate_y = limits.max_rate_x / 60.0, limits.max_rate_y / 60.0
    for raw in checked(gcode_text.splitlines()):
        line = raw.split(";", 1)[0]
        if "(" in line:
            line = re.sub(r"\([^)]*\)", "", line)
        line = line.strip().upper()
        if not line or line[0] in "$%":
            continue
        target_x, target_y, moved, dwell, has_p = x, y, False, None, False
        for letter, value in _WORD_RE.findall(line):
            if letter == "X":
                target_x = float(value) if absolute else x + float(value)
                moved = True
            elif letter == "Y":
                target_y = float(value) if absolute else y + float(value)
                moved = True
            elif letter == "S":
                continue
            elif letter == "F":
                feed = float(value)
            elif letter == "G":
                number = float(value)
                if number in (0.0, 1.0, 2.0, 3.0):
                    motion = int(number)
                elif number == 4.0:
                    dwell = 0.0
                elif number == 90.0:
                    absolute = True
                elif number == 91.0:
                    absolute = False
            elif letter == "P":
                has_p = True
                if dwell is not None:
                    dwell = float(value)
        if dwell is not None and has_p:
            dwell_total += dwell
            continue
        if not moved:
            continue
        dx, dy = target_x - x, target_y - y
        x, y = target_x, target_y
        if dy == 0.0:
            length = abs(dx)
            if length < _MIN_LENGTH_MM:
                continue
            ux, uy, rate, accel = (1.0 if dx > 0 else -1.0), 0.0, rate_x, limits.accel_x
        elif dx == 0.0:
            length = abs(dy)
            if length < _MIN_LENGTH_MM:
                continue
            ux, uy, rate, accel = 0.0, (1.0 if dy > 0 else -1.0), rate_y, limits.accel_y
        else:
            length = math.hypot(dx, dy)
            if length < _MIN_LENGTH_MM:
                continue
            ux, uy = dx / length, dy / length
            # Limites de la machine ramenées à la direction du déplacement (comme GRBL) : l'axe le plus
            # contraint décide.
            rate = min(rate_x / abs(ux), rate_y / abs(uy))
            accel = min(limits.accel_x / abs(ux), limits.accel_y / abs(uy))
        lengths.append(length)
        speeds.append(rate if motion == 0 or not feed else min(feed / 60.0, rate))
        accels.append(accel)
        uxs.append(ux)
        uys.append(uy)
    arrays = (np.array(values, dtype=np.float64) for values in (lengths, speeds, accels, uxs, uys))
    return (*arrays, dwell_total)


def estimate_seconds(gcode_text, limits=None):
    """Durée estimée (secondes) du G-Code `gcode_text` sur une machine de limites `limits`.

    Les passes de GRBL sont calculées d'un bloc avec NumPy : avec des vitesses au carré, « au plus la vitesse
    de la jonction suivante plus ce que le freinage permet » devient un minimum cumulé."""
    limits = limits or MachineLimits()
    length, speed, accel, ux, uy, dwell_total = _segments(gcode_text, limits)
    n = len(length)
    if n == 0:
        return dwell_total
    checkpoint()
    # Vitesse maximale à chaque jonction j (entre les déplacements j-1 et j) ; départ et fin à l'arrêt.
    junction = np.zeros(n + 1)
    if n > 1:
        cos_theta = -(ux[:-1] * ux[1:] + uy[:-1] * uy[1:])
        sin_half = np.sqrt(np.clip(0.5 * (1.0 - cos_theta), 0.0, 1.0))
        corner_accel = np.minimum(accel[:-1], accel[1:])
        with np.errstate(divide="ignore", invalid="ignore"):
            corner = np.sqrt(corner_accel * limits.junction_deviation * sin_half / (1.0 - sin_half))
        corner = np.where(cos_theta >= 0.999999, 0.0, corner)        # demi-tour : arrêt complet
        corner = np.where(cos_theta <= -0.999999, np.inf, corner)    # tout droit : pas de limite due à l'angle
        junction[1:n] = np.minimum(np.minimum(corner, speed[:-1]), speed[1:])
    # Tampon limité : à chaque jonction, la machine doit pouvoir s'arrêter avant la fin des
    # `planner_blocks` déplacements suivants.
    horizon = max(1, int(limits.planner_blocks))
    cumulated = np.concatenate(([0.0], np.cumsum(length)))
    window = cumulated[np.minimum(np.arange(n) + horizon, n)] - cumulated[:n]
    squared = junction ** 2
    squared[:n] = np.minimum(squared[:n], 2 * accel * window)
    # Passe arrière puis passe avant, sur les carrés des vitesses : v²[j] <= v²[j+1] + 2 a L (freiner vers la
    # jonction suivante) et v²[j+1] <= v²[j] + 2 a L (accélérer depuis la précédente). Avec D le cumul des 2 a L,
    # la passe arrière est un minimum cumulé de v² + D pris depuis la fin, la passe avant de v² - D.
    gain = np.concatenate(([0.0], np.cumsum(2 * accel * length)))
    squared = np.minimum.accumulate((squared + gain)[::-1])[::-1] - gain
    squared = np.minimum.accumulate(squared - gain) + gain
    v = np.sqrt(np.maximum(squared, 0.0))
    v_entry, v_exit = np.minimum(v[:-1], speed), np.minimum(v[1:], speed)
    # Trapèze de chaque déplacement : accélère de v_entry, palier à la vitesse de croisière si la distance le
    # permet, freine jusqu'à v_exit ; sinon triangle, au sommet `peak`.
    accel_dist = np.maximum(0.0, (speed ** 2 - v_entry ** 2) / (2 * accel))
    decel_dist = np.maximum(0.0, (speed ** 2 - v_exit ** 2) / (2 * accel))
    plateau = accel_dist + decel_dist <= length
    with np.errstate(invalid="ignore"):
        full = ((speed - v_entry) + (speed - v_exit)) / accel + (length - accel_dist - decel_dist) / speed
    peak = np.sqrt(np.maximum((2 * accel * length + v_entry ** 2 + v_exit ** 2) / 2.0, 0.0))
    short = (np.maximum(peak - v_entry, 0.0) + np.maximum(peak - v_exit, 0.0)) / accel
    return float(dwell_total + np.where(plateau, full, short).sum())


def straight_lines_seconds(lengths_mm, feed_mm_min, accel_mm_s2):
    """Temps total de lignes droites parcourues chacune départ et arrivée arrêtés (lignes d'une image,
    demi-tour à chaque bout), à `feed_mm_min` : estimation rapide sans G-Code (bouton « Estimer »)."""
    lengths = np.asarray(lengths_mm, dtype=float)
    lengths = lengths[lengths > 0]
    if lengths.size == 0:
        return 0.0
    v = max(float(feed_mm_min), 1.0) / 60.0
    a = max(float(accel_mm_s2), 1.0)
    ramp = v * v / a                                   # distance pour accélérer puis freiner (2 × v²/2a)
    full = lengths >= ramp
    t_full = (lengths[full] / v + v / a).sum()         # palier + (accélération + freinage) - distance gagnée
    t_short = (2.0 * np.sqrt(lengths[~full] / a)).sum()
    return float(t_full + t_short)
