"""Machine d'un Compagnon vue par MachineConnection : ouverture, commandes et gravures par l'API, état suivi
par le flux d'événements.

Le flux est lu dans un thread ; après une coupure (Compagnon éteint, Wi-Fi perdu), il est relancé toutes les
RETRY_SECONDS secondes et la machine est notée « ne répond pas » en attendant : à la reprise, l'état complet
(« snapshot ») remet tout d'aplomb. Les commandes partent elles aussi en arrière-plan : l'interface ne se fige
jamais. Résultats par signaux, reçus dans le thread de l'interface.
"""
import threading

from PyQt6.QtCore import QObject, pyqtSignal

from laser_studio.compagnon.client import CompagnonError
from laser_studio.core.debug_log import get_logger
from laser_studio.i18n import tr

log = get_logger()

REMOTE_PREFIX = "compagnon:"           # port d'une machine d'un Compagnon : « compagnon:<id Compagnon>/<id machine> »
RETRY_SECONDS = 2.0


def is_remote_port(port):
    return bool(port) and port.startswith(REMOTE_PREFIX)


def remote_port(compagnon_id, machine_id):
    return f"{REMOTE_PREFIX}{compagnon_id}/{machine_id}"


def split_remote_port(port):
    """« compagnon:<id>/<machine> » -> (id du Compagnon, id de la machine) ; None si ce n'en est pas un."""
    if not is_remote_port(port) or "/" not in port:
        return None
    compagnon_id, machine_id = port[len(REMOTE_PREFIX):].split("/", 1)
    return (compagnon_id, machine_id) if compagnon_id and machine_id else None


# Refus qui disent quoi faire (code de l'API -> clé de texte) ; les autres affichent le message du Compagnon.
REFUSAL_KEYS = {"forbidden": "remote.admin_only", "homing_required": "remote.homing_required",
                "already_resumed": "remote.already_resumed"}


def refusal_text(error):
    """Refus du Compagnon, traduit : « réservé à l'administrateur » pour la console et les réglages, reprise
    refusée (origine à refaire, déjà reprise)."""
    key = REFUSAL_KEYS.get(getattr(error, "code", None))
    return tr(key) if key else tr("remote.refused").format(message=error)


class RemoteMachine(QObject):
    """Signaux : status(dict : état complet de la machine) ; position(x, y, z) ; job_progress(dict) ;
    job_finished(dict : fiche d'historique) ; failed(message traduit) : commande refusée ou Compagnon injoignable ;
    output(texte) : échanges de la console (« > commande » / « < réponse »)."""
    status = pyqtSignal(dict)
    position = pyqtSignal(float, float, float)
    job_progress = pyqtSignal(dict)
    job_finished = pyqtSignal(dict)
    failed = pyqtSignal(str)
    output = pyqtSignal(str)

    def __init__(self, client, machine_id, label, parent=None):
        super().__init__(parent)
        self.client = client
        self.machine_id = machine_id
        self.label = label
        self._listening = False
        self._last_stop = object()                    # remplacé à chaque arrêt demandé : annule ce qui attend
        self._generation = 0                          # un ancien flux (après close puis open) est ignoré

    # --- ouverture

    def open(self, connect=True):
        """Connecte la machine (bloquant, quelques secondes au plus) et commence à suivre son état ; renvoie
        son état. Lève CompagnonError si le Compagnon refuse ou ne répond pas. Sans `connect` : suit seulement
        ses événements (onglet de suivi d'une gravure), sans appel bloquant ; renvoie None."""
        machine = self.client.connect_machine(self.machine_id) if connect else None
        self._generation += 1
        self._listening = True
        threading.Thread(target=self._listen, args=(self._generation,), name=f"compagnon-{self.machine_id}",
                         daemon=True).start()
        return machine

    def close(self, disconnect=True):
        """Ne suit plus la machine et, avec `disconnect`, la déconnecte sur le Compagnon (en arrière-plan ;
        refusé par le Compagnon pendant une gravure, qui continue)."""
        self._listening = False
        self._generation += 1
        self.client.close_events()                    # le thread du flux s'arrête tout de suite
        if disconnect:
            self.run(lambda: self.client.disconnect_machine(self.machine_id), report=False)

    def settings(self):
        """Réglages GRBL ({"$22": "1", …}), bloquant ; {} si le Compagnon ne répond pas."""
        try:
            return self.client.machine_settings(self.machine_id)
        except CompagnonError:
            log.warning("Compagnon : réglages de %s illisibles", self.machine_id, exc_info=True)
            return {}

    # --- commandes

    def run(self, action, on_success=None, report=True):
        """Exécute `action()` (appel de l'API) en arrière-plan ; un refus devient le signal failed."""
        def task():
            try:
                result = action()
            except CompagnonError as e:
                log.warning("Compagnon : %s (%s)", e, e.code)
                if report:
                    self.failed.emit(refusal_text(e))
                return
            except Exception as e:                    # jamais une erreur muette dans un thread
                log.exception("Compagnon : erreur inattendue")
                if report:
                    self.failed.emit(tr("remote.refused").format(message=e))
                return
            if on_success is not None:
                on_success(result)
        threading.Thread(target=task, name="compagnon-commande", daemon=True).start()

    def console(self, lines):
        """Lignes brutes envoyées dans l'ordre par la console du Compagnon (administrateur) ; chaque échange part
        dans le signal output, comme la console d'un graveur USB."""
        since = self._last_stop

        def send_all():
            for line in lines:
                if self._last_stop is not since:
                    return
                response = self.client.command(self.machine_id, "command", {"line": line})["response"]
                self.output.emit(f"> {line}\n< {response}")
        self.run(send_all)

    def console_sync(self, line):
        """Une ligne brute, réponse attendue (bloquant, quelques secondes au plus) : texte de la réponse, ou du
        refus traduit."""
        try:
            return self.client.command(self.machine_id, "command", {"line": line})["response"]
        except CompagnonError as e:
            return refusal_text(e)

    def command(self, action, payload=None):
        """Pilotage : home, unlock, resume, jog, jog/cancel, frame, zero, goto-zero, reset."""
        if action == "reset":
            self._last_stop = object()
        self.run(lambda: self.client.command(self.machine_id, action, payload))

    def start_job(self, gcode, name, on_started, on_refused, **info):
        """Envoie le G-Code et lance sa gravure ; `info` : thumbnail, estimated_seconds (jointes au fichier) ;
        `on_started(job)` ou `on_refused(message)` (thread d'arrière-plan)."""
        since = self._last_stop

        def task():
            try:
                record = self.client.upload(gcode.encode("utf-8"), name=name, **info)
                if self._last_stop is not since:          # arrêt d'urgence pendant l'envoi du fichier
                    on_refused(tr("laser.interrupted"))
                    return
                on_started(self.client.start_job(self.machine_id, record["id"]))
                self._stop_again(since)
            except CompagnonError as e:
                log.warning("Compagnon : gravure refusée (%s) : %s", e.code, e)
                on_refused(tr("remote.refused").format(message=e))
        threading.Thread(target=task, name="compagnon-envoi", daemon=True).start()

    def resume_from(self, job_id, on_refused):
        """Reprend la gravure interrompue `job_id` ; le Compagnon vérifie l'origine et qu'elle n'a pas déjà été
        reprise. `on_refused(code, message traduit)` (thread d'arrière-plan) ; une fois lancée, la gravure se
        suit comme une autre gravure trouvée en cours (job_progress)."""
        since = self._last_stop

        def task():
            try:
                self.client.resume_from(self.machine_id, job_id)
                self._stop_again(since)
            except CompagnonError as e:
                log.warning("Compagnon : reprise refusée (%s) : %s", e.code, e)
                on_refused(e.code or "", refusal_text(e))
        threading.Thread(target=task, name="compagnon-reprise", daemon=True).start()

    def last_interrupted_job(self):
        """(gravure à reprendre ou None, le Compagnon vérifie-t-il la reprise lui-même), bloquant : à appeler
        en arrière-plan. Seule la dernière gravure de la machine compte : si une autre a suivi, la pièce a
        sans doute changé ; une gravure déjà reprise ou annulée ne se reprend pas."""
        checks = "resume_checks" in self.client.discover().get("features", [])
        jobs = self.client.jobs(self.machine_id)
        last = jobs[0] if jobs else None
        if last is None or last.get("status") != "interrupted" or last.get("resumed_by"):
            return None, checks
        return last, checks

    def job_action(self, action):
        """Gravure en cours : pause, resume, cancel."""
        self.run(lambda: self.client.job_action(self.machine_id, action))

    def _stop_again(self, since):
        """Arrêt d'urgence demandé pendant que le Compagnon lançait la gravure : il a pu arriver avant elle."""
        if self._last_stop is not since:
            self.client.emergency_stop(self.machine_id)

    def emergency_stop(self):
        self._last_stop = object()
        self.run(lambda: self.client.emergency_stop(self.machine_id))

    # --- flux d'événements

    def _listen(self, generation):
        lost = False
        while self._listening and generation == self._generation:
            try:
                for event_type, data in self.client.events():
                    if generation != self._generation:
                        return
                    self._dispatch(event_type, data)
                    if lost:
                        # Flux retrouvé : une gravure a pu se terminer pendant la coupure, sans job.finished reçu.
                        lost = False
                        self._resync_last_job()
            except CompagnonError as e:
                if generation != self._generation:
                    return
                if not lost:
                    log.warning("Compagnon : flux d'événements perdu (%s), nouvel essai", e)
                    self.status.emit({"connected": True, "unresponsive": True})
                    lost = True
                threading.Event().wait(RETRY_SECONDS)

    def _resync_last_job(self):
        try:
            jobs = self.client.jobs(self.machine_id)
        except CompagnonError:
            return
        if jobs and jobs[0].get("status") != "running":
            self.job_finished.emit(jobs[0])

    def _dispatch(self, event_type, data):
        if event_type == "snapshot":
            for machine in data.get("machines", []):
                if machine.get("id") == self.machine_id:
                    self.status.emit(machine)
                    if machine.get("position"):
                        self.position.emit(*(machine["position"][k] for k in ("x", "y", "z")))
        elif event_type in ("machine.state", "machine.added") and data.get("id") == self.machine_id:
            self.status.emit(data)
        elif event_type == "machine.removed" and data.get("machine_id") == self.machine_id:
            self.status.emit({"connected": False, "error": "machine_removed"})
        elif event_type == "machine.position" and data.get("machine_id") == self.machine_id:
            self.position.emit(data["x"], data["y"], data["z"])
        elif event_type == "job.progress" and data.get("machine_id") == self.machine_id:
            self.job_progress.emit(data)
        elif event_type == "job.finished" and data.get("machine_id") == self.machine_id:
            self.job_finished.emit(data)
        elif event_type == "system.warning" and data.get("code") == "power_low":
            self.output.emit(tr("remote.power_low"))
