"""Status pill of the engraver, in the header: what is said about the engraver in one word (Connected, Engraving 42
%, Paused, Alarm…), from already known states (models/machine_state.py, followed engravings). Without Qt.

    engraver_badge(ms.STREAMING, hold=False, percent=42, follows=[])          # (ENGRAVING, 42, None)
"""
from laser_studio.models import machine_state as ms

# Kinds of badge: each has its text (i18n "badge.<kind>") and its color (ui/app/header.py).
CONNECTED = "connected"
ENGRAVING = "engraving"
PAUSED = "paused"
ALARM = "alarm"
UNRESPONSIVE = "unresponsive"
RECONNECTING = "reconnecting"
HOMING = "homing"
BUSY = "busy"
KINDS = (CONNECTED, ENGRAVING, PAUSED, ALARM, UNRESPONSIVE, RECONNECTING, HOMING, BUSY)

# States of a followed engraving (controllers/job_follow.py) shown by the badge.
_FOLLOW_KINDS = {"starting": ENGRAVING, "running": ENGRAVING, "paused": PAUSED, "waiting": PAUSED}


def engraver_badge(state, *, hold, percent, follows):
    """(kind, percentage or None, index of the shown follow or None), or None if nothing to show. `state`: engraver
    state of the panel (ms.*); `hold`: GRBL paused; `percent`: progress of its engraving; `follows`: [(state,
    percentage)] of the active followed engravings, in launch order. Order: what requires acting on the panel
    engraver (alarm, silent, reconnection), its engraving, then the first followed engraving, then its idle
    state.

    Args:
        state: engraver state of the panel (`ms.*`).
        hold: GRBL paused.
        percent: progress of its engraving.
        follows: [(state, percentage)] of the followed engravings.

    Returns:
        (kind, percentage or None, follow index or None), or None.
    """
    if state in (ms.ALARM, ms.UNRESPONSIVE, ms.RECONNECTING):
        return {ms.ALARM: ALARM, ms.UNRESPONSIVE: UNRESPONSIVE, ms.RECONNECTING: RECONNECTING}[state], None, None
    if state == ms.STREAMING:
        return (PAUSED, percent, None) if hold else (ENGRAVING, percent, None)
    for index, (follow_state, follow_percent) in enumerate(follows):
        if follow_state in _FOLLOW_KINDS:
            return _FOLLOW_KINDS[follow_state], follow_percent, index
    if state == ms.HOMING:
        return HOMING, None, None
    if state == ms.COMMANDS:
        return BUSY, None, None
    if state == ms.READY:
        return (PAUSED, None, None) if hold else (CONNECTED, None, None)
    return None
