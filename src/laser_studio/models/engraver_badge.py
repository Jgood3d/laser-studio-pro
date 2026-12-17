"""Pastille d'état du graveur, dans l'en-tête : ce qu'on dit du graveur en un mot (Connecté, En gravure 42 %,
En pause, Alarme…), d'après des états déjà connus (models/machine_state.py, gravures suivies). Sans Qt.

    engraver_badge(ms.STREAMING, hold=False, percent=42, follows=[])          # (ENGRAVING, 42, None)
"""
from laser_studio.models import machine_state as ms

# Sortes de pastille : chacune a son texte (i18n « badge.<sorte> ») et sa couleur (ui/app/header.py).
CONNECTED = "connected"
ENGRAVING = "engraving"
PAUSED = "paused"
ALARM = "alarm"
UNRESPONSIVE = "unresponsive"
RECONNECTING = "reconnecting"
HOMING = "homing"
BUSY = "busy"
KINDS = (CONNECTED, ENGRAVING, PAUSED, ALARM, UNRESPONSIVE, RECONNECTING, HOMING, BUSY)

# États d'une gravure suivie (controllers/job_follow.py) montrés par la pastille.
_FOLLOW_KINDS = {"starting": ENGRAVING, "running": ENGRAVING, "paused": PAUSED}


def engraver_badge(state, *, hold, percent, follows):
    """(sorte, pourcentage ou None, indice du suivi montré ou None), ou None si rien à montrer.
    `state` : état du graveur du panneau (ms.*) ; `hold` : GRBL en pause ; `percent` : avancement de sa gravure ;
    `follows` : [(état, pourcentage)] des gravures suivies actives, dans l'ordre de lancement.
    Ordre : ce qui demande d'agir sur le graveur du panneau (alarme, muet, reconnexion), sa gravure, puis la
    première gravure suivie, puis son état au repos."""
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
