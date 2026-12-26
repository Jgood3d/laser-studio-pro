"""Engravers connected to the Compagnon: detection of the ports, validated machines, connection and state.

Each validated engraver becomes a machine with a stable identifier, computed from the USB port (port_id) and not
from its system name (/dev/ttyUSB0, COM3), which changes on replugging:
- USB serial number if there is one;
- otherwise the physical USB socket (engravers with a CH340 chip, without serial number): the machine is found
  again as long as it stays in the same socket.

A connected machine has its own serial link (LaserUSBController) and its own state polling (StatusPoller of
laser_common, in a threading.Thread): several machines live side by side. The validated machines are saved in
data_dir/machines.json.
"""
import hashlib
import json
import logging
import math
import os
import threading

import serial.tools.list_ports

from laser_common.files import atomic_write_text
from laser_common.grbl.commands import READ_SETTINGS, read_grbl_settings
from laser_common.grbl.connection import LaserUSBController
from laser_common.grbl.ports import is_usable, is_usb
from laser_common.grbl.simulator import SIMULATED_PORT, simulation_enabled
from laser_common.grbl.workers import StatusPoller

log = logging.getLogger("laser_compagnon.machines")

MACHINES_FILE = "machines.json"
BAUDRATES = (9600, 19200, 38400, 57600, 115200, 230400, 250000)
DEFAULT_BAUDRATE = 115200
NAME_MAX = 64
SIMULATED_ID = "simulation"


class MachineError(Exception):
    """Impossible request; `code` (stable, translated by the client) and HTTP `status` for the API."""

    def __init__(self, code, message, status=409):
        super().__init__(message)
        self.code = code
        self.status = status


def port_id(info):
    """Stable identifier of a serial port (object of serial.tools.list_ports).

    Args:
        info: port from `serial.tools.list_ports`.

    Returns:
        A 12 character identifier, `SIMULATED_ID` for the simulated port.
    """
    if info.device == SIMULATED_PORT:
        return SIMULATED_ID
    if getattr(info, "vid", None) is not None and getattr(info, "serial_number", None):
        key = f"usb:{info.vid:04x}:{info.pid:04x}:sn:{info.serial_number}"
    elif getattr(info, "vid", None) is not None and getattr(info, "location", None):
        key = f"usb:{info.vid:04x}:{info.pid:04x}:at:{info.location}"
    else:
        key = f"dev:{info.device}"
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:12]


def system_ports():
    """Usable serial ports: [{id, device, description, usb}], USB ports first; the simulated engraver in addition
    when LASER_STUDIO_SIMULATION is set.

    Returns:
        The list of dictionaries with "id", "device", "description" and "usb".
    """
    infos = [p for p in serial.tools.list_ports.comports() if is_usable(p)]
    infos.sort(key=lambda p: (not is_usb(p), p.device))
    ports = [{"id": port_id(p), "device": p.device, "description": p.description or "", "usb": is_usb(p)}
             for p in infos]
    if simulation_enabled():
        ports.append({"id": SIMULATED_ID, "device": SIMULATED_PORT, "description": "Graveur GRBL simulé",
                      "usb": False})
    return ports


class Machine:
    """A validated engraver, connected or not. The state is updated by the polling (other thread) and read by the
    API: it is protected by a lock.
    """

    def __init__(self, machine_id, name, baudrate=DEFAULT_BAUDRATE, usb_factory=LaserUSBController):
        self.id = machine_id
        self.name = name
        self.baudrate = baudrate
        self.camera_id = None              # caméra qui filme cette machine (cameras.py), facultative
        self._usb_factory = usb_factory
        self.usb = None
        self._poller = None
        self._lock = threading.Lock()
        self._status = self._idle_status()
        self.grbl_settings = {}            # réglages « $$ » lus à la connexion ($130, $131 : courses en mm)
        self.job = None                    # gravure en cours (jobs.ActiveJob), posée par jobs.JobManager

    @staticmethod
    def _idle_status(error=None):
        # activity : « homing » pendant une prise d'origine ; homed : prise d'origine réussie depuis la connexion
        # (retiré dès que la position n'est plus sûre : reset en mouvement, arrêt d'urgence, port perdu).
        return {"connected": False, "device": None, "state": None, "position": None, "unresponsive": False,
                "error": error, "activity": None, "homed": False}

    def to_dict(self):
        """State and settings of the machine, for the API.

        Returns:
            Identifier, name, baudrate, camera, state and progress of the engraving ("job", or None).
        """
        with self._lock:
            status = dict(self._status)
        job = self.job
        return {"id": self.id, "name": self.name, "baudrate": self.baudrate, "camera_id": self.camera_id, **status,
                "job": job.summary() if job else None}

    @property
    def activity(self):
        """Current activity (homing…), None if free."""
        with self._lock:
            return self._status["activity"]

    def set_status(self, **fields):
        """Change fields of the state (activity, homed); called by the engravings and the control.

        Args:
            fields: fields of the state to change, such as `activity` or `homed`.
        """
        with self._lock:
            self._status.update(fields)

    def query_state(self):
        """State asked to GRBL now (not the last known one): None if the machine does not answer. Before any action,
        the stored state may be stale (just after an emergency stop, it still says "Idle" while GRBL is in
        alarm).

        Returns:
            The GRBL state, or None if the machine does not answer.
        """
        usb = self.usb
        try:
            fresh = usb.query_status() if usb is not None else None
        except OSError:
            fresh = None
        if fresh is not None:
            self.update_status(*fresh)
        return fresh[0] if fresh else None

    def read_missing_settings(self):
        """Read $$ again if the settings are missing and GRBL accepts it (idle or alarm; in pause, error:8): a
        machine paused at connection has none until it leaves the pause.

        Returns:
            The dictionary of GRBL settings, possibly still empty.
        """
        if not self.grbl_settings and self.usb is not None and self.query_state() in ("Idle", "Alarm"):
            self.grbl_settings = read_grbl_settings(self.usb.send_command(READ_SETTINGS))
        return self.grbl_settings

    def travel_limits(self):
        """Travel (x, y) in mm read in GRBL ($130, $131), or None if unknown.

        Returns:
            The travel (x, y) in mm, or None.
        """
        try:
            return float(self.grbl_settings["$130"]), float(self.grbl_settings["$131"])
        except (KeyError, ValueError):
            return None

    def settings(self):
        """Saved settings of the machine.

        Returns:
            The saved identifier, name, baudrate and camera.
        """
        return {"id": self.id, "name": self.name, "baudrate": self.baudrate, "camera_id": self.camera_id}

    @property
    def connected(self):
        """True if the serial link is open."""
        with self._lock:
            return self._status["connected"]

    def connect(self, device):
        """Open the serial link of the machine.

        Args:
            device: serial device to open ; nothing if already connected.

        Raises:
            MachineError: the connection failed.
        """
        if self.connected:
            return
        usb = self._usb_factory()
        if not usb.connect(device, self.baudrate):
            with self._lock:
                self._status = self._idle_status("connect_failed")
            raise MachineError("connect_failed", f"connexion impossible à {device} ({self.baudrate} baud)", 502)
        self.usb = usb
        # Courses de la machine, pour vérifier qu'une gravure y tient (jobs.JobManager) ; réponse incomplète : {},
        # relue à la prochaine occasion (read_missing_settings).
        self.grbl_settings = read_grbl_settings(usb.send_command(READ_SETTINGS))
        with self._lock:
            self._status = {**self._idle_status(), "connected": True, "device": device}
        self.query_state()          # état dans la réponse de connexion (Hold : les clients savent pourquoi $$ manque)
        self._poller = StatusPoller(usb, on_status=self._on_status, on_connection_lost=self._on_lost,
                                    on_unresponsive=self._on_unresponsive)
        threading.Thread(target=self._poller.run, name=f"sondage-{self.id}", daemon=True).start()
        log.info("Machine %s connectée sur %s", self.id, device)

    def disconnect(self):
        """Close the serial link."""
        self._close()

    def _close(self, error=None):
        """Close the link and stop the polling (disconnection, or port lost: `error`)."""
        poller, usb = self._poller, self.usb
        self._poller = self.usb = None
        if poller:
            poller.stop()                       # le thread s'arrête au prochain tour (0,2 s au plus)
        if usb:
            usb.disconnect()
        with self._lock:
            self._status = self._idle_status(error)

    def pause_polling(self):
        """During an engraving, the sending queries the state: two threads never compete for the serial port."""
        if self._poller:
            self._poller.pause()

    def resume_polling(self):
        """Resume the state polling."""
        if self._poller:
            self._poller.resume()

    def mark_lost(self):
        """Port lost during an engraving (reported by the sending)."""
        log.warning("Machine %s : port perdu pendant une gravure", self.id)
        self._close("port_lost")

    def update_status(self, state, x, y, z):
        """Store a state received from GRBL.

        Args:
            state: GRBL state.
            x: X position in mm.
            y: Y position in mm.
            z: Z position in mm.
        """
        self._on_status(state, x, y, z)

    # Rappels du sondage, appelés depuis son thread.

    def _on_status(self, state, x, y, z):
        with self._lock:
            # NaN (position inconnue) n'existe pas en JSON : null pour les clients.
            self._status.update(state=state, position=None if math.isnan(x) else {"x": x, "y": y, "z": z})

    def _on_unresponsive(self, silent):
        with self._lock:
            self._status["unresponsive"] = silent

    def _on_lost(self):
        # Câble débranché : le sondage s'arrête de lui-même après ce rappel, on ferme la liaison.
        log.warning("Machine %s : port perdu", self.id)
        self._close("port_lost")


class MachineRegistry:
    """Validated machines (machines.json) and ports of the system. `list_ports` and `usb_factory` can be replaced in
    the tests.
    """

    def __init__(self, data_dir, list_ports=system_ports, usb_factory=LaserUSBController):
        self.path = os.path.join(data_dir, MACHINES_FILE)
        os.makedirs(data_dir, mode=0o700, exist_ok=True)
        self.list_ports = list_ports
        self._usb_factory = usb_factory
        self._lock = threading.RLock()
        self._machines = {}
        for item in self._load():
            machine = self._machines[item["id"]] = Machine(item["id"], item["name"], item["baudrate"], usb_factory)
            machine.camera_id = item.get("camera_id")

    def _load(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            return []

    def _save(self):
        atomic_write_text(self.path, json.dumps([m.settings() for m in self._machines.values()],
                                                ensure_ascii=False, indent=1))

    def get(self, machine_id):
        """Machine of this identifier.

        Args:
            machine_id: identifier of the machine.

        Returns:
            The `Machine`.

        Raises:
            MachineError: unknown machine.
        """
        machine = self._machines.get(machine_id)
        if machine is None:
            raise MachineError("machine_not_found", f"machine inconnue : {machine_id}", 404)
        return machine

    def all(self):
        """All validated machines.

        Returns:
            The list of validated machines.
        """
        return list(self._machines.values())

    def ports(self):
        """Ports of the system, each with the identifier of the validated machine using it (or None).

        Returns:
            The ports, each with "machine_id" of the validated machine or None.
        """
        return [{**p, "machine_id": p["id"] if p["id"] in self._machines else None} for p in self.list_ports()]

    def add(self, port, name, baudrate=DEFAULT_BAUDRATE):
        """Validate the port `port` (identifier given by ports()) as a machine.

        Args:
            port: port identifier given by `ports()`.
            name: name of the machine.
            baudrate: serial speed in baud.

        Returns:
            The new `Machine`.

        Raises:
            MachineError: port already used or not found, invalid name or baudrate.
        """
        name = _check_name(name)
        _check_baudrate(baudrate)
        with self._lock:
            if port in self._machines:
                raise MachineError("machine_exists", "ce port est déjà une machine validée")
            if not any(p["id"] == port for p in self.list_ports()):
                raise MachineError("port_not_found", f"port introuvable : {port}", 404)
            machine = Machine(port, name, baudrate, self._usb_factory)
            self._machines[port] = machine
            self._save()
        return machine

    def update(self, machine_id, name=None, baudrate=None, **camera):
        """`camera_id=` (optional) associates a camera; None or "" removes it.

        Args:
            machine_id: identifier of the machine.
            name: new name, None to keep it.
            baudrate: new speed, None to keep it.
            camera: optional `camera_id` keyword ; None or "" removes the camera.

        Returns:
            The updated `Machine`.

        Raises:
            MachineError: unknown machine, invalid value or machine connected.
        """
        with self._lock:
            machine = self.get(machine_id)
            if baudrate is not None:
                _check_baudrate(baudrate)
                if machine.connected and baudrate != machine.baudrate:
                    raise MachineError("machine_connected", "déconnecter la machine avant de changer la vitesse")
                machine.baudrate = baudrate
            if name is not None:
                machine.name = _check_name(name)
            if "camera_id" in camera:
                machine.camera_id = camera["camera_id"] or None
            self._save()
        return machine

    def remove(self, machine_id):
        """Forget a disconnected machine.

        Args:
            machine_id: identifier of the machine.

        Raises:
            MachineError: unknown or connected machine.
        """
        with self._lock:
            machine = self.get(machine_id)
            if machine.connected:
                raise MachineError("machine_connected", "déconnecter la machine avant de l'oublier")
            del self._machines[machine_id]
            self._save()

    def connect(self, machine_id):
        """Connect a machine.

        Args:
            machine_id: identifier of the machine.

        Returns:
            The connected `Machine`.

        Raises:
            MachineError: unknown, unplugged or unreachable machine.
        """
        with self._lock:
            machine = self.get(machine_id)
            device = next((p["device"] for p in self.list_ports() if p["id"] == machine_id), None)
            if device is None:
                raise MachineError("machine_absent", "graveuse non branchée (port introuvable)")
            machine.connect(device)
        return machine

    def disconnect(self, machine_id):
        """Disconnect a free machine.

        Args:
            machine_id: identifier of the machine.

        Returns:
            The `Machine`.

        Raises:
            MachineError: unknown or busy machine.
        """
        machine = self.get(machine_id)
        if machine.job is not None or machine.activity:
            raise MachineError("machine_busy", "gravure ou prise d'origine en cours : attendre ou arrêter la machine")
        machine.disconnect()
        return machine

    def shutdown(self):
        """Stop of the service: close all links."""
        for machine in self.all():
            machine.disconnect()


def _check_name(name):
    name = (name or "").strip() if isinstance(name, str) else ""
    if not name or len(name) > NAME_MAX:
        raise MachineError("invalid_name", f"nom : 1 à {NAME_MAX} caractères", 400)
    return name


def _check_baudrate(baudrate):
    if baudrate not in BAUDRATES:
        raise MachineError("invalid_baudrate", f"vitesse du port : une de {', '.join(map(str, BAUDRATES))}", 400)

