"""Elements common to the G-Code generators: the result of a generation, the power (S value), the overscan distance
and the estimated duration (in seconds, margin included; its translated formatting is in i18n/durations.py).
"""
from typing import NamedTuple

from laser_common.gcode.timing import MachineLimits, estimate_seconds

# Overscan mode (params['overscan_mode']): language-independent value,
# provided by the window (see JobController.overscan_mode_value).
OVERSCAN_PERCENT = "Pourcentage (%)"
OVERSCAN_FIXED = "Distance Fixe (mm)"


class GcodeResult(NamedTuple):
    """Result of a generation: the G-Code, its number of lines, the average power (%) of the engraved paths and the
    estimated duration in seconds, acceleration margin included (with_time_margin).

    It is a tuple: it unpacks like the `finished` signals of the workers (gcode, line_count, average_power,
    duration).
    """
    gcode: str
    line_count: int
    avg_power: float
    duration: float


def power_value(percent, s_max):
    """GRBL S value for a power of `percent` % (S-Max = `s_max`), rounded to the nearest. The only computation of
    G-Code power: a cell of the test matrix and a layer set to the same percentage thus give the same S.

    Args:
        percent: power in %.
        s_max: S value of 100 %.

    Returns:
        The S value, never negative.
    """
    return max(0, int(round(float(percent) / 100.0 * float(s_max))))


def overscan_distance(mode, pct, dist, speed):
    """Overscan distance (mm): in OVERSCAN_PERCENT mode, `pct` % of the speed in mm/s (100 mm/s at 2.5 %:
    2.5 mm), otherwise the fixed distance `dist`. The faster the head, the more room it needs to get up to
    speed. Does not check whether overscan is enabled: that is up to the caller.

    Args:
        mode: overscan mode; `OVERSCAN_PERCENT` or fixed distance.
        pct: percentage of the speed.
        dist: fixed distance in mm.
        speed: engraving speed in mm/min.

    Returns:
        The distance in mm.
    """
    if mode == OVERSCAN_PERCENT:
        return speed / 60.0 * (pct / 100.0)
    return dist


def scan_offset_mm(value):
    """Shift of the return lines (mm, see bidir_test_gcode) read from a setting; 0 if absent or unreadable.

    Args:
        value: stored setting (number, text or None).

    Returns:
        The shift in mm.
    """
    try:
        return float(value or 0.0)
    except (TypeError, ValueError):
        return 0.0


# Margin added to any duration computed from the G-Code (job, test matrix, back-and-forth pattern): the
# machine's accelerations and decelerations lengthen the time of constant-speed moves.
# The quick estimate ("Estimer" (estimate) button) has none: it says so in its message.
TIME_MARGIN = 1.15


def with_time_margin(seconds):
    """Duration computed from the G-Code (seconds), plus the acceleration margin (TIME_MARGIN).

    Args:
        seconds: computed duration.

    Returns:
        The duration in seconds, margin included.
    """
    return max(0.0, float(seconds)) * TIME_MARGIN


def job_duration(gcode_text, limits, simple_seconds):
    """Displayed duration of a generated G-Code: estimate_seconds with the limits of the machine `limits`
    (MachineLimits dictionary); without them, the old "distance ÷ speed" sum `simple_seconds` plus the acceleration
    margin (with_time_margin).

    Args:
        gcode_text: the generated G-Code.
        limits: `MachineLimits` fields as a dictionary, None or empty if unknown.
        simple_seconds: "distance ÷ speed" duration.

    Returns:
        The duration in seconds.
    """
    if not limits:
        return with_time_margin(simple_seconds)
    return estimate_seconds(gcode_text, MachineLimits(**limits))


def duration_parts(seconds):
    """Whole (hours, minutes, seconds) of a duration, rounded to the second.

    Args:
        seconds: duration.

    Returns:
        (hours, minutes, seconds).
    """
    total = max(0, int(round(float(seconds))))
    hours, rest = divmod(total, 3600)
    minutes, secs = divmod(rest, 60)
    return hours, minutes, secs


def num(value):
    """G-Code number, to the thousandth, without useless zeros: 12.5, 3, -0.25 (fewer bytes to send).

    Args:
        value: number to write.

    Returns:
        Its text.
    """
    text = f"{float(value):.3f}".rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


class LaserMoves:
    """Write the laser moves into `lines`, following the rules of GRBL in laser mode ($32=1):

    - the S power travels on the motion line. A line that changes S without moving ("S0", "M4 S500") forces GRBL to
      empty its buffer: the head stops at every switch on, hence a jerky engraving;
    - the laser command (M3, M4) is only written when it changes, and M5 only at the end: GRBL also empties its
      buffer at every M3 / M4 / M5 change;
    - G0 turns the laser off by itself; it still carries S0 if the laser was on (no effect on the move), so that an
      engraver outside laser mode does not burn during the travel;
    - unchanged words (G1, F, X, Y, S) are not repeated: fewer bytes on the serial link, which the engraver reads
      faster than it engraves.

    The first move writes all its words. After lines written by someone else, forget().
    """

    def __init__(self, lines):
        self.lines = lines
        self.cmd = None
        self.forget()

    def forget(self):
        """GRBL state unknown (lines added without going through here): everything will be written again."""
        self.motion = self.feed = self.power = self.x = self.y = None
        self._x_text = self._y_text = None    # last X / Y written, already formatted (num)

    def extend(self, lines):
        """Add lines written elsewhere (matrix label…), which end with the laser off.

        Args:
            lines: G-Code lines.
        """
        self.lines.extend(lines)
        self.cmd = None
        self.forget()

    def laser(self, cmd):
        """Laser mode `cmd` ("M3" or "M4"), zero power, unless it is already active.

        Args:
            cmd: "M3" or "M4".
        """
        if cmd != self.cmd:
            self.lines.append(f"{cmd} S0")
            self.cmd, self.power = cmd, 0

    def off(self):
        """Laser off (M5), at the end of the job (or part of the job)."""
        self.lines.append("M5")
        self.cmd, self.power = None, 0

    def travel(self, x=None, y=None, comment=""):
        """Rapid move (G0), laser off.

        Args:
            x: target X in mm, None to leave X unchanged.
            y: target Y in mm, None to leave Y unchanged.
            comment: end of line comment.
        """
        words = self._axes(x, y)
        if not words:
            return
        if self.power:
            words.append("S0")
            self.power = 0
        self.motion = 0
        self.lines.append(" ".join(["G0"] + words) + (f" ; {comment}" if comment else ""))

    def move(self, x=None, y=None, power=0, feed=None, comment=""):
        """Engraved move (G1) at S power `power` (0: laser off, the head keeps going) and at speed `feed` (mm/min).

        Args:
            x: target X in mm, None to leave X unchanged.
            y: target Y in mm, None to leave Y unchanged.
            power: S value.
            feed: speed in mm/min, None to keep the current one.
            comment: end of line comment.
        """
        words = self._axes(x, y)
        if not words:
            return
        if feed is not None and feed != self.feed:
            words.append(f"F{num(feed)}")
            self.feed = feed
        if power != self.power:
            words.append(f"S{int(power)}")
            self.power = power
        if self.motion != 1:
            words.insert(0, "G1")
            self.motion = 1
        self.lines.append(" ".join(words) + (f" ; {comment}" if comment else ""))

    def moves_x(self, xs, powers, feed):
        """move(x, power=p, feed=feed) for each x of `xs` and p of `powers` (Y unchanged): same text, in a tight loop,
        because a photo has millions of them.

        Args:
            xs: X targets in mm.
            powers: S value of each target.
            feed: speed in mm/min.
        """
        lines = self.lines
        for x, power in zip(xs, powers):
            text = f"{float(x):.3f}".rstrip("0").rstrip(".")       # num(x), without the call
            if text in ("", "-0"):
                text = "0"
            if text == self._x_text:
                continue
            self.x, self._x_text = x, text
            line = "X" + text
            if feed is not None and feed != self.feed:
                line += f" F{num(feed)}"
                self.feed = feed
            if power != self.power:
                line += f" S{int(power)}"
                self.power = power
            if self.motion != 1:
                line = "G1 " + line
                self.motion = 1
            lines.append(line)

    def _axes(self, x, y):
        # Each coordinate is formatted only once: it was the longest part of an image to engrave.
        words = []
        if x is not None:
            text = num(x)
            if text != self._x_text:
                words.append("X" + text)
                self.x, self._x_text = x, text
        if y is not None:
            text = num(y)
            if text != self._y_text:
                words.append("Y" + text)
                self.y, self._y_text = y, text
        return words


def start_lines(homing, start_gcode):
    """Job start lines: homing ($H) and start G-Code, if requested.

    Args:
        homing: add "$H".
        start_gcode: start G-Code of the user, None or blank for none.

    Returns:
        The lines.
    """
    lines = []
    if homing:
        lines.append("$H ; Homing initial")
    start = str(start_gcode or '').strip()
    if start:
        lines.append("; --- G-Code de Début ---")
        lines.append(start)
    return lines
