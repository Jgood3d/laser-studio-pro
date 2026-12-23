"""Bloc de lancement de « Graver » : un seul bouton dont le texte dit la suite (Connecter, Origine, Calculer,
Cadrer, Lancer, Pause / Reprendre, Déverrouiller), d'après l'état du graveur. Il n'envoie rien de lui-même :
chaque étape appelle ce qu'appellent déjà les boutons du panneau du bas (EngraverController), avec les mêmes
confirmations de sécurité.

    launch = LaunchController(connection, engraver, job, placement, current_gcode=console.gcode,
                              generate=window.generate_current)
    launch.changed.connect(box.set_step)          # étape (models/launch_step.py)
    box.run_requested.connect(launch.run)
    box.skip_requested.connect(launch.launch_without_framing)
    box.skip_home_requested.connect(launch.skip_homing)
    box.skip_resume_requested.connect(launch.decline_resume)
    launch.resume_pending.connect(box.set_resume_pending)   # job interrompu, proposé après l'étape affichée
    launch.resume_second.connect(box.set_resume_second)     # réglages changés depuis : reprise en second bouton
    box.resume_requested.connect(launch.resume_outdated_job)
"""
from PyQt6.QtCore import QObject, pyqtSignal

from laser_studio.core.debug_log import get_logger
from laser_studio.models import launch_step as ls
from laser_studio.models import machine_state as ms

log = get_logger()


class LaunchController(QObject):
    """`connection` : MachineConnection ; `engraver` : EngraverController ; `job` : JobController ; `placement` :
    JobPlacement ; `current_gcode()` : G-Code affiché ; `generate()` : « Générer le G-Code » ; `is_empty()` : le
    dessin est vide.

    « Passer l'origine » (skip_homing) vaut jusqu'à la déconnexion, une alarme ou une perte de position.
    Le cadrage compte jusqu'au prochain G-Code, au prochain changement de position du job ou à la perte de la
    connexion ou de la position : ensuite, le bouton redemande « Cadrer ».

    Un job interrompu se reprend toujours avec SON G-Code, tel qu'il est parti (la ligne du point d'arrêt n'aurait
    plus la même place dans un G-Code recalculé). Si les réglages ont changé depuis (resume_outdated), le bouton
    mène une nouvelle gravure et la reprise reste proposée à côté.

    Signaux : changed(étape) ; resume_pending(bool) : un job interrompu sera proposé après l'étape affichée ;
    resume_second(bool) : « Reprendre le job » proposé en second bouton (réglages changés depuis l'arrêt)."""

    changed = pyqtSignal(str)
    resume_pending = pyqtSignal(bool)
    resume_second = pyqtSignal(bool)

    def __init__(self, connection, engraver, job, placement, *, current_gcode, generate, is_empty=lambda: False,
                 parent=None):
        super().__init__(parent)
        self.connection = connection
        self.engraver = engraver
        self.job = job
        self._current_gcode = current_gcode
        self._generate = generate
        self._is_empty = is_empty
        self.framed = False
        self.computing = False
        # « Passer l'origine » : vaut jusqu'à la déconnexion, une alarme ou une perte de position ; jamais enregistré.
        self.homing_skipped = False
        # « Abandonner la reprise » : le bloc ne propose plus le job interrompu (F8 le peut encore), jusqu'à la
        # prochaine interruption. Le point de reprise lui-même n'est pas oublié : rien ne permet de l'oublier.
        self.resume_declined = False
        self._step = None
        self._pending = False
        self._second = False
        job.started.connect(lambda: self._set_computing(True))
        for signal in (job.generated, job.failed, job.stopped, job.cleared):
            signal.connect(lambda *_args: self._set_computing(False))
        for signal in (job.generated, job.imported, job.cleared, engraver.gcode_restored, placement.changed,
                       connection.connection_changed, connection.position_lost, engraver.disconnected):
            signal.connect(self.forget_framing)
        for signal in (connection.connection_changed, connection.position_lost, engraver.disconnected):
            signal.connect(self.forget_homing_skip)
        engraver.resume_available.connect(self._resume_available)
        job.gcode_stale_changed.connect(lambda stale: self.forget_framing() if stale else self.refresh())
        # L'état GRBL (pause, homing fait) arrive avec chaque réponse au sondage.
        for signal in (connection.state_changed, connection.status_updated):
            signal.connect(self.refresh)
        self.refresh()

    @property
    def step(self):
        """Étape actuelle (models/launch_step.py)."""
        return self._step

    def _compute_step(self):
        connection = self.connection
        gcode = self._current_gcode()
        return ls.launch_step(
            connection.state,
            # Reprise : l'origine ne se passe pas, la fin du job serait gravée décalée ; et dans le doute ($$ pas
            # encore lu : None), elle est exigée.
            homing_needed=self._homing_needed(),
            has_gcode=bool(gcode.strip()),
            stale=self.job.is_stale(gcode),
            computing=self.computing,
            framed=self.framed,
            hold=(connection.last_state or "").startswith("Hold"),
            resume=self.resume_wanted(), empty=self._is_empty(), resume_outdated=self.resume_outdated())

    def _homing_needed(self):
        if self.connection.homed:
            return False
        if self._resume_first():
            return self.engraver.homing_supported is not False
        return self.engraver.homing_supported is True and not self.homing_skipped

    def resume_wanted(self):
        """Un job interrompu à proposer : point de reprise d'EngraverController (celui de F8), pas refusé ici."""
        return self.engraver.resume_point is not None and not self.resume_declined

    def resume_outdated(self):
        """Vrai si les réglages ont changé depuis l'envoi du job interrompu (USB) : son G-Code n'est plus celui du
        dessin à jour."""
        point = self.engraver.resume_point
        return isinstance(point, tuple) and self.job.is_stale(point[0])

    def _resume_first(self):
        """La reprise passe avant une nouvelle gravure : un job interrompu attend, réglages inchangés depuis."""
        return self.resume_wanted() and not self.resume_outdated()

    def _second_resume(self, step):
        return ls.second_resume(step, resume=self.resume_wanted(), resume_outdated=self.resume_outdated())

    def _resume_available(self, available):
        if available:
            self.resume_declined = False                  # nouvelle interruption : de nouveau proposée
            self.homing_skipped = False                   # origine passée avant l'incident : redemandée
        self.refresh()

    def refresh(self, *_args):
        if self.homing_skipped and self.connection.state == ms.ALARM:
            self.homing_skipped = False                   # alarme : l'origine est de nouveau demandée
        step = self._compute_step()
        if step != self._step:
            self._step = step
            self.changed.emit(step)
        pending = self._resume_first() and step not in (ls.RESUME_JOB, ls.PAUSE, ls.RESUME)
        if pending != self._pending:
            self._pending = pending
            self.resume_pending.emit(pending)
        second = self._second_resume(step)
        if second != self._second:
            self._second = second
            self.resume_second.emit(second)

    def _set_computing(self, computing):
        self.computing = computing
        self.refresh()

    def forget_homing_skip(self, *_args):
        self.homing_skipped = False
        self.refresh()

    def skip_homing(self):
        """Petit bouton « Passer l'origine » : rien n'est envoyé au graveur, le bouton passe à l'étape suivante ;
        seulement si l'étape affichée et l'étape réelle sont « Origine », et jamais pendant une reprise."""
        if self._step == ls.HOME and self._compute_step() == ls.HOME and not self._resume_first():
            self.homing_skipped = True
        self.refresh()

    def decline_resume(self):
        """Petit bouton « Abandonner la reprise » : retour au parcours normal ; seulement si l'étape affichée et
        l'étape réelle sont « Reprendre le job »."""
        if self._step == ls.RESUME_JOB and self._compute_step() == ls.RESUME_JOB:
            self.resume_declined = True
        self.refresh()

    def resume_outdated_job(self):
        """Second bouton « Reprendre le job » (réglages changés depuis l'arrêt) : la reprise F8, avec le G-Code tel
        qu'il est parti et ses confirmations ; seulement si ce bouton est toujours proposé."""
        if self._second and self._second_resume(self._compute_step()):
            self.engraver.resume()
        self.refresh()

    def forget_framing(self, *_args):
        self.framed = False
        self.refresh()

    def note_framed(self, *_args):
        """Un cadrage vient d'être demandé (ce bloc, le panneau du bas ou la barre d'outils) : compté s'il a pu
        partir."""
        if self.connection.can(ms.JOG):
            self.framed = True
        self.refresh()

    def run(self):
        """Clic sur le bouton : l'action de l'étape AFFICHÉE, celle des boutons existants. Si l'étape a changé
        entre l'affichage et le clic (gravure finie pendant un clic sur « Pause », calcul fini…), rien ne part :
        le bouton est seulement mis à jour, un clic ne fait jamais autre chose que ce qu'il annonçait."""
        step, engraver = self._step, self.engraver
        if self._compute_step() != step:
            self.refresh()
            return
        if step in (ls.CONNECT, ls.DISCONNECT):
            engraver.toggle_connection()
        elif step == ls.HOME:
            engraver.home()
        elif step in (ls.COMPUTE, ls.RECOMPUTE):
            self._generate()
        elif step == ls.FRAME:
            can_frame = self.connection.can(ms.JOG)
            engraver.frame()
            self.framed = self.framed or can_frame
        elif step == ls.LAUNCH:
            engraver.send_job()
        elif step == ls.PAUSE:
            engraver.pause()
        elif step in (ls.RESUME, ls.RESUME_JOB):
            engraver.resume()                             # F8 : reprise après pause, ou du job interrompu
        elif step == ls.UNLOCK:
            engraver.unlock()
        self.refresh()

    def pause_or_resume(self, wanted):
        """Bouton Pause / Reprendre de l'en-tête (controllers/pause_all.py), sans délai de changement de rôle : ne fait
        QUE `wanted` (ls.PAUSE : mettre en pause ; ls.RESUME : sortir de pause, jamais la reprise d'un job
        interrompu), et seulement si l'étape recalculée au clic est celle-là. Sinon (cadrer, lancer, origine…) :
        rien, noté au journal."""
        step = self._compute_step()
        if step == wanted == ls.PAUSE:
            self.engraver.pause()
        elif step == wanted == ls.RESUME:
            self.engraver.resume_realtime()
        else:
            log.info("Lancement : %s de l'en-tête sans effet sur le panneau (étape %s)", wanted, step)
        self.refresh()

    def launch_without_framing(self):
        """Petit bouton « Lancer sans cadrer » : l'envoi, avec la même confirmation ; seulement si l'étape affichée
        et l'étape réelle sont « Cadrer » ou « Lancer »."""
        if self._step in (ls.FRAME, ls.LAUNCH) and self._compute_step() in (ls.FRAME, ls.LAUNCH):
            self.engraver.send_job()
        self.refresh()
