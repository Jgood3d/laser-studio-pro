"""Rotary axis: conversion of the "flat" G-Code into the commands of the machine, without Qt.

The G-Code of the job, the preview, the checks and the estimated duration speak in millimetres ON THE SURFACE of
the object: X along the object, Y around it. Only what goes to the machine (sending, saved file, framing) is
converted: each Y move becomes a move of the rotary axis.

Two families of machines:
  * rotary plugged into Y ("Y" axis): the rotary replaces the Y motor. To turn the object by 1 mm of surface,
    `factor` mm of Y must be commanded, with
        factor = mm_per_turn / (π × diameter)
    where `mm_per_turn` is the Y travel that makes the rotary do a full turn (set in the firmware, $101), and
    `diameter` that of the object (chuck) or of the roller (rollers: the object is driven by the surface of the
    rollers, its diameter does not come into play);
  * dedicated axis ("A": degrees): the Y word becomes an A word, and
        factor = 360 / (π × diameter)   (degrees per mm of surface).

The speed is corrected: GRBL applies F to the machine move, whose rotary component is stretched by `factor`. For
the surface to move at the requested speed, F is recomputed at each move: F_machine = F × √(dx² + (factor·dy)²) /
√(dx² + dy²).

Not supported (RotaryError): G2/G3 arcs with X, Y, I or J, and inches (G20).
"""
import math
import re
from dataclasses import dataclass

AXIS_Y, AXIS_A = "Y", "A"
AXES = (AXIS_Y, AXIS_A)
DRIVE_CHUCK, DRIVE_ROLLER = "chuck", "roller"
DRIVES = (DRIVE_CHUCK, DRIVE_ROLLER)

# Déplacements de moins d'un micromètre : ni pente ni correction de vitesse.
_MIN_MOVE_MM = 1e-6
# Écart de vitesse (mm/min) en dessous duquel F n'est pas réécrit.
_FEED_TOLERANCE = 0.05

_TOKEN = re.compile(r"\([^)]*\)|([A-Za-z])\s*([-+]?(?:\d+\.?\d*|\.\d+))")


class RotaryError(ValueError):
    """G-Code the conversion cannot handle (arc, inches): sending must be refused."""


@dataclass(frozen=True)
class RotaryConfig:
    """Settings of the rotary axis (GrblConfig: rotary_*)."""

    enabled: bool = False
    axis: str = AXIS_Y
    drive: str = DRIVE_CHUCK
    object_mm: float = 60.0        # diamètre de l'objet
    roller_mm: float = 20.0        # diamètre des rouleaux (entraînement par rouleaux)
    mm_per_turn: float = 360.0     # course de Y pour un tour du rotatif (axe Y seulement)

    @classmethod
    def from_settings(cls, settings):
        """From an object holding the `rotary_*` settings (GrblConfig).

        Args:
            settings: object with the `rotary_*` attributes.

        Returns:
            A new `RotaryConfig`.
        """
        return cls(enabled=bool(settings.rotary_enabled), axis=settings.rotary_axis,
                   drive=settings.rotary_drive, object_mm=float(settings.rotary_object_mm),
                   roller_mm=float(settings.rotary_roller_mm),
                   mm_per_turn=float(settings.rotary_mm_per_turn))

    @property
    def driven_diameter(self):
        """Diameter the factor depends on: the object (chuck) or the roller."""
        return self.object_mm if self.drive == DRIVE_CHUCK else self.roller_mm

    @property
    def active(self):
        """Enabled and set in a usable way (positive diameters and travel)."""
        if not self.enabled or self.driven_diameter <= 0 or self.object_mm <= 0:
            return False
        return self.axis == AXIS_A or self.mm_per_turn > 0

    @property
    def factor(self):
        """Axis units (mm of Y, or degrees of A) per mm of surface."""
        turn = 360.0 if self.axis == AXIS_A else self.mm_per_turn
        return turn / (math.pi * self.driven_diameter)

    @property
    def circumference_mm(self):
        """Circumference of the object: the maximum height of a pattern that does not overlap itself."""
        return math.pi * self.object_mm

    def describe(self):
        """Comment line of the converted G-Code.

        Returns:
            The comment line.
        """
        drive = "mandrin" if self.drive == DRIVE_CHUCK else "rouleaux"
        unit = "°/mm" if self.axis == AXIS_A else "mm/mm"
        return (f"; Axe rotatif : axe {self.axis}, {drive}, objet Ø {self.object_mm:g} mm"
                f"{'' if self.drive == DRIVE_CHUCK else f', rouleau Ø {self.roller_mm:g} mm'}"
                f", facteur {self.factor:.4f} {unit}")


def surface_y(machine_y, config):
    """Y position on the surface, from the Y position reported by the machine (Y axis only: an A axis is not reported
    in Y, the value is returned as is).

    Args:
        machine_y: Y reported by the machine in mm.
        config: `RotaryConfig`, or None.

    Returns:
        The Y on the surface in mm.
    """
    if config is None or not config.active or config.axis != AXIS_Y or config.factor == 0:
        return machine_y
    return machine_y / config.factor


def _fmt(value, decimals=4):
    text = f"{value:.{decimals}f}".rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


def machine_gcode(text, config, header=True):
    """G-Code of the job (surface mm) -> G-Code of the machine. No effect (text returned as is) if `config` is None or
    inactive. Raise RotaryError for an arc or inches.

    `header`: adds at the top a comment line describing the conversion (saved file). For sending it is omitted: the
    text sent keeps exactly the lines of the flat G-Code, which lets the resume of an interrupted job
    (grbl.streaming.resume_gcode) find its way by line number.

    Args:
        text: G-Code in surface millimetres.
        config: `RotaryConfig`, or None.
        header: add the description comment.

    Returns:
        The converted G-Code.

    Raises:
        RotaryError: arc (G2 / G3) or inches (G20).
    """
    if config is None or not config.active:
        return text
    factor = config.factor
    out = [config.describe()] if header else []
    relative = False
    motion = None
    x = y = 0.0
    wanted_feed = None          # vitesse demandée, sur la surface
    emitted_feed = None         # dernière vitesse envoyée à la machine

    for raw in text.splitlines():
        stripped = raw.strip()
        if not stripped or stripped[0] in ";$%":
            out.append(raw)
            continue
        code, sep, comment = raw.partition(";")
        words = [(m.group(1).upper(), float(m.group(2))) for m in _TOKEN.finditer(code) if m.group(1)]
        letters = {w for w, _ in words}
        value_of = {}
        for letter, value in words:
            value_of.setdefault(letter, value)

        for letter, value in words:
            if letter == "G":
                if value == 20:
                    raise RotaryError("G20 (pouces)")
                if value == 90:
                    relative = False
                elif value == 91:
                    relative = True
                elif value in (0, 1, 2, 3):
                    motion = int(value)
        has_xy = "X" in letters or "Y" in letters
        if motion in (2, 3) and (has_xy or "I" in letters or "J" in letters):
            raise RotaryError("arc G2/G3")

        is_move = motion in (0, 1) and has_xy
        desired_feed = None
        if is_move:
            new_x = (x + value_of["X"]) if relative and "X" in value_of else value_of.get("X", x)
            new_y = (y + value_of["Y"]) if relative and "Y" in value_of else value_of.get("Y", y)
            if relative:
                dx, dy = value_of.get("X", 0.0), value_of.get("Y", 0.0)
            else:
                dx, dy = new_x - x, new_y - y
            x, y = new_x, new_y
            if "F" in value_of:
                wanted_feed = value_of["F"]
            if motion == 1 and wanted_feed is not None:
                length = math.hypot(dx, dy)
                ratio = math.hypot(dx, factor * dy) / length if length > _MIN_MOVE_MM else 1.0
                desired_feed = wanted_feed * ratio
        elif "F" in value_of:
            wanted_feed = value_of["F"]
            emitted_feed = value_of["F"]          # cette ligne règle F telle quelle sur la machine

        feed_done = False

        def replace(match):
            nonlocal feed_done
            if not match.group(1):
                return match.group(0)             # commentaire entre parenthèses
            letter, value = match.group(1).upper(), float(match.group(2))
            if letter == "Y":
                return f"{config.axis}{_fmt(value * factor)}"
            if letter == "F" and desired_feed is not None:
                feed_done = True
                return f"F{_fmt(desired_feed, 1)}"
            return match.group(0)

        new_code = _TOKEN.sub(replace, code)
        if desired_feed is not None:
            if feed_done:
                emitted_feed = desired_feed
            elif emitted_feed is None or abs(desired_feed - emitted_feed) > _FEED_TOLERANCE:
                new_code = f"{new_code.rstrip()} F{_fmt(desired_feed, 1)}" + (" " if sep else "")
                emitted_feed = desired_feed
        out.append(new_code + (sep + comment if sep else ""))
    return "\n".join(out) + ("\n" if text.endswith("\n") else "")


def machine_lines(lines, config):
    """Same conversion for a list of commands (framing).

    Args:
        lines: commands in surface millimetres.
        config: `RotaryConfig`, or None.

    Returns:
        The converted commands.
    """
    if config is None or not config.active:
        return list(lines)
    return machine_gcode("\n".join(lines), config, header=False).splitlines()
