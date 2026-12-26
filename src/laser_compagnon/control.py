"""Control of a machine: homing, unlocking, JOG, framing, work origin, reset; console, GRBL settings and macros (lot
7).

Before each command, the state is asked to GRBL (Machine.query_state), and the command is only allowed in certain
states (idle, alarm for unlocking…). Everything is refused during an engraving or a homing (machine_busy); during
an engraving, stopping goes through /stop or through cancellation.

A single command at a time per machine (lock): two clients do not mix their lines in GRBL. Homing, long (up to 90
s), runs in the background: the machine goes into the "homing" activity and its result is read in the state
(homed).
"""
import re
import threading

from laser_common.gcode.framing import box_path
from laser_common.grbl.commands import (
    CYCLE_START, GO_TO_WORK_ZERO, HOME, JOG_CANCEL, POINT_SECONDS, READ_SETTINGS, SET_WORK_ZERO, SOFT_RESET, UNLOCK,
    frame_commands, homing_succeeded, homing_support, jog_command, point_commands, read_grbl_settings,
    setting_lines,
)
from laser_common.grbl.journal import exchange_logger
from laser_compagnon.machines import MachineError

log = exchange_logger("laser_compagnon.control")

MAX_SPINDLE_SETTING = "$30"         # S-Max : puissance laser maximale
MAX_FRAME_POWER_PCT = 5.0           # cadrage : laser à peine visible, jamais une gravure
MAX_CONSOLE_LINE = 256
_SETTING_WRITE_RE = re.compile(r"^\$\d+\s*=")
_SETTING_KEY_RE = re.compile(r"^\$\d{1,3}$")
_NUMBER_RE = re.compile(r"^-?\d+(\.\d+)?$")


class MachineControl:
    """Commands sent to the machines, outside engravings."""

    def __init__(self, registry):
        self.registry = registry
        self._locks = {}
        self._locks_lock = threading.Lock()
        self._point_timers = {}            # machine -> threading.Timer qui éteint le laser du pointage

    def _lock(self, machine_id):
        with self._locks_lock:
            return self._locks.setdefault(machine_id, threading.Lock())

    def _last_reset(self, machine_id):
        """Last requested reset, noted before the checks: an emergency stop happening since then cancels what
        follows (LaserUSBController.send_command).

        Args:
            machine_id: identifier of the machine.

        Returns:
            The mark of the last requested reset, or None.
        """
        return getattr(self.registry.get(machine_id).usb, "last_reset", None)

    def _ready(self, machine_id, states):
        """Connected, free machine, in one of the `states` (state asked to GRBL; None: any state, for the console);
        returns the machine.

        Args:
            machine_id: identifier of the machine.
            states: accepted GRBL states, None for any.

        Returns:
            The machine.

        Raises:
            MachineError: disconnected, busy, silent or in another state.
        """
        machine = self.registry.get(machine_id)
        if not machine.connected:
            raise MachineError("machine_not_connected", "machine déconnectée")
        if machine.job is not None or machine.activity:
            raise MachineError("machine_busy", "gravure ou prise d'origine en cours")
        state = machine.query_state()
        if state is None:
            raise MachineError("machine_unresponsive", "la machine ne répond plus")
        if states is not None and state not in states:
            code = "machine_alarm" if state == "Alarm" else "machine_not_idle"
            raise MachineError(code, f"commande impossible dans l'état {state}")
        return machine

    def _command(self, machine_id, states, lines):
        """Send `lines` one after the other; stops at the first answer which is not "ok"."""
        lock = self._lock(machine_id)
        if not lock.acquire(blocking=False):
            raise MachineError("machine_busy", "une autre commande est en cours sur cette machine")
        try:
            since = self._last_reset(machine_id)
            machine = self._ready(machine_id, states)
            for line in lines:
                response = machine.usb.send_command(line, since=since)
                if response.splitlines()[-1:] != ["ok"]:
                    raise MachineError("grbl_error", f"GRBL a répondu à « {line} » : {response}")
            return machine
        finally:
            lock.release()

    def _send(self, machine_id, states, lines):
        """Like _command, but returns the answers of GRBL (console) instead of stopping at the first refusal."""
        lock = self._lock(machine_id)
        if not lock.acquire(blocking=False):
            raise MachineError("machine_busy", "une autre commande est en cours sur cette machine")
        try:
            since = self._last_reset(machine_id)
            machine = self._ready(machine_id, states)
            return machine, [machine.usb.send_command(line, since=since) for line in lines]
        finally:
            lock.release()

    def _refresh_settings(self, machine):
        machine.grbl_settings = read_grbl_settings(machine.usb.send_command(READ_SETTINGS))

    def ensure_settings(self, machine_id):
        """GRBL settings, read again if missing (Machine.read_missing_settings), outside engraving and command.

        Args:
            machine_id: identifier of the machine.

        Returns:
            The GRBL settings, possibly still empty.
        """
        machine = self.registry.get(machine_id)
        if machine.grbl_settings or not machine.connected or machine.job is not None or machine.activity:
            return machine.grbl_settings
        lock = self._lock(machine_id)
        if lock.acquire(blocking=False):
            try:
                machine.read_missing_settings()
            finally:
                lock.release()
        return machine.grbl_settings

    # --- console, réglages, macros (lot 7)

    def console(self, machine_id, line):
        """Raw G-Code line (administrator), in any GRBL state ($X in alarm…); returns the answer. "$H" goes through
        home(): direct, it would keep the port up to 90 s and block the emergency stop.

        Args:
            machine_id: identifier of the machine.
            line: single G-Code or GRBL line.

        Returns:
            The answer of GRBL, "ok" for "$H" which starts homing.

        Raises:
            MachineError: invalid line or machine not available.
        """
        line = (line or "").strip()
        if not line or "\n" in line or "\r" in line or len(line) > MAX_CONSOLE_LINE:
            raise MachineError("invalid_command", f"une seule ligne, {MAX_CONSOLE_LINE} caractères au plus", 400)
        if line.upper().startswith("$H"):
            self.home(machine_id)
            return "ok"
        machine, (response,) = self._send(machine_id, None, [line])
        if _SETTING_WRITE_RE.match(line):
            self._refresh_settings(machine)           # réglage écrit : la copie lue à la connexion est périmée
        return response

    def write_settings(self, machine_id, settings):
        """Write numeric GRBL settings ({"$110": "3000", …}; never $RST, $N0…); returns the settings read again.
        Refused if a single setting does not have the form "$N" / number.

        Args:
            machine_id: identifier of the machine.
            settings: dictionary of "$N" keys to numbers.

        Returns:
            The settings read again.

        Raises:
            MachineError: invalid setting or machine not available.
        """
        # Contrôle strict avant envoi : « $N » et un nombre, rien d'autre (setting_lines est plus permissif).
        if not settings or not all(_SETTING_KEY_RE.match(str(key)) and _NUMBER_RE.match(str(value))
                                   for key, value in settings.items()):
            raise MachineError("invalid_setting", "réglages numériques seulement : {\"$110\": \"3000\"}", 400)
        lines = setting_lines("\n".join(f"{key}={value}" for key, value in settings.items()))
        if len(lines) != len(settings):
            raise MachineError("invalid_setting", "réglages numériques seulement : {\"$110\": \"3000\"}", 400)
        machine = self._command(machine_id, ("Idle", "Alarm"), lines)
        self._refresh_settings(machine)
        return machine.grbl_settings

    def run_macro(self, machine_id, macro):
        """Send the lines of the macro (idle only). The confirmation of a macro which turns on the laser is asked by
        the client before the call.

        Args:
            machine_id: identifier of the machine.
            macro: macro whose `gcode` lines are sent.

        Returns:
            The machine.

        Raises:
            MachineError: machine not idle or not available.
        """
        return self._command(machine_id, ("Idle",), list(macro.gcode))

    # --- commandes

    def unlock(self, machine_id):
        """Unlock an alarm ($X).

        Args:
            machine_id: identifier of the machine.

        Returns:
            The machine.

        Raises:
            MachineError: machine not available.
        """
        return self._command(machine_id, ("Alarm", "Idle"), [UNLOCK])

    def resume(self, machine_id):
        """Leave a pause outside engraving (Hold state: engraver already paused at connection, pause left by another
        software); during an engraving, resuming goes through jobs/current/resume.

        Args:
            machine_id: identifier of the machine.

        Returns:
            The machine.

        Raises:
            MachineError: machine not paused or not available.
        """
        machine = self._ready(machine_id, ("Hold",))
        machine.usb.send_raw_byte(CYCLE_START)
        self.ensure_settings(machine_id)
        return machine

    def set_work_zero(self, machine_id):
        """Set the work origin at the current position.

        Args:
            machine_id: identifier of the machine.

        Returns:
            The machine.

        Raises:
            MachineError: machine not idle or not available.
        """
        return self._command(machine_id, ("Idle",), [SET_WORK_ZERO])

    def go_to_work_zero(self, machine_id):
        """Move to the work origin.

        Args:
            machine_id: identifier of the machine.

        Returns:
            The machine.

        Raises:
            MachineError: machine not idle or not available.
        """
        return self._command(machine_id, ("Idle",), [GO_TO_WORK_ZERO])

    def jog(self, machine_id, dx, dy, speed):
        """Relative move (JOG).

        Args:
            machine_id: identifier of the machine.
            dx: relative move along X in mm.
            dy: relative move along Y in mm.
            speed: feed rate in mm/min.

        Returns:
            The machine.

        Raises:
            MachineError: zero move or machine not available.
        """
        if not dx and not dy:
            raise MachineError("invalid_jog", "déplacement nul", 400)
        # Plusieurs appuis de suite : un JOG peut suivre un autre encore en cours (état Jog).
        return self._command(machine_id, ("Idle", "Jog"), [jog_command(dx, dy, speed)])

    def jog_cancel(self, machine_id):
        """Stop the running JOG.

        Args:
            machine_id: identifier of the machine.

        Returns:
            The machine.

        Raises:
            MachineError: disconnected or engraving.
        """
        machine = self.registry.get(machine_id)
        if machine.job is not None or not machine.connected:
            raise MachineError("machine_busy" if machine.job else "machine_not_connected", "rien à annuler")
        machine.usb.send_raw_byte(JOG_CANCEL)
        return machine

    def frame(self, machine_id, bounds, power_pct, speed, paths=None):
        """Trace of the rectangle `bounds` (xmin, ymin, xmax, ymax, mm), or of the paths `paths` ([[x, y]…], tight
        trace of the parts, `bounds` then being their extent), laser at `power_pct` % of the S-Max ($30).

        Args:
            machine_id: identifier of the machine.
            bounds: dictionary xmin, ymin, xmax, ymax in mm.
            power_pct: laser power in % of the S-Max, at most `MAX_FRAME_POWER_PCT`.
            speed: feed rate in mm/min.
            paths: paths of points (x, y) in mm traced instead of the rectangle, None for the rectangle.

        Returns:
            The machine.

        Raises:
            MachineError: invalid power, frame larger than the machine or machine not available.
        """
        if not 0 <= power_pct <= MAX_FRAME_POWER_PCT:
            raise MachineError("invalid_power", f"puissance du cadrage : 0 à {MAX_FRAME_POWER_PCT:g} %", 400)
        machine = self.registry.get(machine_id)
        self.ensure_settings(machine_id)                  # courses et S-Max
        limits = machine.travel_limits()
        width, height = bounds["xmax"] - bounds["xmin"], bounds["ymax"] - bounds["ymin"]
        if limits and (width > limits[0] or height > limits[1]):
            raise MachineError("out_of_bounds", f"cadre de {width:.1f} × {height:.1f} mm, plus grand que la zone "
                                                f"de la machine ({limits[0]:.0f} × {limits[1]:.0f} mm)")
        s_max = self._s_max(machine)
        paths = paths or [box_path((bounds["xmin"], bounds["ymin"], bounds["xmax"], bounds["ymax"]))]
        lines = frame_commands(paths, s_max * power_pct / 100.0, speed)
        try:
            return self._command(machine_id, ("Idle",), lines)
        except MachineError:
            if machine.usb is not None:
                machine.usb.send_command("M5")            # jamais un laser laissé allumé après un refus
            raise

    @staticmethod
    def _s_max(machine):
        try:
            return float(machine.grbl_settings.get(MAX_SPINDLE_SETTING, 1000))
        except ValueError:
            return 1000.0

    def point(self, machine_id, x, y, power_pct, seconds=POINT_SECONDS):
        """Laser on at `power_pct` % of the S-Max, still at (`x`, `y`) (centre of a part, to locate it), switched
        off by the Compagnon after `seconds` seconds (POINT_SECONDS at most), or earlier by point_off.

        Args:
            machine_id: identifier of the machine.
            x: X in mm.
            y: Y in mm.
            power_pct: laser power in % of the S-Max, at most `MAX_FRAME_POWER_PCT`.
            seconds: duration before switching off, at most `POINT_SECONDS`.

        Returns:
            The machine.

        Raises:
            MachineError: invalid power or duration, or machine not available.
        """
        if not 0 <= power_pct <= MAX_FRAME_POWER_PCT:
            raise MachineError("invalid_power", f"puissance du pointage : 0 à {MAX_FRAME_POWER_PCT:g} %", 400)
        if not 0 < seconds <= POINT_SECONDS:
            raise MachineError("invalid_duration", f"durée du pointage : jusqu'à {POINT_SECONDS} s", 400)
        machine = self.registry.get(machine_id)
        self.ensure_settings(machine_id)                  # S-Max
        try:
            self._command(machine_id, ("Idle",), point_commands(x, y, self._s_max(machine) * power_pct / 100.0))
        except MachineError:
            if machine.usb is not None:
                machine.usb.send_command("M5")            # jamais un laser laissé allumé après un refus
            raise
        timer = threading.Timer(seconds, self.point_off, args=(machine_id,))
        timer.daemon = True
        previous, self._point_timers[machine_id] = self._point_timers.get(machine_id), timer
        if previous is not None:
            previous.cancel()
        timer.start()
        return machine

    def point_off(self, machine_id):
        """Switch off the pointing laser (M5). Nothing during an engraving: it drives the laser itself, and a line
        slipped into its sending would spoil the count of the GRBL buffer.

        Args:
            machine_id: identifier of the machine.

        Returns:
            The machine.

        Raises:
            MachineError: unknown machine.
        """
        timer = self._point_timers.pop(machine_id, None)
        if timer is not None:
            timer.cancel()
        machine = self.registry.get(machine_id)
        if machine.job is None and machine.connected and machine.usb is not None:
            machine.usb.send_command("M5")
        return machine

    def home(self, machine_id):
        """Start homing in the background; returns the machine ("homing" activity).

        Args:
            machine_id: identifier of the machine.

        Returns:
            The machine, in "homing" activity.

        Raises:
            MachineError: homing disabled or machine not available.
        """
        machine = self.registry.get(machine_id)
        support = homing_support(self.ensure_settings(machine_id))
        if support is not None and not support[0]:          # inconnu : GRBL décide (error:5 s'il refuse)
            raise MachineError("homing_disabled", "prise d'origine désactivée sur cette machine ($22=0)")
        lock = self._lock(machine_id)
        if not lock.acquire(blocking=False):
            raise MachineError("machine_busy", "une autre commande est en cours sur cette machine")
        try:
            since = self._last_reset(machine_id)
            self._ready(machine_id, ("Idle", "Alarm"))
            machine.set_status(activity="homing", homed=False)
        except MachineError:
            lock.release()
            raise
        threading.Thread(target=self._run_homing, args=(machine, lock, since), name=f"origine-{machine_id}",
                         daemon=True).start()
        return machine

    def _run_homing(self, machine, lock, since):
        try:
            response = machine.usb.send_command(HOME, since=since) if machine.usb is not None else ""
            success = homing_succeeded(response)
            machine.set_status(homed=success)
            log.info("Machine %s : prise d'origine %s (%r)", machine.id, "réussie" if success else "échouée",
                     response)
        finally:
            machine.set_status(activity=None)
            lock.release()
            machine.query_state()

    def reset(self, machine_id):
        """Software reset outside engraving (during an engraving: /stop). Done while the machine moves, it loses the
        position: homing to be done again.

        Args:
            machine_id: identifier of the machine.

        Returns:
            The machine.

        Raises:
            MachineError: disconnected or engraving.
        """
        machine = self.registry.get(machine_id)
        if not machine.connected:
            raise MachineError("machine_not_connected", "machine déconnectée")
        if machine.job is not None:
            raise MachineError("machine_busy", "gravure en cours : utiliser l'arrêt d'urgence (/stop)")
        if machine.activity == "homing":
            # Interrompt la prise d'origine, qui garde le verrou du port : écriture directe (voir jobs.py).
            machine.usb.send_raw_byte(SOFT_RESET, wait=False)
            machine.set_status(homed=False)
            return machine
        was_idle = machine.query_state() == "Idle"
        machine.usb.send_raw_byte(SOFT_RESET)
        if not was_idle:
            machine.set_status(homed=False)
        return machine
