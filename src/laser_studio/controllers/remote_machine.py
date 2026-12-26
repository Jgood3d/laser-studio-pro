"""Machine of a Compagnon seen by MachineConnection: opening, commands and engravings through the API, state
followed through the event stream.

The stream is read in a thread; after a cut (Compagnon switched off, Wi-Fi lost), it is relaunched every
RETRY_SECONDS seconds and the machine is noted "not answering" meanwhile: on resumption, the complete state
("snapshot") sets everything straight. Commands are also sent in the background: the interface never freezes.
Results through signals, received in the interface thread.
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
    """True if `port` designates a machine of a Compagnon.

    Args:
        port: port label, may be empty or None.

    Returns:
        True for a Compagnon machine.
    """
    return bool(port) and port.startswith(REMOTE_PREFIX)


def remote_port(compagnon_id, machine_id):
    """Port label of the machine `machine_id` of the Compagnon `compagnon_id`.

    Args:
        compagnon_id: identifier of the Compagnon.
        machine_id: identifier of the machine.

    Returns:
        The port label.
    """
    return f"{REMOTE_PREFIX}{compagnon_id}/{machine_id}"


def split_remote_port(port):
    """"compagnon:<id>/<machine>" -> (Compagnon id, machine id); None if it is not one.

    Args:
        port: port label.

    Returns:
        The pair (Compagnon id, machine id), or None.
    """
    if not is_remote_port(port) or "/" not in port:
        return None
    compagnon_id, machine_id = port[len(REMOTE_PREFIX):].split("/", 1)
    return (compagnon_id, machine_id) if compagnon_id and machine_id else None


# Refus qui disent quoi faire (code de l'API -> clé de texte) ; les autres affichent le message du Compagnon.
REFUSAL_KEYS = {"forbidden": "remote.admin_only", "homing_required": "remote.homing_required",
                "already_resumed": "remote.already_resumed"}


def refusal_text(error):
    """Refusal of the Compagnon, translated: "reserved to the administrator" for the console and the settings,
    resume refused (origin to set again, already resumed).

    Args:
        error: Compagnon error.

    Returns:
        The message.
    """
    key = REFUSAL_KEYS.get(getattr(error, "code", None))
    return tr(key) if key else tr("remote.refused").format(message=error)


class RemoteMachine(QObject):
    """Signals: status(dict: complete state of the machine); position(x, y, z); job_progress(dict);
    job_finished(dict: history record); failed(translated message): command refused or Compagnon unreachable;
    output(text): console exchanges ("> command" / "< reply").
    """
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
        """Connect the machine (blocking, a few seconds at most) and start following its state; return its state.
        Raises CompagnonError if the Compagnon refuses or does not answer. Without `connect`: only follow its
        events (follow tab of an engraving), without blocking call; return None.

        Args:
            connect: False to only follow the events.

        Returns:
            The state of the machine, or None.

        Raises:
            CompagnonError: the Compagnon refuses or does not answer.
        """
        machine = self.client.connect_machine(self.machine_id) if connect else None
        self._generation += 1
        self._listening = True
        threading.Thread(target=self._listen, args=(self._generation,), name=f"compagnon-{self.machine_id}",
                         daemon=True).start()
        return machine

    def close(self, disconnect=True):
        """Stop following the machine and, with `disconnect`, disconnect it on the Compagnon (in the background;
        refused by the Compagnon during an engraving, which goes on).

        Args:
            disconnect: True to also disconnect the machine.
        """
        self._listening = False
        self._generation += 1
        self.client.close_events()                    # le thread du flux s'arrête tout de suite
        if disconnect:
            self.run(lambda: self.client.disconnect_machine(self.machine_id), report=False)

    def settings(self):
        """GRBL settings ({"$22": "1", …}), blocking; {} if the Compagnon does not answer.

        Returns:
            Values by GRBL setting name.
        """
        try:
            return self.client.machine_settings(self.machine_id)
        except CompagnonError:
            log.warning("Compagnon : réglages de %s illisibles", self.machine_id, exc_info=True)
            return {}

    # --- commandes

    def run(self, action, on_success=None, report=True):
        """Run `action()` (API call) in the background; a refusal becomes the failed signal.

        Args:
            action: function without argument calling the API.
            on_success: called when it succeeds, or None.
            report: False to keep a refusal silent.
        """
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
        """Raw lines sent in order through the console of the Compagnon (administrator); each exchange goes into the
        output signal, like the console of a USB engraver.

        Args:
            lines: lines to send.
        """
        since = self._last_stop

        def send_all():
            for line in lines:
                if self._last_stop is not since:
                    return
                response = self.client.command(self.machine_id, "command", {"line": line})["response"]
                self.output.emit(f"> {line}\n< {response}")
        self.run(send_all)

    def console_sync(self, line):
        """One raw line, reply awaited (blocking, a few seconds at most): text of the reply, or of the translated
        refusal.

        Args:
            line: line to send.

        Returns:
            The reply or the refusal.
        """
        try:
            return self.client.command(self.machine_id, "command", {"line": line})["response"]
        except CompagnonError as e:
            return refusal_text(e)

    def command(self, action, payload=None):
        """Control: home, unlock, resume, jog, jog/cancel, frame, zero, goto-zero, reset.

        Args:
            action: name of the control.
            payload: parameters of the action, or None.
        """
        if action == "reset":
            self._last_stop = object()
        self.run(lambda: self.client.command(self.machine_id, action, payload))

    def start_job(self, gcode, name, on_started, on_refused, **info):
        """Send the G-Code and launch its engraving; `info`: thumbnail, estimated_seconds (attached to the file);
        `on_started(job)` or `on_refused(message)` (background thread).

        Args:
            gcode: G-Code to engrave.
            name: name of the file.
            on_started: called with the job.
            on_refused: called with the message.
            info: `thumbnail` and `estimated_seconds`.
        """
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
        """Resume the interrupted engraving `job_id`; the Compagnon checks the origin and that it has not already
        been resumed. `on_refused(code, translated message)` (background thread); once launched, the engraving is
        followed like any other engraving found running (job_progress).

        Args:
            job_id: identifier of the interrupted engraving.
            on_refused: called with the code and the message.
        """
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
        """(engraving to resume or None, whether the Compagnon checks the resume itself), blocking: to call in the
        background. Only the last engraving of the machine counts: if another one followed, the part has probably
        changed; an engraving already resumed or cancelled is not resumed.

        Returns:
            The pair (job or None, True if the Compagnon checks the resume).
        """
        checks = "resume_checks" in self.client.discover().get("features", [])
        jobs = self.client.jobs(self.machine_id)
        last = jobs[0] if jobs else None
        if last is None or last.get("status") != "interrupted" or last.get("resumed_by"):
            return None, checks
        return last, checks

    def job_action(self, action):
        """Running engraving: pause, resume, cancel.

        Args:
            action: "pause", "resume" or "cancel".
        """
        self.run(lambda: self.client.job_action(self.machine_id, action))

    def _stop_again(self, since):
        """Emergency stop asked while the Compagnon was launching the engraving: it may have arrived before it."""
        if self._last_stop is not since:
            self.client.emergency_stop(self.machine_id)

    def emergency_stop(self):
        """Ask the Compagnon for an emergency stop of the machine."""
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
