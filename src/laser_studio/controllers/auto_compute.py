"""Automatic G-Code computation: when "Graver" (engrave) is shown and the G-Code of the drawing is missing or no
longer matches the settings, the computation starts by itself. It only computes: nothing is ever sent to the
engraver.

It starts when "Graver" opens, then a short moment after each change (AUTO_DELAY_MS, so as not to compute at
every notch of a setting). It does not start during an engraving (this computer is sending its lines), during
another computation, on an already displayed problem, or after "Annuler" (cancel) until the next change. An
interrupted job waiting to be resumed does not block it: the resume keeps the G-Code as it left
(controllers/launch.py). It starts whatever its duration, with "Annuler" in the launch block. An imported or hand
edited G-Code is never replaced (JobController.needs_calculation).

    auto = AutoComputeController(job, current_gcode=console.gcode, visible=tab.isVisible, burning=...)
    auto.changed.connect(box.set_auto)                     # state, for the launch block
    main_tabs.currentChanged.connect(auto.wake)
    box.cancel_requested.connect(auto.cancel)
"""
from PyQt6.QtCore import QObject, QTimer, pyqtSignal

from laser_studio.models import auto_state as au

AUTO_DELAY_MS = 600


class AutoComputeController(QObject):
    """`job`: JobController; `current_gcode()`: G-Code of the console; `visible()`: "Graver" is shown; `burning()`:
    this computer is sending an engraving.

    Signal changed(state): states of models/auto_state.py.
    """

    changed = pyqtSignal(str)

    def __init__(self, job, *, current_gcode, visible, burning=lambda: False, parent=None):
        super().__init__(parent)
        self.job = job
        self._current_gcode = current_gcode
        self._visible = visible
        self._burning = burning
        self._refused = au.NONE            # pourquoi le calcul n'est pas parti : CANCELLED, QUESTION ou EMPTY
        self.state = au.NONE
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._run)
        job.settings_changed.connect(self._settings_changed)
        job.cleared.connect(self._settings_changed)
        job.started.connect(self._started)
        for signal in (job.generated, job.failed, job.stopped, job.imported, job.problem_changed):
            signal.connect(self.refresh)

    def _settings_changed(self):
        self._refused = au.NONE
        self._timer.start(AUTO_DELAY_MS)
        self.refresh()

    def _started(self):
        self._refused = au.NONE
        self.refresh()

    def wake(self, *_args):
        """"Graver" has just opened, or an engraving has just finished: compute right away, if needed. A recent
        change keeps its delay.

        Args:
            _args: arguments of the signal, ignored.
        """
        if not self._timer.isActive():
            self._timer.start(0)

    def cancel(self):
        """"Annuler" (cancel): the computation does not start again by itself before the next change."""
        self._refused = au.CANCELLED
        self.job.cancel()
        self.refresh()

    def console_edited(self):
        """G-Code edited by hand during an automatic computation: it wins, the computation is stopped."""
        if self.job.automatic and self.job.running:
            self.job.cancel()

    def _compute_state(self):
        if self.job.running:
            return au.COMPUTING
        if self.job.computing or not self.job.needs_calculation(self._current_gcode()):
            return au.NONE
        if self._burning():
            return au.BURNING
        if self._refused == au.QUESTION and not self.job.problem[0]:
            return au.CANCELLED            # posée par un calcul demandé, l'utilisateur a renoncé
        return self._refused

    def refresh(self, *_args):
        """Recompute the state and emit changed if it differs.

        Args:
            _args: arguments of the signal, ignored.
        """
        state = self._compute_state()
        if state != self.state:
            self.state = state
            self.changed.emit(state)

    def _run(self):
        job = self.job
        if self._visible() and not (job.computing or job.problem[0]) \
                and self._compute_state() == au.NONE and job.needs_calculation(self._current_gcode()):
            if job.is_empty():
                self._refused = au.EMPTY
            elif not job.generate(auto=True):
                self._refused = au.QUESTION if job.asking else au.NONE
        self.refresh()
