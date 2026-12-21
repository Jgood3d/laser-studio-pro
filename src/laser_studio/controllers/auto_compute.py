"""Calcul automatique du G-Code : quand « Graver » est affiché et que le G-Code du dessin manque ou ne correspond
plus aux réglages, le calcul part tout seul. Il ne fait que calculer : rien n'est jamais envoyé au graveur.

Il part à l'ouverture de « Graver », puis un court instant après chaque changement (AUTO_DELAY_MS, pour ne pas
calculer à chaque cran d'un réglage). Il ne part pas pendant une gravure (ce poste envoie ses lignes), avec un job à
reprendre, pendant un autre calcul, sur un problème déjà affiché, ni après « Annuler » jusqu'au prochain changement.
Un dessin trop long à calculer attend un clic (JobController.generate(auto=True)). Un G-Code importé ou retouché à la
main n'est jamais remplacé (JobController.needs_calculation).

    auto = AutoComputeController(job, current_gcode=console.gcode, visible=tab.isVisible, burning=..., resuming=...)
    auto.changed.connect(box.set_auto)                     # état et durée estimée, pour le bloc de lancement
    main_tabs.currentChanged.connect(auto.wake)
    box.cancel_requested.connect(auto.cancel)
"""
from PyQt6.QtCore import QObject, QTimer, pyqtSignal

from laser_studio.models import auto_state as au

AUTO_DELAY_MS = 600


class AutoComputeController(QObject):
    """`job` : JobController ; `current_gcode()` : G-Code de la console ; `visible()` : « Graver » est affiché ;
    `burning()` : ce poste envoie une gravure ; `resuming()` : un job interrompu attend sa reprise.

    Signal changed(état, durée estimée en secondes) : états de models/auto_state.py ; la durée ne sert qu'à LONG."""

    changed = pyqtSignal(str, float)

    def __init__(self, job, *, current_gcode, visible, burning=lambda: False, resuming=lambda: False, parent=None):
        super().__init__(parent)
        self.job = job
        self._current_gcode = current_gcode
        self._visible = visible
        self._burning = burning
        self._resuming = resuming
        self._refused = au.NONE            # pourquoi le calcul n'est pas parti : LONG, CANCELLED, QUESTION ou EMPTY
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
        """« Graver » vient de s'ouvrir, ou une gravure de finir : calcul tout de suite, s'il en faut un. Un
        changement récent garde son délai."""
        if not self._timer.isActive():
            self._timer.start(0)

    def cancel(self):
        """« Annuler » : le calcul ne repart pas tout seul avant le prochain changement."""
        self._refused = au.CANCELLED
        self.job.cancel()
        self.refresh()

    def console_edited(self):
        """G-Code retouché à la main pendant un calcul automatique : il l'emporte, le calcul est arrêté."""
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
        state = self._compute_state()
        if state != self.state:
            self.state = state
            self.changed.emit(state, self.job.too_long_s)

    def _run(self):
        job = self.job
        if self._visible() and not (self._resuming() or job.computing or job.problem[0]) \
                and self._compute_state() == au.NONE and job.needs_calculation(self._current_gcode()):
            if job.is_empty():
                self._refused = au.EMPTY
            elif not job.generate(auto=True):
                self._refused = au.LONG if job.too_long_s else au.QUESTION if job.asking else au.NONE
        self.refresh()
