"""Pause / Resume button of the header: a click pauses ALL the engravings (that of the "Graver" panel and those of
the follow tabs, USB or Compagnon), like the emergency stop stops them all; a second click resumes them all. It
can do nothing else: never frame, launch, home nor resume an interrupted job. The action is recomputed at click
(models/launch_step.header_pause).

    pause = PauseAllController(launch, follows)
    pause.changed.connect(header.set_pause_action)        # ls.PAUSE, ls.RESUME or None (button hidden)
    header.pause_clicked.connect(pause.click)
"""
from PyQt6.QtCore import QObject, pyqtSignal

from laser_studio.core.debug_log import get_logger
from laser_studio.models import launch_step as ls

log = get_logger()


class PauseAllController(QObject):
    """`launch`: LaunchController (engraving of the panel); `follows`: JobFollowController (follow tabs)."""

    changed = pyqtSignal(object)

    def __init__(self, launch, follows, parent=None):
        super().__init__(parent)
        self.launch = launch
        self.follows = follows
        self._shown = None
        launch.changed.connect(self.refresh)
        follows.changed.connect(self.refresh)

    def action(self):
        """ls.PAUSE, ls.RESUME or None, according to the engravings here and now.

        Returns:
            The action offered by the header, or None.
        """
        return ls.header_pause(self.launch.step, [follow.state for follow in self.follows.follows])

    def refresh(self, *_args):
        """Recompute the action and emit changed if it differs.

        Args:
            _args: arguments of the signal, ignored.
        """
        action = self.action()
        if action != self._shown:
            self._shown = action
            self.changed.emit(action)

    def pause(self):
        """F7: pause all running engravings; nothing if there are none (never leaves a pause)."""
        if self.action() == ls.PAUSE:
            self.click()

    def resume(self):
        """F8: leave pause for all paused engravings. Return False if there are none: F8 then keeps its other role
        (resume an interrupted job, in the "Graver" panel).

        Returns:
            True if something was resumed.
        """
        if self.action() != ls.RESUME:
            return False
        self.click()
        return True

    def click(self):
        """Click: the action recomputed now (not the displayed one), and only pause or leaving pause."""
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
