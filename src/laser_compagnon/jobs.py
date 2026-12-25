"""Gravures : lancement, suivi, pause, annulation, arrêt d'urgence, reprise après interruption, historique.

Une gravure à la fois par machine ; plusieurs machines gravent en même temps. Chaque gravure a son propre
thread qui exécute GcodeStreamer (laser_common, le même envoi que Laser Studio) ; le sondage d'état de la
machine est en pause pendant ce temps.

Vérifications avant lancement, faites ici pour tout client (Laser Studio, page web, appli mobile) : machine
connectée, qui répond, au repos (Idle : ni alarme ni mouvement), sans autre gravure ; dimensions du fichier
dans les courses lues dans GRBL ($130, $131).

Arrêts :
- annulation : pause (feed hold), attente de l'arrêt complet, puis reset (hold_then_reset) : laser coupé et
  position conservée ;
- arrêt d'urgence : reset immédiat (0x18) : laser coupé tout de suite, position probablement perdue ; jamais
  refusé ;
- arrêt du service pendant une gravure : arrêt d'urgence (jamais un laser laissé allumé).

Statuts : running, finished, cancelled, interrupted (erreur GRBL, port perdu, arrêt d'urgence, coupure de
courant). Une gravure interrompue peut être reprise (resume_from) : son point de reprise (lignes acquittées,
position de la tête) est écrit sur disque toutes les RESUME_SAVE_INTERVAL secondes ; au redémarrage, une
gravure restée « running » est marquée interrompue, jamais relancée seule. Reprise refusée, pour tout client :
une seconde fois (resumed_by, sous verrou : deux clics simultanés n'en lancent qu'une), et position perdue sans
nouvelle prise d'origine, sauf sur une machine dont les réglages lus disent qu'elle n'en a pas
(homing_required : la fin du job serait gravée décalée ; réglages illisibles : origine exigée).

Chaque gravure a son journal (jobs/logs/<id>.log) : les messages de l'envoi, écrits par son thread.
"""
import collections
import datetime
import json
import logging
import math
import os
import threading
import time
import uuid

from laser_common.files import atomic_write_text
from laser_common.grbl.commands import CYCLE_START, FEED_HOLD, SOFT_RESET, homing_support
from laser_common.grbl.journal import exchange_logger
from laser_common.grbl.streaming import resume_gcode
from laser_common.grbl.workers import GcodeStreamer, hold_then_reset
from laser_common.power import inhibit_sleep
from laser_compagnon.machines import MachineError

log = exchange_logger("laser_compagnon.jobs")

JOBS_FILE = "jobs.json"
RUNNING_DIR = os.path.join("jobs", "running")
LOGS_DIR = os.path.join("jobs", "logs")
RESUME_SAVE_INTERVAL = 2.0          # secondes entre deux écritures du point de reprise
SIZE_TOLERANCE_MM = 0.01
# Journaux écrits par l'envoi (laser_common) et par le Compagnon pendant une gravure.
JOB_LOGGERS = ("laser_studio.gravure", "laser_compagnon")


def _now_iso():
    return datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds")


class JobHistory:
    """Historique des gravures (data_dir/jobs.json) et points de reprise des gravures en cours."""

    def __init__(self, data_dir):
        self.path = os.path.join(data_dir, JOBS_FILE)
        self.running_dir = os.path.join(data_dir, RUNNING_DIR)
        os.makedirs(self.running_dir, mode=0o700, exist_ok=True)
        self._lock = threading.Lock()
        self._recover()

    def _load(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            return []

    def _save(self, records):
        atomic_write_text(self.path, json.dumps(records, ensure_ascii=False, indent=1))

    def add(self, record):
        with self._lock:
            records = self._load()
            records.append(record)
            self._save(records)

    def update(self, job_id, **fields):
        with self._lock:
            records = self._load()
            for record in records:
                if record["id"] == job_id:
                    record.update(fields)
            self._save(records)

    def get(self, job_id):
        for record in self._load():
            if record["id"] == job_id:
                return record
        raise MachineError("job_not_found", f"gravure inconnue : {job_id}", 404)

    def all(self, machine_id=None):
        """Gravures, les plus récentes d'abord."""
        records = [r for r in self._load() if machine_id is None or r["machine_id"] == machine_id]
        # Heure à la seconde : à égalité, la dernière ajoutée d'abord (tri stable ; les clients reprennent la
        # plus récente).
        records.reverse()
        return sorted(records, key=lambda r: r["started"], reverse=True)

    def clear(self):
        """Efface les gravures terminées, annulées ou interrompues ; renvoie leurs identifiants. Une gravure en
        cours reste : sa fin doit encore y être notée."""
        with self._lock:
            records = self._load()
            self._save([r for r in records if r["status"] == "running"])
        return [r["id"] for r in records if r["status"] != "running"]

    def _running_path(self, machine_id):
        return os.path.join(self.running_dir, f"{machine_id}.json")

    def save_running(self, machine_id, point):
        atomic_write_text(self._running_path(machine_id), json.dumps(point))

    def clear_running(self, machine_id):
        try:
            os.remove(self._running_path(machine_id))
        except FileNotFoundError:
            pass

    def _recover(self):
        """Démarrage : une gravure restée en cours (service arrêté brutalement, coupure de courant) devient
        interrompue, avec son dernier point de reprise ; elle n'est jamais relancée seule."""
        for name in os.listdir(self.running_dir):
            path = os.path.join(self.running_dir, name)
            try:
                with open(path, encoding="utf-8") as f:
                    point = json.load(f)
                self.update(point["job_id"], status="interrupted", ended=None, acked=point["acked"],
                            head=point.get("head"), error="service_stopped", position_lost=True)
                log.warning("Gravure %s : interrompue par un arrêt du service, reprise possible", point["job_id"])
            except (OSError, ValueError, KeyError):
                log.warning("Point de reprise illisible ignoré : %s", path, exc_info=True)
            os.remove(path)
        # Gravure notée « running » sans point de reprise (arrêt avant la première écriture).
        with self._lock:
            records = self._load()
            stale = [r for r in records if r["status"] == "running"]
            for record in stale:
                record.update(status="interrupted", error="service_stopped", position_lost=True)
            if stale:
                self._save(records)


def _head(status):
    """Position [x, y] de la tête d'après (état, x, y, z), ou None si elle est inconnue (NaN)."""
    return None if math.isnan(status[1]) else [status[1], status[2]]


class ActiveJob:
    """Gravure en cours sur une machine."""

    def __init__(self, machine_id, file_record, total, resumed_from=None, start_line=1):
        self.id = uuid.uuid4().hex[:12]
        self.machine_id = machine_id
        self.file_id = file_record["id"]
        self.name = file_record["name"]
        self.estimated_seconds = file_record.get("estimated_seconds")
        self.total = total
        self.sent = 0
        self.acked = 0
        self.paused = False
        self.head = None
        self.cancel_requested = False
        self.emergency = False
        self.connection_lost = False
        self.resumed_from = resumed_from
        self.start_line = start_line                  # ligne du fichier où commence l'envoi (reprise)
        self.started = _now_iso()
        self.started_at = time.monotonic()
        self.streamer = None
        self.thread = None
        self._last_save = 0.0

    def summary(self):
        elapsed = time.monotonic() - self.started_at
        if self.acked:
            remaining = elapsed / self.acked * (self.total - self.acked)
        elif self.estimated_seconds:
            remaining = self.estimated_seconds
        else:
            remaining = None
        return {"id": self.id, "machine_id": self.machine_id, "file_id": self.file_id, "name": self.name,
                "status": "paused" if self.paused else "running", "sent": self.sent, "acked": self.acked,
                "total": self.total, "percent": round(100.0 * self.acked / self.total, 1) if self.total else 0.0,
                "started": self.started, "elapsed_s": round(elapsed, 1),
                "remaining_s": round(remaining, 1) if remaining is not None else None,
                "resumed_from": self.resumed_from, "start_line": self.start_line}


class JobManager:
    def __init__(self, registry, files, history, data_dir):
        self.registry = registry
        self.files = files
        self.history = history
        self.logs_dir = os.path.join(data_dir, LOGS_DIR)
        os.makedirs(self.logs_dir, mode=0o700, exist_ok=True)
        self._lock = threading.Lock()
        self._resume_lock = threading.Lock()      # resume_from : vérifier puis marquer, sans course entre clients
        # Gravures finies, dans l'ordre : le flux d'événements publie leur job.finished (même finies entre deux
        # relevés, sans jamais avoir été vues en cours).
        self.ended = collections.deque(maxlen=100)
        files.in_use = self.file_in_use
        for name in JOB_LOGGERS:
            logger = logging.getLogger(name)
            if logger.level == logging.NOTSET or logger.level > logging.INFO:
                logger.setLevel(logging.INFO)     # le journal de chaque gravure garde les messages INFO

    # --- état

    def file_in_use(self, file_id):
        return any(m.job is not None and m.job.file_id == file_id for m in self.registry.all())

    def current(self, machine_id):
        job = self.registry.get(machine_id).job
        if job is None:
            raise MachineError("no_current_job", "aucune gravure en cours sur cette machine", 404)
        return job

    def log_path(self, job_id):
        self.history.get(job_id)
        return os.path.join(self.logs_dir, f"{job_id}.log")

    def clear_history(self):
        """Efface l'historique et les journaux des gravures effacées (les fichiers G-Code restent). Une gravure
        interrompue effacée ne peut plus être reprise. Renvoie le nombre de gravures effacées."""
        with self._resume_lock:                       # pas pendant qu'une reprise lit puis marque sa gravure
            removed = self.history.clear()
        for job_id in removed:
            try:
                os.remove(os.path.join(self.logs_dir, f"{job_id}.log"))
            except FileNotFoundError:
                pass
            except OSError:
                log.warning("Journal de la gravure %s non supprimé", job_id, exc_info=True)
        return len(removed)

    # --- lancement

    def start(self, machine_id, file_id):
        record = self.files.get(file_id)
        return self._launch(machine_id, record, self.files.read_text(file_id))

    def resume_from(self, machine_id, job_id):
        """Reprend une gravure interrompue là où elle s'était arrêtée (resume_gcode : état du G-Code au point
        de reprise, retour de la tête au trait en cours). Une seule fois ; position perdue : après une nouvelle
        prise d'origine si la machine la gère ($22), sinon permise (le client avertit, comme en USB)."""
        with self._resume_lock:
            previous = self.history.get(job_id)
            if previous["status"] != "interrupted":
                raise MachineError("not_resumable", "seule une gravure interrompue peut être reprise")
            if previous.get("resumed_by"):
                raise MachineError("already_resumed", "cette gravure a déjà été reprise")
            machine = self.registry.get(machine_id)
            # Dans le doute, l'origine : seule une machine dont on a lu qu'elle n'en a pas ($22=0 ou absent) s'en passe.
            support = homing_support(machine.read_missing_settings())
            no_homing = support is not None and support[0] is False
            if previous.get("position_lost") and not machine.to_dict()["homed"] and not no_homing:
                raise MachineError("homing_required",
                                   "position perdue : faire une prise d'origine avant de reprendre la gravure")
            record = self.files.get(previous["file_id"])
            head = tuple(previous["head"]) if previous.get("head") else None
            resume = resume_gcode(self.files.read_text(previous["file_id"]), previous["acked"], head=head)
            if resume is None:
                raise MachineError("nothing_to_resume", "il ne reste rien à graver")
            text, line, _total = resume
            job = self._launch(machine_id, record, text, resumed_from=job_id, start_line=line)
            self.history.update(job_id, resumed_by=job.id)
            return job

    def _check(self, machine, record):
        status = machine.to_dict()
        if not status["connected"]:
            raise MachineError("machine_not_connected", "machine déconnectée")
        if machine.job is not None or status["activity"]:
            raise MachineError("machine_busy", "une gravure ou une prise d'origine est en cours sur cette machine")
        if status["unresponsive"]:
            raise MachineError("machine_unresponsive", "la machine ne répond plus")
        state = machine.query_state()                   # demandé à GRBL maintenant (Machine.query_state)
        if state is None:
            raise MachineError("machine_unresponsive", "la machine ne répond plus")
        if state == "Alarm":
            raise MachineError("machine_alarm", "machine en alarme : faire une prise d'origine ou la déverrouiller")
        if state != "Idle":
            raise MachineError("machine_not_idle", f"machine pas au repos (état : {state})")
        machine.read_missing_settings()                 # en pause à la connexion : $$ n'avait pas été lu
        limits, bounds = machine.travel_limits(), record.get("bounds")
        if limits and bounds:
            width, height = bounds["xmax"] - bounds["xmin"], bounds["ymax"] - bounds["ymin"]
            if width > limits[0] + SIZE_TOLERANCE_MM or height > limits[1] + SIZE_TOLERANCE_MM:
                raise MachineError("out_of_bounds", f"gravure de {width:.1f} × {height:.1f} mm, plus grande que la "
                                                    f"zone de la machine ({limits[0]:.0f} × {limits[1]:.0f} mm)")

    def _launch(self, machine_id, record, text, resumed_from=None, start_line=1):
        with self._lock:
            machine = self.registry.get(machine_id)
            # Relevé avant les vérifications : un arrêt d'urgence pendant le lancement annule la gravure.
            since = getattr(machine.usb, "last_reset", None)
            self._check(machine, record)
            streamer = GcodeStreamer(machine.usb, text, since=since,
                                     error_stop_text="Machine arrêtée après une erreur GRBL")
            job = ActiveJob(machine_id, record, len(streamer.lines), resumed_from, start_line)
            streamer.on_progress = lambda sent, _total: setattr(job, "sent", sent)
            streamer.on_status = lambda *status: self._on_status(machine, job, status)
            streamer.on_lines_acked = lambda acked: self._on_acked(job, acked)
            streamer.on_connection_lost = lambda: setattr(job, "connection_lost", True)
            streamer.on_log = lambda text: log.warning("%s", text)
            job.streamer = streamer
            self.history.add({"id": job.id, "machine_id": machine_id, "file_id": job.file_id, "name": job.name,
                              "status": "running", "started": job.started, "ended": None, "duration_s": None,
                              "total": job.total, "acked": 0, "head": None, "position_lost": False,
                              "error": None, "resumed_from": resumed_from, "start_line": start_line})
            machine.job = job
            machine.pause_polling()
            job.thread = threading.Thread(target=self._run, args=(machine, job), name=f"gravure-{job.id}",
                                          daemon=True)
            job.thread.start()
        log.info("Gravure %s lancée sur %s : %s (%d lignes)", job.id, machine_id, job.name, job.total)
        return job

    def _on_status(self, machine, job, status):
        machine.update_status(*status)
        job.head = _head(status)

    def _on_acked(self, job, acked):
        job.acked = acked
        now = time.monotonic()
        if now - job._last_save >= RESUME_SAVE_INTERVAL:
            job._last_save = now
            self.history.save_running(job.machine_id, {"job_id": job.id, "acked": acked, "head": job.head})

    # --- déroulement, dans le thread de la gravure

    def _run(self, machine, job):
        handler = logging.FileHandler(os.path.join(self.logs_dir, f"{job.id}.log"), encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        handler.addFilter(lambda record: record.threadName == job.thread.name)
        for name in JOB_LOGGERS:
            logging.getLogger(name).addHandler(handler)
        # Pas de mise en veille (ni de capot fermé qui l'endort) pendant la gravure : elle la couperait net.
        inhibitor = inhibit_sleep(f"Gravure {job.name}", keep_display=True, who="Laser Studio Compagnon")
        try:
            clean = job.streamer.run()
            self._finish(machine, job, clean)
        except Exception:
            log.exception("Gravure %s : erreur inattendue", job.id)
            self._emergency_reset(machine)
            self._record_end(machine, job, "interrupted", error="internal_error", position_lost=True)
        finally:
            inhibitor.release()
            for name in JOB_LOGGERS:
                logging.getLogger(name).removeHandler(handler)
            handler.close()

    def _finish(self, machine, job, clean):
        streamer, usb = job.streamer, machine.usb
        position_lost = streamer.position_lost
        if clean:
            status, error = "finished", None
        elif job.emergency:
            status, error, position_lost = "interrupted", "emergency_stop", True
        elif job.connection_lost:
            status, error, position_lost = "interrupted", "port_lost", True
        elif job.cancel_requested:
            status, error = "cancelled", None
            if usb is not None and usb.is_connected():
                position_lost = not hold_then_reset(usb, usb.ser, machine.update_status)
        elif streamer.stopped_on_error:
            status, error = "interrupted", "grbl_error"
        else:
            status, error = "interrupted", "stream_error"
        if not clean and not job.connection_lost and usb is not None and usb.is_connected():
            stopped = self._stopped_head(usb)
            if stopped:
                machine.update_status(*stopped)            # état réel après l'arrêt (souvent Alarm)
                job.head = _head(stopped)
        self._record_end(machine, job, status, error=error, position_lost=position_lost)

    @staticmethod
    def _stopped_head(usb):
        """État (état, x, y, z) une fois la machine arrêtée : position exacte du point de reprise."""
        for _ in range(5):
            status = usb.query_status()
            if status and status[0] != "Run":
                return status
            time.sleep(0.2)
        return None

    def _record_end(self, machine, job, status, error=None, position_lost=False):
        if position_lost:
            machine.set_status(homed=False)       # erreur GRBL en mouvement aussi : origine à refaire
        duration = round(time.monotonic() - job.started_at, 1)
        self.history.update(job.id, status=status, ended=_now_iso(), duration_s=duration, acked=job.acked,
                            head=job.head, error=error, position_lost=position_lost)
        self.history.clear_running(job.machine_id)
        if position_lost:
            machine.set_status(homed=False)
        machine.job = None
        self.ended.append(job.id)
        if job.connection_lost:
            machine.mark_lost()
        else:
            machine.resume_polling()
        log.info("Gravure %s : %s (%s), %d/%d lignes en %.1f s", job.id, status, error or "ok", job.acked,
                 job.total, duration)

    # --- commandes pendant la gravure

    def pause(self, machine_id):
        job = self.current(machine_id)
        if not job.paused:
            self.registry.get(machine_id).usb.send_raw_byte(FEED_HOLD)
            job.paused = True
        return job

    def resume(self, machine_id):
        job = self.current(machine_id)
        if job.paused:
            self.registry.get(machine_id).usb.send_raw_byte(CYCLE_START)
            job.paused = False
        return job

    def cancel(self, machine_id):
        """Annulation propre : pause tout de suite, puis (thread de la gravure) arrêt complet et reset."""
        job = self.current(machine_id)
        job.cancel_requested = True
        self.registry.get(machine_id).usb.send_raw_byte(FEED_HOLD)
        job.streamer.stop()
        return job

    def emergency_stop(self, machine_id):
        """Arrêt d'urgence : reset immédiat (laser coupé). Jamais refusé ; renvoie True si le reset a été
        envoyé (False : machine déconnectée, rien à arrêter)."""
        machine = self.registry.get(machine_id)
        job = machine.job
        if job is not None:
            job.emergency = True
            job.streamer.stop()
        return self._emergency_reset(machine)

    @staticmethod
    def _emergency_reset(machine):
        usb = machine.usb
        if usb is None or not usb.is_connected():
            return False
        if machine.activity == "homing":
            # La prise d'origine garde le verrou du port jusqu'à 90 s : écrire sans l'attendre (pyserial accepte
            # une écriture pendant qu'un autre thread lit).
            usb.send_raw_byte(SOFT_RESET, wait=False)
        else:
            usb.send_raw_byte(SOFT_RESET)
        machine.set_status(homed=False)
        log.warning("Machine %s : arrêt d'urgence (reset)", machine.id)
        return True

    def emergency_stop_all(self):
        return {m.id: self.emergency_stop(m.id) for m in self.registry.all()}

    def shutdown(self, timeout=5.0):
        """Arrêt du service : toute gravure en cours est arrêtée d'urgence (laser coupé), puis attendue."""
        for machine in self.registry.all():
            job = machine.job
            if job is not None:
                log.warning("Arrêt du service pendant la gravure %s : arrêt d'urgence", job.id)
                self.emergency_stop(machine.id)
                job.thread.join(timeout)
