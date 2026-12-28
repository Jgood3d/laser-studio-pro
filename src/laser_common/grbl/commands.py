"""GRBL commands and reading of the engraver settings, without Qt.

All the commands sent by the control buttons are built here, from domain values (mm, mm/min): the control panel
emits intents, the engraver controller translates them with this module. The future "macro" buttons will build on
it.

    jog_command(10.0, 0.0, 3000)        # "$J=G91 G21 X10.000 Y0.000 F3000"
    frame_commands([[(10, 10), (50, 10), (50, 40), (10, 40), (10, 10)]], 5)   # frame outline, laser at S5
    parse_grbl_settings(reply_to_dollar_dollar)   # {"$22": "1", "$32": "1", ...}
"""

import re

HOME = "$H"                         # homing cycle
UNLOCK = "$X"                       # unlock after an alarm
READ_SETTINGS = "$$"                # engraver settings
SET_WORK_ZERO = "G92 X0 Y0"         # work origin at the current position
GO_TO_WORK_ZERO = "G0 X0 Y0"        # return to the work origin

# GRBL real-time bytes: handled on reception, outside the line buffer.
FEED_HOLD = b"!"                    # pause (deceleration without losing steps; laser off in laser mode)
CYCLE_START = b"~"                  # resume after a pause
SOFT_RESET = b"\x18"                # reset: empties the buffer, turns off the laser
JOG_CANCEL = b"\x85"                # stops a JOG move in progress

# GRBL settings read after connecting.
HOMING_SETTING = "$22"              # 0: homing disabled
MAX_POWER_SETTING = "$30"            # S value of the full power of the laser
LASER_MODE_SETTING = "$32"          # 1: laser mode (dynamic M4, off during G0 moves)


def jog_command(dx_mm, dy_mm, speed):
    """Relative move by `dx_mm`, `dy_mm`, at `speed` mm/min.

    Args:
        dx_mm: X move in mm.
        dy_mm: Y move in mm.
        speed: feed in mm/min.

    Returns:
        The `$J` command line.
    """
    return f"$J=G91 G21 X{dx_mm:.3f} Y{dy_mm:.3f} F{speed}"


# Framing: speed (the power is a machine setting, GrblConfig.frame_power_pct).
FRAME_SPEED = 3000                  # mm/min


def frame_commands(paths, s_value, speed=FRAME_SPEED):
    """Outline of the closed paths `paths` ([(x, y)…] in mm, see gcode.framing) with the laser on at `s_value` (M3,
    constant power) to see the path, in G1 at `speed` mm/min. Reaches each start with the laser off (G0) and turns
    the laser off (M5) at the end of each path.

    Args:
        paths: closed paths [(x, y), …] in mm.
        s_value: laser power (S word).
        speed: feed in mm/min.

    Returns:
        The list of G-Code lines.
    """
    lines = ["G90"]
    for path in paths:
        (x, y), rest = path[0], path[1:]
        lines += [f"G0 X{x:.3f} Y{y:.3f}", f"M3 S{s_value:g}"]
        lines += [f"G1 X{px:.3f} Y{py:.3f}" + (f" F{speed}" if i == 0 else "") for i, (px, py) in enumerate(rest)]
        lines.append("M5")
    return lines


# Pointing at a point (engraving center): maximum laser-on duration, and length of the stroke that turns it on.
POINT_SECONDS = 30
POINT_LEAD_MM = 0.1


def focus_commands(s_value):
    """Laser on at `s_value` (M3, constant power) where the head is, to focus it. As for point_commands, GRBL needs a
    G1 move to turn it on: a stroke of POINT_LEAD_MM and back, relative, so that the head stays in place. The caller
    sends the M5, at the latest after POINT_SECONDS.

    Args:
        s_value: laser power (S word).

    Returns:
        The list of G-Code lines; the final M5 is not included.
    """
    return ["G21", "G91", f"M3 S{s_value:g}", f"G1 X{POINT_LEAD_MM:.3f} F{FRAME_SPEED}", f"G1 X-{POINT_LEAD_MM:.3f}",
            "G90"]


def point_commands(x, y, s_value):
    """Laser on at `s_value` (M3, constant power) and still at (`x`, `y`), to locate this point on the workpiece. In
    laser mode ($32=1), GRBL only turns the laser on during a G1 move: the head reaches the point through a stroke
    of POINT_LEAD_MM, and the laser stays on while still until the M5, which the caller sends at the latest after
    POINT_SECONDS.

    Args:
        x: X of the point in mm.
        y: Y of the point in mm.
        s_value: laser power (S word).

    Returns:
        The list of G-Code lines; the final M5 is not included.
    """
    return ["G90", f"G0 X{x - POINT_LEAD_MM:.3f} Y{y:.3f}", f"M3 S{s_value:g}", f"G1 X{x:.3f} Y{y:.3f} F{FRAME_SPEED}"]


# Lines that modify the GRBL board instead of engraving: "$N=…" setting, "$RST=…" erase,
# "$N0=…" startup line, "$SLP" sleep.
_BOARD_CHANGE_RE = re.compile(r"\$(?:\d+\s*=|RST|N|SLP)", re.IGNORECASE)
_POWER_RE = re.compile(r"S\s*(\d+(?:\.\d*)?)", re.IGNORECASE)


def risky_lines(gcode_text, s_max, limit=10):
    """Lines of a G-Code (file from another tool, edited console) that change the GRBL configuration or ask for a
    power above `s_max`: to be confirmed before sending. At most `limit` lines, in file order; ";" and "(…)"
    comments ignored.

    Args:
        gcode_text: the G-Code to check.
        s_max: highest power (S word) accepted without confirmation.
        limit: maximum number of lines returned.

    Returns:
        The risky lines, stripped; empty if there are none.
    """
    # Common case (G-Code generated here) in a single pass over the text: neither "$" nor power above S-Max.
    if "$" not in gcode_text and all(float(v) <= s_max for v in _POWER_RE.findall(gcode_text)):
        return []
    found = []
    for raw in gcode_text.split("\n"):
        line = re.sub(r"\(.*?\)", "", raw.split(";", 1)[0]).strip()
        if not line:
            continue
        if line.startswith("$"):
            risky = _BOARD_CHANGE_RE.match(line) is not None
        else:
            risky = any(float(value) > s_max for value in _POWER_RE.findall(line))
        if risky:
            found.append(raw.strip())
            if len(found) >= limit:
                break
    return found


def ends_with_ok(response):
    """True if GRBL's reply is complete and accepted: its last line is "ok".

    Args:
        response: reply text of GRBL, None accepted.

    Returns:
        True if the last non blank line is "ok".
    """
    lines = [line.strip() for line in (response or "").splitlines() if line.strip()]
    return bool(lines) and lines[-1] == "ok"


def homing_succeeded(response):
    """True if GRBL's reply to "$H" ends with "ok". "ALARM:9" (limit switch not reached), "error:5" (homing disabled),
    "Pas de réponse" (no reply) or a truncated reply: position still unknown.

    Args:
        response: reply to "$H".

    Returns:
        True if the homing succeeded.
    """
    return ends_with_ok(response)


def parse_grbl_settings(response):
    """Reply to "$$" -> `{"$32": "1", "$22": "0", ...}` ("(...)" comments ignored).

    Args:
        response: reply to "$$", None accepted.

    Returns:
        Setting name to value, both as text.
    """
    grbl_settings = {}
    for line in (response or "").splitlines():
        line = line.strip()
        if line.startswith("$") and "=" in line:
            key, value = line.split("=", 1)
            grbl_settings[key.strip()] = value.split("(", 1)[0].strip()
    return grbl_settings


def read_grbl_settings(response):
    """Settings from an engraver reply to "$$", or {} if it is incomplete (no final "ok": timeout, refusal,
    disconnection). A missing setting would prove nothing there: without $22, the machine would be believed to have
    no homing.

    Args:
        response: reply to "$$".

    Returns:
        The settings, {} if the reply is incomplete.
    """
    return parse_grbl_settings(response) if ends_with_ok(response) else {}


# Numeric setting "$110=6000", optional "(…)" comment discarded. The other commands with
# the same form are never written: $RST=* erases the board, $N0=… runs at every startup
# (an M3 there would turn on the laser), $J=… moves the head, $SLP=… puts the board to sleep.
_SETTING_RE = re.compile(r"\s*\$(\d+)\s*=\s*([^\s(]+)")


def setting_lines(text):
    """Numeric "$N=value" settings of a text (displayed settings, imported file), without spaces or comment; any other
    line is ignored.

    Args:
        text: any text, None accepted.

    Returns:
        The "$N=value" lines, normalised.
    """
    lines = []
    for line in (text or "").splitlines():
        match = _SETTING_RE.match(line)
        if match:
            lines.append(f"${match.group(1)}={match.group(2)}")
    return lines


def response_setting_lines(response):
    """Setting lines of a reply to "$$" (every line starting with "$").

    Args:
        response: reply to "$$", None accepted.

    Returns:
        The stripped lines starting with "$".
    """
    return [line.strip() for line in (response or "").splitlines() if line.strip().startswith("$")]


def without_homing(gcode_text):
    """G-Code for an engraver without homing: each "$H" line becomes "G4 P0" (null pause, accepted by GRBL), which
    GRBL would have refused (error:5), stopping the job. The number of lines does not change: engraving tracking
    and resume stay aligned with the displayed G-Code. Return (text, number of replaced lines).

    Args:
        gcode_text: the whole program.

    Returns:
        (text, number of replaced lines).
    """
    lines = gcode_text.split("\n")
    replaced = 0
    for index, line in enumerate(lines):
        if line.strip().upper() == HOME:
            lines[index] = "G4 P0"
            replaced += 1
    return "\n".join(lines), replaced


def homing_support(grbl_settings):
    """Homing according to the settings read ($22):
    - None: unknown (settings not read, unreadable value), nothing changes;
    - (True, None): homing available;
    - (False, "disabled"): $22=0, homing disabled;
    - (False, "unsupported"): $22 absent, homing not supported.

    Args:
        grbl_settings: settings read from the engraver, `"$n"` to text value.

    Returns:
        None or (available, reason), as described above.
    """
    value = grbl_settings.get(HOMING_SETTING)
    if not grbl_settings or value is not None and not value.isdigit():
        return None
    if value is None:
        return False, "unsupported"
    if value == "0":
        return False, "disabled"
    return True, None
