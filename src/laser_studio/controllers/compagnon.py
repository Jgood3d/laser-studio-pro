"""Pairing of Laser Studio Compagnon: search on the network, check of the certificate, exchange of the code for a
token, remembered Compagnons; and their machines, offered in the port list of the engraver (remote_ports) and
opened by MachineConnection (remote_for).

The network can be slow (3 s mDNS search, Compagnon switched off): each exchange runs in the background and the
result comes back through a signal, the interface never freezes. The network work is in laser_studio/compagnon/
(without Qt); the view is the ui/settings/compagnon_page.py page of the Settings window.
"""
import socket
import threading

from PyQt6.QtCore import QObject, QTimer, pyqtSignal

from laser_common.camera.capture import CameraDevice
from laser_studio.compagnon import discovery, known
from laser_studio.compagnon.camera import RemoteCameraCapture, remote_camera_id, split_remote_camera_id
from laser_studio.compagnon.client import DEFAULT_PORT, CompagnonClient, CompagnonError, fetch_fingerprint
from laser_studio.controllers.remote_machine import RemoteMachine, remote_port, split_remote_port
from laser_studio.core.debug_log import get_logger
from laser_studio.i18n import tr

log = get_logger()

# Relecture des Compagnons appairés (rediscover) : un Compagnon allumé après Laser Studio apparaît dans la liste
# des ports au plus tard après ce délai.
WATCH_INTERVAL_MS = 30_000

ERROR_KEYS = {"network": "compagnon.err.network", "pairing_refused": "compagnon.err.pairing_refused",
              "certificate_mismatch": "compagnon.err.certificate_mismatch", "job_running": "compagnon.err.job_running",
              "power_refused": "compagnon.err.power_refused", "power_unsupported": "compagnon.err.power_unsupported",
              "homing_required": "remote.homing_required", "already_resumed": "remote.already_resumed"}
# Action de POST /system/power -> (question de confirmation, message une fois acceptée).
POWER_TEXTS = {"poweroff": ("compagnon.poweroff_question", "compagnon.poweroff_sent"),
               "reboot": ("compagnon.reboot_question", "compagnon.reboot_sent")}


def parse_address(text):
    """"192.168.1.20", "atelier.local:8443", "[fe80::1]:8443" -> (host, port); None if invalid.

    Args:
        text: address typed by the user, with an optional port.

    Returns:
        The pair (host, port), or None.
    """
    text = (text or "").strip()
    if not text or " " in text:
        return None
    host, port = text, DEFAULT_PORT
    if text.startswith("["):                                  # IPv6 entre crochets
        end = text.find("]")
        if end < 0:
            return None
        host, rest = text[1:end], text[end + 1:]
        if rest:
            if not rest.startswith(":"):
                return None
            port = rest[1:]
    elif text.count(":") == 1:
        host, port = text.split(":")
    try:
        port = int(port)
    except ValueError:
        return None
    return (host, port) if host and 1 <= port <= 65535 else None


def error_text(error):
    """Translated message of a Compagnon error (API code).

    Args:
        error: Compagnon error.

    Returns:
        The message.
    """
    key = ERROR_KEYS.get(getattr(error, "code", None))
    if key is None and getattr(error, "status", None) == 403:      # rôle insuffisant (token d'opérateur)
        key = "compagnon.err.admin_only"
    return tr(key or "compagnon.err.other").format(message=error)


def _in_background(task):
    threading.Thread(target=task, name="compagnon-appairage", daemon=True).start()


class CompagnonController(QObject):
    """Signals (emitted from a background thread, received in the interface thread): known_changed(list);
    discovered(list); fingerprint_ready(host, port, fingerprint); paired(name); failed(translated message);
    machines_changed(): the machines of the Compagnons have been read again; power_sent(translated message):
    shutdown or reboot accepted by the Compagnon.
    """
    machines_changed = pyqtSignal()
    known_changed = pyqtSignal(list)
    discovered = pyqtSignal(list)
    fingerprint_ready = pyqtSignal(str, int, str)
    paired = pyqtSignal(str)
    failed = pyqtSignal(str)
    power_sent = pyqtSignal(str)

    def __init__(self, preferences, dialogs, browse=discovery.browse, fetch=fetch_fingerprint,
                 client_factory=CompagnonClient, run=_in_background, parent=None):
        super().__init__(parent)
        self.preferences = preferences
        self.dialogs = dialogs
        self._browse = browse
        self._fetch = fetch
        self._client_factory = client_factory
        self._run = run
        self._machines = {}                 # id du Compagnon -> machines (dernière lecture réussie)
        self._cameras = {}                  # id du Compagnon -> caméras (idem)
        self._rediscovering = False         # une relecture (rediscover) est en cours
        self._watch_timer = None

    def known(self):
        """Paired Compagnons.

        Returns:
            The list of Compagnons.
        """
        return known.load(self.preferences)

    def run_in_background(self, task):
        """Run `task()` like the exchanges of this controller (background thread, or in place in tests).

        Args:
            task: function without argument.
        """
        self._run(task)

    def discovery_available(self):
        """True if network discovery is available.

        Returns:
            True if it is.
        """
        return discovery.available()

    def _guarded(self, work):
        """Run `work` in the background; a Compagnon error becomes the failed signal."""
        def task():
            try:
                work()
            except CompagnonError as e:
                log.warning("Compagnon : %s (%s)", e, e.code)
                self.failed.emit(error_text(e))
            except Exception as e:                            # jamais une erreur muette dans un thread
                log.exception("Compagnon : erreur inattendue")
                self.failed.emit(tr("compagnon.err.other").format(message=e))
        self._run(task)

    def refresh(self):
        """Search on the network; a known Compagnon seen at another address keeps its pairing."""
        def work():
            found = self._browse()
            self._follow_moves(found)
            self.discovered.emit(found)
        self._guarded(work)

    def _follow_moves(self, found):
        """New address of the known Compagnons seen elsewhere on the network; true if one changed."""
        known_ids = {c["id"]: c for c in self.known()}
        moved = False
        for item in found:
            memory = known_ids.get(item["id"])
            if memory and (memory["host"], memory["port"]) != (item["host"], item["port"]):
                known.update_address(self.preferences, item["id"], item["host"], item["port"])
                moved = True
        if moved:
            self.known_changed.emit(self.known())
        return moved

    def check(self, address):
        """Read the fingerprint of the certificate at the typed address (or chosen in the list).

        Args:
            address: typed address.
        """
        parsed = parse_address(address)
        if parsed is None:
            self.failed.emit(tr("compagnon.bad_address"))
            return
        host, port = parsed
        self._guarded(lambda: self.fingerprint_ready.emit(host, port, self._fetch(host, port)))

    def pair(self, host, port, fingerprint, code):
        """Exchange the code for a token, on a connection that must present the checked certificate.

        Args:
            host: address of the Compagnon.
            port: HTTPS port.
            fingerprint: fingerprint checked by the user.
            code: pairing code.
        """
        def work():
            client = self._client_factory(host, port, fingerprint)
            info = client.discover()
            client.pair(code.strip(), f"Laser Studio ({socket.gethostname()})")
            known.remember(self.preferences, {"id": info["id"], "name": info["name"], "host": host, "port": port,
                                              "fingerprint": fingerprint, "token": client.token})
            log.info("Compagnon %s appairé (%s:%d)", info["name"], host, port)
            self.paired.emit(info["name"])
            self.known_changed.emit(self.known())
            self.refresh_machines()
        self._guarded(work)

    def forget(self, compagnon_id):
        """Forget a paired Compagnon, after confirmation.

        Args:
            compagnon_id: identifier of the Compagnon.
        """
        compagnon = next((c for c in self.known() if c["id"] == compagnon_id), None)
        if compagnon is None:
            return
        if self.dialogs.confirm_default_no(tr("compagnon.title"),
                                           tr("compagnon.forget_question").format(name=compagnon["name"])):
            known.forget(self.preferences, compagnon_id)
            self.known_changed.emit(self.known())

    def power(self, compagnon_id, action):
        """Shut down ("poweroff") or restart ("reboot") the computer of the Compagnon, after confirmation. The
        Compagnon refuses it during an engraving, and to an operator token.

        Args:
            compagnon_id: identifier of the Compagnon.
            action: "poweroff" or "reboot".
        """
        compagnon = next((c for c in self.known() if c["id"] == compagnon_id), None)
        if compagnon is None or action not in POWER_TEXTS:
            return
        question, sent = POWER_TEXTS[action]
        if not self.dialogs.confirm_default_no(tr("compagnon.title"), tr(question).format(name=compagnon["name"])):
            return

        def work():
            self.client(compagnon).power(action)
            log.info("Compagnon %s : %s demandé", compagnon["name"], action)
            self.power_sent.emit(tr(sent).format(name=compagnon["name"]))
        self._guarded(work)

    # --- machines des Compagnons (liste des ports du graveur)

    def client(self, compagnon):
        """API client of a paired Compagnon.

        Args:
            compagnon: paired Compagnon.

        Returns:
            The client.
        """
        return self._client_factory(compagnon["host"], compagnon["port"], compagnon["fingerprint"], compagnon["token"])

    def refresh_machines(self):
        """Read again in the background the machines of each paired Compagnon; an unreachable Compagnon keeps its
        last list (it will reappear when it answers).
        """
        def task():
            self._read_machines(self.known())
            self.machines_changed.emit()
        self._run(task)

    def _read_machines(self, compagnons):
        """Read machines and cameras of `compagnons`; return those that did not answer."""
        unreachable = []
        for compagnon in compagnons:
            try:
                client = self.client(compagnon)
                self._machines[compagnon["id"]] = client.machines()
                self._cameras[compagnon["id"]] = client.cameras()
            except CompagnonError as e:
                log.info("Compagnon %s injoignable (%s) : machines non relues", compagnon["name"], e.code)
                unreachable.append(compagnon)
        return unreachable

    def rediscover(self):
        """Read again in the background the paired Compagnons (startup, port refresh button, every
        WATCH_INTERVAL_MS): a Compagnon switched on after Laser Studio, or an added machine, then appears in the
        port list. A Compagnon that does not answer at its address is searched on the network (it may have
        changed address), then read again. machines_changed only if something changed; no effect if the previous
        read is not finished.
        """
        if self._rediscovering:
            return
        self._rediscovering = True

        def task():
            try:
                before = (dict(self._machines), dict(self._cameras))
                unreachable = self._read_machines(self.known())
                if unreachable and self.discovery_available() and self._follow_moves(self._browse()):
                    ids = {c["id"] for c in unreachable}
                    self._read_machines([c for c in self.known() if c["id"] in ids])
                if (self._machines, self._cameras) != before:
                    self.machines_changed.emit()
            except Exception:                                 # jamais une erreur muette dans un thread
                log.exception("Compagnon : relecture impossible")
            finally:
                self._rediscovering = False
        self._run(task)

    def watch(self, interval_ms=WATCH_INTERVAL_MS):
        """Read the paired Compagnons again now, then every `interval_ms`.

        Args:
            interval_ms: period in milliseconds.
        """
        if self._watch_timer is None:
            self._watch_timer = QTimer(self)
            self._watch_timer.timeout.connect(self.rediscover)
        self._watch_timer.start(interval_ms)
        self.rediscover()

    def remote_ports(self):
        """"port - description" labels of the machines of the Compagnons, like those of the USB ports.

        Returns:
            The labels.
        """
        labels = []
        for compagnon in self.known():
            for machine in self._machines.get(compagnon["id"], []):
                labels.append(f"{remote_port(compagnon['id'], machine['id'])} - "
                              + tr("remote.port_label").format(compagnon=compagnon["name"], machine=machine["name"]))
        return labels

    def running_jobs(self):
        """Engravings running on the machines of the paired Compagnons, according to the last read
        (refresh_machines): [(port "compagnon:<id>/<machine>", job summary)].

        Returns:
            The pairs (port, job summary).
        """
        return [(remote_port(compagnon["id"], machine["id"]), machine["job"])
                for compagnon in self.known() for machine in self._machines.get(compagnon["id"], [])
                if machine.get("job")]

    def remote_for(self, port):
        """RemoteMachine of the port "compagnon:<id>/<machine>" (MachineConnection.remote_factory); LookupError if
        the Compagnon is no longer paired.

        Args:
            port: port of a Compagnon machine.

        Returns:
            The remote machine.

        Raises:
            LookupError: the Compagnon is no longer paired.
        """
        parsed = split_remote_port(port)
        compagnon = next((c for c in self.known() if parsed and c["id"] == parsed[0]), None)
        if compagnon is None:
            raise LookupError(f"Compagnon inconnu : {port}")
        names = {m["id"]: m["name"] for m in self._machines.get(compagnon["id"], [])}
        label = tr("remote.port_label").format(compagnon=compagnon["name"], machine=names.get(parsed[1], parsed[1]))
        return RemoteMachine(self.client(compagnon), parsed[1], label, parent=self)

    # --- caméras des Compagnons (fenêtre Caméra)

    def remote_cameras(self):
        """Cameras of the Compagnons, like the local webcams (CameraDevice): their identifier is that of the remote
        camera (camera.remote_camera_id).

        Returns:
            The camera devices.
        """
        devices = []
        for compagnon in self.known():
            for camera in self._cameras.get(compagnon["id"], []):
                devices.append(CameraDevice(index=remote_camera_id(compagnon["id"], camera["id"]),
                                            name=tr("remote.camera_label").format(compagnon=compagnon["name"],
                                                                                 camera=camera["name"])))
        return devices

    def remote_capture(self, device_id):
        """Remote camera for the identifier `device_id` (CameraController.open_capture); LookupError if its
        Compagnon is no longer paired.

        Args:
            device_id: identifier of a Compagnon camera.

        Returns:
            The capture, not opened.

        Raises:
            LookupError: the Compagnon is no longer paired.
        """
        parsed = split_remote_camera_id(device_id)
        compagnon = next((c for c in self.known() if parsed and c["id"] == parsed[0]), None)
        if compagnon is None:
            raise LookupError(f"Compagnon inconnu : {device_id}")
        return RemoteCameraCapture(self.client(compagnon), parsed[1])
