"""Événements temps réel (flux SSE, GET /api/1/events) : les clients suivent les machines, les gravures et les
fichiers sans interroger l'API en boucle.

Plutôt que d'appeler une publication à chaque endroit du code (gravures, pilotage, sondage, fichiers…), un seul
thread compare l'état toutes les SAMPLE_INTERVAL secondes et publie les différences. Il ne tourne que tant qu'un
client écoute.

| Événement | Contenu | Fréquence |
| machine.state | état complet de la machine (Machine.to_dict, sans la position) | à chaque changement |
| machine.position | machine_id, x, y, z | 4 par seconde au plus |
| job.progress | avancement de la gravure (ActiveJob.summary) | 1 par seconde |
| job.finished | fiche d'historique de la gravure | une fois |
| machine.added / machine.removed | machine validée ou oubliée | à chaque changement |
| port.added / port.removed | graveuse branchée ou débranchée | toutes les 2 s au plus |
| file.added / file.removed | fichier enregistré ou supprimé | toutes les 2 s au plus |
| system.warning | disque presque plein, processeur trop chaud, alimentation trop faible | en entrant dans l'alerte |

À sa connexion (et à chaque reconnexion), un client reçoit d'abord « snapshot » : l'état complet. Les événements
manqués ne sont pas rejoués : l'état complet suffit à repartir.
"""
import json
import logging
import queue
import re
import shutil
import subprocess
import threading
import time

log = logging.getLogger("laser_compagnon.events")

SAMPLE_INTERVAL = 0.25             # secondes : aussi le rythme maximal de machine.position
PROGRESS_INTERVAL = 1.0
SLOW_INTERVAL = 2.0                # ports et fichiers
SYSTEM_INTERVAL = 30.0
MAX_SUBSCRIBERS = 8                # chaque flux occupe un fil du serveur (server.THREADS)
QUEUE_SIZE = 1000                  # client trop lent : déconnecté, il se reconnecte et reçoit l'état complet
DISK_WARNING_RATIO = 0.10          # moins de 10 % d'espace libre
TEMPERATURE_WARNING_C = 75.0
THERMAL_FILE = "/sys/class/thermal/thermal_zone0/temp"
# Raspberry Pi : mot d'état du micrologiciel (même valeur que « vcgencmd get_throttled »), exposé par le noyau.
THROTTLED_FILES = ("/sys/devices/platform/soc/soc:firmware/get_throttled",
                   "/sys/devices/platform/soc/soc:firmware/raspberrypi-hwmon/get_throttled")
UNDERVOLTAGE_NOW = 0x1             # tension d'alimentation trop basse en ce moment
THROTTLED_NOW = 0x4                # processeur bridé en ce moment
UNDERVOLTAGE_SINCE_BOOT = 0x10000  # sous-tension survenue depuis le démarrage
STATE_FIELDS = ("connected", "device", "state", "unresponsive", "error", "activity", "homed")


class TooManySubscribers(Exception):
    pass


def format_event(event_id, event_type, data):
    """Message SSE : id, type et données JSON sur une ligne."""
    return f"id: {event_id}\nevent: {event_type}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


class EventBus:
    def __init__(self, registry, files, jobs, data_dir, list_ports=None, temperature=None, throttled=None):
        self.registry = registry
        self.files = files
        self.jobs = jobs
        self.data_dir = data_dir
        self.list_ports = list_ports or registry.list_ports
        self.temperature = temperature or cpu_temperature
        self.throttled = throttled or cpu_throttled
        # Réentrant : le ramasse-miettes peut fermer un flux abandonné (son « finally » appelle unsubscribe) dans
        # un fil qui tient déjà le verrou (subscribe, publish) ; un Lock simple s'y bloquerait pour de bon.
        self._lock = threading.RLock()
        self._subscribers = []
        self._seq = 0
        self._thread = None
        self._reset_memory()

    def _reset_memory(self):
        """Ce qui a déjà été publié ; remis à l'état courant quand le thread démarre (rien à rattraper)."""
        machines = {m.id: m for m in self.registry.all()}
        self._states = {mid: _state(m.to_dict()) for mid, m in machines.items()}
        self._positions = {mid: m.to_dict()["position"] for mid, m in machines.items()}
        self._jobs_seen = {mid: (m.job.id if m.job else None) for mid, m in machines.items()}
        self.jobs.ended.clear()
        self._ports = {p["id"]: p for p in self.list_ports()}
        self._file_ids = {r["id"] for r in self.files.all()}
        self._warnings = set()
        self._last_progress = self._last_slow = self._last_system = 0.0

    # --- abonnés

    def subscribe(self):
        with self._lock:
            if len(self._subscribers) >= MAX_SUBSCRIBERS:
                raise TooManySubscribers()
            subscriber = queue.Queue(QUEUE_SIZE)
            self._subscribers.append(subscriber)
            if self._thread is None or not self._thread.is_alive():
                self._reset_memory()
                self._thread = threading.Thread(target=self._loop, name="evenements", daemon=True)
                self._thread.start()
        return subscriber

    def unsubscribe(self, subscriber):
        with self._lock:
            if subscriber in self._subscribers:
                self._subscribers.remove(subscriber)

    def close(self):
        """Arrêt du service : chaque flux se termine (None) et le thread d'échantillonnage s'arrête avec le
        dernier abonné."""
        with self._lock:
            for subscriber in list(self._subscribers):
                try:
                    subscriber.put_nowait(None)
                except queue.Full:  # client trop lent : sa file pleine sera abandonnée avec lui
                    pass
            self._subscribers.clear()

    def snapshot(self):
        """Message « snapshot » : état complet, envoyé à chaque (re)connexion."""
        with self._lock:
            event_id = self._seq
        return format_event(event_id, "snapshot", {"machines": [m.to_dict() for m in self.registry.all()]})

    def publish(self, event_type, data):
        with self._lock:
            self._seq += 1
            message = format_event(self._seq, event_type, data)
            for subscriber in list(self._subscribers):
                try:
                    subscriber.put_nowait(message)
                except queue.Full:
                    # Client trop lent : son flux se termine (None), il se reconnectera et recevra l'état complet.
                    log.warning("Événements : client trop lent, déconnecté")
                    if subscriber in self._subscribers:      # peut-être déjà retiré par le ramasse-miettes
                        self._subscribers.remove(subscriber)
                    subscriber.get_nowait()
                    subscriber.put_nowait(None)

    # --- échantillonnage

    def _loop(self):
        while True:
            with self._lock:
                if not self._subscribers:
                    return
            try:
                self.sample()
            except Exception:
                log.exception("Événements : échantillonnage en erreur")
            time.sleep(SAMPLE_INTERVAL)

    def sample(self, now=None):
        """Compare l'état à celui déjà publié et publie les différences (appelé par le thread, ou par les tests)."""
        now = time.monotonic() if now is None else now
        machines = {m.id: m for m in self.registry.all()}
        for mid in set(self._states) - set(machines):
            self.publish("machine.removed", {"machine_id": mid})
            for memory in (self._states, self._positions, self._jobs_seen):
                memory.pop(mid, None)
        progress_due = now - self._last_progress >= PROGRESS_INTERVAL
        for mid, machine in machines.items():
            status = machine.to_dict()
            if mid not in self._states:
                self.publish("machine.added", _without_position(status))
            elif _state(status) != self._states[mid]:
                self.publish("machine.state", _without_position(status))
            self._states[mid] = _state(status)
            if status["position"] and status["position"] != self._positions.get(mid):
                self.publish("machine.position", {"machine_id": mid, **status["position"]})
                self._positions[mid] = status["position"]
            job = machine.job
            previous = self._jobs_seen.get(mid)
            if job is not None and (progress_due or job.id != previous):
                self.publish("job.progress", job.summary())
            self._jobs_seen[mid] = job.id if job else None
        while self.jobs.ended:                     # chaque gravure finie, même entre deux relevés
            self._job_finished(self.jobs.ended.popleft())
        if progress_due:
            self._last_progress = now
        if now - self._last_slow >= SLOW_INTERVAL:
            self._last_slow = now
            self._sample_ports()
            self._sample_files()
        if now - self._last_system >= SYSTEM_INTERVAL:
            self._last_system = now
            self._sample_system()

    def _job_finished(self, job_id):
        try:
            self.publish("job.finished", self.jobs.history.get(job_id))
        except Exception:
            log.warning("Événements : fiche de la gravure %s introuvable", job_id, exc_info=True)

    def _sample_ports(self):
        ports = {p["id"]: p for p in self.list_ports()}
        for pid in ports.keys() - self._ports.keys():
            self.publish("port.added", ports[pid])
        for pid in self._ports.keys() - ports.keys():
            self.publish("port.removed", self._ports[pid])
        self._ports = ports

    def _sample_files(self):
        records = {r["id"]: r for r in self.files.all()}
        for fid in records.keys() - self._file_ids:
            self.publish("file.added", records[fid])
        for fid in self._file_ids - records.keys():
            self.publish("file.removed", {"id": fid})
        self._file_ids = set(records)

    def _sample_system(self):
        warnings = {}
        usage = shutil.disk_usage(self.data_dir)
        if usage.free / usage.total < DISK_WARNING_RATIO:
            warnings["disk_low"] = {"free_mb": usage.free // 2 ** 20, "total_mb": usage.total // 2 ** 20}
        temperature = self.temperature()
        if temperature is not None and temperature >= TEMPERATURE_WARNING_C:
            warnings["cpu_hot"] = {"temperature_c": round(temperature, 1)}
        flags = self.throttled()
        if flags is not None and flags & (UNDERVOLTAGE_NOW | THROTTLED_NOW):
            warnings["power_low"] = {"undervoltage": bool(flags & UNDERVOLTAGE_NOW),
                                     "throttled": bool(flags & THROTTLED_NOW)}
        for code in warnings.keys() - self._warnings:
            self.publish("system.warning", {"code": code, **warnings[code]})
        self._warnings = set(warnings)


def _state(status):
    return tuple(status.get(k) for k in STATE_FIELDS) + ((status.get("job") or {}).get("status"),)


def _without_position(status):
    return {k: v for k, v in status.items() if k != "position"}


def cpu_temperature():
    """Température du processeur (°C) sur Raspberry Pi et la plupart des Linux ; None ailleurs."""
    try:
        with open(THERMAL_FILE, encoding="ascii") as f:
            return int(f.read().strip()) / 1000.0
    except (OSError, ValueError):
        return None


def cpu_throttled(path=None):
    """Mot d'état « get_throttled » d'un Raspberry Pi (bit 0 : sous-tension, bit 2 : bridé ; bits 16 et 18 : survenus
    depuis le démarrage), ou None ailleurs. Lu dans /sys quand le noyau l'expose, sinon par « vcgencmd get_throttled »
    (le Raspberry Pi 3 n'a pas toujours le fichier)."""
    for candidate in ((path,) if path else THROTTLED_FILES):
        try:
            with open(candidate, encoding="ascii") as f:
                return int(f.read().strip(), 0)
        except (OSError, ValueError):
            continue
    if path:
        return None
    try:
        done = subprocess.run(["vcgencmd", "get_throttled"], capture_output=True, text=True, timeout=2, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    found = re.search(r"throttled=(0x[0-9a-fA-F]+)", done.stdout or "")
    return int(found.group(1), 16) if found else None


def supply_voltage():
    """Tension d'alimentation (V) lue par le micrologiciel du Raspberry Pi 5 (« vcgencmd pmic_read_adc EXT5V_V ») ;
    None si la commande est absente, refusée ou ne répond pas (Raspberry Pi 4 et antérieurs : pas de mesure)."""
    try:
        done = subprocess.run(["vcgencmd", "pmic_read_adc", "EXT5V_V"], capture_output=True, text=True, timeout=2,
                              check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    found = re.search(r"=\s*([0-9]+(?:\.[0-9]+)?)\s*V", done.stdout or "")
    return round(float(found.group(1)), 2) if found else None


def power_state(flags, voltage=None):
    """Résumé du mot d'état pour l'API et la page : None hors Raspberry, sinon les indicateurs et, si le Raspberry la
    mesure, la tension d'alimentation."""
    if flags is None:
        return None
    return {"undervoltage": bool(flags & UNDERVOLTAGE_NOW), "throttled": bool(flags & THROTTLED_NOW),
            "undervoltage_since_boot": bool(flags & UNDERVOLTAGE_SINCE_BOOT), "raw": f"0x{flags:x}",
            "voltage_v": voltage}


def stream(bus, subscriber, keepalive=15.0):
    """Générateur du flux SSE d'un client : délai de reconnexion, état complet, puis les événements ; une ligne
    de commentaire toutes les `keepalive` secondes garde la connexion ouverte (et révèle un client parti)."""
    try:
        yield "retry: 3000\n\n"
        yield bus.snapshot()
        while True:
            try:
                message = subscriber.get(timeout=keepalive)
            except queue.Empty:
                yield ": keepalive\n\n"
                continue
            if message is None:                    # client trop lent : fin du flux, il se reconnectera
                return
            yield message
    finally:
        bus.unsubscribe(subscriber)

