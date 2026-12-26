"""Real time events (SSE stream, GET /api/1/events): clients follow the machines, the engravings and the files
without querying the API in a loop.

Rather than calling a publication at each place of the code (engravings, control, polling, files…), a single
thread compares the state every SAMPLE_INTERVAL seconds and publishes the differences. It only runs while a
client is listening.

| Event | Content | Frequency |
| machine.state | complete state of the machine (Machine.to_dict, without the position) | at each change |
| machine.position | machine_id, x, y, z | 4 per second at most |
| job.progress | progress of the engraving (ActiveJob.summary) | 1 per second |
| job.finished | history record of the engraving | once |
| machine.added / machine.removed | machine validated or forgotten | at each change |
| port.added / port.removed | engraver plugged or unplugged | every 2 s at most |
| file.added / file.removed | file saved or deleted | every 2 s at most |
| system.warning | disk almost full, processor too hot, power supply too weak | when entering the alert |

At connection (and at each reconnection), a client first receives "snapshot": the complete state. Missed events
are not replayed: the complete state is enough to start again.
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
    """Too many clients are listening."""



def format_event(event_id, event_type, data):
    """SSE message: id, type and JSON data on one line.

    Args:
        event_id: sequence number of the event.
        event_type: type of the event.
        data: JSON serializable data.

    Returns:
        The server-sent events message.
    """
    return f"id: {event_id}\nevent: {event_type}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


class EventBus:
    """Sampling of the state and publication of the differences to the subscribers."""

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
        """What has already been published; reset to the current state when the thread starts (nothing to catch up)."""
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
        """Add a subscriber; returns its queue.

        Returns:
            The queue of the new subscriber.

        Raises:
            TooManySubscribers: `MAX_SUBSCRIBERS` clients already listen.
        """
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
        """Remove a subscriber.

        Args:
            subscriber: queue returned by `subscribe()`.
        """
        with self._lock:
            if subscriber in self._subscribers:
                self._subscribers.remove(subscriber)

    def close(self):
        """Stop of the service: each stream ends (None) and the sampling thread stops with the last subscriber."""
        with self._lock:
            for subscriber in list(self._subscribers):
                try:
                    subscriber.put_nowait(None)
                except queue.Full:  # client trop lent : sa file pleine sera abandonnée avec lui
                    pass
            self._subscribers.clear()

    def snapshot(self):
        """"snapshot" message: complete state, sent at each (re)connection.

        Returns:
            The "snapshot" message with the state of all machines.
        """
        with self._lock:
            event_id = self._seq
        return format_event(event_id, "snapshot", {"machines": [m.to_dict() for m in self.registry.all()]})

    def publish(self, event_type, data):
        """Send an event to all subscribers.

        Args:
            event_type: type of the event.
            data: JSON serializable data.
        """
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
        """Compare the state with the one already published and publish the differences (called by the thread, or by
        the tests).

        Args:
            now: time from `time.monotonic()`, None for the current one.
        """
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
    """Temperature of the processor (°C) on Raspberry Pi and most Linux; None elsewhere.

    Returns:
        The temperature in °C, or None.
    """
    try:
        with open(THERMAL_FILE, encoding="ascii") as f:
            return int(f.read().strip()) / 1000.0
    except (OSError, ValueError):
        return None


def cpu_throttled(path=None):
    """"get_throttled" status word of a Raspberry Pi (bit 0: under voltage, bit 2: throttled; bits 16 and 18:
    happened since startup), or None elsewhere. Read in /sys when the kernel exposes it, otherwise by "vcgencmd
    get_throttled" (the Raspberry Pi 3 does not always have the file).

    Args:
        path: file to read instead of the known ones, None to try them then `vcgencmd`.

    Returns:
        The status word as an integer, or None.
    """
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
    """Supply voltage (V) read by the firmware of the Raspberry Pi 5 ("vcgencmd pmic_read_adc EXT5V_V"); None if the
    command is absent, refused or does not answer (Raspberry Pi 4 and earlier: no measure).

    Returns:
        The voltage in V, or None.
    """
    try:
        done = subprocess.run(["vcgencmd", "pmic_read_adc", "EXT5V_V"], capture_output=True, text=True, timeout=2,
                              check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    found = re.search(r"=\s*([0-9]+(?:\.[0-9]+)?)\s*V", done.stdout or "")
    return round(float(found.group(1)), 2) if found else None


def power_state(flags, voltage=None):
    """Summary of the status word for the API and the page: None outside Raspberry, otherwise the indicators and, if
    the Raspberry measures it, the supply voltage.

    Args:
        flags: status word of `cpu_throttled()`, or None.
        voltage: supply voltage in V, or None.

    Returns:
        Booleans "undervoltage", "throttled" and "undervoltage_since_boot", "raw" word and "voltage_v",
        or None without status word.
    """
    if flags is None:
        return None
    return {"undervoltage": bool(flags & UNDERVOLTAGE_NOW), "throttled": bool(flags & THROTTLED_NOW),
            "undervoltage_since_boot": bool(flags & UNDERVOLTAGE_SINCE_BOOT), "raw": f"0x{flags:x}",
            "voltage_v": voltage}


def stream(bus, subscriber, keepalive=15.0):
    """Generator of the SSE stream of a client: reconnection delay, complete state, then the events; a comment line
    every `keepalive` seconds keeps the connection open (and reveals a gone client).

    Args:
        bus: EventBus.
        subscriber: queue returned by `bus.subscribe()`.
        keepalive: delay in seconds between keep-alive comments.

    Yields:
        Strings of the server-sent events stream.
    """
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

