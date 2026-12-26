"""State of the engraver as seen by the application, and what may be sent to it in each state. A single table
decides for all: the controllers ask it for permission before sending, and the buttons are enabled or grayed out
according to it. Without Qt, testable alone.

The state is never saved separately: it is deduced from what is true at the moment (port open, activity in
progress, last state reported by GRBL), so it cannot diverge from reality.

    state = machine_state(connected=True, activity=None, grbl_state="Idle")    # READY
    allowed(state, JOG)                                                          # True
"""

# States
DISCONNECTED = "disconnected"     # port closed
RECONNECTING = "reconnecting"     # USB drop during a job: reopening of the port in progress
UNRESPONSIVE = "unresponsive"     # port open, but the engraver no longer answers (off, board stuck)
READY = "ready"                   # connected, nothing running
ALARM = "alarm"                   # GRBL in alarm (limit switch, reset while moving…): unlock or homing
COMMANDS = "commands"             # short commands running (move, framing, console…)
HOMING = "homing"                 # homing cycle ($H), up to 90 s
STREAMING = "streaming"           # job being sent

# Activities launched by the application (MachineConnection notes them at start and clears them at the end).
ACTIVITY_COMMANDS = "commands"
ACTIVITY_HOMING = "homing"
ACTIVITY_STREAMING = "streaming"

# Actions
CONNECT = "connect"               # open the port
DISCONNECT = "disconnect"         # close the port
JOG = "jog"                       # moves, framing, zero, return to zero
CONSOLE = "console"               # command typed in the direct console
HOME = "home"                     # homing
UNLOCK = "unlock"                 # $X
MACRO = "macro"                   # user macro
SEND_JOB = "send_job"             # "Envoyer au laser" (send to laser), "Répéter" (repeat), queue
SETTINGS = "settings"             # read or write the $$ settings
REALTIME = "realtime"             # pause, resume, reset, emergency stop

# What is allowed in each state.
# - COMMANDS keeps moves and console active: a short command (a move) lasts a few
#   milliseconds, the buttons do not blink; the next one simply waits for the end of the previous one.
# - During a homing or a job, only real-time commands go through: everything else would slip
#   between the job lines, or distort the homing.
# - In alarm, GRBL refuses movements: only unlocking, homing, the console (to type $X or
#   $H) and reading the settings remain useful.
ALLOWED = {
    DISCONNECTED: {CONNECT},
    RECONNECTING: set(),
    UNRESPONSIVE: {DISCONNECT},
    READY: {DISCONNECT, JOG, CONSOLE, HOME, UNLOCK, MACRO, SEND_JOB, SETTINGS, REALTIME},
    ALARM: {DISCONNECT, CONSOLE, HOME, UNLOCK, SETTINGS, REALTIME},
    COMMANDS: {DISCONNECT, JOG, CONSOLE, REALTIME},
    HOMING: {REALTIME},
    STREAMING: {REALTIME},
}

# States where we wait for an activity to end ("Graveur occupé" (engraver busy) message), as opposed to alarm.
BUSY = {COMMANDS, HOMING, STREAMING, RECONNECTING}


def machine_state(connected, activity=None, grbl_state=None, reconnecting=False, unresponsive=False):
    """State of the engraver: `connected` (port open), `activity` (ACTIVITY_*, or None), `grbl_state` (last state
    reported by GRBL: "Idle", "Run", "Alarm"…), `reconnecting` (port being reopened), `unresponsive` (no more
    reply to status requests).

    Args:
        connected: port open.
        activity: `ACTIVITY_*`, or None.
        grbl_state: last GRBL state, or None.
        reconnecting: port being reopened.
        unresponsive: no reply to status requests.

    Returns:
        The engraver state.
    """
    if reconnecting:
        return RECONNECTING
    if not connected:
        return DISCONNECTED
    if unresponsive:
        return UNRESPONSIVE
    if activity == ACTIVITY_STREAMING:
        return STREAMING
    if activity == ACTIVITY_HOMING:
        return HOMING
    if activity == ACTIVITY_COMMANDS:
        return COMMANDS
    if grbl_state == "Alarm":
        return ALARM
    return READY


def allowed(state, action):
    """True if `action` is allowed in state `state`.

    Args:
        state: engraver state.
        action: action name.

    Returns:
        True if allowed.
    """
    return action in ALLOWED.get(state, ())
