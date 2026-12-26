"""Next step of the launch of an engraving, for the button of the launch block of "Graver" (engrave): what the user
must do now (connect, set the origin, compute, frame, launch…). Without Qt, testable alone; the engraver state
comes from models/machine_state.py.

    launch_step(ms.READY, homing_needed=False, has_gcode=True, stale=False, computing=False, framed=False,
                hold=False, resume=False)                                        # FRAME
"""
from laser_studio.models import machine_state as ms

# Steps: each has its label and explanation (i18n "launch.<step>", "launch.hint.<step>").
CONNECT = "connect"               # open the port chosen in the bottom panel
HOME = "home"                     # homing ($H), only if the machine supports it and it is not done
RESUME_JOB = "resume_job"         # resume the interrupted job (alarm, stop, drop), at the stop point
COMPUTE = "compute"               # compute the G-Code (none yet)
EMPTY = "empty"                   # nothing to engrave (empty drawing): button disabled
RECOMPUTE = "recompute"           # recompute it: the drawing or the settings changed since the computation
COMPUTING = "computing"           # computation in progress: button disabled
FRAME = "frame"                   # frame (a smaller button allows launching without framing)
LAUNCH = "launch"                 # launch the engraving
PAUSE = "pause"                   # engraving in progress
RESUME = "resume"                 # engraver paused
UNLOCK = "unlock"                 # alarm: unlock ($X)
DISCONNECT = "disconnect"         # engraver silent: disconnect it before retrying
HOMING = "homing"                 # homing in progress: button disabled
BUSY = "busy"                     # commands in progress (framing, move): button disabled
RECONNECTING = "reconnecting"     # USB drop during a job: button disabled

# Steps where the button has nothing to do: we wait for what is running to end.
WAITING = {COMPUTING, EMPTY, HOMING, BUSY, RECONNECTING}
# Steps of a new engraving, machine ready: a resume with the previous settings stays offered beside.
NEW_JOB_STEPS = {COMPUTE, RECOMPUTE, COMPUTING, EMPTY, FRAME, LAUNCH}


def second_resume(step, *, resume, resume_outdated):
    """True if "Reprendre le job" (resume the job) is offered as a second button: an interrupted job is waiting
    (`resume`), but the settings have changed since it was sent (`resume_outdated`); the main button then leads a
    new engraving (step `step`), and the resume sends the G-Code back as it had left.

    Args:
        step: current step.
        resume: an interrupted job can be resumed.
        resume_outdated: settings changed since it was sent.

    Returns:
        True to offer the second button.
    """
    return resume and resume_outdated and step in NEW_JOB_STEPS


def header_pause(step, follow_states):
    """Pause / Resume button of the header, for ALL engravings: PAUSE if one is running (that of the panel, step
    `step`, or a followed engraving, `follow_states`: states of controllers/job_follow.py), RESUME if all are
    paused, None if there is nothing to pause. Mixed states: PAUSE first, the safest.

    Args:
        step: step of the panel engraver.
        follow_states: states of the followed engravings.

    Returns:
        `PAUSE`, `RESUME` or None.
    """
    if step == PAUSE or any(state in ("starting", "running") for state in follow_states):
        return PAUSE
    if step == RESUME or "paused" in follow_states:
        return RESUME
    return None


def launch_step(state, *, homing_needed, has_gcode, stale, computing, framed, hold, resume=False, empty=False,
                resume_outdated=False):
    """Next step. `state`: engraver state (ms.*); `homing_needed`: the machine supports homing and it is not done;
    `has_gcode` / `stale`: a G-Code is ready / it no longer matches the settings; `computing`: computation in
    progress; `framed`: framing done since the last G-Code or last position change; `hold`: GRBL paused (Hold);
    `resume`: an interrupted job can be resumed (F8); `empty`: the drawing is empty; `resume_outdated`: the
    settings changed since the interrupted job was sent, the normal path (new engraving) goes before its resume
    (second_resume). Resume comes after unlocking and homing, which safety imposes first, and after a computation
    in progress.

    Args:
        state: engraver state (`ms.*`).
        homing_needed: homing supported and not done.
        has_gcode: a G-Code is ready.
        stale: it no longer matches the settings.
        computing: computation in progress.
        framed: framing done.
        hold: GRBL paused.
        resume: an interrupted job can be resumed.
        empty: the drawing is empty.
        resume_outdated: settings changed since that job.

    Returns:
        The next step.
    """
    if state == ms.STREAMING:
        return RESUME if hold else PAUSE
    if state == ms.ALARM:
        return UNLOCK
    if state == ms.DISCONNECTED:
        return CONNECT
    if state == ms.UNRESPONSIVE:
        return DISCONNECT
    if state == ms.RECONNECTING:
        return RECONNECTING
    if state == ms.HOMING:
        return HOMING
    if state == ms.COMMANDS:
        return BUSY
    if hold:                                          # pause outside engraving: nothing goes out before the resume
        return RESUME
    if homing_needed:
        return HOME
    if computing:
        return COMPUTING
    if resume and not resume_outdated:
        return RESUME_JOB
    if empty and (stale or not has_gcode):
        return EMPTY
    if not has_gcode:
        return COMPUTE
    if stale:
        return RECOMPUTE
    return LAUNCH if framed else FRAME
