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
    box.set_problem(text, "grbl")                 # problème du calcul ; ("", "") l'efface
    box.go_requested.connect(...)                 # bouton du problème : "prepare", "layers" ou "grbl"
"""
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtWidgets import QGroupBox, QLabel, QPushButton, QVBoxLayout

from laser_studio.i18n import tr
from laser_studio.models import launch_step as ls

# Le bouton qui devient « Lancer » ou « Reprendre le job » reste inactif ce temps-là, d'où qu'il vienne : un double
# clic sur « Cadrer », « Calculer », « Déverrouiller » ou « Origine » n'envoie pas la gravure.
LAUNCH_GUARD_MS = 800

# Où régler un problème du calcul : titre de la page ouverte par le bouton du problème.
PROBLEM_TARGETS = {"prepare": "ui.tab_vector_editor", "layers": "tab.layers", "grbl": "tab.grbl_config"}


class LaunchBox(QGroupBox):
    """Signaux : run_requested() (gros bouton), skip_requested() (« Lancer sans cadrer »), skip_home_requested()
    (« Passer l'origine »), go_requested(cible) (bouton du problème). Le bouton devient
    « Lancer » inactif pendant LAUNCH_GUARD_MS."""

    run_requested = pyqtSignal()
    skip_requested = pyqtSignal()
    skip_home_requested = pyqtSignal()
    skip_resume_requested = pyqtSignal()
    go_requested = pyqtSignal(str)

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
        self._guard.timeout.connect(lambda: self.button.setEnabled(self.step not in ls.WAITING))
        layout = QVBoxLayout(self)
        layout.addWidget(self.button)
        layout.addWidget(self.skip_button, alignment=Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(self.skip_home_button, alignment=Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(self.skip_resume_button, alignment=Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(self.hint)
        layout.addWidget(self.resume_note)
        layout.addWidget(self.problem)
        layout.addWidget(self.problem_button, alignment=Qt.AlignmentFlag.AlignLeft)

    def set_step(self, step):
        """Libellé, explication et boutons de l'étape `step` (models/launch_step.py)."""
        previous, self.step = self.step, step
        self.button.setText(tr(f"launch.{step}"))
        self.hint.setText(tr(f"launch.hint.{step}"))
        self.skip_button.setVisible(step == ls.FRAME)
        self._show_resume_state()
        self.skip_resume_button.setVisible(step == ls.RESUME_JOB)
        guarded = step in (ls.LAUNCH, ls.RESUME_JOB) and previous != step
        self.button.setEnabled(step not in ls.WAITING and not guarded)
        if guarded:
            self._guard.start()

    def set_resume_pending(self, pending):
        """Un job interrompu sera proposé à la reprise après l'étape affichée : une note le dit, et « Passer
        l'origine » disparaît (reprendre sans origine graverait la fin du job décalée)."""
        self.resume_pending = bool(pending)
        self._show_resume_state()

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
