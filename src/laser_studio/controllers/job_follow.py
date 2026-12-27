"""Parallel engravings: each one is followed in its own tab.

The Engraver panel is used to prepare and launch; at launch, the engraving is handed to a follow (its tab) and
the panel is freed to prepare the next job on another machine. A machine stays busy as long as its tab is open.
No limit on the number of machines or Compagnons.

- `JobFollow`: machine of a Compagnon, which engraves on its own; the follow only listens to the events of its
  machine (RemoteMachine opened without connecting it) and relays pause, resume, stop and emergency stop. An
  engraving already running (at startup, or when connecting the panel to an engraving machine) also has its tab
  (`follow_running`);
- `LocalJobFollow`: USB engraver; the follow receives the open serial link of the panel
  (MachineConnection.hand_over, without reopening the port) and sends the lines itself: its tab does not close
  during the engraving.

    follows = JobFollowController(compagnon.remote_for, dialogs)
    follows.opened.connect(window_tabs.open_follow_tab)
    follows.launch("compagnon:abc/m1", gcode, machine_gcode)
"""
import threading

from PyQt6.QtCore import QObject, pyqtSignal

from laser_common.grbl.streaming import gcode_lines
from laser_studio.compagnon import default_file_name
from laser_studio.compagnon.client import CompagnonError
from laser_studio.controllers.machine_connection import resumed_offset
from laser_studio.core.debug_log import get_logger
from laser_studio.i18n import tr

log = get_logger()

# State of a followed engraving.
STARTING = "starting"          # file upload, launch requested
RUNNING = "running"
PAUSED = "paused"
WAITING = "waiting"            # queue: job finished, material to change before the next (continue_queue)
FINISHED = "finished"
CANCELLED = "cancelled"        # stopped by the user
INTERRUPTED = "interrupted"    # emergency stop, port lost, error
REFUSED = "refused"            # the Compagnon did not launch the engraving
ACTIVE_STATES = (STARTING, RUNNING, PAUSED, WAITING)


class _Follow(QObject):
    """What the tabs and the controller read of a followed engraving, USB or Compagnon.

    Signals: state_changed(state); progress(engraved G-Code lines, total); position(x, y) of the head;
    log(message); job_changed(): next job of the queue. `gcode_text`: the G-Code shown in the tab (flat); `port`:
    the busy machine.

    Queue (`queue`, [{name, gcode, stream, info, confirm}]): its jobs run one after the other in the same follow; each
    clean end launches the next, the first failure stops the queue (final state of the engraving). `index`: the
    current job. Without queue, `queue` is empty. `confirm`: the material must be changed before this job; the follow
    stays WAITING, nothing is sent until continue_queue.
    """

    state_changed = pyqtSignal(str)
    job_changed = pyqtSignal()
    progress = pyqtSignal(int, int)
    position = pyqtSignal(float, float)
    log = pyqtSignal(str)
    local = False                      # true: Laser Studio sends the lines itself (USB engraver)

    def __init__(self, port, gcode_text, parent=None, queue=None):
        super().__init__(parent)
        self.port = port
        self.gcode_text = gcode_text
        self.total = len(gcode_lines(gcode_text))
        self.state = STARTING
        self.acked = 0
        self.queue = queue or []
        self._began = -1                   # last job of the queue really launched
        self.index = 0

    @property
    def started(self):
        """False if the current job never began (queue stopped while waiting for the material): nothing to resume."""
        return self._began == self.index

    def _next_job(self):
        """Job of the queue finished cleanly: move to the next (G-Code, total, progress); False if there is none
        left.

        Returns:
            False if the queue is finished.
        """
        if self.index + 1 >= len(self.queue):
            return False
        self.index += 1
        self.gcode_text = self.queue[self.index]["gcode"]
        self.total, self.acked = len(gcode_lines(self.gcode_text)), 0
        log.info("Suivi : file sur %s, job %d/%d", self.port, self.index + 1, len(self.queue))
        self.job_changed.emit()
        if self.queue[self.index].get("confirm"):
            self._set_state(WAITING)
        else:
            self._start_job()
        return True

    def _start_job(self):
        """Launch the current job of the queue."""
        raise NotImplementedError

    def continue_queue(self):
        """Material changed (user): launch the waiting job; nothing if the queue is not waiting."""
        if self.state == WAITING:
            log.info("Suivi : matière changée sur %s, job %d/%d", self.port, self.index + 1, len(self.queue))
            self._start_job()

    @property
    def active(self):
        """True as long as the engraving is not finished (running, paused, or not launched yet)."""
        return self.state in ACTIVE_STATES

    def _set_state(self, state):
        if state != self.state:
            self.state = state
            self.state_changed.emit(state)


class JobFollow(_Follow):
    """An engraving launched on a machine of a Compagnon (`port`: "compagnon:<id>/<machine>")."""

    _started = pyqtSignal(dict)        # Compagnon replies, received in a background thread
    _refused = pyqtSignal(str)
    _ended = pyqtSignal(dict)          # history record re-read (background thread)

    def __init__(self, remote, port, gcode_text, parent=None, queue=None):
        super().__init__(port, gcode_text, parent, queue)
        self.remote = remote
        self.job_id = None
        self._offset = 0               # resumed engraving: lines of the displayed G-Code before the 1st engraved
        self._started.connect(self._on_started)
        self._refused.connect(self._on_refused)
        self._ended.connect(self._on_finished)
        remote.status.connect(self._on_status)
        remote.job_progress.connect(self._on_progress)
        remote.job_finished.connect(self._on_finished)
        remote.position.connect(lambda x, y, _z: self.position.emit(x, y))
        remote.failed.connect(self.log)

    @property
    def label(self):
        """Label of the followed machine."""
        return self.remote.label

    def start(self, stream_text, name, **info):
        """Send `stream_text` (what the machine receives) to the Compagnon and launch its engraving; `info`:
        thumbnail, estimated_seconds.

        Args:
            stream_text: G-Code sent to the machine.
            name: name of the file on the Compagnon.
            info: `thumbnail` and `estimated_seconds`.
        """
        self.remote.open(connect=False)
        self.remote.start_job(stream_text, name, on_started=self._started.emit, on_refused=self._refused.emit,
                              **info)

    def attach(self, job):
        """Follow the engraving `job` (Compagnon summary) already running on the machine, instead of launching one.

        Args:
            job: summary of the engraving given by the Compagnon.
        """
        self.job_id = job.get("id")
        self._offset = resumed_offset(job, self.gcode_text)
        log.info("Suivi : gravure %s déjà en cours sur %s", self.job_id, self.port)
        self.remote.open(connect=False)
        self.log.emit(tr("remote.following").format(name=job.get("name", ""), port=self.label))
        self._on_progress(job)                         # lines already engraved: right away in the preview

    def pause(self):
        """Ask the Compagnon to pause the engraving."""
        self.remote.job_action("pause")

    def resume(self):
        """Ask the Compagnon to resume the engraving."""
        self.remote.job_action("resume")

    def cancel(self):
        """Ask the Compagnon to cancel the engraving."""
        if self.state == WAITING:                      # nothing runs on the machine: the queue simply ends
            self._set_state(CANCELLED)
            return
        self.remote.job_action("cancel")

    def emergency_stop(self):
        """Ask the Compagnon for an emergency stop of the machine."""
        self.remote.emergency_stop()
        if self.state == WAITING:
            self._set_state(CANCELLED)

    def _start_job(self):
        job, self.job_id = self.queue[self.index], None
        self._offset = 0
        self._set_state(STARTING)
        self.remote.start_job(job["stream"], default_file_name(), on_started=self._started.emit,
                              on_refused=self._refused.emit, **job["info"])

    def close(self):
        """Stop following the engraving (it goes on on the Compagnon if not finished)."""
        self.remote.close(disconnect=False)

    # -- Compagnon events

    def _on_started(self, job):
        self.job_id = job.get("id")
        log.info("Suivi : gravure %s lancée sur %s", self.job_id, self.port)
        self.log.emit(tr("follow.started_log").format(machine=self.label))
        self._set_state(RUNNING)
        # A very short job may have finished (job.finished received, ignored: job_id still unknown) before this reply.
        self._read_record()

    def _on_refused(self, message):
        self.log.emit(message)
        self._set_state(REFUSED)

    def _on_status(self, machine):
        """Machine state (snapshot, machine.state): its engraving is no longer ours while no job.finished arrived
        (finished before the stream opened): its history record is read again.

        Args:
            machine: state of the machine.
        """
        if self.job_id is None or not self.active or "job" not in machine:
            return
        if (machine["job"] or {}).get("id") != self.job_id:
            self._read_record()

    def _read_record(self):
        """Read again the history record of the followed engraving (in the background): finished, it ends the follow
        like a job.finished (received twice, the second one is ignored).
        """
        job_id = self.job_id

        def ended(jobs):
            record = next((job for job in jobs if job.get("id") == job_id), None)
            if record is not None and record.get("status") != "running":
                self._ended.emit(record)
        self.remote.run(lambda: self.remote.client.jobs(self.remote.machine_id), on_success=ended, report=False)

    def _on_progress(self, job):
        if self.job_id is None or job.get("id") != self.job_id or not self.active:
            return
        self.acked = job.get("acked", self.acked)
        self.progress.emit(self.acked + self._offset, self.total)
        self._set_state(PAUSED if job.get("status") == "paused" else RUNNING)

    def _on_finished(self, record):
        if self.job_id is None or record.get("id") != self.job_id or not self.active:
            return
        self.acked = record.get("acked", self.acked)
        self.progress.emit(self.acked + self._offset, self.total)
        status = record.get("status")
        if status == "finished":
            self.job_id = None                         # late events of the finished job: ignored
            if self._next_job():
                return
        self._set_state(FINISHED if status == "finished" else CANCELLED if status == "cancelled" else INTERRUPTED)


class LocalJobFollow(_Follow):
    """An engraving on a USB engraver, sent by `connection` (MachineConnection received from the panel through
    hand_over); `label`: "/dev/ttyUSB0 - USB Serial". `recorder` (JobHistoryRecorder on `connection`, or None)
    notes the engraving in the history. Resume (EngraverController.resume_job): `offset` lines of the whole job
    before the first one sent (preview, `acked` count in lines of the whole job), `start_line` noted in the
    history.
    """

    local = True

    def __init__(self, connection, port, label, gcode_text, recorder=None, offset=0, start_line=None, parent=None,
                 queue=None):
        super().__init__(port, gcode_text, parent, queue)
        self.connection = connection
        self.label = label
        self._recorder = recorder
        self._offset = offset
        self._start_line = start_line
        connection.stream_lines_acked.connect(self._on_acked)
        connection.status_updated.connect(lambda _state, x, y, _z: self.position.emit(x, y))
        connection.log.connect(self.log)

    def start(self, stream_text):
        """Send `stream_text` (what the machine receives); the preview keeps `gcode_text`.

        Args:
            stream_text: G-Code sent to the machine.
        """
        if self._recorder is not None:
            self._recorder.job_started(self.gcode_text, resumed_from_line=self._start_line)
        self._began = self.index
        self._set_state(RUNNING)
        if self._offset > 0:
            self._on_acked(0)                          # lines already engraved: right away in the preview
        if self.connection.start_stream(self.gcode_text, self._on_finished, stream_text=stream_text) is None:
            self._set_state(REFUSED)

    def pause(self):
        """Pause the sending and switch to the paused state."""
        self.connection.pause()
        self._set_state(PAUSED)

    def resume(self):
        """Resume the sending and switch to the running state."""
        self.connection.resume()
        self._set_state(RUNNING)

    def cancel(self):
        """No soft stop over USB: stop of the sending and reset of GRBL, like the emergency stop. Queue waiting for
        the material: nothing runs, it simply ends.
        """
        if self.state == WAITING:
            self._set_state(CANCELLED)
            return
        self.connection.soft_reset()

    def emergency_stop(self):
        """Soft reset of the engraver."""
        self.connection.soft_reset()
        if self.state == WAITING:
            self._set_state(CANCELLED)

    def _start_job(self):
        self._offset, self._start_line = 0, None       # the resume only concerned the first job
        self.start(self.queue[self.index]["stream"])

    def close(self):
        """Engraving finished: the serial link closes, the machine becomes available for the panel again."""
        self.connection.disconnect()

    def _on_acked(self, acked):
        self.acked = max(acked + self._offset, 0)     # the resume prologue counts before the 1st resumed line
        self.progress.emit(self.acked, self.total)

    def _on_finished(self, clean):
        streamer = self.connection.streamer
        if self._recorder is not None:
            self._recorder.job_ended(clean)
        self.connection.check_position_after_stream()
        if clean:
            if not self._next_job():
                self._set_state(FINISHED)
        else:
            self._set_state(CANCELLED if getattr(streamer, "stopped_by_user", False) else INTERRUPTED)


class JobFollowController(QObject):
    """The followed engravings, one per tab; a machine whose tab is open is busy (busy_ports).

    Signals: opened(JobFollow): a follow tab is to be opened; changed(): an engraving changed state, was launched
    or closed (port list, emergency stop to update).
    """

    opened = pyqtSignal(object)
    changed = pyqtSignal()
    _found = pyqtSignal(object, str, dict, object)   # G-Code of a running engraving downloaded (or None)

    def __init__(self, remote_factory, dialogs, upload_info=lambda _text: {}, recorder_factory=None, parent=None):
        """`remote_factory(port)` -> RemoteMachine (CompagnonController.remote_for); `upload_info(gcode)` ->
        {thumbnail, estimated_seconds} attached to the sent file; `recorder_factory(connection)` ->
        JobHistoryRecorder of a USB engraving (history), or None.

        Args:
            remote_factory: gives the remote machine of a port.
            dialogs: dialogs of the application.
            upload_info: gives the thumbnail and estimated duration of a G-Code.
            recorder_factory: gives the history recorder of a USB connection, or None.
            parent: Qt parent.
        """
        super().__init__(parent)
        self._remote_factory = remote_factory
        self.dialogs = dialogs
        self._upload_info = upload_info
        self._recorder_factory = recorder_factory
        # `give_back(connection, gcode, acknowledged lines, clean end)` (EngraverController.take_back, set by the
        # window): USB tab closed, the serial link returns to the panel if it is free; true if done.
        self.give_back = None
        self.follows = []
        self._pending = set()                        # running engravings whose G-Code is downloading
        self._found.connect(self._on_found)

    def launch(self, port, gcode_text, stream_text=None, queue=None):
        """Launch `gcode_text` (or `stream_text`, G-Code converted for the machine) on the machine `port` of a
        Compagnon and open its follow tab; `queue`: [(name, G-Code, machine text)] of a job queue, whose first
        job is this one. Return the JobFollow.

        Args:
            port: port of the Compagnon machine.
            gcode_text: G-Code of the job.
            stream_text: G-Code converted for the machine, or None.
            queue: list of (name, G-Code, machine text), or None.

        Returns:
            The follower.
        """
        follow = JobFollow(self._remote_factory(port), port, gcode_text, parent=self,
                           queue=self._queue(queue, self._upload_info))
        self._add(follow)
        follow.start(stream_text or gcode_text, default_file_name(), **self._upload_info(gcode_text))
        self.changed.emit()
        return follow

    def launch_local(self, connection, port, label, gcode_text, stream_text=None, offset=0, start_line=None,
                     queue=None):
        """Launch `gcode_text` (or `stream_text`) on the USB engraver whose serial link `connection`
        (MachineConnection.hand_over) holds, and open its follow tab; `offset`, `start_line`: resume
        (LocalJobFollow); `queue`: job queue, as for launch. Return the LocalJobFollow.

        Args:
            connection: serial connection of the engraver.
            port: serial port.
            label: name shown.
            gcode_text: G-Code of the job.
            stream_text: G-Code converted for the machine, or None.
            offset: lines already engraved, for a resume.
            start_line: line of the resume, or None.
            queue: job queue, or None.

        Returns:
            The follower.
        """
        recorder = self._recorder_factory(connection) if self._recorder_factory is not None else None
        follow = LocalJobFollow(connection, port, label, gcode_text, recorder=recorder, offset=offset,
                                start_line=start_line, parent=self, queue=self._queue(queue))
        self._add(follow)
        follow.start(stream_text or gcode_text)
        self.changed.emit()
        return follow

    @staticmethod
    def _queue(queue, info=lambda _gcode: {}):
        """Job queue [(name, G-Code, machine text[, material to change before])] -> entries of the follow; `info`:
        upload_info (Compagnon).
        """
        return [{"name": name, "gcode": gcode, "stream": stream, "info": info(gcode), "confirm": any(confirm)}
                for name, gcode, stream, *confirm in queue or []]

    def follow_running_jobs(self, running):
        """Open a tab for each running engraving of `running` ([(port, job summary)],
        CompagnonController.running_jobs) which has none yet: at the startup of Laser Studio.

        Args:
            running: pairs (port, job summary).
        """
        for port, job in running:
            self.follow_running(port, job)

    def follow_running(self, port, job, gcode_text=None):
        """Open the follow tab of the engraving `job` already running on the machine `port` of a Compagnon (launched
        before Laser Studio was opened, or from another computer). Without `gcode_text`, the G-Code of the
        engraving is first downloaded from the Compagnon (in the background). Nothing if the machine already has
        its tab.

        Args:
            port: port of the Compagnon machine.
            job: summary of the running engraving.
            gcode_text: its G-Code, None to download it.
        """
        if port in self.busy_ports() or port in self._pending or not job.get("file_id"):
            return
        remote = self._remote_factory(port)
        if gcode_text is not None:
            self._open_running(remote, port, job, gcode_text)
            return
        self._pending.add(port)

        def download():
            try:
                text = remote.client.file_content(job["file_id"])
            except CompagnonError as e:
                log.warning("Suivi : G-Code de la gravure %s illisible (%s)", job.get("id"), e.code)
                text = None
            self._found.emit(remote, port, job, text)
        threading.Thread(target=download, name="compagnon-suivi", daemon=True).start()

    def _on_found(self, remote, port, job, text):
        self._pending.discard(port)
        if text is None or port in self.busy_ports():
            remote.deleteLater()
            return
        self._open_running(remote, port, job, text)

    def _open_running(self, remote, port, job, gcode_text):
        follow = JobFollow(remote, port, gcode_text, parent=self)
        self._add(follow)
        follow.attach(job)
        self.changed.emit()

    def _add(self, follow):
        follow.state_changed.connect(lambda _state: self.changed.emit())
        self.follows.append(follow)
        self.opened.emit(follow)

    def busy_ports(self):
        """Ports of the machines whose follow tab is open.

        Returns:
            The set of ports.
        """
        return {follow.port for follow in self.follows}

    def any_active(self):
        """True if at least one followed engraving is not finished.

        Returns:
            True if one is not finished.
        """
        return any(follow.active for follow in self.follows)

    def local_active(self):
        """True if a followed USB engraving is not finished: this computer sends its lines (no sleep).

        Returns:
            True if a USB engraving is not finished.
        """
        return any(follow.active and follow.local for follow in self.follows)

    def close(self, follow):
        """Close the tab of `follow`; the machine becomes available again. Engraving not finished: on a Compagnon,
        after confirmation (it goes on there); over USB, refused (this computer sends its lines: stop it first).
        Return True if the tab can close.

        Args:
            follow: follower of the tab.

        Returns:
            True if the tab can close.
        """
        if follow.active and follow.local:
            self.dialogs.warning(tr("follow.close_title"), tr("follow.close_local_running"))
            return False
        if follow.active and not self.dialogs.confirm(
                tr("follow.close_title"), tr("follow.close_running").format(machine=follow.label)):
            return False
        self.follows.remove(follow)                    # no longer busy: the panel can take it back
        if not (follow.local and self.give_back is not None and self.give_back(
                follow.connection, follow.gcode_text, follow.acked,
                follow.state == FINISHED or not follow.started)):
            follow.close()
        follow.deleteLater()
        self.changed.emit()
        return True

    def pause_all(self):
        """Pause all the followed running engravings (header button); an engraving not started yet (starting) cannot
        be: noted in the log.
        """
        for follow in self.follows:
            if follow.state == RUNNING:
                follow.pause()
            elif follow.state == STARTING:
                log.warning("Pause : gravure de %s pas encore partie, pas mise en pause", follow.port)

    def resume_all(self):
        """Leave pause for all the followed paused engravings (header button)."""
        for follow in self.follows:
            if follow.state == PAUSED:
                follow.resume()

    def emergency_stop_all(self):
        """Emergency stop of all the followed engravings which are not finished."""
        for follow in self.follows:
            if follow.active:
                follow.emergency_stop()

    def shutdown(self):
        """Application closing: no more follow (the engravings go on on the Compagnons; a USB engraving stops with
        the serial link).
        """
        for follow in self.follows:
            follow.close()
