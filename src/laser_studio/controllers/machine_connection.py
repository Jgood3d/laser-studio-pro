"""Connexion au graveur : port série, threads de dialogue avec GRBL, état
« référencé » (homing fait depuis la connexion). Sans aucune boîte de
dialogue : la fenêtre s'abonne à ses signaux et affiche ce qu'il faut.

    connection = MachineConnection(parent=window)
    connection.status_updated.connect(job_display.status_updated)
    connection.state_changed.connect(lambda _state: job_display.update_machine_state())
    if connection.connect("/dev/ttyUSB0"):
        settings = connection.read_settings()      # {"$22": "1", "$32": "1", ...}
        connection.home()

Pendant un job (start_stream), c'est le thread d'envoi qui interroge l'état
du graveur ; le sondage périodique est alors mis en pause par l'appelant
(pause_status_poll / resume_status_poll), comme le fait la file d'attente.

État du graveur (models/machine_state.py) : `state` (prêt, alarme, homing, job…)
et `can(action)` disent ce qu'on peut envoyer ; state_changed(état) prévient les
boutons. L'activité en cours (commandes, homing, job) est notée au départ de son
thread et effacée par son signal de fin, avant les fonctions de l'appelant : la
file d'attente peut donc lancer le job suivant dès la fin du précédent.
"""

from PyQt6.QtCore import QObject, pyqtSignal

import re

from laser_common.grbl.streaming import gcode_lines
from laser_studio.compagnon import default_file_name
from laser_studio.compagnon.client import CompagnonError
from laser_studio.controllers.remote_machine import is_remote_port
from laser_studio.core.debug_log import get_logger
from laser_studio.i18n import tr
from laser_studio.models import machine_state as ms
from laser_common.grbl.commands import (
    CYCLE_START, FEED_HOLD, GO_TO_WORK_ZERO, HOME, SET_WORK_ZERO, SOFT_RESET, UNLOCK, READ_SETTINGS,
    homing_succeeded, jog_command, read_grbl_settings,
)
from laser_common.grbl.connection import LaserUSBController
from laser_studio.controllers.workers import (
    CommandThread, GCodeStreamerThread, ReconnectThread, StatusPollThread,
)

log = get_logger()

# Machine d'un Compagnon : commandes de l'application qui ont leur route dans l'API (permises à l'opérateur) ;
# les autres passent par la console du Compagnon (administrateur).
REMOTE_COMMANDS = {HOME: "home", UNLOCK: "unlock", SET_WORK_ZERO: "zero", GO_TO_WORK_ZERO: "goto-zero"}
_JOG_RE = re.compile(r"^\$J=G91 G21 X(-?[\d.]+) Y(-?[\d.]+) F(\d+(?:\.\d*)?)$")


class RemoteStream:
    """Gravure envoyée à un Compagnon : ce que MachineConnection, EngraverController et l'historique lisent d'un
    envoi local (GCodeStreamerThread)."""

    def __init__(self, text):
        self.lines = gcode_lines(text)
        self.offset = 0                               # gravure reprise : lignes du fichier avant la 1re envoyée
        self.sent = 0
        self.acked = 0
        self.job_id = None
        self.stopped_by_user = False
        self.stopped_on_error = False
        self.position_lost = False

    def apply_record(self, record):
        """Fin de la gravure sur le Compagnon (fiche d'historique) ; renvoie True pour une fin propre."""
        error = record.get("error")
        self.acked = record.get("acked", self.acked)
        self.stopped_by_user = record.get("status") == "cancelled" or error == "emergency_stop"
        self.stopped_on_error = error == "grbl_error"
        self.position_lost = bool(record.get("position_lost"))
        return record.get("status") == "finished"


def resumed_offset(job, text):
    """Gravure du Compagnon reprise en cours de fichier (`start_line`) : nombre de lignes du fichier `text` avant
    la première ligne qu'elle a gravée, compte tenu du retour au point d'arrêt ajouté en tête (même calcul que
    EngraverController.resume_job). 0 pour une gravure entière."""
    start = job.get("start_line", 1) - 1
    if start <= 0:
        return 0
    prologue = job.get("total", 0) - (len(gcode_lines(text)) - start)
    return start - prologue

class MachineConnection(QObject):
    """Dialogue avec le graveur GRBL.

    Signaux :
    - connection_changed(bool) : port ouvert ou fermé (connexion,
      déconnexion, câble débranché, reconnexion automatique) ;
    - status_updated(état, x, y, z) : état et position du graveur (NaN : inconnue), en
      continu (sondage hors job, thread d'envoi pendant un job) ;
    - log(texte) : échanges et événements à afficher à l'utilisateur ;
    - position_lost() : la position n'est plus fiable (reset en mouvement,
      arrêt sur erreur, reconnexion) : un nouveau homing est nécessaire ;
    - stream_progress(lignes, total), stream_lines_sent(lignes),
      stream_lines_acked(nombre) : avancement du job en cours ;
    - reconnecting() / reconnected(réussi) : coupure USB pendant un job et
      tentative de réouverture du port (le job, lui, n'est jamais relancé) ;
    - state_changed(état) : l'état du graveur a changé (voir models/machine_state.py) ;
    - port_lost() : port perdu hors job (câble débranché) : il est fermé, on repasse en « non connecté » ;
    - unresponsive_changed(muet) : hors job, le graveur ne répond plus (éteint, carte bloquée), puis de
      nouveau.
    Après une perte (port ou réponses), le homing est oublié : GRBL a pu redémarrer.
    """

    connection_changed = pyqtSignal(bool)
    status_updated = pyqtSignal(str, float, float, float)
    log = pyqtSignal(str)
    position_lost = pyqtSignal()
    stream_progress = pyqtSignal(int, int)
    stream_lines_sent = pyqtSignal(list)
    stream_lines_acked = pyqtSignal(int)
    reconnecting = pyqtSignal()
    reconnected = pyqtSignal(bool)
    state_changed = pyqtSignal(str)
    port_lost = pyqtSignal()
    unresponsive_changed = pyqtSignal(bool)
    _remote_job_refused = pyqtSignal(str)       # envoi refusé par le Compagnon (thread d'arrière-plan)
    # Gravure en cours sur le Compagnon que ce poste ne suit pas encore (lancée avant l'ouverture de Laser Studio,
    # ou par un autre poste) : avancement, G-Code de son fichier, lignes du fichier avant la 1re gravée (reprise).
    remote_job_running = pyqtSignal(dict, str, int)
    _remote_job_file = pyqtSignal(dict, str)    # fichier de cette gravure téléchargé (thread d'arrière-plan)

    def __init__(self, usb=None, parent=None):
        super().__init__(parent)
        self.usb = usb if usb is not None else LaserUSBController()
        # Homing fait depuis la connexion : sinon, la fenêtre demande
        # confirmation avant un job (position non référencée).
        self.homed = False
        # Dernier G-Code réellement envoyé (« Répéter le dernier job »).
        self.last_sent_gcode = None
        self.streamer = None
        self._status_poll = None
        self._cmd_thread = None
        self._reconnect_thread = None
        self._activity = None             # ms.ACTIVITY_* en cours, ou None
        self._reconnecting = False
        self._unresponsive = False        # le sondage n'obtient plus de réponse
        # Machine d'un Compagnon : `remote_factory(port)` -> RemoteMachine (posé par la fenêtre principale) ;
        # `remote` : la machine ouverte, son dernier état complet et sa position.
        self.remote_factory = None
        # `remote_upload_info(texte)` -> {thumbnail, estimated_seconds} joints au G-Code envoyé (fenêtre principale).
        self.remote_upload_info = lambda _text: {}
        self.remote = None
        self._remote_port = None
        self._remote_status = {}
        self._remote_position = (0.0, 0.0, 0.0)
        self._remote_on_finished = None
        self._remote_found_job = None     # id de la gravure du Compagnon dont le fichier est demandé ou suivi
        self._remote_job_refused.connect(self._on_remote_job_refused)
        self._remote_job_file.connect(self._on_remote_job_file)
        self._state = self.state
        # Un changement de connexion ou d'état GRBL (alarme) peut changer l'état du graveur.
        self.connection_changed.connect(self._refresh_state)
        self.status_updated.connect(self._refresh_state)

    # -- état

    def is_connected(self):
        if self.remote is not None:
            return bool(self._remote_status.get("connected"))
        return self.usb.is_connected()

    @property
    def last_state(self):
        """Dernier état GRBL connu (« Idle », « Run », « Alarm »...)."""
        if self.remote is not None:
            return self._remote_status.get("state")
        return getattr(self.usb, "last_state", None)

    @property
    def port(self):
        """Port de la dernière connexion réussie."""
        if self.remote is not None:
            return self._remote_port
        return getattr(self.usb, "last_port", None)

    def simulation_speed(self):
        """Facteur de vitesse du graveur simulé auquel on est connecté (LASER_STUDIO_SIMULATION), ou None
        sur une vraie machine : une gravure simulée à ×20 dure vingt fois moins que sur la machine."""
        if not self.is_connected():
            return None
        speed = getattr(getattr(self.usb, "ser", None), "speed", None)
        return float(speed) if isinstance(speed, (int, float)) and speed > 0 else None

    @property
    def state(self):
        """État du graveur (ms.READY, ms.ALARM, ms.STREAMING…)."""
        activity, unresponsive = self._activity, self._unresponsive
        if self.remote is not None:
            # Prise d'origine ou gravure lancée sur le Compagnon (par ce poste ou un autre client).
            if activity is None and self._remote_status.get("activity") == "homing":
                activity = ms.ACTIVITY_HOMING
            if activity is None and self._remote_status.get("job"):
                activity = ms.ACTIVITY_STREAMING
            unresponsive = bool(self._remote_status.get("unresponsive"))
        return ms.machine_state(self.is_connected(), activity, self.last_state, self._reconnecting, unresponsive)

    def can(self, action):
        """Vrai si `action` (ms.JOG, ms.SEND_JOB…) est permise dans l'état actuel."""
        return ms.allowed(self.state, action)

    def is_streaming(self):
        """Vrai pendant l'envoi d'un job."""
        return self._activity == ms.ACTIVITY_STREAMING

    def is_busy(self):
        """Vrai pendant un job, un homing ou un envoi de commandes : rien d'autre ne peut partir."""
        return self._activity is not None

    def _refresh_state(self, *_args):
        state = self.state
        if state != self._state:
            log.info("Connexion : état du graveur %s -> %s", self._state, state)
            self._state = state
            self.state_changed.emit(state)

    def _forget_homing(self):
        if self.homed:
            self.homed = False
        self.position_lost.emit()

    # -- connexion

    def connect(self, port, baudrate=115200):
        """Ouvre `port` à `baudrate` bauds (sans effet pour une machine d'un Compagnon, qui a la sienne) et
        lance le sondage de l'état. Faux si le port ne s'ouvre pas."""
        if is_remote_port(port):
            return self._connect_remote(port)
        if not self.usb.connect(port, baudrate):
            return False
        self.homed = False
        self.start_status_poll()
        self.connection_changed.emit(True)
        return True

    def disconnect(self):
        if self.remote is not None:
            self._disconnect_remote()
            return
        self.stop_status_poll()
        self.usb.disconnect()
        self.homed = False
        self._unresponsive = False
        self.connection_changed.emit(False)

    def hand_over(self):
        """Confie la liaison série ouverte à une nouvelle MachineConnection (onglet de suivi d'une gravure USB),
        sans fermer le port : beaucoup de cartes GRBL redémarrent à son ouverture et perdraient l'origine de
        travail. Celle-ci repart déconnectée, prête pour une autre machine. Renvoie la nouvelle connexion."""
        self.stop_status_poll()
        taken = MachineConnection(self.usb, parent=self.parent())
        taken.homed = self.homed
        self.usb = LaserUSBController()
        self.homed = False
        self._unresponsive = False
        self.connection_changed.emit(False)
        return taken

    def take_back(self, other):
        """Reprend la liaison série que tient `other` (onglet de suivi fermé, gravure finie), sans fermer le port,
        si ce panneau est libre. Renvoie True si la liaison est reprise."""
        if self.is_connected() or not other.is_connected():
            return False
        other.stop_status_poll()
        self.usb, other.usb = other.usb, LaserUSBController()
        self.homed = other.homed
        self.start_status_poll()
        self.connection_changed.emit(True)
        return True

    # -- commandes

    def send_command(self, cmd):
        """Envoie `cmd` et attend la réponse de GRBL (bloquant, quelques
        secondes au plus). Peut lever une exception (port fermé...)."""
        if self.remote is not None:
            if cmd.strip() == READ_SETTINGS:                 # « Lire » de la configuration GRBL
                lines = [f"{key}={value}" for key, value in self.remote.settings().items()]
                return "\n".join(lines + ["ok"]) if lines else ""
            return self.remote.console_sync(cmd)              # écriture des réglages, console (administrateur)
        return self.usb.send_command(cmd)

    def read_settings(self):
        """Réglages du graveur ($$) : {"$22": "1", ...} ; {} si le graveur
        ne répond pas, ou pas jusqu'au bout. Peut lever une exception (port fermé...)."""
        if self.remote is not None:
            return self.remote.settings()
        response = self.send_command(READ_SETTINGS)
        log.info("Connexion : réponse à $$ (%d caractères)", len(response or ""))
        return read_grbl_settings(response)

    def run_commands(self, commands, activity=ms.ACTIVITY_COMMANDS):
        """Envoie une commande ou une liste de commandes en arrière-plan,
        réponses dans le signal log. Faux (rien n'est envoyé) si un envoi de
        commandes ou un job est déjà en cours : une commande glissée au milieu
        d'un job fausserait le compte du tampon de GRBL, et son « ok » ou son
        « error » serait pris pour celui d'une ligne du job."""
        if self.is_busy():
            log.warning("Connexion : commande %r refusée, graveur occupé", commands)
            return False
        if self.remote is not None:
            return self._remote_run_commands(commands)
        self._cmd_thread = CommandThread(self.usb, commands)
        self._cmd_thread.log_signal.connect(self.log)
        self._cmd_thread.finished_signal.connect(self._commands_finished)
        self._activity = activity
        self._refresh_state()
        self._cmd_thread.start()
        return True

    def _commands_finished(self):
        """Fin d'un envoi de commandes ; un homing ne compte qu'au « ok » de GRBL (alarme, refus : position
        toujours inconnue)."""
        if self._activity == ms.ACTIVITY_HOMING:
            responses = getattr(self._cmd_thread, "responses", None) or [""]
            self.homed = homing_succeeded(responses[-1])
        self._activity = None
        self._refresh_state()

    def home(self):
        """Cycle de homing ($H). La position n'est référencée qu'une fois le « ok » de GRBL reçu : un homing
        refusé, en alarme (fin de course non atteinte) ou pas envoyé (graveur occupé) la laisse inconnue."""
        self.homed = False
        if self.remote is not None:
            if self.is_busy():
                return False
            self.remote.command("home")
            return True
        return self.run_commands(HOME, activity=ms.ACTIVITY_HOMING)

    def jog(self, dx_mm, dy_mm, speed):
        """Déplacement relatif de `dx_mm`, `dy_mm`, à `speed` mm/min."""
        self.run_commands(jog_command(dx_mm, dy_mm, speed))

    def unlock(self):
        """Déverrouillage après une alarme ($X)."""
        self.run_commands(UNLOCK)

    def pause(self):
        if self.remote is not None:
            if self._remote_status.get("job"):
                self.remote.job_action("pause")
            return
        self.usb.send_raw_byte(FEED_HOLD)

    def resume(self):
        if self.remote is not None:
            if self._remote_status.get("job"):
                self.remote.job_action("resume")
            elif self._remote_status.get("state") == "Hold":       # pause hors gravure
                self.remote.command("resume")
            return
        self.usb.send_raw_byte(CYCLE_START)

    def soft_reset(self):
        """Reset logiciel GRBL (0x18), commun à RESET et KILL : arrête
        l'envoi en cours puis réinitialise le contrôleur.

        Si la machine n'était PAS à l'arrêt complet (job en cours, pause,
        jog, état inconnu), GRBL perd sa position (ALARM:3 « Reset while in
        motion ») : le statut « référencé » est retiré (signal
        position_lost) pour que le prochain job redemande un homing. Un
        reset fait machine à l'arrêt (Idle) ne change rien.

        Renvoie True si la position a été perdue."""
        streaming = self.is_streaming()
        was_idle = (not streaming) and self.last_state == "Idle"
        if self.remote is not None:
            # Gravure en cours sur le Compagnon (de ce poste ou d'un autre) : arrêt d'urgence ; sinon reset.
            if streaming or self._remote_status.get("job"):
                self.remote.emergency_stop()
            else:
                self.remote.command("reset")
            if not was_idle:
                self._forget_homing()
            return not was_idle
        if streaming:
            self.streamer.stop()
        self.usb.send_raw_byte(SOFT_RESET)
        if not was_idle:
            self._forget_homing()
        return not was_idle

    # -- sondage de l'état (hors job)

    def start_status_poll(self):
        """Interroge l'état du graveur (« ? ») à intervalles réguliers."""
        self.stop_status_poll()
        self._unresponsive = False
        poll = self._status_poll = StatusPollThread(self.usb)
        poll.status_updated.connect(self.status_updated)
        # `poll` retenu : un signal en file d'un ancien sondage (déconnexion puis reconnexion) est ignoré.
        poll.connection_lost.connect(lambda: self._on_port_lost(poll))
        poll.unresponsive.connect(lambda silent: self._on_unresponsive(poll, silent))
        poll.start()

    def _on_port_lost(self, poll):
        """Port perdu hors job (câble débranché, pilote qui décroche) : on le ferme. Le point de reprise d'un
        job interrompu (EngraverController.resume_point) est gardé."""
        if poll is not self._status_poll:
            return
        log.warning("Connexion : port %s perdu hors job", self.port)
        self.disconnect()
        self._forget_homing()
        self.port_lost.emit()

    def _on_unresponsive(self, poll, silent):
        """Port ouvert mais graveur muet (éteint, carte bloquée), puis de nouveau là : GRBL a redémarré, la
        position est à refaire."""
        if poll is not self._status_poll:
            return
        log.warning("Connexion : le graveur %s", "ne répond plus" if silent else "répond de nouveau")
        self._unresponsive = silent
        if silent:
            self._forget_homing()
        self._refresh_state()
        self.unresponsive_changed.emit(silent)

    def stop_status_poll(self):
        if self._status_poll is not None:
            self._status_poll.stop()
            self._status_poll.wait(1000)
            self._status_poll = None

    def pause_status_poll(self):
        """Pendant un envoi, c'est le thread d'envoi qui interroge l'état (Compagnon : rien à faire, son état
        arrive par le flux d'événements)."""
        if self._status_poll is not None:
            self._status_poll.pause()

    def resume_status_poll(self):
        if self._status_poll is not None:
            self._status_poll.resume()

    # -- envoi d'un job

    def start_stream(self, gcode_text, on_finished, stream_text=None):
        """Lance l'envoi de `gcode_text` (GCodeStreamerThread) ; `stream_text` : ce qui part vraiment vers la
        machine si ce n'est pas `gcode_text` (axe rotatif : G-Code converti ; `last_sent_gcode` garde le
        G-Code à plat, pour « Répéter »).
        `on_finished(fin_propre)` est appelée à la fin. Avancement, état et
        messages passent par les signaux stream_*, status_updated et log.
        None (rien n'est envoyé) si un job ou des commandes sont déjà en cours : deux envois
        mélangeraient leurs lignes dans GRBL."""
        if self.is_busy():
            log.warning("Connexion : job refusé, graveur occupé")
            return None
        if self.remote is not None:
            return self._remote_start_stream(gcode_text, on_finished, stream_text)
        self.last_sent_gcode = gcode_text
        self.streamer = GCodeStreamerThread(self.usb, gcode_text if stream_text is None else stream_text)
        # Branché avant on_finished : quand l'appelant apprend la fin, le graveur est déjà libre.
        self.streamer.finished_signal.connect(self._stream_finished)
        self.streamer.lines_sent.connect(self.stream_lines_sent)
        self.streamer.lines_acked.connect(self.stream_lines_acked)
        self.streamer.progress.connect(self.stream_progress)
        self.streamer.log_signal.connect(self.log)
        self.streamer.status_updated.connect(self.status_updated)
        self.streamer.finished_signal.connect(on_finished)
        self.streamer.connection_lost.connect(self._on_stream_connection_lost)
        self._activity = ms.ACTIVITY_STREAMING
        self._refresh_state()
        self.streamer.start()
        return self.streamer

    def _stream_finished(self, _clean_finish):
        self._activity = None
        self._refresh_state()

    def check_position_after_stream(self):
        """Après un job arrêté sur erreur GRBL : si le reset a eu lieu
        machine encore en mouvement, la position n'est plus fiable (signal
        position_lost). Renvoie True dans ce cas."""
        if self.streamer is not None and getattr(self.streamer, "position_lost", False):
            self._forget_homing()
            return True
        return False

    def _on_stream_connection_lost(self):
        """Coupure USB pendant un job : rouvre le même port en arrière-plan.
        Le job reste arrêté : seule la LIAISON est rétablie, jamais l'envoi
        du G-Code (la position réelle n'est plus fiable)."""
        port = self.port
        if not port:
            return
        self._reconnecting = True
        self._refresh_state()
        self.reconnecting.emit()
        self._reconnect_thread = ReconnectThread(
            self.usb, port, getattr(self.usb, "last_baudrate", 115200))
        self._reconnect_thread.reconnected.connect(self._on_reconnect_result)
        self._reconnect_thread.start()

    def _on_reconnect_result(self, success):
        self._reconnecting = False
        if success:
            self.homed = False
            self.start_status_poll()
        self.connection_changed.emit(self.is_connected())
        self.reconnected.emit(success)

    def shutdown(self):
        """Fermeture de l'application : arrête le sondage (Compagnon : ne suit plus la machine ; une gravure
        en cours continue sur le Compagnon)."""
        if self.remote is not None:
            self._disconnect_remote()
        self.stop_status_poll()

    # -- machine d'un Compagnon

    def _connect_remote(self, port):
        if self.remote_factory is None:
            return False
        try:
            remote = self.remote_factory(port)
            machine = remote.open()
        except (CompagnonError, LookupError) as e:
            log.warning("Connexion : Compagnon %s refusé (%s)", port, e)
            self.log.emit(tr("remote.connect_failed").format(message=e))
            return False
        remote.status.connect(self._on_remote_status)
        remote.position.connect(self._on_remote_position)
        remote.job_progress.connect(self._on_remote_progress)
        remote.job_finished.connect(self._on_remote_finished)
        remote.failed.connect(self.log)
        remote.output.connect(self.log)
        self.remote, self._remote_port = remote, port
        self._remote_status = dict(machine)
        self.homed = bool(machine.get("homed"))
        log.info("Connexion : machine %s du Compagnon ouverte", port)
        self.connection_changed.emit(True)
        return True

    def _disconnect_remote(self, close=True):
        remote, self.remote = self.remote, None
        if close and remote is not None:
            remote.close()
        self._remote_status = {}
        self._remote_found_job = None
        self.homed = False
        self.connection_changed.emit(False)

    def frame_remote(self, paths, power_pct):
        """Cadrage par le Compagnon : tour des tracés `paths` ([(x, y)…] en mm : rectangle, ou tour au plus près
        des pièces), laser à `power_pct` % du S-Max."""
        self.remote.command("frame", {"paths": [[[round(x, 3), round(y, 3)] for x, y in path] for path in paths],
                                      "power_pct": power_pct})

    def point_remote(self, x, y, power_pct):
        """Pointage par le Compagnon : laser à `power_pct` % du S-Max, immobile en (`x`, `y`) ; le Compagnon
        l'éteint lui-même au bout de 30 s (point_off avant)."""
        self.remote.command("point", {"x": round(x, 3), "y": round(y, 3), "power_pct": power_pct})

    def point_off(self):
        """Éteint le laser du pointage (M5) ; False si rien n'est parti (commande encore en cours)."""
        if self.remote is not None:
            self.remote.command("point/off")
            return True
        return self.run_commands("M5")

    def _remote_run_commands(self, commands):
        """Commandes de l'application vers le Compagnon. Une commande connue seule (origine, déverrouillage, zéro,
        JOG) passe par sa route, permise à l'opérateur ; toute autre suite (console, macro)
        passe ligne à ligne par la console du Compagnon, réservée à l'administrateur."""
        commands = [c.strip() for c in (commands if isinstance(commands, list) else [commands]) if c.strip()]
        if len(commands) == 1:
            jog = _JOG_RE.match(commands[0])
            if commands[0] in REMOTE_COMMANDS:
                self.remote.command(REMOTE_COMMANDS[commands[0]])
                return True
            if jog:
                self.remote.command("jog", {"dx": float(jog.group(1)), "dy": float(jog.group(2)),
                                            "speed": int(float(jog.group(3)))})
                return True
        self.remote.console(commands)
        return True

    def _remote_start_stream(self, gcode_text, on_finished, stream_text):
        text = gcode_text if stream_text is None else stream_text
        self.last_sent_gcode = gcode_text
        streamer = self.streamer = RemoteStream(text)
        self._remote_on_finished = on_finished
        self._activity = ms.ACTIVITY_STREAMING
        self._refresh_state()
        self.log.emit(tr("remote.sending").format(lines=len(streamer.lines), port=self.remote.label))
        info = self.remote_upload_info(gcode_text)          # thread de l'interface : capture de l'aperçu 2D
        self.remote.start_job(text, default_file_name(),
                              on_started=lambda job: setattr(streamer, "job_id", job["id"]),
                              on_refused=self._remote_job_refused.emit, **info)
        return streamer

    def _on_remote_job_refused(self, message):
        self.log.emit(message)
        self._finish_remote_stream(False)

    def _finish_remote_stream(self, clean):
        on_finished, self._remote_on_finished = self._remote_on_finished, None
        self._activity = None
        self._refresh_state()
        if on_finished is not None:
            on_finished(clean)

    def _on_remote_status(self, status):
        """État de la machine sur le Compagnon (complet, ou seulement « ne répond pas » pendant une coupure)."""
        if self.remote is None:
            return
        was_unresponsive = bool(self._remote_status.get("unresponsive"))
        self._remote_status = {**self._remote_status, "unresponsive": False, **status}
        if "homed" in status:
            self.homed = bool(status["homed"])
        if not self._remote_status.get("connected"):
            # Machine déconnectée sur le Compagnon (câble débranché là-bas, autre client) : comme un port perdu.
            log.warning("Connexion : machine %s déconnectée sur le Compagnon", self._remote_port)
            self._disconnect_remote(close=False)
            self._forget_homing()
            self.port_lost.emit()
            return
        unresponsive = bool(self._remote_status.get("unresponsive"))
        if unresponsive != was_unresponsive:
            self.unresponsive_changed.emit(unresponsive)
        self._refresh_state()
        self.status_updated.emit(self.last_state or "", *self._remote_position)

    def _on_remote_position(self, x, y, z):
        self._remote_position = (x, y, z)
        self.status_updated.emit(self.last_state or "", x, y, z)

    def _on_remote_progress(self, job):
        streamer = self.streamer
        if self._remote_on_finished is None:
            self._find_remote_job(job)
            return
        if not isinstance(streamer, RemoteStream):
            return
        sent, acked = job.get("sent", 0), job.get("acked", 0)
        if sent > streamer.sent:
            self.stream_lines_sent.emit(streamer.lines[streamer.offset + streamer.sent:streamer.offset + sent])
            streamer.sent = sent
        if acked != streamer.acked:
            streamer.acked = acked
            self.stream_lines_acked.emit(acked)
        self.stream_progress.emit(sent, job.get("total", len(streamer.lines)))

    def _find_remote_job(self, job):
        """Gravure en cours sur le Compagnon, que ce poste ne suit pas : son fichier est téléchargé (une fois) pour
        l'aperçu 2D et le suivi (remote_job_running)."""
        remote = self.remote
        if remote is None or not job.get("file_id") or job.get("id") == self._remote_found_job:
            return
        self._remote_found_job = job.get("id")
        remote.run(lambda: remote.client.file_content(job["file_id"]),
                   on_success=lambda text: self._remote_job_file.emit(job, text))

    def _on_remote_job_file(self, job, text):
        # Déconnecté, gravure finie ou autre envoi lancé pendant le téléchargement : plus rien à suivre.
        if self.remote is None or self._remote_found_job != job.get("id") or self._remote_on_finished is not None:
            return
        self.remote_job_running.emit(job, text, resumed_offset(job, text))

    def follow_remote_job(self, job, text, offset, on_finished):
        """Suit la gravure `job` déjà en cours sur le Compagnon comme un envoi de ce poste : avancement (signaux
        stream_*), pause, arrêt, fin (`on_finished(fin_propre)`). `text` : G-Code de son fichier ; `offset` :
        lignes du fichier avant la première gravée (reprise)."""
        streamer = self.streamer = RemoteStream(text)
        streamer.job_id, streamer.offset = job.get("id"), offset
        self.last_sent_gcode = text
        self._remote_on_finished = on_finished
        self._activity = ms.ACTIVITY_STREAMING
        self._refresh_state()
        self.log.emit(tr("remote.following").format(name=job.get("name", ""), port=self.remote.label))
        self._on_remote_progress(job)                 # lignes déjà gravées : tout de suite dans l'aperçu

    def _on_remote_finished(self, record):
        if record.get("id") == self._remote_found_job:
            self._remote_found_job = None             # finie avant la fin du téléchargement : rien à suivre
        streamer = self.streamer
        if not isinstance(streamer, RemoteStream) or self._remote_on_finished is None:
            return
        if streamer.job_id is not None and record.get("id") != streamer.job_id:
            return                                    # fin d'une autre gravure (relue après une coupure)
        if record.get("acked", 0) > streamer.acked:
            self.stream_lines_acked.emit(record["acked"])
        self._finish_remote_stream(streamer.apply_record(record))
