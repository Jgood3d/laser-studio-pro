"""Gravures en parallèle : chacune est suivie dans son propre onglet.

Le panneau Graveur sert à préparer et lancer ; au lancement, la gravure est confiée à un suivi (son onglet) et le
panneau est libéré pour préparer le job suivant sur une autre machine. Une machine reste occupée tant que son
onglet est ouvert. Aucune limite sur le nombre de machines ou de Compagnons.

- `JobFollow` : machine d'un Compagnon, qui grave seul ; le suivi n'écoute que les événements de sa machine
  (RemoteMachine ouverte sans la connecter) et relaie pause, reprise, arrêt et arrêt d'urgence. Une gravure déjà
  en cours (au démarrage, ou en connectant le panneau à une machine qui grave) a aussi son onglet
  (`follow_running`) ;
- `LocalJobFollow` : graveur USB ; le suivi reçoit la liaison série ouverte du panneau
  (MachineConnection.hand_over, sans rouvrir le port) et envoie lui-même les lignes : son onglet ne se ferme pas
  pendant la gravure.

    follows = JobFollowController(compagnon.remote_for, dialogs)
    follows.opened.connect(window_tabs.open_follow_tab)
    follows.launch("compagnon:abc/m1", gcode, machine_gcode)
"""
import threading

from PyQt6.QtCore import QObject, pyqtSignal

from laser_common.grbl.streaming import gcode_lines
from laser_studio.compagnon import default_file_name
from laser_studio.compagnon.client import CompagnonError
from laser_studio.controllers.machine_connection import resumed_offset
from laser_studio.core.debug_log import get_logger
from laser_studio.i18n import tr

log = get_logger()

# État d'une gravure suivie.
STARTING = "starting"          # envoi du fichier, lancement demandé
RUNNING = "running"
PAUSED = "paused"
FINISHED = "finished"
CANCELLED = "cancelled"        # arrêtée par l'utilisateur
INTERRUPTED = "interrupted"    # arrêt d'urgence, port perdu, erreur
REFUSED = "refused"            # le Compagnon n'a pas lancé la gravure
ACTIVE_STATES = (STARTING, RUNNING, PAUSED)


class _Follow(QObject):
    """Ce que les onglets et le contrôleur lisent d'une gravure suivie, USB ou Compagnon.

    Signaux : state_changed(état) ; progress(lignes du G-Code gravées, total) ; position(x, y) de la tête ;
    log(message) ; job_changed() : job suivant de la file. `gcode_text` : le G-Code affiché dans l'onglet (à plat) ;
    `port` : la machine occupée.

    File d'attente (`queue`, [{name, gcode, stream, info}]) : ses jobs passent l'un après l'autre dans le même
    suivi ; chaque fin propre lance le suivant, le premier échec arrête la file (état final de la gravure).
    `index` : le job en cours. Sans file, `queue` est vide."""

    state_changed = pyqtSignal(str)
    job_changed = pyqtSignal()
    progress = pyqtSignal(int, int)
    position = pyqtSignal(float, float)
    log = pyqtSignal(str)
    local = False                      # vrai : Laser Studio envoie lui-même les lignes (graveur USB)

    def __init__(self, port, gcode_text, parent=None, queue=None):
        super().__init__(parent)
        self.port = port
        self.gcode_text = gcode_text
        self.total = len(gcode_lines(gcode_text))
        self.state = STARTING
        self.acked = 0
        self.queue = queue or []
        self.index = 0

    def _next_job(self):
        """Job de la file fini proprement : passe au suivant (G-Code, total, avancement) ; False s'il n'y en a
        plus."""
        if self.index + 1 >= len(self.queue):
            return False
        self.index += 1
        self.gcode_text = self.queue[self.index]["gcode"]
        self.total, self.acked = len(gcode_lines(self.gcode_text)), 0
        log.info("Suivi : file sur %s, job %d/%d", self.port, self.index + 1, len(self.queue))
        self.job_changed.emit()
        return True

    @property
    def active(self):
        """Vrai tant que la gravure n'est pas terminée (en cours, en pause, ou pas encore lancée)."""
        return self.state in ACTIVE_STATES

    def _set_state(self, state):
        if state != self.state:
            self.state = state
            self.state_changed.emit(state)


class JobFollow(_Follow):
    """Une gravure lancée sur une machine d'un Compagnon (`port` : « compagnon:<id>/<machine> »)."""

    _started = pyqtSignal(dict)        # réponses du Compagnon, reçues dans un thread d'arrière-plan
    _refused = pyqtSignal(str)
    _ended = pyqtSignal(dict)          # fiche d'historique relue (thread d'arrière-plan)

    def __init__(self, remote, port, gcode_text, parent=None, queue=None):
        super().__init__(port, gcode_text, parent, queue)
        self.remote = remote
        self.job_id = None
        self._offset = 0               # gravure reprise : lignes du G-Code affiché avant la 1re gravée
        self._started.connect(self._on_started)
        self._refused.connect(self._on_refused)
        self._ended.connect(self._on_finished)
        remote.status.connect(self._on_status)
        remote.job_progress.connect(self._on_progress)
        remote.job_finished.connect(self._on_finished)
        remote.position.connect(lambda x, y, _z: self.position.emit(x, y))
        remote.failed.connect(self.log)

    @property
    def label(self):
        return self.remote.label

    def start(self, stream_text, name, **info):
        """Envoie `stream_text` (ce que reçoit la machine) au Compagnon et lance sa gravure ; `info` :
        thumbnail, estimated_seconds."""
        self.remote.open(connect=False)
        self.remote.start_job(stream_text, name, on_started=self._started.emit, on_refused=self._refused.emit,
                              **info)

    def attach(self, job):
        """Suit la gravure `job` (résumé du Compagnon) déjà en cours sur la machine, au lieu d'en lancer une."""
        self.job_id = job.get("id")
        self._offset = resumed_offset(job, self.gcode_text)
        log.info("Suivi : gravure %s déjà en cours sur %s", self.job_id, self.port)
        self.remote.open(connect=False)
        self.log.emit(tr("remote.following").format(name=job.get("name", ""), port=self.label))
        self._on_progress(job)                         # lignes déjà gravées : tout de suite dans l'aperçu

    def pause(self):
        self.remote.job_action("pause")

    def resume(self):
        self.remote.job_action("resume")

    def cancel(self):
        self.remote.job_action("cancel")

    def emergency_stop(self):
        self.remote.emergency_stop()

    def close(self):
        """Ne suit plus la gravure (elle continue sur le Compagnon si elle n'est pas finie)."""
        self.remote.close(disconnect=False)

    # -- événements du Compagnon

    def _on_started(self, job):
        self.job_id = job.get("id")
        log.info("Suivi : gravure %s lancée sur %s", self.job_id, self.port)
        self.log.emit(tr("follow.started_log").format(machine=self.label))
        self._set_state(RUNNING)
        # Un job très court a pu finir (job.finished reçu, ignoré : job_id encore inconnu) avant cette réponse.
        self._read_record()

    def _on_refused(self, message):
        self.log.emit(message)
        self._set_state(REFUSED)

    def _on_status(self, machine):
        """État de la machine (snapshot, machine.state) : sa gravure n'est plus la nôtre alors qu'aucun job.finished
        n'est arrivé (finie avant l'ouverture du flux) : sa fiche d'historique est relue."""
        if self.job_id is None or not self.active or "job" not in machine:
            return
        if (machine["job"] or {}).get("id") != self.job_id:
            self._read_record()

    def _read_record(self):
        """Relit la fiche d'historique de la gravure suivie (en arrière-plan) : finie, elle termine le suivi
        comme un job.finished (reçu deux fois, le second est ignoré)."""
        job_id = self.job_id

        def ended(jobs):
            record = next((job for job in jobs if job.get("id") == job_id), None)
            if record is not None and record.get("status") != "running":
                self._ended.emit(record)
        self.remote.run(lambda: self.remote.client.jobs(self.remote.machine_id), on_success=ended, report=False)

    def _on_progress(self, job):
        if self.job_id is None or job.get("id") != self.job_id or not self.active:
            return
        self.acked = job.get("acked", self.acked)
        self.progress.emit(self.acked + self._offset, self.total)
        self._set_state(PAUSED if job.get("status") == "paused" else RUNNING)

    def _on_finished(self, record):
        if self.job_id is None or record.get("id") != self.job_id or not self.active:
            return
        self.acked = record.get("acked", self.acked)
        self.progress.emit(self.acked + self._offset, self.total)
        status = record.get("status")
        if status == "finished" and self._next_job():
            self.job_id = None
            self._set_state(STARTING)
            job = self.queue[self.index]
            self.remote.start_job(job["stream"], default_file_name(), on_started=self._started.emit,
                                  on_refused=self._refused.emit, **job["info"])
            return
        self._set_state(FINISHED if status == "finished" else CANCELLED if status == "cancelled" else INTERRUPTED)


class LocalJobFollow(_Follow):
    """Une gravure sur un graveur USB, envoyée par `connection` (MachineConnection reçue du panneau par
    hand_over) ; `label` : « /dev/ttyUSB0 - USB Serial ». `recorder` (JobHistoryRecorder sur `connection`, ou
    None) note la gravure dans l'historique. Reprise (EngraverController.resume_job) : `offset` lignes du job
    entier avant la 1re envoyée (aperçu, `acked` comptent en lignes du job entier), `start_line` notée dans
    l'historique."""

    local = True

    def __init__(self, connection, port, label, gcode_text, recorder=None, offset=0, start_line=None, parent=None,
                 queue=None):
        super().__init__(port, gcode_text, parent, queue)
        self.connection = connection
        self.label = label
        self._recorder = recorder
        self._offset = offset
        self._start_line = start_line
        connection.stream_lines_acked.connect(self._on_acked)
        connection.status_updated.connect(lambda _state, x, y, _z: self.position.emit(x, y))
        connection.log.connect(self.log)

    def start(self, stream_text):
        """Envoie `stream_text` (ce que reçoit la machine) ; l'aperçu garde `gcode_text`."""
        if self._recorder is not None:
            self._recorder.job_started(self.gcode_text, resumed_from_line=self._start_line)
        self._set_state(RUNNING)
        if self._offset > 0:
            self._on_acked(0)                          # lignes déjà gravées : tout de suite dans l'aperçu
        if self.connection.start_stream(self.gcode_text, self._on_finished, stream_text=stream_text) is None:
            self._set_state(REFUSED)

    def pause(self):
        self.connection.pause()
        self._set_state(PAUSED)

    def resume(self):
        self.connection.resume()
        self._set_state(RUNNING)

    def cancel(self):
        """Pas d'arrêt doux en USB : arrêt de l'envoi et reset de GRBL, comme l'arrêt d'urgence."""
        self.connection.soft_reset()

    def emergency_stop(self):
        self.connection.soft_reset()

    def close(self):
        """Gravure finie : la liaison série se ferme, la machine redevient disponible pour le panneau."""
        self.connection.disconnect()

    def _on_acked(self, acked):
        self.acked = max(acked + self._offset, 0)     # le prologue de reprise compte avant la 1re ligne reprise
        self.progress.emit(self.acked, self.total)

    def _on_finished(self, clean):
        streamer = self.connection.streamer
        if self._recorder is not None:
            self._recorder.job_ended(clean)
        self.connection.check_position_after_stream()
        if clean and self._next_job():
            self.start(self.queue[self.index]["stream"])
        elif clean:
            self._set_state(FINISHED)
        else:
            self._set_state(CANCELLED if getattr(streamer, "stopped_by_user", False) else INTERRUPTED)


class JobFollowController(QObject):
    """Les gravures suivies, une par onglet ; une machine dont l'onglet est ouvert est occupée (busy_ports).

    Signaux : opened(JobFollow) : un onglet de suivi est à ouvrir ; changed() : une gravure a changé d'état, a été
    lancée ou fermée (liste des ports, arrêt d'urgence à mettre à jour)."""

    opened = pyqtSignal(object)
    changed = pyqtSignal()
    _found = pyqtSignal(object, str, dict, object)   # G-Code d'une gravure en cours téléchargé (ou None)

    def __init__(self, remote_factory, dialogs, upload_info=lambda _text: {}, recorder_factory=None, parent=None):
        """`remote_factory(port)` -> RemoteMachine (CompagnonController.remote_for) ; `upload_info(gcode)` ->
        {thumbnail, estimated_seconds} joints au fichier envoyé ; `recorder_factory(connection)` ->
        JobHistoryRecorder d'une gravure USB (historique), ou None."""
        super().__init__(parent)
        self._remote_factory = remote_factory
        self.dialogs = dialogs
        self._upload_info = upload_info
        self._recorder_factory = recorder_factory
        # `give_back(connexion, gcode, lignes acquittées, fin propre)` (EngraverController.take_back, posé par la
        # fenêtre) : onglet USB fermé, la liaison série revient au panneau s'il est libre ; vrai si c'est fait.
        self.give_back = None
        self.follows = []
        self._pending = set()                        # gravures en cours dont le G-Code se télécharge
        self._found.connect(self._on_found)

    def launch(self, port, gcode_text, stream_text=None, queue=None):
        """Lance `gcode_text` (ou `stream_text`, G-Code converti pour la machine) sur la machine `port` d'un
        Compagnon et ouvre son onglet de suivi ; `queue` : [(nom, G-Code, texte machine)] d'une file d'attente,
        dont le premier job est celui-ci. Renvoie le JobFollow."""
        follow = JobFollow(self._remote_factory(port), port, gcode_text, parent=self,
                           queue=self._queue(queue, self._upload_info))
        self._add(follow)
        follow.start(stream_text or gcode_text, default_file_name(), **self._upload_info(gcode_text))
        self.changed.emit()
        return follow

    def launch_local(self, connection, port, label, gcode_text, stream_text=None, offset=0, start_line=None,
                     queue=None):
        """Lance `gcode_text` (ou `stream_text`) sur le graveur USB dont `connection` (MachineConnection.hand_over)
        tient la liaison série, et ouvre son onglet de suivi ; `offset`, `start_line` : reprise (LocalJobFollow) ;
        `queue` : file d'attente, comme pour launch. Renvoie le LocalJobFollow."""
        recorder = self._recorder_factory(connection) if self._recorder_factory is not None else None
        follow = LocalJobFollow(connection, port, label, gcode_text, recorder=recorder, offset=offset,
                                start_line=start_line, parent=self, queue=self._queue(queue))
        self._add(follow)
        follow.start(stream_text or gcode_text)
        self.changed.emit()
        return follow

    @staticmethod
    def _queue(queue, info=lambda _gcode: {}):
        """File d'attente [(nom, G-Code, texte machine)] -> entrées du suivi ; `info` : upload_info (Compagnon)."""
        return [{"name": name, "gcode": gcode, "stream": stream, "info": info(gcode)}
                for name, gcode, stream in queue or []]

    def follow_running_jobs(self, running):
        """Ouvre un onglet pour chaque gravure en cours de `running` ([(port, résumé du job)],
        CompagnonController.running_jobs) qui n'en a pas encore : au démarrage de Laser Studio."""
        for port, job in running:
            self.follow_running(port, job)

    def follow_running(self, port, job, gcode_text=None):
        """Ouvre l'onglet de suivi de la gravure `job` déjà en cours sur la machine `port` d'un Compagnon (lancée
        avant l'ouverture de Laser Studio, ou par un autre poste). Sans `gcode_text`, le G-Code de la gravure est
        d'abord téléchargé depuis le Compagnon (en arrière-plan). Rien si la machine a déjà son onglet."""
        if port in self.busy_ports() or port in self._pending or not job.get("file_id"):
            return
        remote = self._remote_factory(port)
        if gcode_text is not None:
            self._open_running(remote, port, job, gcode_text)
            return
        self._pending.add(port)

        def download():
            try:
                text = remote.client.file_content(job["file_id"])
            except CompagnonError as e:
                log.warning("Suivi : G-Code de la gravure %s illisible (%s)", job.get("id"), e.code)
                text = None
            self._found.emit(remote, port, job, text)
        threading.Thread(target=download, name="compagnon-suivi", daemon=True).start()

    def _on_found(self, remote, port, job, text):
        self._pending.discard(port)
        if text is None or port in self.busy_ports():
            remote.deleteLater()
            return
        self._open_running(remote, port, job, text)

    def _open_running(self, remote, port, job, gcode_text):
        follow = JobFollow(remote, port, gcode_text, parent=self)
        self._add(follow)
        follow.attach(job)
        self.changed.emit()

    def _add(self, follow):
        follow.state_changed.connect(lambda _state: self.changed.emit())
        self.follows.append(follow)
        self.opened.emit(follow)

    def busy_ports(self):
        """Ports des machines dont l'onglet de suivi est ouvert."""
        return {follow.port for follow in self.follows}

    def any_active(self):
        return any(follow.active for follow in self.follows)

    def local_active(self):
        """Vrai si une gravure USB suivie n'est pas finie : ce poste envoie ses lignes (pas de mise en veille)."""
        return any(follow.active and follow.local for follow in self.follows)

    def close(self, follow):
        """Ferme l'onglet de `follow` ; la machine redevient disponible. Gravure pas finie : sur un Compagnon,
        après confirmation (elle continue là-bas) ; en USB, refusé (ce poste envoie ses lignes : l'arrêter d'abord).
        Renvoie True si l'onglet peut se fermer."""
        if follow.active and follow.local:
            self.dialogs.warning(tr("follow.close_title"), tr("follow.close_local_running"))
            return False
        if follow.active and not self.dialogs.confirm(
                tr("follow.close_title"), tr("follow.close_running").format(machine=follow.label)):
            return False
        self.follows.remove(follow)                    # plus occupée : le panneau peut la reprendre
        if not (follow.local and self.give_back is not None and self.give_back(
                follow.connection, follow.gcode_text, follow.acked, follow.state == FINISHED)):
            follow.close()
        follow.deleteLater()
        self.changed.emit()
        return True

    def pause_all(self):
        """Pause de toutes les gravures suivies en cours (bouton de l'en-tête) ; une gravure pas encore partie
        (starting) ne peut pas l'être : notée au journal."""
        for follow in self.follows:
            if follow.state == RUNNING:
                follow.pause()
            elif follow.state == STARTING:
                log.warning("Pause : gravure de %s pas encore partie, pas mise en pause", follow.port)

    def resume_all(self):
        """Sortie de pause de toutes les gravures suivies en pause (bouton de l'en-tête)."""
        for follow in self.follows:
            if follow.state == PAUSED:
                follow.resume()

    def emergency_stop_all(self):
        """Arrêt d'urgence de toutes les gravures suivies qui ne sont pas finies."""
        for follow in self.follows:
            if follow.active:
                follow.emergency_stop()

    def shutdown(self):
        """Fermeture de l'application : plus aucun suivi (les gravures continuent sur les Compagnons ; une
        gravure USB s'arrête avec la liaison série)."""
        for follow in self.follows:
            follow.close()
