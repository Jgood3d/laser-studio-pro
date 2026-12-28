"""Engraver, logic side: choice of port, connection and check of the GRBL settings, control (jog, homing, zero,
framing, pause, reset, console), sending of a job and its end, GRBL configuration ($$).

The dialogue with GRBL (serial port, threads) is in MachineConnection; the commands are built by
laser_common/grbl/commands.py. This controller does not touch widgets: it reads the state of the interface
through functions, asks its questions through UserDialogs and notifies the window through signals.

    engraver = EngraverController(connection, grbl, UserDialogs(window),
                                  selected_port=panel.selected_port,
                                  selected_baudrate=panel.selected_baudrate, ...)
    panel.connect_requested.connect(engraver.toggle_connection)
    engraver.ports_changed.connect(panel.set_ports)
"""
import math

import serial.tools.list_ports
from PyQt6.QtCore import QObject, QTimer, pyqtSignal

from laser_studio.core.debug_log import get_logger, log_gcode_summary
from laser_common.gcode import framing
from laser_studio.gcode.preview import parse_preview_cached
from laser_studio.gcode.raster import image_origin
from laser_studio.gcode.rotary import RotaryConfig, RotaryError, machine_gcode, machine_lines, surface_y
from laser_common.grbl import commands
from laser_common.grbl.ports import DEFAULT_BAUDRATE, port_labels, port_of, preferred_index
from laser_common.grbl.simulator import SIMULATED_PORT, simulation_enabled
from laser_common.grbl.streaming import gcode_lines, resume_gcode
from laser_studio.core.preferences import ui_preferences
from laser_studio.i18n import tr
from laser_studio.models import machine_state as ms

log = get_logger()

GRBL_SETTINGS_FILE_FILTER = "Texte (*.txt);;Tous (*.*)"


LAST_PORT_KEY = "last_port"
LAST_BAUDRATE_KEY = "last_baudrate"
LASER_OFF_MS = 300          # time left to the M5 of the still laser before the move that follows


def load_last_port():
    """Last port connected to successfully ("" if none).

    Returns:
        The port.
    """
    return str(ui_preferences().get(LAST_PORT_KEY, "") or "")


def save_last_port(port):
    """Remember the last port.

    Args:
        port: port label.
    """
    ui_preferences().set(LAST_PORT_KEY, port)


def load_last_baudrate():
    """Speed of the last successful connection (115200 by default).

    Returns:
        The speed in bauds.
    """
    try:
        return int(ui_preferences().get(LAST_BAUDRATE_KEY, DEFAULT_BAUDRATE))
    except (TypeError, ValueError):     # damaged preference: the most common speed
        return DEFAULT_BAUDRATE


def launch_confirmation_text(warnings=(), question=None):
    """Text of the single window before a sending: the safety warning of the startup (same translations), then, if
    any, the points to check (`warnings`, one per line: outdated G-Code, no homing, risky lines), then the list
    of checks and the question (`question`, otherwise that of the launch).

    Args:
        warnings: points to check, one sentence each.
        question: final question, None for that of the launch.

    Returns:
        The text of the window.
    """
    parts = [tr("startup.safety.body"), tr("startup.safety.detail"), ""]
    if warnings:
        parts += [tr("laser.check_title")] + [f"• {warning}" for warning in warnings] + [""]
    parts.append(question or tr("laser.confirm_body"))
    return "\n".join(parts)


class EngraverController(QObject):
    """Control of the engraver.

    `connection`: MachineConnection. `grbl`: GrblConfig (displayed GRBL configuration, read and sent by
    read_settings / send_settings). `dialogs`: UserDialogs.

    State of the interface, read at each use:
    - selected_port(): label of the chosen port ("/dev/ttyUSB0 - USB Serial");
    - current_gcode(): displayed G-Code, sent by send_job;
    - job_geometry(): dict width_mm, height_mm, origin_pos, offset_x, offset_y (framing);
    - set_homing_available(available, tooltip): grays out or not the "homing" boxes; returns True if a ticked box
      had to be unticked.

    Signals:
    - ports_changed(labels, index): list of ports to display;
    - disconnected(): port closed by the user (no more known position);
    - log(text): message for the console;
    - direct_job_started() / direct_job_finished(): "Envoyer au laser" (send to laser) (send button, tracking of
      the sent G-Code);
    - stream_starting(gcode): a sending begins (direct or job queue): progress bar, 2D preview;
    - stream_ended(clean_end): a sending ends: tracking, 2D preview;
    - gcode_restored(gcode): "Répéter le dernier job" (repeat the last job) puts the sent G-Code back in the
      console;
    - job_done(): end of a job or of the queue (sound signal);
    - resume_available(bool): a job stopped before the end and can be resumed (resume_job); machine of a
      Compagnon: its last engraving, interrupted, resumed by the Compagnon (resume_from);
    - resume_starting(gcode, offset): right before the stream_starting of a resume: `gcode` is the whole job, and
      line n sent by the resume is its line n + offset (the 2D preview keeps the whole job and continues the
      already engraved path);
    - pointing_changed(on): the still laser (engraving centre, focusing) is on or off.
    """

    ports_changed = pyqtSignal(list, int)
    busy_ports_changed = pyqtSignal(list)   # busy Compagnon machines (follow tab open): greyed out
    disconnected = pyqtSignal()
    log = pyqtSignal(str)
    direct_job_started = pyqtSignal()
    direct_job_finished = pyqtSignal()
    stream_starting = pyqtSignal(str)
    stream_ended = pyqtSignal(bool)
    gcode_restored = pyqtSignal(str)
    job_done = pyqtSignal()
    resume_available = pyqtSignal(bool)
    resume_starting = pyqtSignal(str, int)
    pointing_changed = pyqtSignal(bool)
    _remote_resume_found = pyqtSignal(object, bool)     # (Compagnon engraving or None, it checks the resume)
    _remote_resume_refused = pyqtSignal(str, str)       # (code, translated message), from a thread

    def __init__(self, connection, grbl, dialogs, *, selected_port=lambda: "",
                 selected_baudrate=lambda: DEFAULT_BAUDRATE, current_gcode=lambda: "",
                 job_geometry=None, set_homing_available=lambda available, tip: False,
                 gcode_stale=lambda gcode_text: False, launch_checks=lambda gcode_text: [], remote_ports=list,
                 computing=lambda: False,
                 parent=None):
        super().__init__(parent)
        # Machines of the paired Compagnons, added to the port list (CompagnonController.remote_ports).
        self._remote_ports = remote_ports
        # Parallel engravings (set by the window, JobFollowController): `launch_remote(port, gcode, machine
        # text)` launches the engraving on a Compagnon machine in its follow tab;
        # `launch_local(connection, port, label, gcode, machine text[, offset, start_line])` does the same for a
        # USB engraver, with the panel's serial link (offset, start_line: resume, resume_job);
        # `busy_ports()`: machines taken by a tab. None: "Envoyer au laser" (send to laser) keeps the machine in this
        # panel. `follow_running(port, job, gcode)`: engraving found running at
        # connection, followed in a tab rather than in this panel.
        self.follow_running = None
        self.launch_remote = None
        self.launch_local = None
        self.busy_ports = set
        self.connection = connection
        self.grbl = grbl
        self.dialogs = dialogs
        self._selected_port = selected_port
        self._selected_baudrate = selected_baudrate
        self._current_gcode = current_gcode
        self._job_geometry = job_geometry
        self._set_homing_available = set_homing_available
        self._homing_supported = None        # from $22 at connection; None: not read yet
        # $22 read on each port handed to a follow tab: given back with the link (take_back), without re-reading $$,
        # so that the resume asks for the origin again.
        self._handed_homing = {}
        # G-Code generated before a settings change? (JobController.is_stale)
        self._gcode_stale = gcode_stale
        # A G-Code is being computed (JobController.computing): nothing goes out before the end.
        self._computing = computing
        # Extra points to check before a send (translated sentences): launch_checks(gcode_text) -> list.
        self._launch_checks = launch_checks
        connection.reconnected.connect(self._on_reconnect_result)
        # Send in progress (G-Code, acknowledged lines, last head position) and job stopped before the end,
        # to resume (resume_job): (G-Code, acknowledged lines, head position at stop or None).
        self._streaming = None
        self._acked = 0
        self._head = None
        self._await_stop_position = False
        # Compagnon machine: resume_point is the record of its interrupted engraving (dict), resumed by the
        # Compagnon itself; `_remote_checks`: it checks the origin and the single resume (otherwise, too old,
        # Laser Studio requires the origin).
        self.resume_point = None
        self._remote_checks = True
        self._remote_resume_found.connect(self._on_remote_resume_found)
        self._remote_resume_refused.connect(self._on_remote_resume_refused)
        self._settings_pending = False     # engraver paused at connection: $$ re-read after "Reprendre" (resume)
        connection.stream_lines_acked.connect(self._lines_acked)
        connection.status_updated.connect(self._status_updated)
        connection.remote_job_running.connect(self.follow_remote_job)
        # "Centre de la gravure" (engraving center): laser on at the center, turned off by this timer (or next click).
        self.pointing = False
        self._position = None              # last known head position (x, y) in mm
        self._machine_smax = None          # $30 read at connection: the real S value of the full power
        self._focus_accepted = False       # danger of the still laser accepted since the start of the application
        self._point_timer = QTimer(self)
        self._point_timer.setSingleShot(True)
        self._point_timer.timeout.connect(self._point_off)
        connection.connection_changed.connect(self._on_connection_changed)

    def _on_connection_changed(self, connected):
        if connected:
            return
        self._forget_pointing()
        self._position = self._machine_smax = None
        if isinstance(self.resume_point, dict):
            self._set_resume_point(None)              # engraving of a Compagnon machine: re-read at connection

    @property
    def homing_supported(self):
        """The machine supports homing ($22 non zero): True; False otherwise; None as long as $$ has not been read."""
        return self._homing_supported

    # -- port and connection

    def allowed(self, action, message_key="laser.connect_first"):
        """True if `action` (models/machine_state.py: ms.JOG, ms.SEND_JOB…) is allowed in the engraver state;
        otherwise, says why (not connected: `message_key`, busy, in alarm) and returns False. The buttons are
        already grayed out according to the same table: this message covers the shortcuts and the queue. No job
        (sending, resume, queue) starts during a G-Code computation either.

        Args:
            action: one of the actions of `models.machine_state`.
            message_key: translation key used when not connected.

        Returns:
            True if allowed.
        """
        if self.connection.can(action):
            return action != ms.SEND_JOB or not self._refuse_while_computing()
        state = self.connection.state
        if state == ms.DISCONNECTED:
            self.dialogs.warning(tr("laser.usb_not_connected_title"), tr(message_key))
        elif state == ms.ALARM:
            self.dialogs.warning(tr("laser.alarm_title"), tr("laser.alarm_blocked"))
        elif state == ms.UNRESPONSIVE:
            self.dialogs.warning(tr("laser.unresponsive_title"), tr("laser.unresponsive_blocked"))
        else:
            self.dialogs.warning(tr("laser.busy_title"), tr("laser.busy"))
        return False

    def refresh_ports(self):
        """List the usable ports (without the "n/a" ports with no hardware), USB ports first, and reselect the port
        displayed before the refresh, otherwise the last port connected to.
        """
        if self.connection.is_connected():
            wanted = self.connection.port                   # the list shows the connected port
        else:
            wanted = port_of(self._selected_port()) or load_last_port()
        labels = self._port_labels()
        self.ports_changed.emit(labels, preferred_index(labels, wanted))
        self.busy_ports_changed.emit(sorted(self.busy_ports()))

    def _port_labels(self):
        labels = []
        if simulation_enabled():
            labels.append(f"{SIMULATED_PORT} - {tr('usb.simulated_port')}")
        return labels + port_labels(serial.tools.list_ports.comports()) + self._remote_ports()

    def connect_to(self, port):
        """Connect this panel to `port` ("Reprendre depuis Graver" (resume from engrave) of a Compagnon engraving):
        the list shows it chosen, then connection as with the button. False if it already holds an engraver, if
        `port` is no longer in the list (Compagnon switched off) or if the connection fails.

        Args:
            port: port to connect to.

        Returns:
            True if connected.
        """
        labels = self._port_labels()
        if self.connection.is_connected() or port not in [port_of(label) for label in labels]:
            return False                              # never another port in its place (preferred_index: 0)
        self.ports_changed.emit(labels, preferred_index(labels, port))
        self.toggle_connection()
        return self.connection.is_connected()

    def ensure_connected(self):
        """Connect to the chosen port (port list read again first); no effect if already connected, unlike
        toggle_connection (First steps).
        """
        if self.connection.is_connected():
            return
        self.refresh_ports()
        self.toggle_connection()

    def toggle_connection(self):
        """Connect to the chosen port, or disconnect."""
        if self.connection.is_connected():
            self.laser_off_before_leaving()
            self.connection.disconnect()
            self._homing_supported = None
            self.log.emit(tr("laser.disconnected"))
            self.disconnected.emit()
            return
        selected = self._selected_port()
        if not selected:
            self.dialogs.warning(tr("laser.no_port_title"), tr("laser.no_port"))
            return
        port = port_of(selected)
        if port in self.busy_ports():                 # its engraving is in a tab: never two links
            self.dialogs.warning(tr("laser.no_port_title"), tr("follow.port_busy"))
            return
        baudrate = self._selected_baudrate()
        if not self.connection.connect(port, baudrate):
            self.dialogs.error(tr("laser.no_port_title"), tr("laser.connection_error").format(port=port))
            return
        save_last_port(port)
        ui_preferences().set(LAST_BAUDRATE_KEY, baudrate)
        self.log.emit(tr("laser.connected").format(port=port))
        self.check_grbl_settings()
        self.load_remote_resume()

    def check_grbl_settings(self):
        """Read the engraver settings ($$) right after connecting.

        - No reply: the engraver does not answer on this port (wrong port chosen?); warn, without changing the
          settings.
        - $22 (homing): see _apply_homing_support.
        - $32 (laser mode) absent: impossible to check laser mode, warn. Other than 1: dynamic laser mode is off.
          The optimizations of the G-Code generated in M4 mode (no laser switch off sent on each line, relying on
          GRBL's automatic switch off during G0 rapid moves) assume this setting.
        """
        try:
            grbl_settings = self.connection.read_settings()
        except Exception:
            log.warning("Lecture de $$ impossible : $22 et $32 non vérifiés", exc_info=True)
            return
        self._settings_pending = False
        if not grbl_settings and self.connection.last_state == "Hold":
            # When paused, GRBL refuses $$ (error:8): it does answer, it waits for "Reprendre" (resume).
            self._settings_pending = True
            self.log.emit(tr("laser.grbl_paused"))
            return
        if not grbl_settings:
            log.info("Connexion : aucune réponse à $$")
            self.dialogs.warning(
                tr("laser.grbl_no_answer_title"),
                tr("laser.grbl_no_answer").format(port=self.connection.port or "?"),
            )
            return
        self._apply_homing_support(grbl_settings)
        self._machine_smax = self._read_smax(grbl_settings)
        value = grbl_settings.get(commands.LASER_MODE_SETTING)
        if value is None:
            self.log.emit(tr("laser.grbl_mode_unknown"))
            self.dialogs.warning(tr("laser.grbl_mode_missing_title"), tr("laser.grbl_mode_missing"))
            return
        self.log.emit(tr("laser.grbl_mode_status").format(value=value))
        if value != "1":
            self.dialogs.warning(tr("laser.grbl_dynamic_off_title"),
                                 tr("laser.grbl_dynamic_off").format(value=value))

    @staticmethod
    def _read_smax(grbl_settings):
        """S value of the full power ($30), or None if it is absent or unusable."""
        try:
            smax = float(grbl_settings.get(commands.MAX_POWER_SETTING, ""))
        except ValueError:
            return None
        return smax if 0 < smax < float("inf") else None

    def _apply_homing_support(self, grbl_settings):
        """Homing ($22) according to the reply to "$$".

        - $22=0 (homing disabled) or $22 absent (homing not supported): GRBL would refuse the "$H" at the head of
          the job (error:5). "Inclure $H" (include $H) and the homing of the test matrix are unticked AND grayed
          out, with a tooltip explaining why. The unticking is saved in the machine profile: the box stays
          unticked at later starts. "Homing not supported" message only if a box was still ticked (not at every
          connection).
        - $22 non zero: the boxes become usable again, without being ticked again.
        - Unreadable value: nothing changes.

        Args:
            grbl_settings: reply of the engraver to the settings request.
        """
        support = commands.homing_support(grbl_settings)
        if support is None:
            return
        available, reason = support
        self._homing_supported = available
        tip = ""
        if not available:
            tip = tr("ui.homing_unavailable_tip" if reason == "disabled" else "ui.homing_unsupported_tip")
        if self._set_homing_available(available, tip):
            self.log.emit(tr("laser.grbl_homing_disabled"))
            self.dialogs.warning(tr("laser.homing_unsupported_title"), tr("laser.homing_unsupported"))

    def _on_reconnect_result(self, success):
        """Automatic reconnection after a USB disconnection during a job (the job itself stays stopped)."""
        if success:
            self.log.emit(tr("laser.reconnect_success"))
            self.dialogs.warning(tr("laser.reconnect_success_title"), tr("laser.reconnect_success_body"))
        else:
            self.log.emit(tr("laser.reconnect_failed"))
            self.dialogs.error(tr("laser.reconnect_failed_title"), tr("laser.reconnect_failed_body"))

    # -- control

    def home(self):
        """Run homing ($H); the position becomes referenced (see confirm_homed)."""
        if self._laser_off_first(self.home):
            return
        if self.allowed(ms.HOME):
            self.connection.home()

    def jog(self, dx_mm, dy_mm, speed):
        """Relative move by `dx_mm`, `dy_mm`, at `speed` mm/min (JogControlPanel.jog_requested).

        Args:
            dx_mm: move along X in mm.
            dy_mm: move along Y in mm.
            speed: speed in mm/min.
        """
        if self._laser_off_first(lambda: self.jog(dx_mm, dy_mm, speed)):
            return
        if self.allowed(ms.JOG):
            self.connection.jog(dx_mm, dy_mm, speed)

    def send_direct(self, cmd):
        """Send a move (zero, return to zero…) or a list of commands, if allowed.

        Args:
            cmd: command or list of commands.
        """
        if self._laser_off_first(lambda: self.send_direct(cmd)):
            return
        if self.allowed(ms.JOG, "laser.connect_via_usb"):
            self.connection.run_commands(cmd)

    def set_work_zero(self):
        """Work origin at the current position (JobActionsPanel)."""
        self.send_direct(commands.SET_WORK_ZERO)

    def go_to_work_zero(self):
        """Return to the work origin (JobActionsPanel)."""
        self.send_direct(commands.GO_TO_WORK_ZERO)

    def send_console_command(self, cmd):
        """GRBL command typed in the direct console.

        Args:
            cmd: typed command, empty does nothing.
        """
        if cmd and self.allowed(ms.CONSOLE):
            self.connection.run_commands(cmd)

    def frame(self, contour=False):
        """Framing, laser on at GrblConfig.frame_power_pct % of S-Max (0.5 % by default, machine setting) to see the
        path, according to the G-Code of the console (what will be engraved: image and vector layers). Rectangle:
        X max, Y max, back to X0 then Y0; without G-Code, the frame of the image. `contour`: the closest outline
        of each part (gcode.framing.contour_paths), which requires the G-Code.

        Args:
            contour: True to follow the outline of each part.
        """
        if self._laser_off_first(lambda: self.frame(contour)):
            return
        if not self.allowed(ms.JOG):
            return
        remote = getattr(self.connection, "remote", None) is not None
        segments = self._burn_segments()
        if contour:
            paths = framing.contour_paths(segments)
            if not paths:
                self.dialogs.warning(tr("frame.title"), tr("frame.need_gcode"))
                return
        else:
            paths = [framing.box_path(self._job_extent(segments))]
        if remote:
            # Compagnon framing route (operator; power bounded by the Compagnon).
            self.connection.frame_remote(paths, self.grbl.frame_power_pct)
            return
        power = self.grbl.smax * self.grbl.frame_power_pct / 100.0
        frame = commands.frame_commands(paths, power)
        self.connection.run_commands(machine_lines(frame, self._rotary_config()))

    def _burn_segments(self):
        """Laser on strokes of the console G-Code (what will be engraved or cut)."""
        text = self._current_gcode()
        return parse_preview_cached(text).burn_segments if text.strip() else []

    def _job_extent(self, segments):
        """Bounding box (xmin, ymin, xmax, ymax) of what will be engraved; without G-Code, the frame of the image."""
        extent = framing.burn_extent(segments)
        if extent is None:
            geometry = self._job_geometry()
            x, y = image_origin(geometry)
            extent = (x, y, x + geometry.width_mm, y + geometry.height_mm)
        return extent

    def point_center(self):
        """"Centre de la gravure" (engraving centre): laser at GrblConfig.frame_power_pct % (0.5 % by default),
        still at the centre of the bounding box of the engraving and cutting (X and Y), to locate this centre on
        the workpiece (round medal…). Switched off after POINT_SECONDS seconds, or at the next click.
        """
        if self.pointing:
            self._point_off()
            return
        if not self.allowed(ms.JOG):
            return
        xmin, ymin, xmax, ymax = self._job_extent(self._burn_segments())
        x, y = (xmin + xmax) / 2.0, (ymin + ymax) / 2.0
        if getattr(self.connection, "remote", None) is not None:
            self.connection.point_remote(x, y, self.grbl.frame_power_pct)      # the Compagnon turns it off too
        else:
            lines = commands.point_commands(x, y, self.grbl.smax * self.grbl.frame_power_pct / 100.0)
            if not self.connection.run_commands(machine_lines(lines, self._rotary_config())):
                return
        self._pointing_started()
        self.log.emit(tr("laser.point_center_log").format(x=x, y=y, seconds=commands.POINT_SECONDS))

    def toggle_focus_laser(self):
        """Tools menu, "Allumer le laser pour la mise au point": laser at GrblConfig.focus_power_pct %, still where
        the head is, after a warning the first time. Switched off after POINT_SECONDS seconds, at the next click, or
        before any move.
        """
        if self.pointing:
            self._point_off()
        else:
            self._focus_on()
        self.pointing_changed.emit(self.pointing)          # also after a refusal: the click ticked the button

    def _focus_on(self):
        if not self.allowed(ms.JOG):
            return
        power = self.grbl.focus_power_pct
        if not self._focus_accepted:
            if not self.dialogs.confirm_default_no(
                    tr("laser.focus_title"),
                    tr("laser.focus_warning").format(power=power, seconds=commands.POINT_SECONDS)):
                return
            self._focus_accepted = True
            if not self.allowed(ms.JOG):                       # the state may have changed during the question
                return
        if getattr(self.connection, "remote", None) is not None:
            if self._position is None:
                self.dialogs.warning(tr("laser.focus_title"), tr("laser.focus_no_position"))
                return
            # The Compagnon lights the laser at the end of a stroke of POINT_LEAD_MM: it starts from the head.
            x, y = self._position
            self.connection.point_remote(x + commands.POINT_LEAD_MM, y, power)
        elif not self.connection.run_commands(
                commands.focus_commands((self._machine_smax or self.grbl.smax) * power / 100.0)):
            return
        self._pointing_started()
        self.log.emit(tr("laser.focus_log").format(power=power, seconds=commands.POINT_SECONDS))

    def _pointing_started(self):
        self.pointing = True
        self._point_timer.start(commands.POINT_SECONDS * 1000)
        self.pointing_changed.emit(True)

    def _laser_off_first(self, action):
        """Before a move: if the still laser is on, switch it off, then run `action` a bit later. The laser would
        otherwise stay on during the move and mark the material.

        Args:
            action: function called again once the laser is off.

        Returns:
            True if `action` is postponed.
        """
        if not self.pointing:
            return False
        self._point_off()
        QTimer.singleShot(LASER_OFF_MS, action)
        return True

    def laser_off_before_leaving(self):
        """Disconnection or closing of the application: closing the port does not switch off the laser."""
        if not self.pointing:
            return
        try:
            if getattr(self.connection, "remote", None) is not None:
                self.connection.point_off()
            elif "ok" not in (self.connection.send_command("M5") or ""):       # waits for the answer
                self.connection.soft_reset()
        except Exception:
            log.warning("Laser de mise au point : M5 sans réponse, réinitialisation", exc_info=True)
            self.connection.soft_reset()
        self._forget_pointing()

    def _point_off(self):
        """Switch off the pointing laser. Previous command still running: new attempt a bit later; engraving
        launched meanwhile: it drives the laser, nothing to do.
        """
        if not self.pointing:
            return
        if not self.connection.point_off() and self.connection.is_connected() and \
                not self.connection.is_streaming():
            self._point_timer.start(300)
            return
        self._forget_pointing()
        self.log.emit(tr("laser.point_off_log"))

    def _forget_pointing(self):
        """No more pointing in progress (laser off, reset or engraver disconnected)."""
        self._point_timer.stop()
        if self.pointing:
            self.pointing = False
            self.pointing_changed.emit(False)

    def unlock(self):
        """Send $X (GRBL unlock) after an alarm (e.g. limit switch triggered). Always a deliberate action of the
        user, as the alarm may signal a real mechanical problem.
        """
        if not self.connection.can(ms.UNLOCK):
            return
        self.connection.unlock()
        self.log.emit(tr("laser.unlock_log"))

    def pause(self):
        """Pause (button, F7); no effect if the engraver cannot receive it (disconnected)."""
        if not self.connection.can(ms.REALTIME):
            return
        self.connection.pause()
        self.log.emit(tr("laser.pause_log"))

    def resume(self):
        """Resume (green button, F8): after a pause during a sending, the real time resume (~); without a running
        sending and with an interrupted job, the resume of that job (resume_job): this is the button one looks
        for after an emergency stop, and ~ would do nothing there. No effect if the engraver cannot receive it.
        """
        if self.resume_point is not None and not self.connection.is_streaming():
            self.resume_job()
            return
        self.resume_realtime()

    def resume_realtime(self):
        """Leaving pause only (~), without ever launching the resume of an interrupted job: header button."""
        if not self.connection.can(ms.REALTIME):
            return
        self.connection.resume()
        self.log.emit(tr("laser.resume_log"))
        if self._settings_pending:
            QTimer.singleShot(1000, self.check_grbl_settings)     # out of pause: $$ is accepted again

    def reset(self):
        """Soft reset of the engraver (laser off)."""
        self.log.emit(tr("laser.reset_log"))
        self._forget_pointing()                            # the reset turns off the laser
        self.connection.soft_reset()

    def emergency_stop(self):
        """Emergency stop (button of the panel, of the toolbar, F9): immediate reset of the engraver; no effect if
        it cannot receive it (disconnected).
        """
        if not self.connection.can(ms.REALTIME):
            return
        self.log.emit(tr("laser.kill_log"))
        self._forget_pointing()
        self.connection.soft_reset()

    # -- sending a job

    def _refuse_while_computing(self):
        if not self._computing():
            return False
        self.dialogs.warning(tr("laser.computing_title"), tr("laser.computing_body"))
        return True

    def _refuse_stale(self, gcode_text):
        """An outdated G-Code never leaves, by any path: it no longer matches what is displayed. Only the resume of
        an interrupted job (resume_job) sends its G-Code back as it had left, even outdated.

        Args:
            gcode_text: G-Code about to leave.

        Returns:
            True if refused.
        """
        if not self._gcode_stale(gcode_text):
            return False
        self.dialogs.warning(tr("laser.stale_gcode_title"), tr("laser.stale_gcode_body"))
        return True

    def confirm_safe_gcode(self, gcode_text):
        """Before adding to the queue or sending to the Compagnon: refused during a computation, or if a setting
        (layer, size, image…) changed since; a G-Code that rewrites the GRBL configuration ($130=…, $RST=*) or
        exceeds S-Max asks for a confirmation. True to continue.

        Args:
            gcode_text: G-Code about to leave.

        Returns:
            True to continue.
        """
        if self._refuse_while_computing() or self._refuse_stale(gcode_text):
            return False
        lines = commands.risky_lines(gcode_text, self.grbl.smax)
        if not lines:
            return True
        return self.dialogs.confirm_default_no(
            tr("laser.risky_gcode_title"),
            tr("laser.risky_gcode_body").format(smax=self.grbl.smax, lines="\n".join(lines)))

    def launch_warnings(self, gcode_text=None):
        """Points to check before sending `gcode_text` (None: resume, G-Code already checked): lines that rewrite
        the configuration or exceed S-Max, no homing since the connection.

        Args:
            gcode_text: G-Code to send, None for a resume.

        Returns:
            The sentences to show.
        """
        warnings = []
        if gcode_text is not None:
            lines = commands.risky_lines(gcode_text, self.grbl.smax)
            if lines:
                warnings.append(tr("laser.check_risky").format(smax=self.grbl.smax, lines="\n    ".join(lines)))
        if gcode_text is not None:
            warnings.extend(self._launch_checks(gcode_text))
        if not self.connection.homed:
            warnings.append(tr("laser.check_not_homed"))
        return warnings

    def countdown(self):
        """Countdown before the laser starts (GrblConfig.countdown_s seconds, soft beep every second): time to put
        on one's goggles. False if the user cancels it.

        Returns:
            False if cancelled.
        """
        return self.dialogs.countdown(self.grbl.countdown_s)

    def confirm_homed(self):
        """Warn before launching a job if no homing was done since the connection — an unreferenced position may
        shift the whole engraved part. True to continue. Never blocks: some machines have no limit switches.

        Returns:
            True to continue.
        """
        if self.connection.homed:
            return True
        return self.dialogs.confirm_default_no(tr("laser.no_homing_title"), tr("laser.no_homing_body"))

    def _rotary_config(self):
        """Rotary axis according to the GRBL configuration (gcode/rotary.py)."""
        return RotaryConfig.from_settings(self.grbl)

    def _surface_head(self, x, y):
        """Head position reported by the machine -> position on the surface of the flat G-Code, which the resume of
        a job (resume_gcode) compares with the strokes. Rotary axis on Y: Y is converted back. Dedicated axis
        (A): GRBL does not report A in Y, the Y position is unknown (None: the resume then restarts a few lines
        before the stop, without looking for the exact point).

        Args:
            x: reported X in mm.
            y: reported Y in mm.

        Returns:
            The pair (x, y) on the surface, or None if Y is unknown.
        """
        config = self._rotary_config()
        if not config.active:
            return (x, y)
        return (x, surface_y(y, config)) if config.axis == "Y" else None

    def _rotary_error(self, error):
        self.dialogs.error(tr("rotary.error_title"), tr("rotary.error_body").format(reason=error))

    def _check_rotary(self, gcode_text):
        """With the rotary axis, the G-Code must be convertible (no arc nor inches): otherwise the sending is
        refused before any confirmation. Return True if the sending can continue.

        Args:
            gcode_text: G-Code to send.

        Returns:
            True if it can be sent.
        """
        try:
            machine_gcode(gcode_text, self._rotary_config())
        except RotaryError as error:
            self._rotary_error(error)
            return False
        return True

    def _rotary_confirmation(self):
        """Reminder added to the launch confirmation when the rotary axis is active."""
        config = self._rotary_config()
        if not config.active:
            return ""
        return "\n\n" + tr("laser.confirm_rotary").format(axis=config.axis, diameter=config.object_mm)

    def send_job(self, gcode_text=None):
        """"Envoyer au laser" (send to laser): the displayed G-Code (or `gcode_text`), after ONE confirmation window
        that recalls safety and lists what is a problem (risky G-Code, no homing): a series of questions ended up
        being validated without being read. Refused if the G-Code is outdated or being computed. Return True if
        the sending started.

        Args:
            gcode_text: G-Code to send, None for that of the console.

        Returns:
            True if the sending started.
        """
        if gcode_text is None:
            gcode_text = self._current_gcode()
        log.info("Envoi : clic sur « Envoyer au laser » (port ouvert=%s, homing fait=%s, état %s)",
                 self.connection.is_connected(), self.connection.homed, self.connection.last_state)
        log_gcode_summary(log, "Envoi : G-Code de la console", gcode_text)
        if not gcode_text.strip():
            self.dialogs.warning(tr("laser.no_port_title"), tr("laser.no_gcode"))
            return False
        if not self._check_rotary(gcode_text):
            return False
        if not self.allowed(ms.SEND_JOB, "laser.connect_via_usb"):     # also: job, homing, computation in progress
            return False
        if self._refuse_stale(gcode_text):
            return False
        if not self.dialogs.confirm_default_no(
                tr("laser.confirm_title"),
                launch_confirmation_text(self.launch_warnings(gcode_text)) + self._rotary_confirmation()):
            return False
        if not self.countdown():
            return False
        if self.connection.remote is not None and self.launch_remote is not None:
            return bool(self._launch_in_follow_tab(gcode_text))
        if self.connection.remote is None and self.launch_local is not None:
            return bool(self._launch_local_in_follow_tab(gcode_text))
        self.direct_job_started.emit()
        self.connection.pause_status_poll()
        self.start_stream(gcode_text, self._on_direct_job_finished)
        return True

    def send_queue(self, jobs):
        """Job queue launched (JobQueueController.run, checks done): all its jobs ([{name, gcode}]) go into ONE
        engraving tab of the panel machine, one after the other. Return the follow; False: conversion impossible
        (reported); None: no engraving tabs, the queue sends its jobs itself.

        Args:
            jobs: jobs as dictionaries with `name` and `gcode`; `confirm`: material to change before it.

        Returns:
            The follower, False if a conversion fails, None without engraving tabs.
        """
        remote = self.connection.remote is not None
        if (self.launch_remote if remote else self.launch_local) is None:
            return None
        queue = []
        for job in jobs:
            machine_text = self._machine_text(job["gcode"])
            if machine_text is None:
                return False
            queue.append((job["name"], job["gcode"], machine_text, bool(job.get("confirm"))))
        launch = self._launch_in_follow_tab if remote else self._launch_local_in_follow_tab
        return launch(queue[0][1], queue=queue)

    def _launch_in_follow_tab(self, gcode_text, queue=None):
        """Machine of a Compagnon: the engraving starts in its follow tab, and this panel disconnects to prepare the
        next job on another machine, once the engraving is launched or refused (before, the Compagnon would close
        the serial link under the sending; after, it refuses to disconnect an engraving machine). `queue`: job
        queue (send_queue). Return the follow, or False.

        Args:
            gcode_text: G-Code of the job.
            queue: list of (name, G-Code, machine text), or None.

        Returns:
            The follower, or False.
        """
        machine_text = queue[0][2] if queue else self._machine_text(gcode_text)
        if machine_text is None:
            return False
        port = self.connection.port
        log.info("Envoi : gravure lancée sur %s dans un onglet de suivi", port)
        self.connection.last_sent_gcode = gcode_text
        follow = self.launch_remote(port, gcode_text, machine_text, queue=queue)
        follow.state_changed.connect(lambda _state: self._release_port(port))
        self.refresh_ports()
        return follow

    def _launch_local_in_follow_tab(self, gcode_text, resume=None, queue=None):
        """USB engraver: the open serial link goes to the follow tab of the engraving (without closing the port,
        which would reboot the board), and this panel starts again disconnected to prepare the next job.
        `resume`: (resume G-Code, offset, line) of a resume (resume_job); the tab keeps the whole job. `queue`:
        job queue (send_queue). Return the follow, or False.

        Args:
            gcode_text: G-Code of the job.
            resume: (resume G-Code, offset, line) of a resume, or None.
            queue: list of (name, G-Code, machine text), or None.

        Returns:
            The follower, or False.
        """
        machine_text = queue[0][2] if queue else self._machine_text(gcode_text if resume is None else resume[0])
        if machine_text is None:
            return False
        port, label = self.connection.port, self._selected_port() or self.connection.port
        log.info("Envoi : gravure %s sur %s dans un onglet de suivi",
                 "lancée" if resume is None else f"reprise ligne {resume[2]}", port)
        self.connection.last_sent_gcode = gcode_text
        self._handed_homing[port] = self._homing_supported
        self._set_resume_point(None)                       # a resume is only launched once
        extra = {"queue": queue} if resume is None else {"offset": resume[1], "start_line": resume[2]}
        follow = self.launch_local(self.connection.hand_over(), port, label, gcode_text, machine_text, **extra)
        self._homing_supported = None
        self.disconnected.emit()
        self.refresh_ports()
        return follow

    def take_back(self, connection, gcode_text, acked, clean_finish):
        """Follow tab of a USB engraving closed: its serial link comes back to this panel if it is free (port not
        reopened). Stopped before the end, the engraving can be resumed from here (resume_job), at the stop
        point. Return True if the panel took the link back.

        Args:
            connection: serial connection of the tab.
            gcode_text: G-Code of the engraving.
            acked: number of lines acknowledged.
            clean_finish: True if it ran to its end.

        Returns:
            True if the panel took the link back.
        """
        if not self.connection.take_back(connection):
            return False
        self._homing_supported = self._handed_homing.pop(self.connection.port, None)
        self.log.emit(tr("laser.connected").format(port=self.connection.port))
        if not clean_finish:
            self._set_resume_point((gcode_text, acked, None))
            self._await_stop_position = True               # the position at stop completes the resume point
        return True

    def _release_port(self, port):
        """Engraving launched (or refused) on `port`: this panel disconnects from it if it is still on it."""
        if self.connection.is_connected() and self.connection.port == port:
            self.toggle_connection()
        self.refresh_ports()

    def resume_job(self):
        """Resume the job stopped before the end (alarm, stop, disconnection) where it had stopped, with the G-Code
        state at that point (grbl.streaming.resume_gcode), after confirmation and the homing reminder.

        Returns:
            True if the resume started.
        """
        if self.resume_point is None:
            return False
        if isinstance(self.resume_point, dict):
            return self._resume_remote_job(self.resume_point)
        gcode_text, acked, head = self.resume_point
        resume = resume_gcode(gcode_text, acked, head=head)
        if resume is None:
            self._set_resume_point(None)
            return False
        text, line, total = resume
        if self.connection.state == ms.ALARM:
            # After an emergency stop, GRBL is in alarm: a safe position must first be recovered.
            self.dialogs.warning(tr("laser.resume_title"), tr("laser.resume_alarm"))
            return False
        if not self.allowed(ms.SEND_JOB, "laser.connect_via_usb"):
            return False
        question = tr("laser.resume_body").format(line=line, total=total)
        if not self.dialogs.confirm_default_no(
                tr("laser.resume_title"),
                launch_confirmation_text(self.launch_warnings(), question) + self._rotary_confirmation()):
            return False
        if not self.countdown():
            return False
        start = line - 1                                       # 1st line of the resumed job (lines sent)
        prologue = len(gcode_lines(text)) - (total - start)    # return to the stop point, G-Code state
        if self.launch_local is not None:                      # in an engraving tab, like send_job
            return bool(self._launch_local_in_follow_tab(gcode_text, resume=(text, start - prologue, line)))
        self.direct_job_started.emit()
        self.connection.pause_status_poll()
        self.resume_starting.emit(gcode_text, start - prologue)
        self.start_stream(text, self._on_direct_job_finished)
        return True

    # -- resuming an engraving of a Compagnon machine

    def load_remote_resume(self):
        """Machine of a Compagnon: its last engraving, if interrupted and not yet resumed, becomes the resume point
        (Launch block, F8). Read in the background; a USB point left from before is forgotten: it does not
        concern this machine.
        """
        remote = getattr(self.connection, "remote", None)
        if remote is None:
            return
        remote.run(remote.last_interrupted_job, on_success=lambda found: self._remote_resume_found.emit(*found),
                   report=False)

    def _on_remote_resume_found(self, job, checks):
        if getattr(self.connection, "remote", None) is None or self.connection.is_streaming():
            return                                    # disconnected or engraving followed in the meantime
        self._remote_checks = checks
        if job is not None and not checks:
            self.log.emit(tr("remote.outdated_home"))
        self._set_resume_point(job)

    def _resume_remote_job(self, job):
        """Resume of a Compagnon engraving (F8, Launch block): same checks as the USB resume, then resume_from. The
        Compagnon refuses a second resume and, position lost, a resume without a new origin; too old to do so,
        Laser Studio requires the origin itself. Once launched, the engraving is found running and followed like
        any other (follow_remote_job).

        Args:
            job: interrupted engraving of the Compagnon.

        Returns:
            True if the resume was asked.
        """
        if self.connection.state == ms.ALARM:
            self.dialogs.warning(tr("laser.resume_title"), tr("laser.resume_alarm"))
            return False
        # When in doubt ($$ not read: None), the origin is required; only a read $22=0 does without it.
        if not self._remote_checks and job.get("position_lost") and self._homing_supported is not False \
                and not self.connection.homed:
            self.dialogs.warning(tr("laser.resume_title"), tr("remote.outdated_home"))
            return False
        if not self.allowed(ms.SEND_JOB, "laser.connect_via_usb"):
            return False
        question = tr("remote.resume_question").format(file=job.get("name", ""))
        if not self.dialogs.confirm_default_no(tr("laser.resume_title"),
                                               launch_confirmation_text(self.launch_warnings(), question)):
            return False
        if not self.countdown():
            return False
        log.info("Envoi : reprise de la gravure %s par le Compagnon", job.get("id"))
        self.connection.remote.resume_from(job["id"], self._remote_resume_refused.emit)
        return True

    def _on_remote_resume_refused(self, code, message):
        self.log.emit(message)
        self.dialogs.warning(tr("laser.resume_title"), message)
        if code == "already_resumed":
            self._set_resume_point(None)
        else:
            self.load_remote_resume()

    def _lines_acked(self, acked):
        self._acked = acked

    def _status_updated(self, state, x, y, _z):
        """Head position during a sending; after a stop before the end, the first position reported with the machine
        stopped (exact) becomes that of the resume, then no longer moves (a later homing does not count).

        Args:
            state: GRBL state.
            x: head X in mm.
            y: head Y in mm.
            _z: unused.
        """
        self._position = (x, y) if math.isfinite(x) and math.isfinite(y) else None
        if self._streaming is not None:
            self._head = self._surface_head(x, y)
        elif self._await_stop_position and state != "Run":
            self._await_stop_position = False
            if self.resume_point is not None:
                gcode_text, acked, _head = self.resume_point
                self.resume_point = (gcode_text, acked, self._surface_head(x, y))

    def _set_resume_point(self, point):
        self.resume_point = point
        self.resume_available.emit(point is not None)

    def repeat_last_job(self):
        """Launch again the last G-Code actually sent (even if the console changed since), with the same checks as
        send_job. Refused, it leaves the console as is.
        """
        last = self.connection.last_sent_gcode
        if not last or self._refuse_while_computing() or self._refuse_stale(last):
            return
        self.gcode_restored.emit(last)
        self.send_job(last)

    def start_stream(self, gcode_text, on_finished):
        """Launch the sending of `gcode_text`, for "Envoyer au laser" (send to laser) as for each job of the queue;
        `on_finished(clean_end)` is called at the end.

        Args:
            gcode_text: G-Code of the job.
            on_finished: called with True for a clean end.

        Returns:
            The streaming object, or None if nothing was sent.
        """
        self._begin_stream(gcode_text)
        machine_text = self._machine_text(gcode_text)
        if machine_text is None:
            on_finished(False)
            return None
        return self.connection.start_stream(gcode_text, on_finished, stream_text=machine_text)

    def _machine_text(self, gcode_text):
        """What the machine receives: preview, tracking and "Repeat" keep the flat G-Code, the machine receives the
        converted G-Code (rotary axis), without $H if GRBL has no homing. None: conversion impossible (already
        reported).

        Args:
            gcode_text: flat G-Code.

        Returns:
            The G-Code for the machine, or None.
        """
        try:
            machine_text = machine_gcode(gcode_text, self._rotary_config(), header=False)
        except RotaryError as error:
            self._rotary_error(error)
            return None
        if self._homing_supported is False:
            # G-Code generated before connection ("Inclure $H" (include $H) checked by default): GRBL would refuse $H.
            machine_text, replaced = commands.without_homing(machine_text)
            if replaced:
                self.log.emit(tr("laser.homing_skipped_log"))
        return machine_text

    def _begin_stream(self, gcode_text):
        """A sending begins: tracking reset, 2D preview (stream_starting)."""
        self._streaming, self._acked, self._head = gcode_text, 0, None
        self._await_stop_position = False
        self._set_resume_point(None)
        self.stream_starting.emit(gcode_text)

    def follow_remote_job(self, job, gcode_text, offset):
        """Engraving found running on the Compagnon at connection (launched before Laser Studio was opened, or from
        another computer): its G-Code in the 2D preview, the already engraved lines then the progress, and the
        end as after "Envoyer au laser" (send to laser).

        Args:
            job: summary of the engraving.
            gcode_text: G-Code of its file.
            offset: lines before the first engraved one.
        """
        log.info("Envoi : suivi de la gravure %s en cours sur le Compagnon", job.get("id"))
        if self.follow_running is not None:
            port = self.connection.port               # in its tab; this panel is freed
            self.follow_running(port, job, gcode_text)
            self._release_port(port)
            return
        self.direct_job_started.emit()
        if offset:
            self.resume_starting.emit(gcode_text, offset)      # resume: the preview keeps the whole file
        self._begin_stream(gcode_text)
        self.connection.follow_remote_job(job, gcode_text, offset, self._on_direct_job_finished)

    def end_stream(self, clean_finish):
        """End of a sending (direct or queue job): tracking, position check, 2D preview. Stopped before the end: the
        job can be resumed (resume_job).

        Args:
            clean_finish: True if the job ran to its end.
        """
        if self._streaming is not None and getattr(self.connection, "remote", None) is not None:
            self._streaming = None
            if not clean_finish:
                self.load_remote_resume()             # resume by the Compagnon, from its history
        elif self._streaming is not None:
            self._set_resume_point(None if clean_finish else (self._streaming, self._acked, self._head))
            self._await_stop_position = not clean_finish
            self._streaming = None
        self.stream_ended.emit(clean_finish)
        self.connection.check_position_after_stream()

    def notify_job_done(self):
        """End of a job or of the queue: sound signal (job_done)."""
        self.job_done.emit()

    def _on_direct_job_finished(self, clean_finish):
        log.info("Envoi : terminé, fin propre=%s", clean_finish)
        self.end_stream(clean_finish)
        self.direct_job_finished.emit()
        self.connection.resume_status_poll()
        self.notify_job_done()
        if clean_finish:
            self.dialogs.info(tr("laser.finished_title"), tr("laser.finished"))
        else:
            text = tr("laser.interrupted")
            if self.resume_point is not None:
                text += "\n\n" + tr("laser.interrupted_resume")
            self.dialogs.warning(tr("laser.interrupted_title"), text)

    # -- GRBL configuration ($$)

    def read_settings(self):
        """Read the whole GRBL configuration ($$) of the connected engraver and put it in GrblConfig (displayed in
        GRBL Configuration): steps/mm, soft limits, accelerations…
        """
        if not self.allowed(ms.SETTINGS):
            return
        try:
            response = self.connection.send_command(commands.READ_SETTINGS)
        except Exception as e:
            self.dialogs.error(tr("laser.error"), str(e))
            return
        lines = commands.response_setting_lines(response)
        if not lines:
            self.dialogs.warning(tr("ui.grbl_settings_box"), tr("ui.grbl_read_empty"))
            return
        self.grbl.update(grbl_settings="\n".join(lines))
        self.log.emit(tr("ui.grbl_read_success").format(count=len(lines)))

    def send_settings(self):
        """Send each displayed $N=value line: modifies the persistent EEPROM configuration of the engraver, hence
        always after confirmation.
        """
        if not self.allowed(ms.SETTINGS):
            return
        lines = commands.setting_lines(self.grbl.grbl_settings)
        if not lines:
            self.dialogs.warning(tr("ui.grbl_settings_box"), tr("ui.grbl_send_empty"))
            return
        if not self.dialogs.confirm_default_no(tr("ui.grbl_send_confirm_title"),
                                               tr("ui.grbl_send_confirm_body").format(count=len(lines))):
            return
        errors = []
        for line in lines:
            try:
                resp = self.connection.send_command(line)
            except Exception as e:
                errors.append(f"{line}: {e}")
                continue
            if "error" in resp.lower():
                errors.append(f"{line}: {resp.strip()}")
        if errors:
            self.log.emit(tr("ui.grbl_send_errors").format(errors="\n".join(errors)))
            self.dialogs.warning(tr("ui.grbl_settings_box"),
                                 tr("ui.grbl_send_partial").format(count=len(lines) - len(errors), total=len(lines)))
        else:
            self.log.emit(tr("ui.grbl_send_success").format(count=len(lines)))
            self.dialogs.notify(tr("ui.grbl_send_all_success").format(count=len(lines)))

    def export_settings(self):
        """Save the displayed GRBL configuration to a text file."""
        text = self.grbl.grbl_settings.strip()
        if not text:
            self.dialogs.warning(tr("ui.grbl_settings_box"), tr("ui.grbl_send_empty"))
            return
        path = self.dialogs.save_file(tr("ui.grbl_export"), "grbl_settings.txt", "Texte (*.txt)")
        if not path:
            return
        try:
            with open(path, 'w', encoding='utf-8') as f:
                f.write(text + "\n")
        except Exception as e:
            self.dialogs.error(tr("laser.error"), str(e))

    def import_settings(self):
        """Load a GRBL configuration from a file ($N=value lines)."""
        path = self.dialogs.open_file(tr("ui.grbl_import"), GRBL_SETTINGS_FILE_FILTER)
        if not path:
            return
        try:
            with open(path, encoding='utf-8') as f:
                content = f.read()
        except Exception as e:
            self.dialogs.error(tr("laser.error"), str(e))
            return
        self.grbl.update(grbl_settings="\n".join(commands.setting_lines(content)))
