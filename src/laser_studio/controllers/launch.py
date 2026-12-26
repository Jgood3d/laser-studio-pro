"""Launch block of "Graver" (engrave): a single button whose text says what comes next (Connect, Homing, Compute,
Frame, Launch, Pause / Resume, Unlock), according to the engraver state. It sends nothing by itself: each step
calls what the buttons of the bottom panel already call (EngraverController), with the same safety confirmations.

    launch = LaunchController(connection, engraver, job, placement, current_gcode=console.gcode,
                              generate=window.generate_current)
    launch.changed.connect(box.set_step)          # step (models/launch_step.py)
    box.run_requested.connect(launch.run)
    box.skip_requested.connect(launch.launch_without_framing)
    box.skip_home_requested.connect(launch.skip_homing)
    box.skip_resume_requested.connect(launch.decline_resume)
    launch.resume_pending.connect(box.set_resume_pending)   # interrupted job, offered after the shown step
    launch.resume_second.connect(box.set_resume_second)     # settings changed since: resume as second button
    box.resume_requested.connect(launch.resume_outdated_job)
"""
from PyQt6.QtCore import QObject, pyqtSignal

from laser_studio.core.debug_log import get_logger
from laser_studio.models import launch_step as ls
from laser_studio.models import machine_state as ms

log = get_logger()


class LaunchController(QObject):
    """`connection`: MachineConnection; `engraver`: EngraverController; `job`: JobController; `placement`:
    JobPlacement; `current_gcode()`: displayed G-Code; `generate()`: "Générer le G-Code" (generate the G-Code);
    `is_empty()`: the drawing is empty.

    "Passer l'origine" (skip homing, skip_homing) holds until disconnection, an alarm or a loss of position. The
    framing counts until the next G-Code, the next change of job position or the loss of the connection or of the
    position: then the button asks to "Cadrer" (frame) again.

    An interrupted job is always resumed with ITS G-Code, as it was sent (the line of the stop point would no
    longer have the same place in a recomputed G-Code). If the settings changed since (resume_outdated), the
    button leads a new engraving and the resume stays offered beside it.

    Signals: changed(step); resume_pending(bool): an interrupted job will be offered after the shown step;
    resume_second(bool): "Reprendre le job" (resume the job) offered as second button (settings changed since the
    stop).
    """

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
        """Current step (models/launch_step.py)."""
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
        """An interrupted job to offer: resume point of EngraverController (that of F8), not declined here.

        Returns:
            True if a resume must be offered.
        """
        return self.engraver.resume_point is not None and not self.resume_declined

    def resume_outdated(self):
        """True if the settings changed since the interrupted job was sent (USB): its G-Code is no longer that of
        the up to date drawing.

        Returns:
            True if the G-Code of the resume point is stale.
        """
        point = self.engraver.resume_point
        return isinstance(point, tuple) and self.job.is_stale(point[0])

    def _resume_first(self):
        """The resume comes before a new engraving: an interrupted job waits, settings unchanged since."""
        return self.resume_wanted() and not self.resume_outdated()

    def _second_resume(self, step):
        return ls.second_resume(step, resume=self.resume_wanted(), resume_outdated=self.resume_outdated())

    def _resume_available(self, available):
        if available:
            self.resume_declined = False                  # nouvelle interruption : de nouveau proposée
            self.homing_skipped = False                   # origine passée avant l'incident : redemandée
        self.refresh()

    def refresh(self, *_args):
        """Recompute the step and emit changed, as well as the resume signals, if something differs.

        Args:
            _args: arguments of the signal, ignored.
        """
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
        """Ask for homing again (lost connection or position).

        Args:
            _args: arguments of the signal, ignored.
        """
        self.homing_skipped = False
        self.refresh()

    def skip_homing(self):
        """Small "Passer l'origine" (skip homing) button: nothing is sent to the engraver, the button moves to the
        next step; only if the shown step and the real step are "Origine" (homing), and never during a resume.
        """
        if self._step == ls.HOME and self._compute_step() == ls.HOME and not self._resume_first():
            self.homing_skipped = True
        self.refresh()

    def decline_resume(self):
        """Small "Abandonner la reprise" (give up the resume) button: back to the normal course; only if the shown
        step and the real step are "Reprendre le job" (resume the job).
        """
        if self._step == ls.RESUME_JOB and self._compute_step() == ls.RESUME_JOB:
            self.resume_declined = True
        self.refresh()

    def resume_outdated_job(self):
        """Second button "Reprendre le job" (resume the job; settings changed since the stop): the F8 resume, with
        the G-Code as it was sent and its confirmations; only if this button is still offered.
        """
        if self._second and self._second_resume(self._compute_step()):
            self.engraver.resume()
        self.refresh()

    def forget_framing(self, *_args):
        """The framing is no longer valid: ask for it again.

        Args:
            _args: arguments of the signal, ignored.
        """
        self.framed = False
        self.refresh()

    def note_framed(self, *_args):
        """A framing has just been asked (this block, the bottom panel or the toolbar): counted if it could be sent.

        Args:
            _args: arguments of the signal, ignored.
        """
        if self.connection.can(ms.JOG):
            self.framed = True
        self.refresh()

    def run(self):
        """Click on the button: the action of the DISPLAYED step, that of the existing buttons. If the step changed
        between display and click (engraving finished during a click on "Pause", computation finished…), nothing
        is sent: the button is only updated, a click never does anything else than what it announced.
        """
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
        """Pause / Resume button of the header (controllers/pause_all.py), without role change delay: does ONLY
        `wanted` (ls.PAUSE: pause; ls.RESUME: leave pause, never the resume of an interrupted job), and only if
        the step recomputed at click is that one. Otherwise (frame, launch, homing…): nothing, noted in the log.

        Args:
            wanted: `ls.PAUSE` or `ls.RESUME`.
        """
        step = self._compute_step()
        if step == wanted == ls.PAUSE:
            self.engraver.pause()
        elif step == wanted == ls.RESUME:
            self.engraver.resume_realtime()
        else:
            log.info("Lancement : %s de l'en-tête sans effet sur le panneau (étape %s)", wanted, step)
        self.refresh()

    def launch_without_framing(self):
        """Small "Lancer sans cadrer" (launch without framing) button: the sending, with the same confirmation; only
        if the shown step and the real step are "Cadrer" (frame) or "Lancer" (launch).
        """
        if self._step in (ls.FRAME, ls.LAUNCH) and self._compute_step() in (ls.FRAME, ls.LAUNCH):
            self.engraver.send_job()
        self.refresh()
