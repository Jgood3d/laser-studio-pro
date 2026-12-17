"""Appairage de Laser Studio Compagnon : recherche sur le réseau, vérification du certificat, échange du code
contre un token, Compagnons mémorisés ; et leurs machines, proposées dans la liste des ports du graveur
(remote_ports) et ouvertes par MachineConnection (remote_for).

Le réseau peut être lent (recherche mDNS de 3 s, Compagnon éteint) : chaque échange tourne en arrière-plan et
le résultat revient par signal, l'interface ne se fige jamais. Le travail réseau est dans laser_studio/compagnon/
(sans Qt) ; la vue est la page ui/settings/compagnon_page.py de la fenêtre Paramètres.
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
    """« 192.168.1.20 », « atelier.local:8443 », « [fe80::1]:8443 » -> (hôte, port) ; None si invalide."""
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
    """Message traduit d'une erreur du Compagnon (code de l'API)."""
    key = ERROR_KEYS.get(getattr(error, "code", None))
    if key is None and getattr(error, "status", None) == 403:      # rôle insuffisant (token d'opérateur)
        key = "compagnon.err.admin_only"
    return tr(key or "compagnon.err.other").format(message=error)


def _in_background(task):
    threading.Thread(target=task, name="compagnon-appairage", daemon=True).start()


class CompagnonController(QObject):
    """Signaux (émis depuis un thread d'arrière-plan, reçus dans celui de l'interface) :
    known_changed(liste) ; discovered(liste) ; fingerprint_ready(hôte, port, empreinte) ; paired(nom) ;
    failed(message traduit) ; machines_changed() : les machines des Compagnons ont été relues ;
    power_sent(message traduit) : arrêt ou redémarrage accepté par le Compagnon."""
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
        return known.load(self.preferences)

    def run_in_background(self, task):
        """Exécute `task()` comme les échanges de ce contrôleur (thread d'arrière-plan, ou sur place en test)."""
        self._run(task)

    def discovery_available(self):
        return discovery.available()

    def _guarded(self, work):
        """Exécute `work` en arrière-plan ; une erreur du Compagnon devient le signal failed."""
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
        """Recherche sur le réseau ; un Compagnon connu vu à une autre adresse garde son appairage."""
        def work():
            found = self._browse()
            self._follow_moves(found)
            self.discovered.emit(found)
        self._guarded(work)

    def _follow_moves(self, found):
        """Nouvelle adresse des Compagnons connus vus ailleurs sur le réseau ; vrai si l'une a changé."""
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
        """Lit l'empreinte du certificat à l'adresse saisie (ou choisie dans la liste)."""
        parsed = parse_address(address)
        if parsed is None:
            self.failed.emit(tr("compagnon.bad_address"))
            return
        host, port = parsed
        self._guarded(lambda: self.fingerprint_ready.emit(host, port, self._fetch(host, port)))

    def pair(self, host, port, fingerprint, code):
        """Échange le code contre un token, sur une connexion qui doit présenter le certificat vérifié."""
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
        compagnon = next((c for c in self.known() if c["id"] == compagnon_id), None)
        if compagnon is None:
            return
        if self.dialogs.confirm_default_no(tr("compagnon.title"),
                                           tr("compagnon.forget_question").format(name=compagnon["name"])):
            known.forget(self.preferences, compagnon_id)
            self.known_changed.emit(self.known())

    def power(self, compagnon_id, action):
        """Éteint (« poweroff ») ou redémarre (« reboot ») l'ordinateur du Compagnon, après confirmation.
        Le Compagnon le refuse pendant une gravure, et à un token d'opérateur."""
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
        return self._client_factory(compagnon["host"], compagnon["port"], compagnon["fingerprint"], compagnon["token"])

    def refresh_machines(self):
        """Relit en arrière-plan les machines de chaque Compagnon appairé ; un Compagnon injoignable garde sa
        dernière liste (il réapparaîtra quand il répondra)."""
        def task():
            self._read_machines(self.known())
            self.machines_changed.emit()
        self._run(task)

    def _read_machines(self, compagnons):
        """Lit machines et caméras de `compagnons` ; renvoie ceux qui n'ont pas répondu."""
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
        """Relit en arrière-plan les Compagnons appairés (démarrage, bouton d'actualisation des ports, toutes
        les WATCH_INTERVAL_MS) : un Compagnon allumé après Laser Studio, ou une machine ajoutée, apparaît alors
        dans la liste des ports. Un Compagnon qui ne répond pas à son adresse est cherché sur le réseau (il a
        pu changer d'adresse), puis relu. machines_changed seulement si quelque chose a changé ; sans effet si
        la relecture précédente n'est pas finie."""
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
        """Relit les Compagnons appairés maintenant, puis toutes les `interval_ms`."""
        if self._watch_timer is None:
            self._watch_timer = QTimer(self)
            self._watch_timer.timeout.connect(self.rediscover)
        self._watch_timer.start(interval_ms)
        self.rediscover()

    def remote_ports(self):
        """Libellés « port - description » des machines des Compagnons, comme ceux des ports USB."""
        labels = []
        for compagnon in self.known():
            for machine in self._machines.get(compagnon["id"], []):
                labels.append(f"{remote_port(compagnon['id'], machine['id'])} - "
                              + tr("remote.port_label").format(compagnon=compagnon["name"], machine=machine["name"]))
        return labels

    def running_jobs(self):
        """Gravures en cours sur les machines des Compagnons appairés, d'après la dernière lecture
        (refresh_machines) : [(port « compagnon:<id>/<machine> », résumé du job)]."""
        return [(remote_port(compagnon["id"], machine["id"]), machine["job"])
                for compagnon in self.known() for machine in self._machines.get(compagnon["id"], [])
                if machine.get("job")]

    def remote_for(self, port):
        """RemoteMachine du port « compagnon:<id>/<machine> » (MachineConnection.remote_factory) ; LookupError
        si le Compagnon n'est plus appairé."""
        parsed = split_remote_port(port)
        compagnon = next((c for c in self.known() if parsed and c["id"] == parsed[0]), None)
        if compagnon is None:
            raise LookupError(f"Compagnon inconnu : {port}")
        names = {m["id"]: m["name"] for m in self._machines.get(compagnon["id"], [])}
        label = tr("remote.port_label").format(compagnon=compagnon["name"], machine=names.get(parsed[1], parsed[1]))
        return RemoteMachine(self.client(compagnon), parsed[1], label, parent=self)

    # --- caméras des Compagnons (fenêtre Caméra)

    def remote_cameras(self):
        """Caméras des Compagnons, comme les webcams locales (CameraDevice) : leur identifiant est celui de la
        caméra distante (camera.remote_camera_id)."""
        devices = []
        for compagnon in self.known():
            for camera in self._cameras.get(compagnon["id"], []):
                devices.append(CameraDevice(index=remote_camera_id(compagnon["id"], camera["id"]),
                                            name=tr("remote.camera_label").format(compagnon=compagnon["name"],
                                                                                 camera=camera["name"])))
        return devices

    def remote_capture(self, device_id):
        """Caméra distante pour l'identifiant `device_id` (CameraController.open_capture) ; LookupError si son
        Compagnon n'est plus appairé."""
        parsed = split_remote_camera_id(device_id)
        compagnon = next((c for c in self.known() if parsed and c["id"] == parsed[0]), None)
        if compagnon is None:
            raise LookupError(f"Compagnon inconnu : {device_id}")
        return RemoteCameraCapture(self.client(compagnon), parsed[1])
