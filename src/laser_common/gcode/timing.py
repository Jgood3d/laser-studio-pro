"""Duration of a G-Code on a GRBL machine, computed the way GRBL plans its moves (without Qt).

What matters, and that the "distance ÷ speed" sum ignored:
- G0 rapid moves, at the maximum speed of the machine;
- acceleration: each move follows a trapezoid (accelerate, cruise, brake);
- the speed at which one segment passes into the next, based on the angle between the two (GRBL's "junction
  deviation", $11): a U-turn at the end of a line stops completely, a straight line cut into pieces (power changes
  of an image) does not slow down;
- GRBL's buffer, which only plans a few moves ahead: on a very fine image, the machine must always be able to brake
  before the end of what it sees, and does not reach its speed;
- the speeds and accelerations specific to X and Y ($110, $111, $120, $121);
- G4 pauses.

    limits = MachineLimits.from_grbl_settings(parse_grbl_settings(text_of_$$), max_speed, accel)
    seconds = estimate_seconds(gcode_text, limits)
"""
import math
import re
from dataclasses import dataclass

import numpy as np

from laser_common.cancel import checked, checkpoint

_WORD_RE = re.compile(r"([A-Z])\s*([-+]?\d*\.?\d+)")
# Shorter moves: neglected (no block in GRBL).
_MIN_LENGTH_MM = 1e-6


@dataclass
class MachineLimits:
    """Maximum speeds (mm/min) and accelerations (mm/s²) per axis, junction deviation (mm) and number of moves GRBL
    plans ahead (usable size of its planner buffer).
    """
    max_rate_x: float = 6000.0
    max_rate_y: float = 6000.0
    accel_x: float = 500.0
    accel_y: float = 500.0
    junction_deviation: float = 0.01
    planner_blocks: int = 15

    @classmethod
    def from_grbl_settings(cls, settings, max_speed=None, accel=None):
        """Settings read with "$$" (`{"$110": "6000", ...}`); failing that, `max_speed` (mm/min) and `accel` (mm/s²)
        from "Paramètres du graveur" (engraver settings); failing that, the default values.

        Args:
            settings: GRBL settings, `"$n"` to text value; None or missing and non positive values are ignored.
            max_speed: fallback maximum speed in mm/min.
            accel: fallback acceleration in mm/s².

        Returns:
            A new `MachineLimits`.
        """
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
        """The limits as a {field: value} dictionary.

        Returns:
            A copy of the fields.
        """
        return dict(self.__dict__)


def _segments(gcode_text, limits):
    """Moves of the G-Code, as NumPy arrays: (lengths mm, cruise speeds mm/s, accelerations mm/s², X and Y components
    of the unit vector, total of the G4 pauses in s). Moves shorter than _MIN_LENGTH_MM are discarded.

    Args:
        gcode_text: the whole program.
        limits: `MachineLimits` of the machine.

    Returns:
        The tuple (lengths, speeds, accels, ux, uy, dwell_total): five arrays (one value per move) and the pauses in s.
    """
    x = y = 0.0
    absolute = True
    motion = 0
    feed = None
    dwell_total = 0.0
    lengths, speeds, accels, uxs, uys = [], [], [], [], []
    # A photo yields millions of lines: the most common one (horizontal or vertical line) avoids min() and
    # the divisions, and comments in parentheses are only removed if there are any.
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
            # Machine limits projected onto the move direction (like GRBL): the most
            # constrained axis decides.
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
    """Estimated duration (seconds) of the G-Code `gcode_text` on a machine with limits `limits`.

    GRBL's passes are computed all at once with NumPy: with squared speeds, "at most the speed of the next junction
    plus what braking allows" becomes a cumulative minimum.

    Args:
        gcode_text: the whole program.
        limits: `MachineLimits` of the machine, None for the default values.

    Returns:
        The duration in seconds, pauses included.
    """
    limits = limits or MachineLimits()
    length, speed, accel, ux, uy, dwell_total = _segments(gcode_text, limits)
    n = len(length)
    if n == 0:
        return dwell_total
    checkpoint()
    # Maximum speed at each junction j (between moves j-1 and j); start and end at rest.
    junction = np.zeros(n + 1)
    if n > 1:
        cos_theta = -(ux[:-1] * ux[1:] + uy[:-1] * uy[1:])
        sin_half = np.sqrt(np.clip(0.5 * (1.0 - cos_theta), 0.0, 1.0))
        corner_accel = np.minimum(accel[:-1], accel[1:])
        with np.errstate(divide="ignore", invalid="ignore"):
            corner = np.sqrt(corner_accel * limits.junction_deviation * sin_half / (1.0 - sin_half))
        corner = np.where(cos_theta >= 0.999999, 0.0, corner)        # U-turn: full stop
        corner = np.where(cos_theta <= -0.999999, np.inf, corner)    # straight on: no limit due to the angle
        junction[1:n] = np.minimum(np.minimum(corner, speed[:-1]), speed[1:])
    # Limited buffer: at each junction, the machine must be able to stop before the end of the
    # next `planner_blocks` moves.
    horizon = max(1, int(limits.planner_blocks))
    cumulated = np.concatenate(([0.0], np.cumsum(length)))
    window = cumulated[np.minimum(np.arange(n) + horizon, n)] - cumulated[:n]
    squared = junction ** 2
    squared[:n] = np.minimum(squared[:n], 2 * accel * window)
    # Backward pass then forward pass, on the squared speeds: v²[j] <= v²[j+1] + 2 a L (brake towards the
    # next junction) and v²[j+1] <= v²[j] + 2 a L (accelerate from the previous one). With D the running sum of 2 a L,
    # the backward pass is a running minimum of v² + D taken from the end, the forward pass of v² - D.
    gain = np.concatenate(([0.0], np.cumsum(2 * accel * length)))
    squared = np.minimum.accumulate((squared + gain)[::-1])[::-1] - gain
    squared = np.minimum.accumulate(squared - gain) + gain
    v = np.sqrt(np.maximum(squared, 0.0))
    v_entry, v_exit = np.minimum(v[:-1], speed), np.minimum(v[1:], speed)
    # Trapezoid of each move: accelerates from v_entry, cruises at cruise speed if the distance
    # allows it, brakes down to v_exit; otherwise a triangle, with its top at `peak`.
    accel_dist = np.maximum(0.0, (speed ** 2 - v_entry ** 2) / (2 * accel))
    decel_dist = np.maximum(0.0, (speed ** 2 - v_exit ** 2) / (2 * accel))
    plateau = accel_dist + decel_dist <= length
    with np.errstate(invalid="ignore"):
        full = ((speed - v_entry) + (speed - v_exit)) / accel + (length - accel_dist - decel_dist) / speed
    peak = np.sqrt(np.maximum((2 * accel * length + v_entry ** 2 + v_exit ** 2) / 2.0, 0.0))
    short = (np.maximum(peak - v_entry, 0.0) + np.maximum(peak - v_exit, 0.0)) / accel
    return float(dwell_total + np.where(plateau, full, short).sum())


def straight_lines_seconds(lengths_mm, feed_mm_min, accel_mm_s2):
    """Total time of straight lines each travelled starting and ending at a standstill (lines of an image, U-turn at
    each end), at `feed_mm_min`: quick estimate without G-Code ("Estimer" (estimate) button).

    Args:
        lengths_mm: length of each line in mm; non positive ones are ignored.
        feed_mm_min: cruise speed in mm/min.
        accel_mm_s2: acceleration in mm/s².

    Returns:
        The total time in seconds.
    """
    lengths = np.asarray(lengths_mm, dtype=float)
    lengths = lengths[lengths > 0]
    if lengths.size == 0:
        return 0.0
    v = max(float(feed_mm_min), 1.0) / 60.0
    a = max(float(accel_mm_s2), 1.0)
    ramp = v * v / a                                   # distance to accelerate then brake (2 × v²/2a)
    full = lengths >= ramp
    t_full = (lengths[full] / v + v / a).sum()         # cruise + (acceleration + braking) - distance covered
    t_short = (2.0 * np.sqrt(lengths[~full] / a)).sum()
    return float(t_full + t_short)
