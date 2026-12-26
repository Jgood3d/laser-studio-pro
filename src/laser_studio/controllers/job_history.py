"""Recording of each engraving in the history (models/job_history.py): start and end of the sending, real duration,
estimated duration when the G-Code comes from a generation, outcome, statistics of the G-Code and settings of the
machine.

    recorder = JobHistoryRecorder(history, connection, context=lambda: {...})
    engraver.stream_starting.connect(recorder.job_started)
    engraver.stream_ended.connect(recorder.job_ended)
    job.generated.connect(recorder.remember_estimate)

Actions of the "Historique des gravures" (engraving history) window (it emits, these functions act on the model):

    dialog.export_requested.connect(lambda: export_history(history, dialogs))
    dialog.clear_requested.connect(lambda: clear_history(history, dialogs))
"""
import hashlib
import statistics
import threading
import time

from laser_common.gcode.stats import gcode_statistics
from laser_studio.i18n import tr

# Issue d'une gravure (champ « result »).
DONE = "done"            # tout envoyé, machine revenue à l'arrêt
STOPPED = "stopped"      # arrêtée par l'utilisateur (Reset, arrêt d'urgence)
ERROR = "error"          # GRBL a refusé une ligne : machine arrêtée
INTERRUPTED = "interrupted"   # autre fin non propre (liaison perdue…)

# Estimation recalée sur l'historique (duration_factor) : au moins FACTOR_MIN_JOBS gravures terminées du profil
# machine, les FACTOR_RECENT_JOBS dernières ; un job plus court que FACTOR_MIN_SECONDS mesure surtout le
# démarrage de la machine.
FACTOR_MIN_JOBS = 3
FACTOR_RECENT_JOBS = 20
FACTOR_MIN_SECONDS = 30.0


def duration_factor(entries, profile):
    """(factor, number of engravings): median of real duration / estimated duration over the last finished
    engravings of the machine profile `profile` (entries of JobHistory, oldest to newest); None as long as there
    are fewer than FACTOR_MIN_JOBS. Simulations do not count.

    Args:
        entries: history entries, oldest first.
        profile: name of the machine profile.

    Returns:
        The pair (factor, number of engravings), or None.
    """
    ratios = [entry["duration_s"] / entry["estimated_s"] for entry in entries
              if entry.get("result") == DONE and entry.get("profile") == profile and not entry.get("simulation")
              and (entry.get("estimated_s") or 0) >= FACTOR_MIN_SECONDS and entry.get("duration_s")]
    ratios = ratios[-FACTOR_RECENT_JOBS:]
    if len(ratios) < FACTOR_MIN_JOBS:
        return None
    return statistics.median(ratios), len(ratios)


def _key(gcode_text):
    return hashlib.sha1(gcode_text.encode("utf-8", "replace")).hexdigest()


class JobHistoryRecorder:
    """`history`: JobHistory; `connection`: MachineConnection (sending thread: acknowledged lines, stop on error or
    by the user); `context()`: settings to note (machine profile, maximum speed, acceleration, S-Max, laser
    command); `clock()`: time (seconds), replaceable for tests.

    Simulated engraver (connection.simulation_speed(), LASER_STUDIO_SIMULATION): the measured duration is
    multiplied by the speed factor of the simulation, to give that of the simulated machine, comparable with the
    estimate; the factor is noted ("simulation").
    """

    def __init__(self, history, connection, context=dict, clock=time.time, estimates=None):
        self.history = history
        self.connection = connection
        self._context = context
        self._clock = clock
        # Empreinte du G-Code généré -> durée estimée (s) ; partagé par les enregistreurs des onglets de suivi.
        self._estimates = {} if estimates is None else estimates
        self._current = None

    def for_connection(self, connection):
        """Recorder of an engraving sent by another connection (follow tab of a USB engraver): same history, same
        context and same estimated durations.

        Args:
            connection: other machine connection.

        Returns:
            A new recorder.
        """
        return JobHistoryRecorder(self.history, connection, context=self._context, clock=self._clock,
                                  estimates=self._estimates)

    def remember_estimate(self, gcode_text, _lines=0, _avg_power=0.0, seconds=0.0):
        """G-Code generated (signal JobController.generated): its estimated duration, found again if it is sent.

        Args:
            gcode_text: G-Code generated.
            _lines: unused.
            _avg_power: unused.
            seconds: estimated duration in seconds.
        """
        self._estimates = {_key(gcode_text): float(seconds)}

    def job_started(self, gcode_text, resumed_from_line=None):
        """`resumed_from_line`: resume of a stopped engraving, at this line of the G-Code (noted in the entry).

        Args:
            gcode_text: G-Code sent.
            resumed_from_line: line where a stopped engraving resumes, None for a new one.
        """
        started = self._clock()
        entry = {"started_at": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(started)),
                 "estimated_s": self._estimates.get(_key(gcode_text))}
        if resumed_from_line is not None:
            entry["resumed_from_line"] = resumed_from_line
        entry.update(self._context())
        speed = getattr(self.connection, "simulation_speed", lambda: None)()
        if speed:
            entry["simulation"] = speed
        stats = {}
        # Statistiques calculées à côté : environ une seconde pour un gros G-Code d'image.
        worker = threading.Thread(target=lambda: stats.update(gcode_statistics(gcode_text)), daemon=True)
        worker.start()
        self._current = (started, entry, stats, worker)

    def job_ended(self, clean_finish):
        """Add the finished engraving to the history (result, duration, statistics). Return the entry, or None if no
        engraving was being recorded.

        Args:
            clean_finish: True if the engraving ran to its end.

        Returns:
            The history entry, or None.
        """
        if self._current is None:
            return None
        started, entry, stats, worker = self._current
        self._current = None
        worker.join(timeout=10)
        streamer = getattr(self.connection, "streamer", None)
        if clean_finish:
            result = DONE
        elif getattr(streamer, "stopped_on_error", False):
            result = ERROR
        elif getattr(streamer, "stopped_by_user", False):
            result = STOPPED
        else:
            result = INTERRUPTED
        elapsed = (self._clock() - started) * (entry.get("simulation") or 1.0)
        entry.update(result=result, duration_s=round(elapsed, 1),
                     acked_lines=getattr(streamer, "acked", None))
        entry.update({k: stats.get(k) for k in ("lines", "burn_mm", "travel_mm", "max_feed", "max_power", "bounds")})
        self.history.append(entry)
        return entry


def export_history(history, dialogs):
    """Export the history as CSV, into the file chosen by the user. Return the path, or None.

    Args:
        history: job history.
        dialogs: dialogs of the application.

    Returns:
        The path of the file, or None.
    """
    path = dialogs.save_file(tr("history.export"), "historique-gravures.csv", tr("history.csv_filter"))
    if not path:
        return None
    try:
        history.export_csv(path)
    except OSError as error:
        dialogs.warning(tr("history.title"), str(error))
        return None
    return path


def clear_history(history, dialogs):
    """Clear the history, after confirmation (No by default). Return True if it was cleared.

    Args:
        history: job history.
        dialogs: dialogs of the application.

    Returns:
        True if the history was cleared.
    """
    if not dialogs.confirm_default_no(tr("history.title"), tr("history.clear_question")):
        return False
    history.clear()
    return True
