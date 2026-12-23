"""Bouton Pause / Reprendre de l'en-tête : un clic met en pause TOUTES les gravures (celle du panneau de « Graver »
et celles des onglets de suivi, USB ou Compagnon), comme l'arrêt d'urgence les arrête toutes ; un second clic les
reprend toutes. Il ne peut rien faire d'autre : jamais cadrer, lancer, faire l'origine ni reprendre un job
interrompu. L'action est recalculée au clic (models/launch_step.header_pause).

    pause = PauseAllController(launch, follows)
    pause.changed.connect(header.set_pause_action)        # ls.PAUSE, ls.RESUME ou None (bouton caché)
    header.pause_clicked.connect(pause.click)
"""
from PyQt6.QtCore import QObject, pyqtSignal

from laser_studio.core.debug_log import get_logger
from laser_studio.models import launch_step as ls

log = get_logger()


class PauseAllController(QObject):
    """`launch` : LaunchController (gravure du panneau) ; `follows` : JobFollowController (onglets de suivi)."""

    changed = pyqtSignal(object)

    def __init__(self, launch, follows, parent=None):
        super().__init__(parent)
        self.launch = launch
        self.follows = follows
        self._shown = None
        launch.changed.connect(self.refresh)
        follows.changed.connect(self.refresh)

    def action(self):
        """ls.PAUSE, ls.RESUME ou None, d'après les gravures d'ici et de maintenant."""
        return ls.header_pause(self.launch.step, [follow.state for follow in self.follows.follows])

    def refresh(self, *_args):
        action = self.action()
        if action != self._shown:
            self._shown = action
            self.changed.emit(action)

    def pause(self):
        """F7 : pause de toutes les gravures en cours ; rien s'il n'y en a pas (jamais une sortie de pause)."""
        if self.action() == ls.PAUSE:
            self.click()

    def resume(self):
        """F8 : sortie de pause de toutes les gravures en pause. Renvoie False s'il n'y en a pas : F8 garde alors
        son autre rôle (reprendre un job interrompu, dans le panneau de « Graver »)."""
        if self.action() != ls.RESUME:
            return False
        self.click()
        return True

    def click(self):
        """Clic : l'action recalculée maintenant (pas celle affichée), et seulement pause ou sortie de pause."""
        action = self.action()
        log.info("En-tête : clic sur Pause / Reprendre (%s)", action)
        if action == ls.PAUSE:
            if self.launch.step == ls.PAUSE:
                self.launch.pause_or_resume(ls.PAUSE)
            self.follows.pause_all()
        elif action == ls.RESUME:
            if self.launch.step == ls.RESUME:
                self.launch.pause_or_resume(ls.RESUME)
            self.follows.resume_all()
        self.refresh()
