"""Étape suivante du lancement d'une gravure, pour le bouton du bloc de lancement de « Graver » : ce que
l'utilisateur doit faire maintenant (se connecter, faire l'origine, calculer, cadrer, lancer…). Sans Qt,
testable seul ; l'état du graveur vient de models/machine_state.py.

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
    """Vrai si « Reprendre le job » est proposé en second bouton : un job interrompu attend (`resume`), mais les
    réglages ont changé depuis son envoi (`resume_outdated`) ; le bouton principal mène alors une nouvelle gravure
    (étape `step`), et la reprise renvoie le G-Code tel qu'il était parti."""
    return resume and resume_outdated and step in NEW_JOB_STEPS


def header_pause(step, follow_states):
    """Bouton Pause / Reprendre de l'en-tête, pour TOUTES les gravures : PAUSE si l'une tourne (celle du panneau,
    étape `step`, ou une gravure suivie, `follow_states` : états de controllers/job_follow.py), RESUME si toutes
    sont en pause, None s'il n'y a rien à mettre en pause. États mêlés : PAUSE d'abord, le plus sûr."""
    if step == PAUSE or any(state in ("starting", "running") for state in follow_states):
        return PAUSE
    if step == RESUME or "paused" in follow_states:
        return RESUME
    return None


def launch_step(state, *, homing_needed, has_gcode, stale, computing, framed, hold, resume=False, empty=False,
                resume_outdated=False):
    """Étape suivante. `state` : état du graveur (ms.*) ; `homing_needed` : la machine gère le homing et il
    n'est pas fait ; `has_gcode` / `stale` : un G-Code est prêt / il ne correspond plus aux réglages ;
    `computing` : calcul en cours ; `framed` : cadrage fait depuis le dernier G-Code ou le dernier changement
    de position ; `hold` : GRBL en pause (Hold) ; `resume` : un job interrompu peut être repris (F8) ; `empty` :
    le dessin est vide ; `resume_outdated` : les réglages ont changé depuis l'envoi du job interrompu, le parcours
    normal (nouvelle gravure) passe avant sa reprise (second_resume). La reprise vient après le déverrouillage et
    l'origine, que la sécurité impose avant, et après un calcul en cours."""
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
