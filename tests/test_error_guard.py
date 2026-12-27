"""Safety net against crashes: uncaught exceptions logged without closing the application, one window per burst,
report with the traceback, trace of a fatal error read back at the next launch, rotated error file."""
import faulthandler
import logging
import os
import sys
import tempfile
import threading
import unittest
from unittest import mock

import support  # noqa: F401

try:
    from laser_studio.core import debug_log
    from laser_studio.ui.app import error_guard
except ImportError:  # PyQt6 missing
    error_guard = None


def _raise_error():
    raise ZeroDivisionError("division by zero in /home/bob/project.lsp")


def _exc_info():
    try:
        _raise_error()
    except ZeroDivisionError:
        return sys.exc_info()


@unittest.skipIf(error_guard is None, "PyQt6 missing")
class ErrorGuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()
        debug_log.install_memory_log()

    def setUp(self):
        self.hooks = sys.excepthook, threading.excepthook
        self.addCleanup(self._restore_hooks)
        self.shown = []
        patcher = mock.patch.object(error_guard, "show_error_report", side_effect=self._fake_box)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.terminal = mock.patch.object(sys, "__excepthook__").start()
        self.addCleanup(mock.patch.stopall)
        self.guard = error_guard.ErrorGuard()
        self.guard.install()

    def _restore_hooks(self):
        sys.excepthook, threading.excepthook = self.hooks

    def _fake_box(self, parent, text, report, open_log=None):
        self.shown.append(report)
        return mock.Mock()

    def test_hook_logs_and_keeps_running(self):
        sys.excepthook(*_exc_info())        # must not raise nor quit
        self.app.processEvents()
        log = debug_log.journal_text()
        self.assertIn("Exception non rattrapée", log)
        self.assertIn("_raise_error", log)
        self.assertNotIn("/home/bob", log)
        self.assertEqual(len(self.shown), 1)

    def test_trace_still_printed_to_terminal(self):
        sys.excepthook(*_exc_info())
        self.terminal.assert_called_once()

    def test_exit_and_ctrl_c_pass_without_window(self):
        for error in (KeyboardInterrupt, SystemExit):
            sys.excepthook(error, error(), None)
        self.app.processEvents()
        self.assertEqual(self.shown, [])
        self.assertEqual(self.terminal.call_count, 2)

    def test_error_inside_hook_does_not_raise(self):
        self.guard.error_raised = mock.Mock(emit=mock.Mock(side_effect=RuntimeError("deleted")))
        sys.excepthook(*_exc_info())        # must not raise

    def test_one_window_per_burst(self):
        for _ in range(5):
            sys.excepthook(*_exc_info())
        self.app.processEvents()
        self.assertEqual(len(self.shown), 1)
        self.guard.box = None               # window closed, but still within the burst delay
        sys.excepthook(*_exc_info())
        self.app.processEvents()
        self.assertEqual(len(self.shown), 1)

    def test_thread_exception_goes_through_main_thread(self):
        thread = threading.Thread(target=_raise_error, name="calcul")
        thread.start()
        thread.join()
        self.assertEqual(self.shown, [])    # never built from the worker thread
        self.app.processEvents()
        self.assertEqual(len(self.shown), 1)
        self.assertIn("fil calcul", debug_log.journal_text())

    def test_report_contains_traceback_and_installation(self):
        sys.excepthook(*_exc_info())
        self.app.processEvents()
        report = self.shown[0]
        self.assertIn("ZeroDivisionError", report)
        self.assertIn("_raise_error", report)
        self.assertIn("Laser Studio Pro", report)
        self.assertNotIn("/home/bob", report)

    def test_window_again_after_box_destroyed(self):
        from PyQt6.QtCore import QCoreApplication, QEvent
        from laser_studio.ui.dialogs.error_report import show_error_report
        error_guard.show_error_report.side_effect = show_error_report
        sys.excepthook(*_exc_info())
        self.app.processEvents()
        self.assertIsNotNone(self.guard.box)
        self.assertIsNone(self.guard.box.parent())      # a closed tool window cannot destroy it
        self.guard.box.close()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        self.assertIsNone(self.guard.box)

    def test_real_dialog_is_non_modal(self):
        from PyQt6.QtCore import Qt
        from laser_studio.ui.dialogs.error_report import show_error_report
        box = show_error_report(None, "texte", "rapport")
        self.addCleanup(box.close)
        self.assertEqual(box.windowModality(), Qt.WindowModality.NonModal)
        self.assertTrue(box.isVisible())


@unittest.skipIf(error_guard is None, "PyQt6 missing")
class CrashFilesTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp(dir=os.environ["XDG_DATA_HOME"])

    def test_previous_crash_detected_once(self):
        path = os.path.join(self.folder, debug_log.CRASH_TRACE_FILENAME)
        with open(path, "w", encoding="utf-8") as file:
            file.write('Fatal Python error: Segmentation fault\n  File "/home/bob/x.py", line 1\n')
        text = debug_log.take_previous_crash(self.folder)
        self.assertIn("Segmentation fault", text)
        self.assertNotIn("bob", text)
        self.assertFalse(os.path.exists(path))
        with open(os.path.join(self.folder, debug_log.PREVIOUS_CRASH_FILENAME), encoding="utf-8") as file:
            self.assertNotIn("bob", file.read())
        self.assertEqual(debug_log.take_previous_crash(self.folder), "")

    def test_empty_trace_is_not_a_crash(self):
        open(os.path.join(self.folder, debug_log.CRASH_TRACE_FILENAME), "w").close()
        self.assertEqual(debug_log.take_previous_crash(self.folder), "")

    def test_crash_trace_enabled(self):
        was_enabled = faulthandler.is_enabled()
        path = debug_log.enable_crash_trace(self.folder)
        self.addCleanup(self._disable, was_enabled)
        self.assertTrue(faulthandler.is_enabled())
        self.assertEqual(os.path.dirname(path), self.folder)
        self.assertTrue(os.path.exists(path))

    @staticmethod
    def _disable(was_enabled):
        faulthandler.disable()
        debug_log._crash_file.close()
        debug_log._crash_file = None
        if was_enabled:
            faulthandler.enable()

    def test_error_file_rotated_and_private(self):
        handler = debug_log.install_error_file_log(self.folder)
        self.addCleanup(self._remove, handler)
        self.assertEqual((handler.maxBytes, handler.backupCount), (1_000_000, 3))
        self.assertEqual(handler.level, logging.WARNING)
        logging.getLogger("laser_studio.test").info("not kept")
        logging.getLogger("laser_studio.test").warning("file /home/bob/secret.svg missing")
        handler.flush()
        with open(handler.baseFilename, encoding="utf-8") as file:
            text = file.read()
        self.assertIn("missing", text)
        self.assertNotIn("bob", text)
        self.assertNotIn("not kept", text)

    @staticmethod
    def _remove(handler):
        root = logging.getLogger()
        root.removeHandler(handler)
        handler.close()
        debug_log._error_file = None


if __name__ == "__main__":
    unittest.main()
