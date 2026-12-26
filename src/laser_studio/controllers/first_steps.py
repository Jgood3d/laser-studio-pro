"""Getting started at the first launch: four steps to engrave at the right place from the first job (choose your
machine, connect, home, try a framing), without reading the help first. The window (ui/dialogs/first_steps/)
opens at the first start, then from Aide › Premiers pas (Help › First steps).

    steps = FirstStepsController(connection, {"machine": ..., "connect": ..., "home": ..., "frame": ...},
                                 ui_preferences())
    if steps.should_show_at_launch():
        open_first_steps(window, steps)
    steps.run("home")              # button of the step
    steps.done()                   # {"machine": True, "connect": True, "home": False, "frame": False}
"""
from PyQt6.QtCore import QObject, pyqtSignal

from laser_studio.models import machine_state as ms

STEPS = ("machine", "connect", "home", "frame")
SHOW_KEY = "first_steps/show_at_launch"


class FirstStepsController(QObject):
    """`connection`: MachineConnection (connected, homing done); `actions`: step -> function that launches it
    (catalogue window, connection, homing, framing); `settings`: Preferences (core/preferences.py).

    A step is done when the engraver state shows it (connected, homing succeeded); the choice of the machine and
    the framing, with no state to read again, are done once launched (the framing, engraver connected). Signal
    changed(): a step may just have changed state.
    """

    changed = pyqtSignal()

    def __init__(self, connection, actions, settings, parent=None):
        super().__init__(parent)
        self.connection = connection
        self.actions = actions
        self.settings = settings
        self._launched = set()
        connection.connection_changed.connect(lambda _connected: self.changed.emit())
        connection.state_changed.connect(lambda _state: self.changed.emit())

    def should_show_at_launch(self):
        """At the first start, and then as long as the "Afficher au démarrage" (show at startup) box stays ticked.

        Returns:
            True if the window must be shown.
        """
        return self.settings.get_bool(SHOW_KEY, True)

    def set_show_at_launch(self, show):
        """Remember whether the window shows at startup.

        Args:
            show: state of the box.
        """
        self.settings.set(SHOW_KEY, bool(show))

    def run(self, step):
        """Run step `step` (a key of STEPS).

        Args:
            step: key of `STEPS`.
        """
        self._launched.add(step)
        self.actions[step]()
        self.changed.emit()

    def done(self):
        """State of each step: {key: done}.

        Returns:
            True for each step done, by step key.
        """
        # Silent engraver: the connection must be redone (switch the engraver on again), as if unplugged.
        connected = self.connection.is_connected() and self.connection.state != ms.UNRESPONSIVE
        return {
            "machine": "machine" in self._launched,
            "connect": connected,
            "home": connected and self.connection.homed,
            "frame": connected and "frame" in self._launched,
        }
