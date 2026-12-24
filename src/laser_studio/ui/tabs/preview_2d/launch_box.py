"""Bloc de lancement, en tête de la colonne de « Graver » : un gros bouton dont le texte dit la suite, une
phrase qui explique l'étape, un petit bouton pour lancer sans cadrer ou passer l'origine (controllers/launch.py),
et le problème qui a arrêté le calcul, avec un bouton vers l'endroit où le régler (JobController.problem_changed).

    box = LaunchBox()
    box.set_step("frame")                         # étape de models/launch_step.py
    box.run_requested.connect(...)                # gros bouton
    box.skip_requested.connect(...)               # « Lancer sans cadrer »
    box.skip_home_requested.connect(...)          # « Passer l'origine »
    box.skip_resume_requested.connect(...)        # « Abandonner la reprise »
    box.set_resume_pending(True)                  # note : un job interrompu sera proposé ensuite
    box.set_resume_second(True)                   # réglages changés depuis l'arrêt : reprise en second bouton
    box.resume_requested.connect(...)             # ce second bouton « Reprendre le job »
    box.set_problem(text, "grbl")                 # problème du calcul ; ("", "") l'efface
    box.set_auto("long", 24.0)                    # calcul automatique (models/auto_state.py), durée estimée
    box.cancel_requested.connect(...)             # « Annuler » (le calcul)
    box.compute_requested.connect(...)            # « Calculer le G-Code »
    box.go_requested.connect(...)                 # bouton du problème : "prepare", "layers" ou "grbl"
"""
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtWidgets import QGroupBox, QLabel, QPushButton, QVBoxLayout

from laser_studio.i18n import tr
from laser_studio.i18n.durations import duration_text
from laser_studio.models import auto_state as au
from laser_studio.models import launch_step as ls

# Un bouton qui change de rôle reste inactif ce temps-là : un double clic, ou un clic au moment où un calcul finit tout
# seul, ne fait pas l'action suivante (cadrer, lancer…). Sauf « Pause », qui doit répondre tout de suite.
LAUNCH_GUARD_MS = 800

# Où régler un problème du calcul : titre de la page ouverte par le bouton du problème.
PROBLEM_TARGETS = {"prepare": "ui.tab_vector_editor", "layers": "tab.layers", "grbl": "tab.grbl_config"}


class LaunchBox(QGroupBox):
    """Signaux : run_requested() (gros bouton), skip_requested() (« Lancer sans cadrer »), skip_home_requested()
    (« Passer l'origine »), resume_requested() (« Reprendre le job » en second bouton), go_requested(cible) (bouton
    du problème), cancel_requested() et compute_requested() (calcul automatique). Un bouton qui change de rôle est
    inactif pendant LAUNCH_GUARD_MS."""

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
        self.button.setProperty("role", "primary")            # bouton principal du thème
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
        self.auto_button = QPushButton()                       # « Annuler » ou « Calculer le G-Code »
        self.auto_button.clicked.connect(lambda: (
            self.cancel_requested if self.auto_state == au.COMPUTING else self.compute_requested).emit())
        self.problem = QLabel()
        self.problem.setWordWrap(True)
        self.problem.setStyleSheet("color: #e5533d;")   # lisible en clair comme en sombre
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
        """Libellé, explication et boutons de l'étape `step` (models/launch_step.py)."""
        previous, self.step = self.step, step
        self.button.setText(tr(f"launch.{step}"))
        self.hint.setText(tr(f"launch.hint.{step}"))
        self.skip_button.setVisible(step == ls.FRAME)
        self._show_resume_state()
        self.skip_resume_button.setVisible(step == ls.RESUME_JOB)
        self._show_auto()
        if previous == step:
            return
        # Premier affichage : rien n'a encore pu être cliqué, sauf si le bouton fait partir la gravure.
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

    def set_auto(self, state, seconds=0.0):
        """État du calcul automatique (models/auto_state.py) : une phrase, et « Annuler » pendant le calcul ou
        « Calculer le G-Code » quand il n'est pas parti. `seconds` : durée estimée d'un calcul trop long."""
        self.auto_state = state
        if state:
            self.auto_note.setText("" if state == au.QUESTION else tr(f"launch.auto.{state}").format(
                duration=duration_text(seconds)))
            self.auto_button.setText(tr("launch.auto.cancel" if state == au.COMPUTING else "launch.compute"))
            self.auto_button.setEnabled(False)
            self._auto_guard.start()
        self._show_auto()

    def _show_auto(self):
        """Rien en double : la phrase et le bouton se cachent quand l'étape affichée dit déjà la même chose. Un calcul
        n'apparaît qu'après LAUNCH_GUARD_MS : presque tous sont finis avant, le bloc clignoterait pour rien."""
        state = self.auto_state
        if state == au.COMPUTING and self._auto_guard.isActive():
            state = au.NONE
        said = {au.COMPUTING: ls.COMPUTING, au.EMPTY: ls.EMPTY}.get(state)
        self.auto_note.setVisible(state not in (au.NONE, au.QUESTION) and (said is None or said != self.step))
        self.auto_button.setVisible(state == au.COMPUTING or (
            state in (au.LONG, au.CANCELLED, au.QUESTION) and self.step not in (ls.COMPUTE, ls.RECOMPUTE)))

    def set_resume_pending(self, pending):
        """Un job interrompu sera proposé à la reprise après l'étape affichée : une note le dit, et « Passer
        l'origine » disparaît (reprendre sans origine graverait la fin du job décalée)."""
        self.resume_pending = bool(pending)
        self._show_resume_state()

    def set_resume_second(self, shown):
        """Réglages changés depuis l'arrêt d'un job : le gros bouton mène une nouvelle gravure, et « Reprendre le
        job » (le G-Code tel qu'il est parti) reste proposé en second bouton, avec une phrase qui le dit."""
        self.resume_button.setVisible(bool(shown))
        self.resume_outdated_note.setVisible(bool(shown))

    def _show_resume_state(self):
        home = self.step == ls.HOME
        self.skip_home_button.setVisible(home and not self.resume_pending)
        self.resume_note.setText(tr("launch.resume_pending_home" if home else "launch.resume_pending"))
        self.resume_note.setVisible(self.resume_pending)

    def set_problem(self, text, target=""):
        """Problème qui a arrêté le calcul (`text` vide : aucun), et bouton vers `target` (PROBLEM_TARGETS)."""
        self._target = target
        self.problem.setText(text)
        self.problem.setVisible(bool(text))
        self.problem_button.setVisible(bool(text) and target in PROBLEM_TARGETS)
        if target in PROBLEM_TARGETS:
            self.problem_button.setText(tr("launch.go_to").format(name=tr(PROBLEM_TARGETS[target])))
