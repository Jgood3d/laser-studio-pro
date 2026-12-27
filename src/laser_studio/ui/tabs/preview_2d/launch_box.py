"""Launch block, at the head of the "Engrave" column: a big button whose text says what comes next, a sentence which
explains the step, a small button to run without framing or to skip homing (controllers/launch.py), and the
problem which stopped the computation, with a button to the place where it is solved
(JobController.problem_changed).

    box = LaunchBox()
    box.set_step("frame")                         # step of models/launch_step.py
    box.run_requested.connect(...)                # big button
    box.skip_requested.connect(...)               # "Run without framing"
    box.skip_home_requested.connect(...)          # "Skip homing"
    box.skip_resume_requested.connect(...)        # "Abandon the resume"
    box.set_resume_pending(True)                  # note: an interrupted job will be offered next
    box.set_resume_second(True)                   # settings changed since the stop: resume as second button
    box.resume_requested.connect(...)             # this second button "Resume the job"
    box.set_problem(text, "grbl")                 # problem of the computation; ("", "") clears it
    box.set_auto("computing")                     # automatic computation (models/auto_state.py)
    box.cancel_requested.connect(...)             # "Cancel" (the computation)
    box.compute_requested.connect(...)            # "Compute the G-Code"
    box.go_requested.connect(...)                 # button of the problem: "prepare", "layers" or "grbl"
"""
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtWidgets import QGroupBox, QLabel, QPushButton, QVBoxLayout

from laser_studio.i18n import tr
from laser_studio.models import auto_state as au
from laser_studio.models import launch_step as ls

# A button that changes role stays inactive for that time: a double click, or a click just as a computation ends by
# itself, does not trigger the next action (frame, start…). Except "Pause", which must respond right away.
LAUNCH_GUARD_MS = 800

# Where to fix a computation problem: title of the page opened by the problem's button.
PROBLEM_TARGETS = {"prepare": "ui.tab_vector_editor", "layers": "tab.layers", "grbl": "tab.grbl_config"}


class LaunchBox(QGroupBox):
    """Signals: run_requested() (big button), skip_requested() ("Run without framing"), skip_home_requested() ("Skip
    homing"), resume_requested() ("Resume the job" as second button), go_requested(target) (button of the
    problem), cancel_requested() and compute_requested() (automatic computation). A button which changes role is
    inactive during LAUNCH_GUARD_MS.
    """

    run_requested = pyqtSignal()
    skip_requested = pyqtSignal()
    skip_home_requested = pyqtSignal()
    skip_resume_requested = pyqtSignal()
    resume_requested = pyqtSignal()
    go_requested = pyqtSignal(str)
    cancel_requested = pyqtSignal()
    compute_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(tr("launch.box"), parent)
        self.step = None
        self.resume_pending = False
        self.button = QPushButton()
        self.button.setProperty("role", "primary")            # main button of the theme
        self.button.setMinimumHeight(44)
        self.button.clicked.connect(self.run_requested)
        self.hint = QLabel()
        self.hint.setWordWrap(True)
        self.hint.setStyleSheet("color: palette(placeholder-text);")
        self.skip_button = QPushButton(tr("launch.skip"))
        self.skip_button.setToolTip(tr("launch.skip_tip"))
        self.skip_button.clicked.connect(self.skip_requested)
        self.skip_home_button = QPushButton(tr("launch.skip_home"))
        self.skip_home_button.setToolTip(tr("launch.skip_home_tip"))
        self.skip_home_button.clicked.connect(self.skip_home_requested)
        self.skip_resume_button = QPushButton(tr("launch.skip_resume"))
        self.skip_resume_button.setToolTip(tr("launch.skip_resume_tip"))
        self.skip_resume_button.clicked.connect(self.skip_resume_requested)
        self.resume_note = QLabel(tr("launch.resume_pending"))
        self.resume_note.setWordWrap(True)
        self.resume_note.hide()
        self.resume_button = QPushButton(tr("launch.resume_job"))
        self.resume_button.setToolTip(tr("launch.resume_outdated_tip"))
        self.resume_button.clicked.connect(self.resume_requested)
        self.resume_button.hide()
        self.resume_outdated_note = QLabel(tr("launch.resume_outdated"))
        self.resume_outdated_note.setWordWrap(True)
        self.resume_outdated_note.hide()
        self.auto_state = au.NONE
        self.auto_note = QLabel()
        self.auto_note.setWordWrap(True)
        self.auto_button = QPushButton()                       # "Annuler" (cancel) or "Calculer le G-Code" (compute)
        self.auto_button.clicked.connect(lambda: (
            self.cancel_requested if self.auto_state == au.COMPUTING else self.compute_requested).emit())
        self.problem = QLabel()
        self.problem.setWordWrap(True)
        self.problem.setStyleSheet("color: #e5533d;")   # readable on light as on dark
        self.problem.hide()
        self.problem_button = QPushButton()
        self.problem_button.hide()
        self.problem_button.clicked.connect(lambda: self.go_requested.emit(self._target))
        self._target = ""
        self._guard = QTimer(self)
        self._guard.setSingleShot(True)
        self._guard.setInterval(LAUNCH_GUARD_MS)
        self._guard.timeout.connect(self._end_guard)
        self._auto_guard = QTimer(self)
        self._auto_guard.setSingleShot(True)
        self._auto_guard.setInterval(LAUNCH_GUARD_MS)
        self._auto_guard.timeout.connect(self._end_auto_guard)
        layout = QVBoxLayout(self)
        layout.addWidget(self.button)
        layout.addWidget(self.skip_button, alignment=Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(self.skip_home_button, alignment=Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(self.skip_resume_button, alignment=Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(self.hint)
        layout.addWidget(self.auto_note)
        layout.addWidget(self.auto_button, alignment=Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(self.resume_note)
        layout.addWidget(self.resume_outdated_note)
        layout.addWidget(self.resume_button, alignment=Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(self.problem)
        layout.addWidget(self.problem_button, alignment=Qt.AlignmentFlag.AlignLeft)
        self._show_auto()

    def set_step(self, step):
        """Label, explanation and buttons of the step `step` (models/launch_step.py).

        Args:
            step: step of models/launch_step.py.
        """
        previous, self.step = self.step, step
        self.button.setText(tr(f"launch.{step}"))
        self.hint.setText(tr(f"launch.hint.{step}"))
        self.skip_button.setVisible(step == ls.FRAME)
        self._show_resume_state()
        self.skip_resume_button.setVisible(step == ls.RESUME_JOB)
        self._show_auto()
        if previous == step:
            return
        # First display: nothing could have been clicked yet, unless the button starts the engraving.
        guarded = step != ls.PAUSE and (previous is not None or step in (ls.LAUNCH, ls.RESUME_JOB))
        self._end_guard()
        self._guard.stop()
        if guarded:
            self.button.setEnabled(False)
            self.skip_button.setEnabled(False)
            self._guard.start()

    def _end_guard(self):
        self.button.setEnabled(self.step not in ls.WAITING)
        self.skip_button.setEnabled(True)

    def _end_auto_guard(self):
        self.auto_button.setEnabled(True)
        self._show_auto()

    def set_auto(self, state):
        """State of the automatic computation (models/auto_state.py): a sentence, and "Cancel" during the
        computation or "Compute the G-Code" when it has not started (cancelled, question).

        Args:
            state: state of models/auto_state.py, "" or None for none.
        """
        self.auto_state = state
        if state:
            self.auto_note.setText("" if state == au.QUESTION else tr(f"launch.auto.{state}"))
            self.auto_button.setText(tr("launch.auto.cancel" if state == au.COMPUTING else "launch.compute"))
            self.auto_button.setEnabled(False)
            self._auto_guard.start()
        self._show_auto()

    def _show_auto(self):
        """Nothing twice: the sentence and the button hide when the displayed step already says the same thing. A
        computation only appears after LAUNCH_GUARD_MS: almost all are over before, the block would blink for
        nothing.
        """
        state = self.auto_state
        if state == au.COMPUTING and self._auto_guard.isActive():
            state = au.NONE
        said = {au.COMPUTING: ls.COMPUTING, au.EMPTY: ls.EMPTY}.get(state)
        self.auto_note.setVisible(state not in (au.NONE, au.QUESTION) and (said is None or said != self.step))
        self.auto_button.setVisible(state == au.COMPUTING or (
            state in (au.CANCELLED, au.QUESTION) and self.step not in (ls.COMPUTE, ls.RECOMPUTE)))

    def set_resume_pending(self, pending):
        """An interrupted job will be offered for resume after the displayed step: a note says so, and "Skip homing"
        disappears (resuming without homing would engrave the end of the job offset).

        Args:
            pending: True if an interrupted job will be offered for resume.
        """
        self.resume_pending = bool(pending)
        self._show_resume_state()

    def set_resume_second(self, shown):
        """Settings changed since a job stopped: the big button leads a new engraving, and "Resume the job" (the
        G-Code as it was sent) is still offered as second button, with a sentence saying so.

        Args:
            shown: True to offer "Resume the job" as second button.
        """
        self.resume_button.setVisible(bool(shown))
        self.resume_outdated_note.setVisible(bool(shown))

    def _show_resume_state(self):
        home = self.step == ls.HOME
        self.skip_home_button.setVisible(home and not self.resume_pending)
        self.resume_note.setText(tr("launch.resume_pending_home" if home else "launch.resume_pending"))
        self.resume_note.setVisible(self.resume_pending)

    def set_problem(self, text, target=""):
        """Problem which stopped the computation (`text` empty: none), and button to `target` (PROBLEM_TARGETS).

        Args:
            text: problem that stopped the computation, "" for none.
            target: key of PROBLEM_TARGETS for the button, "" for none.
        """
        self._target = target
        self.problem.setText(text)
        self.problem.setVisible(bool(text))
        self.problem_button.setVisible(bool(text) and target in PROBLEM_TARGETS)
        if target in PROBLEM_TARGETS:
            self.problem_button.setText(tr("launch.go_to").format(name=tr(PROBLEM_TARGETS[target])))
