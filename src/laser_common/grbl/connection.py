"""USB / GRBL connection manager."""
import contextlib
import math
import time
import threading
import re
import serial
import serial.tools.list_ports

from laser_common.grbl.commands import SOFT_RESET
from laser_common.grbl.journal import exchange_logger
from laser_common.grbl.simulator import SIMULATED_PORT, SimulatedGrblSerial, simulation_speed
from laser_common.grbl.streaming import ERROR, OK, classify

# Same name as laser_studio.core.debug_log.LOGGER_NAME: the Laser Studio engraving log picks it up.
log = exchange_logger("laser_studio.gravure")

# Full status report, e.g. "<Idle|MPos:0.000,0.000,0.000|FS:0,0>". Without the final ">", the line is truncated.
_REPORT_RE = re.compile(r'<\s*([A-Za-z]*)[^<>]*>')
# Coordinates of a field (MPos, WPos, WCO): two axes (engravers without Z) or more. They only count if the field
# is complete, followed by the next field or the end: a cut number would give a wrong position.
_NUMBER = r'-?\d+(?:\.\d+)?'
_AXES_RES = {name: re.compile(rf'[|,]\s*{name}:\s*({_NUMBER}(?:\s*,\s*{_NUMBER})+)\s*(?=[|>]|,\s*[A-Za-z]+:)')
             for name in ("MPos", "WPos", "WCO")}
# Unknown position: never 0, which would be a real position. NaN goes through computations and Qt signals (float).
UNKNOWN_POSITION = (math.nan, math.nan, math.nan)


def _read_axes(report, name):
    """(x, y, z) of the `name` field of a status report: Z at 0 if missing, further axes ignored; UNKNOWN_POSITION if
    the field is absent or unreadable.

    Args:
        report: GRBL status report line.
        name: field to read ("MPos", "WPos" or "WCO").

    Returns:
        (x, y, z) in mm, or `UNKNOWN_POSITION`.
    """
    match = _AXES_RES[name].search(report)
    if not match:
        return UNKNOWN_POSITION
    values = [value.strip() for value in match.group(1).split(",")]
    # GRBL writes all values with the same number of decimals: otherwise, characters were lost on the way.
    if len({len(value.partition(".")[2]) for value in values}) > 1:
        return UNKNOWN_POSITION
    return tuple(([float(value) for value in values] + [0.0])[:3])


class LaserUSBController:
    """USB / GRBL connection manager."""
    def __init__(self):
        self.ser = None
        self._lock = threading.Lock()
        # Last known status (updated by CommandThread/GCodeStreamerThread/
        # StatusPollThread as soon as a "<...>" line is received), read by the UI
        # for the DRO display (live machine position/state).
        self.last_state = None
        self.last_x = None
        self.last_y = None
        self.last_z = None
        # Replaced at every requested reset: whoever sends several lines keeps its value at the start, and stops as soon
        # as it has changed (see send_command): after an emergency stop, none of its lines goes out anymore.
        self.last_reset = object()
        self.work_offset = (0.0, 0.0, 0.0)   # last WCO received: MPos - WCO = work position
        # Kept even after a disconnection (see disconnect): needed
        # to attempt an automatic reconnection on the SAME port after a
        # USB drop during a job (see ReconnectThread in controllers/workers.py).
        self.last_port = None
        self.last_baudrate = 115200

    @staticmethod
    def parse_status_line(line):
        """Read a GRBL status report line: (state, x, y, z), or None if it is not a complete "<…>" report. A complete
        report proves that the engraver replies, even without a readable position: x, y and z are then NaN
        (UNKNOWN_POSITION).

        Args:
            line: line received from the engraver.

        Returns:
            (state, x, y, z), None if the line is not a complete report.
        """
        match = _REPORT_RE.match(line.strip())
        if not match:
            return None
        return match.group(1), *_read_axes(match.group(), "WPos" if "WPos:" in match.group() else "MPos")

    def update_last_status(self, line):
        """Read a status line and update last_state/x/y/z. Return (state, x, y, z) in work coordinates, those of the
        G-Code and of the preview: a machine position (MPos, $10=1) is corrected by the last WCO offset received,
        so that after "Origine ici" (set origin here, G92 X0 Y0) the head is at 0:0. Unknown position: NaN, see
        parse_status_line. None if the line is not a complete report.

        Args:
            line: line received from the engraver.

        Returns:
            (state, x, y, z) in work coordinates (mm), None if the line is not a complete report.
        """
        parsed = self.parse_status_line(line)
        if parsed:
            if "WCO:" in line:
                # Unreadable: offset unknown, hence position too, until the next WCO (the old one would be stale).
                self.work_offset = _read_axes(line, "WCO")
            if "WPos:" not in line:
                state, x, y, z = parsed
                ox, oy, oz = self.work_offset
                parsed = (state, x - ox, y - oy, z - oz)
            if parsed[0] != self.last_state:
                log.info("GRBL : état %s -> %s (%r)", self.last_state, parsed[0], line.strip())
            self.last_state, self.last_x, self.last_y, self.last_z = parsed
        return parsed

    def query_status(self, timeout=0.5):
        r"""Send a real time status request ('?', a single character — GRBL answers it immediately without consuming
        the RX buffer of the running G-Code, unlike a regular command ended by '\n') and read the reply. Reserved
        for use outside active streaming (see StatusPollThread): during a job, GCodeStreamerThread polls
        periodically by itself, to avoid any concurrent access to the serial port from two threads.

        None: no reply within the timeout (a truncated line is not one); an engraver replying without a readable
        position gives a NaN position (parse_status_line). A port error (unplugged cable) is not swallowed: it
        propagates (OSError, including serial.SerialException) so that StatusPollThread closes the connection.

        Args:
            timeout: longest wait for the reply, in seconds.

        Returns:
            (state, x, y, z), None if not connected or without reply.

        Raises:
            OSError: the port is lost (`serial.SerialException` included).
        """
        with self._lock:
            if not (self.ser and self.ser.is_open):
                return None
            self.ser.write(b'?')
            start = time.time()
            while time.time() - start < timeout:
                line = self.ser.readline().decode('utf-8', errors='ignore').strip()
                parsed = self.update_last_status(line)
                if parsed:
                    return parsed
            return None

    def port_present(self):
        """False if the port of the connection is no longer in the system list: on Windows, an unplugged port stays
        "open", and this is often the only sign of the unplugging.

        Returns:
            True if the port is still listed, or if there is no real port to look for.
        """
        port = self.last_port
        if not port or port == SIMULATED_PORT:
            return True
        return any(info.device == port for info in serial.tools.list_ports.comports())

    def is_connected(self):
        """True if the serial port is open (on Windows, it may remain so after unplugging: see port_present).

        Returns:
            True if the port is open.
        """
        return bool(self.ser and self.ser.is_open)

    # Maximum wait for a first GRBL reply at connection: an ESP32 board (Grbl_ESP32, FluidNC)
    # takes several seconds to boot, Wi-Fi included; an Arduino board restarted on opening, ~2 s.
    CONNECT_TIMEOUT = 10.0
    _STATUS_POLL_INTERVAL = 0.5

    def connect(self, port, baudrate=115200):
        """Open `port` and wait for GRBL to reply, like LaserGRBL: port opened without DTR or RTS (no hardware reboot
        of the board), software reset (Ctrl-X), then "?" status request repeated until the first "<…>" report.
        False if the port does not open or if nothing replies within CONNECT_TIMEOUT seconds (wrong port, wrong
        speed, a protocol other than GRBL).

        Args:
            port: device name of the serial port.
            baudrate: speed in baud.

        Returns:
            True if GRBL replied; errors are logged, never raised.
        """
        log.info("USB : connexion à %s (%d baud)", port, baudrate)
        try:
            speed = simulation_speed()
            if speed is not None and port == SIMULATED_PORT:
                # Simulated engraver (LASER_STUDIO_SIMULATION variable): same exchange as with a real board.
                ser = SimulatedGrblSerial(port, baudrate, timeout=0.2, speed=speed)
            else:
                # Ports seen by the system, with their USB chip (CH340, CP210x…): first clue for support.
                for info in serial.tools.list_ports.comports():
                    log.info("USB : port disponible %s : %s [%s]", info.device, info.description, info.hwid)
                ser = serial.Serial()
                ser.port, ser.baudrate, ser.timeout = port, baudrate, 0.2
                # Set before opening: raised DTR/RTS restart many boards (ESP32 of the Longer
                # Ray5, Arduino), some of which then take too long to answer.
                ser.dtr = False
                ser.rts = False
                ser.open()
            self.ser = ser
            if not self._wait_for_grbl(port):
                ser.close()
                self.ser = None
                return False
            ser.timeout = 1
            self.last_port = port
            self.last_baudrate = baudrate
            log.info("USB : connecté à %s", port)
            # Identification of the firmware and the board ([VER:…], [OPT:…], [Machine:…] on Longer).
            self.send_command("$I")
            return True
        except Exception:
            log.exception("USB : échec de connexion à %s", port)
            if self.ser is not None:
                try:
                    self.ser.close()
                except Exception:   # half-open port: nothing more to close
                    pass
            self.ser = None
            return False

    def _wait_for_grbl(self, port):
        """Reset GRBL (Ctrl-X) then poll it ("?") until its first status report. The lines received meanwhile ("Grbl
        1.1h" greeting, [MSG:…]) go to the log: they identify the machine.

        Args:
            port: port name, for the log.

        Returns:
            True on the first status report, False after `CONNECT_TIMEOUT` seconds.
        """
        ser = self.ser
        ser.reset_input_buffer()
        ser.write(b"\x18")
        start = time.monotonic()
        next_poll = start       # "?" right away: a board that is already ready answers without waiting
        while time.monotonic() - start < self.CONNECT_TIMEOUT:
            if time.monotonic() >= next_poll:
                ser.write(b"?")
                next_poll = time.monotonic() + self._STATUS_POLL_INTERVAL
            line = ser.readline().decode("utf-8", errors="replace").strip()
            if line.startswith("<"):
                self.update_last_status(line)
                log.info("USB : premier état reçu après %.1f s : %s", time.monotonic() - start, line)
                return True
            if line:
                log.info("USB : message à la connexion : %s", line)
        log.error("USB : aucune réponse de GRBL sur %s en %.0f s : vérifier le port, la vitesse (baud) et "
                  "qu'aucun autre logiciel n'utilise ce port", port, self.CONNECT_TIMEOUT)
        return False

    def disconnect(self):
        """Close the port and forget the known state and position of the machine."""
        log.info("USB : déconnexion")
        with self._lock:
            if self.ser and self.ser.is_open:
                try:
                    self.ser.close()
                except Exception:   # port already lost (cable unplugged): nothing to close
                    pass
            self.ser = None
        self.last_state = None
        self.work_offset = (0.0, 0.0, 0.0)
        self.last_x = None
        self.last_y = None
        self.last_z = None

    # Commands whose "ok" reply only arrives at the end of a physical
    # movement (homing cycle): they far exceed 2 s.
    SLOW_COMMAND_TIMEOUT = 90.0
    DEFAULT_COMMAND_TIMEOUT = 2.0

    def send_command(self, cmd, timeout=None, since=None):
        """Send a command and read the reply up to 'ok' / 'error' / 'ALARM'. `timeout` (seconds): 2 s by default,
        raised to 90 s for homing ($H, $HX...) so as not to return a truncated reply while the machine is still
        moving.

        `since` (last_reset noted at the start of a series of commands): nothing is sent if a reset was requested
        since then. A reset requested while waiting for the reply ends the wait: GRBL will not reply any more, and
        the reset is waiting for this lock.

        Args:
            cmd: command line, without the newline.
            timeout: longest wait in seconds, None for the default.
            since: value of `last_reset` noted before the series, None to ignore.

        Returns:
            The reply lines joined by newlines; otherwise a message saying why there is none (not connected, cancelled,
            no reply, connection lost).
        """
        if timeout is None:
            timeout = (self.SLOW_COMMAND_TIMEOUT if cmd.strip().upper().startswith("$H")
                       else self.DEFAULT_COMMAND_TIMEOUT)
        with self._lock:
            if not (self.ser and self.ser.is_open):
                return "Non connecté"
            reset = self.last_reset
            if since is not None and since is not reset:
                return "Annulé (reset)"
            try:
                self.ser.write(f"{cmd.strip()}\n".encode())
                response_lines = []
                start_time = time.time()
                while self.last_reset is reset:
                    line = self.ser.readline().decode('utf-8', errors='ignore').strip()
                    if line:
                        response_lines.append(line)
                        if classify(line) in (OK, ERROR):
                            break
                    if time.time() - start_time > timeout:
                        log.warning("USB : commande %r sans réponse finale après %.1f s", cmd.strip(), timeout)
                        break
                log.info("USB : commande %r -> %r", cmd.strip(), response_lines)
                return "\n".join(response_lines) if response_lines else "Pas de réponse"
            except Exception as e:
                log.exception("USB : commande %r, connexion perdue", cmd.strip())
                try:
                    self.ser.close()
                except Exception:   # port already lost: the disconnection is already logged above
                    pass
                self.ser = None
                return f"ERROR: Connexion perdue ({e})"

    def send_raw_byte(self, raw_bytes, wait=True):
        """Send a real time command. A reset first cancels the running series of commands (last_reset). `wait` false:
        write without waiting for the port lock (emergency stop during homing).

        Args:
            raw_bytes: the real time command.
            wait: wait for the port lock before writing.
        """
        if raw_bytes == SOFT_RESET:
            self.last_reset = object()          # before the lock: whoever is waiting for it must see it too
        with self._lock if wait else contextlib.nullcontext():
            if self.ser and self.ser.is_open:
                try:
                    log.info("USB : commande temps réel %r", raw_bytes)
                    self.ser.write(raw_bytes)
                    self.ser.flush()
                except Exception as e:
                    log.warning("USB : commande temps réel non envoyée : %s", e)
