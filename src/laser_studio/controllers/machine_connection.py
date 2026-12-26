"""Connection to the engraver: serial port, threads talking with GRBL, "referenced" state (homing done since the
connection). No dialog box: the window subscribes to its signals and shows what is needed.

    connection = MachineConnection(parent=window)
    connection.status_updated.connect(job_display.status_updated)
    connection.state_changed.connect(lambda _state: job_display.update_machine_state())
    if connection.connect("/dev/ttyUSB0"):
        settings = connection.read_settings()      # {"$22": "1", "$32": "1", ...}
        connection.home()

During a job (start_stream), the sending thread queries the engraver state; the periodic polling is then paused
by the caller (pause_status_poll / resume_status_poll), as the job queue does.

Engraver state (models/machine_state.py): `state` (ready, alarm, homing, job…) and `can(action)` say what can be
sent; state_changed(state) notifies the buttons. The activity in progress (commands, homing, job) is noted when
its thread starts and cleared by its end signal, before the functions of the caller: the job queue can therefore
launch the next job as soon as the previous one ends.
"""

from PyQt6.QtCore import QObject, pyqtSignal

import re

from laser_common.grbl.streaming import gcode_lines
from laser_studio.compagnon import default_file_name
from laser_studio.compagnon.client import CompagnonError
from laser_studio.controllers.remote_machine import is_remote_port
from laser_studio.core.debug_log import get_logger
from laser_studio.i18n import tr
from laser_studio.models import machine_state as ms
from laser_common.grbl.commands import (
    CYCLE_START, FEED_HOLD, GO_TO_WORK_ZERO, HOME, SET_WORK_ZERO, SOFT_RESET, UNLOCK, READ_SETTINGS,
    homing_succeeded, jog_command, read_grbl_settings,
)
from laser_common.grbl.connection import LaserUSBController
from laser_studio.controllers.workers import (
    CommandThread, GCodeStreamerThread, ReconnectThread, StatusPollThread,
)

log = get_logger()

# Machine d'un Compagnon : commandes de l'application qui ont leur route dans l'API (permises à l'opérateur) ;
# les autres passent par la console du Compagnon (administrateur).
REMOTE_COMMANDS = {HOME: "home", UNLOCK: "unlock", SET_WORK_ZERO: "zero", GO_TO_WORK_ZERO: "goto-zero"}
_JOG_RE = re.compile(r"^\$J=G91 G21 X(-?[\d.]+) Y(-?[\d.]+) F(\d+(?:\.\d*)?)$")


class RemoteStream:
    """Engraving sent to a Compagnon: what MachineConnection, EngraverController and the history read of a local
    sending (GCodeStreamerThread).
    """

    def __init__(self, text):
        self.lines = gcode_lines(text)
        self.offset = 0                               # gravure reprise : lignes du fichier avant la 1re envoyée
        self.sent = 0
        self.acked = 0
        self.job_id = None
        self.stopped_by_user = False
        self.stopped_on_error = False
        self.position_lost = False

    def apply_record(self, record):
        """End of the engraving on the Compagnon (history record); return True for a clean end.

        Args:
            record: history record of the engraving.

        Returns:
            True for a clean end.
        """
        error = record.get("error")
        self.acked = record.get("acked", self.acked)
        self.stopped_by_user = record.get("status") == "cancelled" or error == "emergency_stop"
        self.stopped_on_error = error == "grbl_error"
        self.position_lost = bool(record.get("position_lost"))
        return record.get("status") == "finished"


def resumed_offset(job, text):
    """Compagnon engraving resumed in the middle of a file (`start_line`): number of lines of the file `text` before
    the first line it engraved, taking into account the return to the stop point added at the head (same
    computation as EngraverController.resume_job). 0 for a whole engraving.

    Args:
        job: summary of the engraving on the Compagnon.
        text: G-Code of the file.

    Returns:
        The number of lines before the first engraved one.
    """
    start = job.get("start_line", 1) - 1
    if start <= 0:
        return 0
    prologue = job.get("total", 0) - (len(gcode_lines(text)) - start)
    return start - prologue

class MachineConnection(QObject):
    """Dialogue with the GRBL engraver.

    Signals:
    - connection_changed(bool): port opened or closed (connection, disconnection, unplugged cable, automatic
      reconnection);
    - status_updated(state, x, y, z): state and position of the engraver (NaN: unknown), continuously (polling
      outside jobs, sending thread during a job);
    - log(text): exchanges and events to show to the user;
    - position_lost(): the position is no longer reliable (reset while moving, stop on error, reconnection): a
      new homing is needed;
    - stream_progress(lines, total), stream_lines_sent(lines), stream_lines_acked(count): progress of the current
      job;
    - reconnecting() / reconnected(success): USB cut during a job and attempt to reopen the port (the job itself
      is never relaunched);
    - state_changed(state): the engraver state changed (see models/machine_state.py);
    - port_lost(): port lost outside a job (unplugged cable): it is closed, back to "not connected";
    - unresponsive_changed(silent): outside a job, the engraver no longer answers (switched off, board stuck),
      then again.

    After a loss (port or replies), the homing is forgotten: GRBL may have restarted.
    """

    connection_changed = pyqtSignal(bool)
    status_updated = pyqtSignal(str, float, float, float)
    log = pyqtSignal(str)
    position_lost = pyqtSignal()
    stream_progress = pyqtSignal(int, int)
    stream_lines_sent = pyqtSignal(list)
    stream_lines_acked = pyqtSignal(int)
    reconnecting = pyqtSignal()
    reconnected = pyqtSignal(bool)
    state_changed = pyqtSignal(str)
    port_lost = pyqtSignal()
    unresponsive_changed = pyqtSignal(bool)
    _remote_job_refused = pyqtSignal(str)       # envoi refusé par le Compagnon (thread d'arrière-plan)
    # Gravure en cours sur le Compagnon que ce poste ne suit pas encore (lancée avant l'ouverture de Laser Studio,
    # ou par un autre poste) : avancement, G-Code de son fichier, lignes du fichier avant la 1re gravée (reprise).
    remote_job_running = pyqtSignal(dict, str, int)
    _remote_job_file = pyqtSignal(dict, str)    # fichier de cette gravure téléchargé (thread d'arrière-plan)

    def __init__(self, usb=None, parent=None):
        super().__init__(parent)
        self.usb = usb if usb is not None else LaserUSBController()
        # Homing fait depuis la connexion : sinon, la fenêtre demande
        # confirmation avant un job (position non référencée).
        self.homed = False
        # Dernier G-Code réellement envoyé (« Répéter le dernier job »).
        self.last_sent_gcode = None
        self.streamer = None
        self._status_poll = None
        self._cmd_thread = None
        self._reconnect_thread = None
        self._activity = None             # ms.ACTIVITY_* en cours, ou None
        self._reconnecting = False
        self._unresponsive = False        # le sondage n'obtient plus de réponse
        # Machine d'un Compagnon : `remote_factory(port)` -> RemoteMachine (posé par la fenêtre principale) ;
        # `remote` : la machine ouverte, son dernier état complet et sa position.
        self.remote_factory = None
        # `remote_upload_info(texte)` -> {thumbnail, estimated_seconds} joints au G-Code envoyé (fenêtre principale).
        self.remote_upload_info = lambda _text: {}
        self.remote = None
        self._remote_port = None
        self._remote_status = {}
        self._remote_position = (0.0, 0.0, 0.0)
        self._remote_on_finished = None
        self._remote_found_job = None     # id de la gravure du Compagnon dont le fichier est demandé ou suivi
        self._remote_job_refused.connect(self._on_remote_job_refused)
        self._remote_job_file.connect(self._on_remote_job_file)
        self._state = self.state
        # Un changement de connexion ou d'état GRBL (alarme) peut changer l'état du graveur.
        self.connection_changed.connect(self._refresh_state)
        self.status_updated.connect(self._refresh_state)

    # -- état

    def is_connected(self):
        """True if the engraver is connected (USB port open, or Compagnon machine connected).

        Returns:
            True if connected.
        """
        if self.remote is not None:
            return bool(self._remote_status.get("connected"))
        return self.usb.is_connected()

    @property
    def last_state(self):
        """Last known GRBL state ("Idle", "Run", "Alarm"...)."""
        if self.remote is not None:
            return self._remote_status.get("state")
        return getattr(self.usb, "last_state", None)

    @property
    def port(self):
        """Port of the last successful connection."""
        if self.remote is not None:
            return self._remote_port
        return getattr(self.usb, "last_port", None)

    def simulation_speed(self):
        """Speed factor of the simulated engraver one is connected to (LASER_STUDIO_SIMULATION), or None on a real
        machine: an engraving simulated at ×20 lasts twenty times less than on the machine.

        Returns:
            The speed factor, or None.
        """
        if not self.is_connected():
            return None
        speed = getattr(getattr(self.usb, "ser", None), "speed", None)
        return float(speed) if isinstance(speed, (int, float)) and speed > 0 else None

    @property
    def state(self):
        """Engraver state (ms.READY, ms.ALARM, ms.STREAMING…)."""
        activity, unresponsive = self._activity, self._unresponsive
        if self.remote is not None:
            # Prise d'origine ou gravure lancée sur le Compagnon (par ce poste ou un autre client).
            if activity is None and self._remote_status.get("activity") == "homing":
                activity = ms.ACTIVITY_HOMING
            if activity is None and self._remote_status.get("job"):
                activity = ms.ACTIVITY_STREAMING
            unresponsive = bool(self._remote_status.get("unresponsive"))
        return ms.machine_state(self.is_connected(), activity, self.last_state, self._reconnecting, unresponsive)

    def can(self, action):
        """True if `action` (ms.JOG, ms.SEND_JOB…) is allowed in the current state.

        Args:
            action: one of the actions of `models.machine_state`.

        Returns:
            True if allowed.
        """
        return ms.allowed(self.state, action)

    def is_streaming(self):
        """True while a job is being sent.

        Returns:
            True during a job.
        """
        return self._activity == ms.ACTIVITY_STREAMING

    def is_busy(self):
        """True during a job, a homing or a sending of commands: nothing else can be sent.

        Returns:
            True if busy.
        """
        return self._activity is not None

    def _refresh_state(self, *_args):
        state = self.state
        if state != self._state:
            log.info("Connexion : état du graveur %s -> %s", self._state, state)
            self._state = state
            self.state_changed.emit(state)

    def _forget_homing(self):
        if self.homed:
            self.homed = False
        self.position_lost.emit()

    # -- connexion

    def connect(self, port, baudrate=115200):
        """Open `port` at `baudrate` bauds (no effect for a Compagnon machine, which has its own) and start polling
        the state. False if the port does not open.

        Args:
            port: serial port or port of a Compagnon machine.
            baudrate: serial speed.

        Returns:
            False if the connection failed.
        """
        if is_remote_port(port):
            return self._connect_remote(port)
        if not self.usb.connect(port, baudrate):
            return False
        self.homed = False
        self.start_status_poll()
        self.connection_changed.emit(True)
        return True

    def disconnect(self):
        """Close the connection (serial port and polling, or Compagnon machine)."""
        if self.remote is not None:
            self._disconnect_remote()
            return
        self.stop_status_poll()
        self.usb.disconnect()
        self.homed = False
        self._unresponsive = False
        self.connection_changed.emit(False)

    def hand_over(self):
        """Hand the open serial link to a new MachineConnection (follow tab of a USB engraving), without closing the
        port: many GRBL boards restart when it is opened and would lose the work origin. This one starts again
        disconnected, ready for another machine. Return the new connection.

        Returns:
            The new connection, which holds the serial link.
        """
        self.stop_status_poll()
        taken = MachineConnection(self.usb, parent=self.parent())
        taken.homed = self.homed
        self.usb = LaserUSBController()
        self.homed = False
        self._unresponsive = False
        self.connection_changed.emit(False)
        return taken

    def take_back(self, other):
        """Take back the serial link held by `other` (follow tab closed, engraving finished), without closing the
        port, if this panel is free. Return True if the link is taken back.

        Args:
            other: connection that holds the link.

        Returns:
            True if the link was taken back.
        """
        if self.is_connected() or not other.is_connected():
            return False
        other.stop_status_poll()
        self.usb, other.usb = other.usb, LaserUSBController()
        self.homed = other.homed
        self.start_status_poll()
        self.connection_changed.emit(True)
        return True

    # -- commandes

    def send_command(self, cmd):
        """Send `cmd` and wait for the reply of GRBL (blocking, a few seconds at most). May raise an exception (port
        closed...).

        Args:
            cmd: GRBL command.

        Returns:
            The text of the reply.
        """
        if self.remote is not None:
            if cmd.strip() == READ_SETTINGS:                 # « Lire » de la configuration GRBL
                lines = [f"{key}={value}" for key, value in self.remote.settings().items()]
                return "\n".join(lines + ["ok"]) if lines else ""
            return self.remote.console_sync(cmd)              # écriture des réglages, console (administrateur)
        return self.usb.send_command(cmd)

    def read_settings(self):
        """Engraver settings ($$): {"$22": "1", ...}; {} if the engraver does not answer, or not to the end. May
        raise an exception (port closed...).

        Returns:
            Values by setting name, empty on failure.
        """
        if self.remote is not None:
            return self.remote.settings()
        response = self.send_command(READ_SETTINGS)
        log.info("Connexion : réponse à $$ (%d caractères)", len(response or ""))
        return read_grbl_settings(response)

    def run_commands(self, commands, activity=ms.ACTIVITY_COMMANDS):
        """Send a command or a list of commands in the background, replies in the log signal. False (nothing is
        sent) if a sending of commands or a job is already running: a command slipped into the middle of a job
        would distort the count of the GRBL buffer, and its "ok" or "error" would be taken for that of a line of
        the job.

        Args:
            commands: command or list of commands.
            activity: activity shown while they are sent.

        Returns:
            False if nothing was sent.
        """
        if self.is_busy():
            log.warning("Connexion : commande %r refusée, graveur occupé", commands)
            return False
        if self.remote is not None:
            return self._remote_run_commands(commands)
        self._cmd_thread = CommandThread(self.usb, commands)
        self._cmd_thread.log_signal.connect(self.log)
        self._cmd_thread.finished_signal.connect(self._commands_finished)
        self._activity = activity
        self._refresh_state()
        self._cmd_thread.start()
        return True

    def _commands_finished(self):
        """End of a sending of commands; a homing only counts at the "ok" of GRBL (alarm, refusal: position still
        unknown).
        """
        if self._activity == ms.ACTIVITY_HOMING:
            responses = getattr(self._cmd_thread, "responses", None) or [""]
            self.homed = homing_succeeded(responses[-1])
        self._activity = None
        self._refresh_state()

    def home(self):
        """Homing cycle ($H). The position is referenced only once the "ok" of GRBL is received: a homing refused,
        in alarm (limit switch not reached) or not sent (engraver busy) leaves it unknown.

        Returns:
            False if nothing was sent.
        """
        self.homed = False
        if self.remote is not None:
            if self.is_busy():
                return False
            self.remote.command("home")
            return True
        return self.run_commands(HOME, activity=ms.ACTIVITY_HOMING)

    def jog(self, dx_mm, dy_mm, speed):
        """Relative move by `dx_mm`, `dy_mm`, at `speed` mm/min.

        Args:
            dx_mm: move along X in mm.
            dy_mm: move along Y in mm.
            speed: speed in mm/min.
        """
        self.run_commands(jog_command(dx_mm, dy_mm, speed))

    def unlock(self):
        """Unlock after an alarm ($X)."""
        self.run_commands(UNLOCK)

    def pause(self):
        """Pause the running engraving (Compagnon job, or USB sending)."""
        if self.remote is not None:
            if self._remote_status.get("job"):
                self.remote.job_action("pause")
            return
        self.usb.send_raw_byte(FEED_HOLD)

    def resume(self):
        """Resume after a pause."""
        if self.remote is not None:
            if self._remote_status.get("job"):
                self.remote.job_action("resume")
            elif self._remote_status.get("state") == "Hold":       # pause hors gravure
                self.remote.command("resume")
            return
        self.usb.send_raw_byte(CYCLE_START)

    def soft_reset(self):
        """GRBL soft reset (0x18), common to RESET and KILL: stops the running sending then resets the controller.

        If the machine was NOT completely stopped (job running, pause, jog, unknown state), GRBL loses its
        position (ALARM:3 "Reset while in motion"): the "referenced" status is removed (position_lost signal) so
        that the next job asks for homing again. A reset made while the machine is stopped (Idle) changes
        nothing.

        Return True if the position was lost.

        Returns:
            True if the position was lost.
        """
        streaming = self.is_streaming()
        was_idle = (not streaming) and self.last_state == "Idle"
        if self.remote is not None:
            # Gravure en cours sur le Compagnon (de ce poste ou d'un autre) : arrêt d'urgence ; sinon reset.
            if streaming or self._remote_status.get("job"):
                self.remote.emergency_stop()
            else:
                self.remote.command("reset")
            if not was_idle:
                self._forget_homing()
            return not was_idle
        if streaming:
            self.streamer.stop()
        self.usb.send_raw_byte(SOFT_RESET)
        if not was_idle:
            self._forget_homing()
        return not was_idle

    # -- sondage de l'état (hors job)

    def start_status_poll(self):
        """Query the engraver state ("?") at regular intervals."""
        self.stop_status_poll()
        self._unresponsive = False
        poll = self._status_poll = StatusPollThread(self.usb)
        poll.status_updated.connect(self.status_updated)
        # `poll` retenu : un signal en file d'un ancien sondage (déconnexion puis reconnexion) est ignoré.
        poll.connection_lost.connect(lambda: self._on_port_lost(poll))
        poll.unresponsive.connect(lambda silent: self._on_unresponsive(poll, silent))
        poll.start()

    def _on_port_lost(self, poll):
        """Port lost outside a job (unplugged cable, driver dropping out): close it. The resume point of an
        interrupted job (EngraverController.resume_point) is kept.

        Args:
            poll: polling thread that reported it, ignored if it is an old one.
        """
        if poll is not self._status_poll:
            return
        log.warning("Connexion : port %s perdu hors job", self.port)
        self.disconnect()
        self._forget_homing()
        self.port_lost.emit()

    def _on_unresponsive(self, poll, silent):
        """Port open but silent engraver (switched off, board stuck), then back again: GRBL restarted, the position
        is to be established again.

        Args:
            poll: polling thread that reported it, ignored if it is an old one.
            silent: True when the engraver stops answering.
        """
        if poll is not self._status_poll:
            return
        log.warning("Connexion : le graveur %s", "ne répond plus" if silent else "répond de nouveau")
        self._unresponsive = silent
        if silent:
            self._forget_homing()
        self._refresh_state()
        self.unresponsive_changed.emit(silent)

    def stop_status_poll(self):
        """Stop the periodic polling of the state."""
        if self._status_poll is not None:
            self._status_poll.stop()
            self._status_poll.wait(1000)
            self._status_poll = None

    def pause_status_poll(self):
        """During a sending, the sending thread queries the state (Compagnon: nothing to do, its state arrives
        through the event stream).
        """
        if self._status_poll is not None:
            self._status_poll.pause()

    def resume_status_poll(self):
        """Resume the periodic polling of the state."""
        if self._status_poll is not None:
            self._status_poll.resume()

    # -- envoi d'un job

    def start_stream(self, gcode_text, on_finished, stream_text=None):
        """Start sending `gcode_text` (GCodeStreamerThread); `stream_text`: what really goes to the machine if it is
        not `gcode_text` (rotary axis: converted G-Code; `last_sent_gcode` keeps the flat G-Code, for "Repeat").
        `on_finished(clean_end)` is called at the end. Progress, state and messages go through the stream_*,
        status_updated and log signals. None (nothing is sent) if a job or commands are already running: two
        sendings would mix their lines in GRBL.

        Args:
            gcode_text: G-Code of the job.
            on_finished: called with True for a clean end.
            stream_text: G-Code really sent, or None for `gcode_text`.

        Returns:
            The streaming object, or None if nothing was sent.
        """
        if self.is_busy():
            log.warning("Connexion : job refusé, graveur occupé")
            return None
        if self.remote is not None:
            return self._remote_start_stream(gcode_text, on_finished, stream_text)
        self.last_sent_gcode = gcode_text
        self.streamer = GCodeStreamerThread(self.usb, gcode_text if stream_text is None else stream_text)
        # Branché avant on_finished : quand l'appelant apprend la fin, le graveur est déjà libre.
        self.streamer.finished_signal.connect(self._stream_finished)
        self.streamer.lines_sent.connect(self.stream_lines_sent)
        self.streamer.lines_acked.connect(self.stream_lines_acked)
        self.streamer.progress.connect(self.stream_progress)
        self.streamer.log_signal.connect(self.log)
        self.streamer.status_updated.connect(self.status_updated)
        self.streamer.finished_signal.connect(on_finished)
        self.streamer.connection_lost.connect(self._on_stream_connection_lost)
        self._activity = ms.ACTIVITY_STREAMING
        self._refresh_state()
        self.streamer.start()
        return self.streamer

    def _stream_finished(self, _clean_finish):
        self._activity = None
        self._refresh_state()

    def check_position_after_stream(self):
        """After a job stopped on a GRBL error: if the reset happened while the machine was still moving, the
        position is no longer reliable (position_lost signal). Return True in that case.

        Returns:
            True if the position was lost.
        """
        if self.streamer is not None and getattr(self.streamer, "position_lost", False):
            self._forget_homing()
            return True
        return False

    def _on_stream_connection_lost(self):
        """USB cut during a job: reopen the same port in the background. The job stays stopped: only the LINK is
        restored, the G-Code is never sent again (the real position is no longer reliable).
        """
        port = self.port
        if not port:
            return
        self._reconnecting = True
        self._refresh_state()
        self.reconnecting.emit()
        self._reconnect_thread = ReconnectThread(
            self.usb, port, getattr(self.usb, "last_baudrate", 115200))
        self._reconnect_thread.reconnected.connect(self._on_reconnect_result)
        self._reconnect_thread.start()

    def _on_reconnect_result(self, success):
        self._reconnecting = False
        if success:
            self.homed = False
            self.start_status_poll()
        self.connection_changed.emit(self.is_connected())
        self.reconnected.emit(success)

    def shutdown(self):
        """Application closing: stop the polling (Compagnon: no longer follow the machine; a running engraving goes
        on on the Compagnon).
        """
        if self.remote is not None:
            self._disconnect_remote()
        self.stop_status_poll()

    # -- machine d'un Compagnon

    def _connect_remote(self, port):
        if self.remote_factory is None:
            return False
        try:
            remote = self.remote_factory(port)
            machine = remote.open()
        except (CompagnonError, LookupError) as e:
            log.warning("Connexion : Compagnon %s refusé (%s)", port, e)
            self.log.emit(tr("remote.connect_failed").format(message=e))
            return False
        remote.status.connect(self._on_remote_status)
        remote.position.connect(self._on_remote_position)
        remote.job_progress.connect(self._on_remote_progress)
        remote.job_finished.connect(self._on_remote_finished)
        remote.failed.connect(self.log)
        remote.output.connect(self.log)
        self.remote, self._remote_port = remote, port
        self._remote_status = dict(machine)
        self.homed = bool(machine.get("homed"))
        log.info("Connexion : machine %s du Compagnon ouverte", port)
        self.connection_changed.emit(True)
        return True

    def _disconnect_remote(self, close=True):
        remote, self.remote = self.remote, None
        if close and remote is not None:
            remote.close()
        self._remote_status = {}
        self._remote_found_job = None
        self.homed = False
        self.connection_changed.emit(False)

    def frame_remote(self, paths, power_pct):
        """Framing by the Compagnon: go round the paths `paths` ([(x, y)…] in mm: rectangle, or closest outline of
        the parts), laser at `power_pct` % of S-Max.

        Args:
            paths: paths as lists of (x, y) in mm.
            power_pct: laser power in percent of S-Max.
        """
        self.remote.command("frame", {"paths": [[[round(x, 3), round(y, 3)] for x, y in path] for path in paths],
                                      "power_pct": power_pct})

    def point_remote(self, x, y, power_pct):
        """Pointing by the Compagnon: laser at `power_pct` % of S-Max, still at (`x`, `y`); the Compagnon switches
        it off itself after 30 s (point_off before that).

        Args:
            x: X in mm.
            y: Y in mm.
            power_pct: laser power in percent of S-Max.
        """
        self.remote.command("point", {"x": round(x, 3), "y": round(y, 3), "power_pct": power_pct})

    def point_off(self):
        """Switch off the pointing laser (M5); False if nothing was sent (command still running).

        Returns:
            False if nothing was sent.
        """
        if self.remote is not None:
            self.remote.command("point/off")
            return True
        return self.run_commands("M5")

    def _remote_run_commands(self, commands):
        """Commands of the application to the Compagnon. A known single command (homing, unlock, zero, jog) goes
        through its route, allowed to the operator; any other sequence (console, macro) goes line by line through
        the console of the Compagnon, reserved to the administrator.

        Args:
            commands: command or list of commands.

        Returns:
            True.
        """
        commands = [c.strip() for c in (commands if isinstance(commands, list) else [commands]) if c.strip()]
        if len(commands) == 1:
            jog = _JOG_RE.match(commands[0])
            if commands[0] in REMOTE_COMMANDS:
                self.remote.command(REMOTE_COMMANDS[commands[0]])
                return True
            if jog:
                self.remote.command("jog", {"dx": float(jog.group(1)), "dy": float(jog.group(2)),
                                            "speed": int(float(jog.group(3)))})
                return True
        self.remote.console(commands)
        return True

    def _remote_start_stream(self, gcode_text, on_finished, stream_text):
        text = gcode_text if stream_text is None else stream_text
        self.last_sent_gcode = gcode_text
        streamer = self.streamer = RemoteStream(text)
        self._remote_on_finished = on_finished
        self._activity = ms.ACTIVITY_STREAMING
        self._refresh_state()
        self.log.emit(tr("remote.sending").format(lines=len(streamer.lines), port=self.remote.label))
        info = self.remote_upload_info(gcode_text)          # thread de l'interface : capture de l'aperçu 2D
        self.remote.start_job(text, default_file_name(),
                              on_started=lambda job: setattr(streamer, "job_id", job["id"]),
                              on_refused=self._remote_job_refused.emit, **info)
        return streamer

    def _on_remote_job_refused(self, message):
        self.log.emit(message)
        self._finish_remote_stream(False)

    def _finish_remote_stream(self, clean):
        on_finished, self._remote_on_finished = self._remote_on_finished, None
        self._activity = None
        self._refresh_state()
        if on_finished is not None:
            on_finished(clean)

    def _on_remote_status(self, status):
        """State of the machine on the Compagnon (complete, or only "not answering" during a cut)."""
        if self.remote is None:
            return
        was_unresponsive = bool(self._remote_status.get("unresponsive"))
        self._remote_status = {**self._remote_status, "unresponsive": False, **status}
        if "homed" in status:
            self.homed = bool(status["homed"])
        if not self._remote_status.get("connected"):
            # Machine déconnectée sur le Compagnon (câble débranché là-bas, autre client) : comme un port perdu.
            log.warning("Connexion : machine %s déconnectée sur le Compagnon", self._remote_port)
            self._disconnect_remote(close=False)
            self._forget_homing()
            self.port_lost.emit()
            return
        unresponsive = bool(self._remote_status.get("unresponsive"))
        if unresponsive != was_unresponsive:
            self.unresponsive_changed.emit(unresponsive)
        self._refresh_state()
        self.status_updated.emit(self.last_state or "", *self._remote_position)

    def _on_remote_position(self, x, y, z):
        self._remote_position = (x, y, z)
        self.status_updated.emit(self.last_state or "", x, y, z)

    def _on_remote_progress(self, job):
        streamer = self.streamer
        if self._remote_on_finished is None:
            self._find_remote_job(job)
            return
        if not isinstance(streamer, RemoteStream):
            return
        sent, acked = job.get("sent", 0), job.get("acked", 0)
        if sent > streamer.sent:
            self.stream_lines_sent.emit(streamer.lines[streamer.offset + streamer.sent:streamer.offset + sent])
            streamer.sent = sent
        if acked != streamer.acked:
            streamer.acked = acked
            self.stream_lines_acked.emit(acked)
        self.stream_progress.emit(sent, job.get("total", len(streamer.lines)))

    def _find_remote_job(self, job):
        """Engraving running on the Compagnon which this computer does not follow: its file is downloaded (once) for
        the 2D preview and the follow (remote_job_running).

        Args:
            job: summary of the engraving found running.
        """
        remote = self.remote
        if remote is None or not job.get("file_id") or job.get("id") == self._remote_found_job:
            return
        self._remote_found_job = job.get("id")
        remote.run(lambda: remote.client.file_content(job["file_id"]),
                   on_success=lambda text: self._remote_job_file.emit(job, text))

    def _on_remote_job_file(self, job, text):
        # Déconnecté, gravure finie ou autre envoi lancé pendant le téléchargement : plus rien à suivre.
        if self.remote is None or self._remote_found_job != job.get("id") or self._remote_on_finished is not None:
            return
        self.remote_job_running.emit(job, text, resumed_offset(job, text))

    def follow_remote_job(self, job, text, offset, on_finished):
        """Follow the engraving `job` already running on the Compagnon like a sending of this computer: progress
        (stream_* signals), pause, stop, end (`on_finished(clean_end)`). `text`: G-Code of its file; `offset`:
        lines of the file before the first engraved one (resume).

        Args:
            job: summary of the engraving.
            text: G-Code of its file.
            offset: lines before the first engraved one.
            on_finished: called with True for a clean end.
        """
        streamer = self.streamer = RemoteStream(text)
        streamer.job_id, streamer.offset = job.get("id"), offset
        self.last_sent_gcode = text
        self._remote_on_finished = on_finished
        self._activity = ms.ACTIVITY_STREAMING
        self._refresh_state()
        self.log.emit(tr("remote.following").format(name=job.get("name", ""), port=self.remote.label))
        self._on_remote_progress(job)                 # lignes déjà gravées : tout de suite dans l'aperçu

    def _on_remote_finished(self, record):
        if record.get("id") == self._remote_found_job:
            self._remote_found_job = None             # finie avant la fin du téléchargement : rien à suivre
        streamer = self.streamer
        if not isinstance(streamer, RemoteStream) or self._remote_on_finished is None:
            return
        if streamer.job_id is not None and record.get("id") != streamer.job_id:
            return                                    # fin d'une autre gravure (relue après une coupure)
        if record.get("acked", 0) > streamer.acked:
            self.stream_lines_acked.emit(record["acked"])
        self._finish_remote_stream(streamer.apply_record(record))
