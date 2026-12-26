"""Next step of the launch of an engraving, for the button of the launch block of "Graver" (engrave): what the user
must do now (connect, set the origin, compute, frame, launch…). Without Qt, testable alone; the engraver state
comes from models/machine_state.py.

    launch_step(ms.READY, homing_needed=False, has_gcode=True, stale=False, computing=False, framed=False,
                hold=False, resume=False)                                        # FRAME
"""
from laser_studio.models import machine_state as ms

# Étapes : chacune a son libellé et son explication (i18n « launch.<étape> », « launch.hint.<étape> »).
CONNECT = "connect"               # ouvrir le port choisi dans le panneau du bas
HOME = "home"                     # homing ($H), seulement si la machine le gère et qu'il n'est pas fait
RESUME_JOB = "resume_job"         # reprendre le job interrompu (alarme, arrêt, coupure), au point d'arrêt
COMPUTE = "compute"               # calculer le G-Code (aucun encore)
EMPTY = "empty"                   # rien à graver (dessin vide) : bouton inactif
RECOMPUTE = "recompute"           # le recalculer : le dessin ou les réglages ont changé depuis le calcul
COMPUTING = "computing"           # calcul en cours : bouton inactif
FRAME = "frame"                   # cadrer (un bouton plus petit permet de lancer sans cadrer)
LAUNCH = "launch"                 # lancer la gravure
PAUSE = "pause"                   # gravure en cours
RESUME = "resume"                 # graveur en pause
UNLOCK = "unlock"                 # alarme : déverrouiller ($X)
DISCONNECT = "disconnect"         # graveur muet : le déconnecter avant de réessayer
HOMING = "homing"                 # homing en cours : bouton inactif
BUSY = "busy"                     # commandes en cours (cadrage, déplacement) : bouton inactif
RECONNECTING = "reconnecting"     # coupure USB pendant un job : bouton inactif

# Étapes où le bouton n'a rien à faire : on attend la fin de ce qui tourne.
WAITING = {COMPUTING, EMPTY, HOMING, BUSY, RECONNECTING}
# Étapes d'une nouvelle gravure, machine prête : une reprise aux réglages d'avant y reste proposée à côté.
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
    if hold:                                          # pause hors gravure : rien ne part avant la reprise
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
