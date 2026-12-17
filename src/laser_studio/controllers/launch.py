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
"""
from PyQt6.QtCore import QObject, pyqtSignal

from laser_studio.models import launch_step as ls
from laser_studio.models import machine_state as ms


class LaunchController(QObject):
    """`connection` : MachineConnection ; `engraver` : EngraverController ; `job` : JobController ; `placement` :
    JobPlacement ; `current_gcode()` : G-Code affiché ; `generate()` : « Générer le G-Code ».

    « Passer l'origine » (skip_homing) vaut jusqu'à la déconnexion, une alarme ou une perte de position.
    Le cadrage compte jusqu'au prochain G-Code, au prochain changement de position du job ou à la perte de la
    connexion ou de la position : ensuite, le bouton redemande « Cadrer ». Signal changed(étape)."""

    changed = pyqtSignal(str)

    def __init__(self, connection, engraver, job, placement, *, current_gcode, generate, parent=None):
        super().__init__(parent)
        self.connection = connection
        self.engraver = engraver
        self.job = job
        self._current_gcode = current_gcode
        self._generate = generate
        self.framed = False
        self.computing = False
        # « Passer l'origine » : vaut jusqu'à la déconnexion, une alarme ou une perte de position ; jamais enregistré.
        self.homing_skipped = False
        self._step = None
        job.started.connect(lambda: self._set_computing(True))
        for signal in (job.generated, job.failed, job.cleared):
            signal.connect(lambda *_args: self._set_computing(False))
        for signal in (job.generated, job.imported, job.cleared, engraver.gcode_restored, placement.changed,
                       connection.connection_changed, connection.position_lost, engraver.disconnected):
            signal.connect(self.forget_framing)
        for signal in (connection.connection_changed, connection.position_lost, engraver.disconnected):
            signal.connect(self.forget_homing_skip)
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
            homing_needed=(self.engraver.homing_supported is True and not connection.homed
                           and not self.homing_skipped),
            has_gcode=bool(gcode.strip()),
            stale=self.job.is_stale(gcode),
            computing=self.computing,
            framed=self.framed,
            hold=(connection.last_state or "").startswith("Hold"))

    def refresh(self, *_args):
        if self.homing_skipped and self.connection.state == ms.ALARM:
            self.homing_skipped = False                   # alarme : l'origine est de nouveau demandée
        step = self._compute_step()
        if step != self._step:
            self._step = step
            self.changed.emit(step)

    def _set_computing(self, computing):
        self.computing = computing
        self.refresh()

    def forget_homing_skip(self, *_args):
        self.homing_skipped = False
        self.refresh()

    def skip_homing(self):
        """Petit bouton « Passer l'origine » : rien n'est envoyé au graveur, le bouton passe à l'étape suivante ;
        seulement si l'étape affichée et l'étape réelle sont « Origine »."""
        if self._step == ls.HOME and self._compute_step() == ls.HOME:
            self.homing_skipped = True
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
        elif step == ls.RESUME:
            engraver.resume()
        elif step == ls.UNLOCK:
            engraver.unlock()
        self.refresh()

    def launch_without_framing(self):
        """Petit bouton « Lancer sans cadrer » : l'envoi, avec la même confirmation ; seulement si l'étape affichée
        et l'étape réelle sont « Cadrer » ou « Lancer »."""
        if self._step in (ls.FRAME, ls.LAUNCH) and self._compute_step() in (ls.FRAME, ls.LAUNCH):
            self.engraver.send_job()
        self.refresh()
