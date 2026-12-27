"""Computation of a preview in the background, for the generator windows (keychain; later coaster, garland): the
window no longer freezes during the computation.

- anti-burst delay: a burst of changes (typing, wheel) starts only one computation;
- only one computation thread at a time: a change during a computation becomes the "next one", and only the last
  is kept, the intermediate ones are never computed;
- each computation carries a ticket: a result whose ticket is no longer the last is thrown away, an old result
  never overwrites a recent one;
- the result comes back to the interface thread through a Qt signal; `busy_changed` allows showing "Computing…".

The computation must release the Python lock (GIL) so that the window stays fluid: OpenCV and numpy do, PyQt6
keeps it during QPainterPath operations (to be kept short). A started computation is not interrupted: if it
becomes useless, it runs to its end and its result is thrown away. If the window is closed and destroyed during a
computation, the result is lost without error.
"""
import threading

from PyQt6 import sip
from PyQt6.QtCore import QCoreApplication, QObject, QTimer, pyqtSignal

# Threads still alive: waited for before QApplication disappears. No "daemon" thread: Python would kill it on
# exit in the middle of a Qt computation (font, path), which aborts the program (see GeneratorsController.preload).
_threads = set()
_join_connected = False


def _join_all():
    for thread in list(_threads):
        thread.join()


class _Relay(QObject):
    """Qt object never destroyed through which a computation thread gives back its result to the interface thread.
    Emitting from the thread on an object of the window while the interface thread destroys this window damages
    memory (random crash, systematic on Copr): here, the thread only emits on this relay, and it is the interface
    thread, the one which destroys, which checks whether the recipient still exists.
    """

    finished = pyqtSignal(object, int, object, object)   # recipient (BackgroundPreview), ticket, result, error

    def __init__(self):
        super().__init__()
        self.finished.connect(self._deliver)

    def _deliver(self, owner, ticket, result, error):
        if not sip.isdeleted(owner):
            owner._on_finished(ticket, result, error)


_relay = None


def _relay_object():
    """The relay, created at the first computation (in the interface thread, on which it depends)."""
    global _relay
    if _relay is None:
        _relay = _Relay()
    return _relay


class BackgroundPreview(QObject):
    """`prepare()` is called in the interface thread, after the delay: it reads the settings and returns the
    argumentless function to compute in the thread, or None if there is nothing to compute (it has then updated
    the window itself). `deliver(result, error)` receives in the interface thread the result of the last
    requested computation, or the exception it raised (error None otherwise).
    """

    busy_changed = pyqtSignal(bool)

    def __init__(self, prepare, deliver, delay_ms=180, parent=None):
        super().__init__(parent)
        self._prepare = prepare
        self._deliver = deliver
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(delay_ms)
        self._timer.timeout.connect(self.run_now)
        self._ticket = 0
        self._running = False
        self._next = None                 # (ticket, computation) requested during the current computation

    def schedule(self, *_args):
        """A setting has changed: computation after the anti-burst delay (restarted at each call).

        Args:
            _args: ignored arguments of the connected signals.
        """
        self._timer.start()

    def run_now(self):
        """Compute at once, without waiting for the delay (opening of the window, "Reset")."""
        self._timer.stop()
        job = self._prepare()
        self._ticket += 1                 # a running computation must no longer display anything
        self._next = None
        if job is None:
            return
        if self._running:
            self._next = (self._ticket, job)
        else:
            self._start(self._ticket, job)

    def busy(self) -> bool:
        """True while a computation is waiting (delay) or running: the displayed preview may not be up to date.

        Returns:
            True while a computation is delayed or running.
        """
        return self._timer.isActive() or self._running

    def cancel(self):
        """Forget the awaited computation and throw away the result of the running one."""
        self._timer.stop()
        self._ticket += 1
        self._next = None

    def _start(self, ticket, job):
        global _join_connected
        if not self._running:
            self._running = True
            self.busy_changed.emit(True)
        thread = threading.Thread(target=self._work, args=(_relay_object(), ticket, job), name="preview")
        _threads.add(thread)
        app = QCoreApplication.instance()
        if app is not None and not _join_connected:
            app.aboutToQuit.connect(_join_all)
            _join_connected = True
        thread.start()

    def _work(self, relay, ticket, job):
        try:
            try:
                result, error = job(), None
            except Exception as e:        # handed to the interface thread, which shows it or restarts it
                result, error = None, e
            relay.finished.emit(self, ticket, result, error)     # never on self: see _Relay
        finally:
            _threads.discard(threading.current_thread())

    def _on_finished(self, ticket, result, error):
        if self._next is not None:
            next_ticket, job = self._next
            self._next = None
            self._start(next_ticket, job)
        else:
            self._running = False
            self.busy_changed.emit(False)
        if ticket == self._ticket:
            self._deliver(result, error)
