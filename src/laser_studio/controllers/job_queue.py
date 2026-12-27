"""Job queue: several engravings sent to the laser one after the other, without reconfiguring nor relaunching
between each.

The queue is saved to disk at each change and restored at startup (see save / load), so as not to lose it on
closing.
"""

import datetime
import json
import os
from dataclasses import dataclass
from collections.abc import Callable


from laser_studio.core.debug_log import get_logger, log_gcode_summary
from laser_common.files import get_background_writer
from laser_studio.core.paths import get_autosave_dir
from laser_studio.i18n import tr

log = get_logger()

QUEUE_FILENAME = "laser_studio_pro_queue.json"


@dataclass
class Engraver:
    """What the queue asks of the engraver (see EngraverController)."""

    # Is the port open?
    is_connected: Callable[[], bool]
    # Last known GRBL state (for the log).
    last_state: Callable[[], str]
    # No homing since connection: warns; False if cancelled.
    confirm_homed: Callable[[], bool]
    # Starts sending a G-Code; the function receives clean_end at the end. None: refused (engraver busy).
    start_stream: Callable[[str, Callable[[bool], None]], None]
    # End of a send: marker in the follow-up, position, 2D preview.
    stream_ended: Callable[[bool], None]
    # Engraver state polling, suspended during sends.
    pause_status_poll: Callable[[], None]
    resume_status_poll: Callable[[], None]
    # No more job running (notification, button states...).
    jobs_finished: Callable[[], None]
    # Can a job start (connected, no job, no homing, no alarm)? Otherwise, tells the user.
    may_send: Callable[[], bool] = lambda: True
    # G-Code that rewrites the GRBL configuration or exceeds S-Max: confirmed? (see confirm_safe_gcode)
    confirm_gcode: Callable[[str], bool] = lambda _gcode: True
    # Countdown before the first job (safety glasses); False if cancelled.
    countdown: Callable[[], bool] = lambda: True
    # The whole queue in ONE engraving tab (EngraverController.send_queue): the follow, False (refused) or
    # None (no tabs: the queue sends its jobs itself).
    run_in_tab: Callable[[list], object] = lambda _jobs: None


class JobQueueController:
    """List of the jobs, saving, and chaining of the sendings.

        queue = JobQueueController(
            tab, self, engraver,
            current_gcode=console_tab.gcode,
            log_to_console=self.log_message,
            sent_log=machine_panel.sent_gcode_log,
        )
        tab.run_requested.connect(queue.run)

    `tab`: the Queue tab (JobQueueTab). `parent`: window of the messages. `engraver`: see Engraver.
    `current_gcode()`: G-Code shown in the console, added by "Ajouter le G-Code actuel" (add the current G-Code).
    `log_to_console(text)`: message for the user (status bar). `sent_log`: tracking of the sent G-Code
    (SentGcodeLog: clear_lines, append_lines).
    """

    def __init__(self, tab, parent, engraver, current_gcode, log_to_console, sent_log, dialogs=None):
        self._tab = tab
        self._sent_log = sent_log
        # Dialogs (UserDialogs): those of the window, or an object
        # that answers in place of the user in tests.
        if dialogs is None:
            from laser_studio.ui.user_dialogs import UserDialogs
            dialogs = UserDialogs(parent)
        self._dialogs = dialogs
        self._engraver = engraver
        self._current_gcode = current_gcode
        self._log_to_console = log_to_console
        # [{"name": ..., "gcode": ...}], in send order; "confirm": True: the material must be changed before this
        # job (plate of a drawing larger than the bed), the queue then waits for the user.
        self.jobs = []
        self._running_index = 0

    # -- list

    def add_current_gcode(self):
        """Add the G-Code of the console to the queue, under a time stamped name."""
        gcode = self._current_gcode()
        if not gcode.strip():
            self._dialogs.warning(tr("queue.empty_title"), tr("queue.no_gcode"))
            return
        if not self._engraver.confirm_gcode(gcode):
            return
        time = datetime.datetime.now().strftime("%H:%M:%S")
        name = self._unique_name(f"Job {len(self.jobs) + 1} — {time}")
        log_gcode_summary(log, f"File : ajout de « {name} »", gcode)
        self.jobs.append({"name": name, "gcode": gcode})
        self._tab.add_job(name)
        self._update_status()
        self.save()

    def add_plates(self, jobs, replace=False):
        """Add the plates of a drawing: before each one (except the very first job of the queue), the user is asked
        to change the material.

        Args:
            jobs: list of (name, G-Code), already checked (accepts).
            replace: empty the queue first.
        """
        if replace:
            self.jobs = []
        for name, gcode in jobs:
            name = self._unique_name(name)
            log_gcode_summary(log, f"File : ajout de « {name} »", gcode)
            self.jobs.append({"name": name, "gcode": gcode, "confirm": True})
        self._tab.set_jobs([job["name"] for job in self.jobs])
        self._update_status()
        self.save()

    def accepts(self, gcode):
        """Checks before adding a G-Code to the queue (up to date, no GRBL setting…); asks the user if needed.

        Args:
            gcode: G-Code just computed, while its drawing is displayed.

        Returns:
            False if it is refused.
        """
        return self._engraver.confirm_gcode(gcode)

    def _unique_name(self, base_name):
        """Unique name in the queue: two jobs added within the same second had the same name, and reordering (by
        name) failed.

        Args:
            base_name: wanted name of the job.

        Returns:
            The name, numbered if already taken.
        """
        existing = {job["name"] for job in self.jobs}
        if base_name not in existing:
            return base_name
        n = 2
        while f"{base_name} ({n})" in existing:
            n += 1
        return f"{base_name} ({n})"

    def remove_selected(self):
        """Remove the selected job from the queue."""
        row = self._tab.selected_row()
        if row < 0:
            return
        self._tab.remove_job(row)
        del self.jobs[row]
        self._update_status()
        self.save()

    def clear(self):
        """Empty the queue and save it."""
        self.jobs = []
        self._tab.set_jobs([])
        self._update_status()
        self.save()

    def on_reordered(self):
        """After a drag and drop in the list: the queue follows the displayed order (jobs matched again by their
        unique name).
        """
        by_name = {job["name"]: job for job in self.jobs}
        new_order = [
            by_name[name] for name in self._tab.job_names() if name in by_name
        ]
        if len(new_order) == len(self.jobs):
            self.jobs = new_order
            self.save()

    def _update_status(self):
        n = len(self.jobs)
        if n == 0:
            self._tab.set_status(tr("queue.status_empty"))
        else:
            self._tab.set_status(tr("queue.status_count").format(count=n))

    # -- saving

    def save(self):
        """Silent save: an error here must never interrupt the user (like the automatic save)."""
        try:
            path = os.path.join(get_autosave_dir(), QUEUE_FILENAME)
            writer = get_background_writer()
            error = writer.pop_error(path)
            if error is not None:
                self._log_to_console(
                    tr("queue.save_failed").format(error=error)
                )
            # Shallow copy (the G-Code texts are shared):
            # serialization and writing happen in the writer thread.
            snapshot = [dict(job) for job in self.jobs]
            writer.submit(path, lambda: json.dumps(snapshot))
        except Exception:
            log.exception("File d'attente : sauvegarde impossible")

    def load(self):
        """Restore the queue of the previous session (at startup)."""
        path = os.path.join(get_autosave_dir(), QUEUE_FILENAME)
        if not os.path.exists(path):
            return
        try:
            with open(path, encoding="utf-8") as f:
                loaded = json.load(f)
            if not isinstance(loaded, list):
                return
            self.jobs = []
            for job in loaded:
                if isinstance(job, dict) and "name" in job and "gcode" in job:
                    # Queues saved before the fix: names deduplicated.
                    job["name"] = self._unique_name(job["name"])
                    self.jobs.append(job)
        except Exception:
            log.warning("File d'attente illisible : elle repart vide", exc_info=True)
            self.jobs = []
            return
        self._tab.set_jobs([job["name"] for job in self.jobs])
        self._update_status()

    # -- sending

    def run(self):
        """Send the jobs one after the other: as soon as a job ends cleanly, the next one starts. An error or an
        interruption stops the queue (the rest is not sent blindly).
        """
        engraver = self._engraver
        log.info(
            "File : clic sur « Lancer la file » (%d job(s), port ouvert=%s)",
            len(self.jobs),
            engraver.is_connected(),
        )
        if not self.jobs:
            log.warning("File : vide, abandon")
            self._dialogs.warning(tr("queue.empty_title"), tr("queue.status_empty"))
            return
        if not engraver.may_send():
            log.warning("File : envoi impossible dans l'état du graveur (%s), abandon", engraver.last_state())
            return
        if not engraver.confirm_homed():
            log.info("File : annulée à l'avertissement « pas de homing »")
            return
        if not self._dialogs.confirm_default_no(tr("queue.confirm_title"),
                                                tr("queue.confirm_body").format(count=len(self.jobs))):
            log.info("File : annulée à la confirmation")
            return
        if not engraver.countdown():
            log.info("File : annulée pendant le compte à rebours")
            return
        log.info(
            "File : démarrage, dernier état GRBL connu %s",
            engraver.last_state(),
        )
        follow = engraver.run_in_tab([dict(job) for job in self.jobs])
        if follow is False:
            return
        if follow is not None:                      # the engraving tab chains the jobs
            self._tab.set_run_enabled(False)
            sent = [dict(job) for job in self.jobs]
            follow.state_changed.connect(lambda state: self._on_tab_state(state, follow, sent))
            return
        self._running_index = 0
        self._sent_log.clear_lines()
        self._tab.set_run_enabled(False)
        engraver.pause_status_poll()
        self._run_next()

    def _run_next(self):
        total = len(self.jobs)
        if self._running_index >= total:
            log.info("File : terminée, %d job(s) envoyés", total)
            self._log_to_console(tr("queue.finished_log"))
            self._engraver.resume_status_poll()
            self._engraver.jobs_finished()
            self._dialogs.info(tr("queue.done_title"), tr("queue.done_body"))
            self._tab.set_run_enabled(True)
            self.clear()
            return
        job = self.jobs[self._running_index]
        index = self._running_index + 1
        self._tab.select_job(self._running_index)
        log_gcode_summary(
            log, f"File : job {index}/{total} « {job['name']} »", job["gcode"]
        )
        self._log_to_console(
            tr("queue.job_log").format(
                name=job["name"], index=index, total=total
            )
        )
        self._tab.set_status(
            tr("queue.in_progress").format(
                name=job["name"], index=index, total=total
            )
        )
        self._sent_log.append_lines(
            [
                tr("queue.sent_log_job").format(
                    index=index, total=total, name=job["name"]
                )
            ]
        )
        if self._engraver.start_stream(job["gcode"], self._on_job_finished) is None:
            self._on_job_finished(False)            # engraver busy: the queue stops

    def _forget_done(self, done):
        """Plates already engraved when the queue stops: removed, so as not to be engraved again on the next material.
        The other jobs (added by hand) stay, as before.

        Args:
            done: jobs finished cleanly.
        """
        names = {job["name"] for job in done if job.get("confirm")}
        if not names:
            return
        self.jobs = [job for job in self.jobs if job["name"] not in names]
        self._tab.set_jobs([job["name"] for job in self.jobs])
        self._update_status()
        self.save()

    def _on_tab_state(self, state, follow, sent):
        """State of the follow of the queue (engraving tab): at the end, as for sending by the queue itself."""
        if state not in ("finished", "cancelled", "interrupted", "refused"):
            return
        log.info("File : fin dans l'onglet de gravure, état %s", state)
        self._tab.set_run_enabled(True)
        if state != "finished":
            self._forget_done(sent[:getattr(follow, "index", 0)])
            self._dialogs.warning(tr("queue.stopped_title"), tr("queue.stopped_body"))
            return
        self._log_to_console(tr("queue.finished_log"))
        self._dialogs.info(tr("queue.done_title"), tr("queue.done_body"))
        self.clear()

    def _on_job_finished(self, clean_finish):
        log.info(
            "File : job %d terminé, fin propre=%s",
            self._running_index + 1,
            clean_finish,
        )
        self._engraver.stream_ended(clean_finish)
        if not clean_finish:
            self._stop()
            return
        self._running_index += 1
        if self._running_index < len(self.jobs) and self.jobs[self._running_index].get("confirm"):
            # Non blocking: the emergency stop of another engraver stays reachable while the material is changed.
            self._dialogs.ask_material_change(self.jobs[self._running_index]["name"], self._on_material_changed)
            return
        self._run_next()

    def _on_material_changed(self, ready):
        """Answer to "change the material": the next job, after the countdown; otherwise the queue stops.

        Args:
            ready: True if the material is in place.
        """
        if ready and self._engraver.countdown():
            self._run_next()
        else:
            self._stop()

    def _stop(self):
        """The queue stops before its end; the jobs left stay in it."""
        self._tab.set_run_enabled(True)
        self._engraver.resume_status_poll()
        self._engraver.jobs_finished()
        self._forget_done(self.jobs[:self._running_index])
        self._dialogs.warning(tr("queue.stopped_title"), tr("queue.stopped_body"))
