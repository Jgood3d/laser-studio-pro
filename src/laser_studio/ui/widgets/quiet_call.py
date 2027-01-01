"""A question asked to the network in the background, which nobody waits for.

Unlike BackgroundPreview, whose threads are awaited when the application closes, the thread here is abandoned: without
a connection, the search for an address may last long, and must not hold the closing. It therefore never touches Qt:
it drops its result, and a timer of the interface picks it up.
"""
import threading

from PyQt6.QtCore import QObject, QTimer

POLL_MS = 150


class QuietCall(QObject):
    """`start(job, deliver)`: `job()` runs in a thread, without Qt; `deliver(result, error)` receives its result, or
    its exception, in the interface thread. A new start, or the destruction of this object, drops the previous one.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self._box = None
        self._deliver = None
        self._timer = QTimer(self)
        self._timer.setInterval(POLL_MS)
        self._timer.timeout.connect(self._pick_up)

    def start(self, job, deliver):
        """Run `job` in a thread.

        Args:
            job: function without argument, which must not use Qt.
            deliver: function receiving (result, error).
        """
        box = []

        def work():
            try:
                box.append((job(), None))
            except Exception as e:        # handed to `deliver`
                box.append((None, e))

        self._box, self._deliver = box, deliver
        threading.Thread(target=work, name="quiet-call", daemon=True).start()
        self._timer.start()

    def busy(self):
        """Is a result awaited?

        Returns:
            True until `deliver` is called.
        """
        return self._timer.isActive()

    def _pick_up(self):
        if self._box:
            self._timer.stop()
            self._deliver(*self._box[0])
