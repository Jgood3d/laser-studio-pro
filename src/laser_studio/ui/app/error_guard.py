"""Last safety net against uncaught exceptions (sys.excepthook, threading.excepthook): the error is logged with its
traceback, the application keeps running, and one non modal window per burst offers to copy the report.
"""
import sys
import threading
import time
import traceback

from PyQt6.QtCore import QObject, Qt, pyqtSignal
from PyQt6.QtWidgets import QApplication

from laser_studio.core.debug_log import error_report, get_logger, journal_text
from laser_studio.i18n import tr
from laser_studio.ui.dialogs.error_report import show_error_report

# Errors within this delay after a window was shown are only logged: no cascade of windows (e.g. a failing paint).
BURST_SECONDS = 10


class ErrorGuard(QObject):
    """Install with install(); the window is always built in the GUI thread (queued signal)."""
    error_raised = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.box = None
        self._last_shown = None
        self.error_raised.connect(self._show, Qt.ConnectionType.QueuedConnection)

    def install(self):
        """Replace sys.excepthook and threading.excepthook. With its own hook, PyQt no longer aborts the
        application on an exception raised in a slot.
        """
        sys.excepthook = self.handle
        threading.excepthook = self.handle_thread

    def handle(self, exc_type, exc_value, exc_traceback, thread=None):
        """Log the exception and ask for the window; never raises.

        Args:
            exc_type: class of the exception.
            exc_value: the exception.
            exc_traceback: its traceback.
            thread: thread where it was raised, None for the main one.
        """
        sys.__excepthook__(exc_type, exc_value, exc_traceback)     # the trace stays in the terminal, as before
        if issubclass(exc_type, (KeyboardInterrupt, SystemExit)):  # Ctrl+C or a wanted exit: no window
            return
        try:
            where = f" (fil {thread.name})" if thread is not None else ""
            get_logger().error("Exception non rattrapée%s", where, exc_info=(exc_type, exc_value, exc_traceback))
            self.error_raised.emit("".join(traceback.format_exception(exc_type, exc_value, exc_traceback)))
        except Exception:   # the last safety net must not raise: the trace is already in the terminal
            pass

    def handle_thread(self, args):
        """threading.excepthook: same as handle; SystemExit ends the thread quietly, as by default.

        Args:
            args: `threading.ExceptHookArgs`.
        """
        if not issubclass(args.exc_type, SystemExit):
            self.handle(args.exc_type, args.exc_value, args.exc_traceback, args.thread)

    def _show(self, trace):
        """Show the error window, unless one is open or was shown less than BURST_SECONDS ago."""
        now = time.monotonic()
        if self.box is not None or (self._last_shown is not None and now - self._last_shown < BURST_SECONDS):
            return
        self._last_shown = now
        # No parent: a tool window closed under the box would destroy it, and no window would show again.
        self.box = show_error_report(None, tr("error_report.text"), error_report(trace), open_diagnostic_log)
        self.box.destroyed.connect(self._closed)    # WA_DeleteOnClose: also emitted when the box is closed

    def _closed(self):
        self.box = None


def open_diagnostic_log():
    """Open Aide › Journal de diagnostic (Help › Diagnostic log)."""
    # Imported here: only needed if the user asks for it.
    from laser_studio.ui.dialogs.diagnostic_log import DiagnosticLogDialog
    DiagnosticLogDialog(journal_text, QApplication.activeWindow()).exec()
