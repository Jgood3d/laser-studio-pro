"""BackgroundPreview (plugin_ui) : aperçu calculé dans un fil, seul le dernier changement calculé, vieux résultats
jetés, fenêtre détruite pendant un calcul sans erreur."""
import threading
import time
import unittest

import support  # noqa: F401

try:
    from PyQt6 import sip
    from PyQt6.QtCore import QObject

    from laser_studio.plugin_ui import BackgroundPreview
    HAS_QT = True
except ImportError:  # pragma: no cover - without Qt
    HAS_QT = False


def wait(app, condition, timeout=5.0):
    end = time.monotonic() + timeout
    while not condition() and time.monotonic() < end:
        app.processEvents()
        time.sleep(0.002)
    app.processEvents()
    return condition()


@unittest.skipUnless(HAS_QT, "PyQt6 absent")
class BackgroundPreviewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()

    def make(self, delay_ms=0, parent=None):
        self.value = 0
        self.computed, self.delivered, self.states = [], [], []

        def prepare():
            value = self.value

            def job():
                self.computed.append(value)
                time.sleep(0.05)
                if value < 0:
                    raise ValueError(value)
                return value * 10
            return job

        worker = BackgroundPreview(prepare, lambda r, e: self.delivered.append((r, e)), delay_ms, parent)
        worker.busy_changed.connect(self.states.append)
        return worker

    def test_result_comes_back_in_the_interface_thread(self):
        worker = self.make()
        main = threading.get_ident()
        seen = []
        worker._deliver = lambda r, e: seen.append((r, threading.get_ident()))
        self.value = 3
        worker.run_now()
        self.assertTrue(worker.busy())
        self.assertTrue(wait(self.app, lambda: seen and not worker.busy()))
        self.assertEqual(seen, [(30, main)])
        self.assertEqual(self.states, [True, False])

    def test_only_the_last_change_is_computed_and_delivered(self):
        worker = self.make()
        for value in range(1, 6):                     # 5 changes during the first computation
            self.value = value
            worker.run_now()
        self.assertTrue(wait(self.app, lambda: not worker.busy()))
        self.assertEqual(self.computed, [1, 5])       # the first (already started) and the last, nothing in between
        self.assertEqual(self.delivered, [(50, None)])  # the result of the first, stale, is thrown away
        self.assertEqual(self.states, [True, False])

    def test_burst_waits_for_the_delay(self):
        worker = self.make(delay_ms=60)
        for value in range(1, 4):
            self.value = value
            worker.schedule()
        self.assertTrue(worker.busy())
        self.assertTrue(wait(self.app, lambda: self.delivered and not worker.busy()))
        self.assertEqual(self.computed, [3])

    def test_error_is_handed_to_deliver(self):
        worker = self.make()
        self.value = -1
        worker.run_now()
        self.assertTrue(wait(self.app, lambda: self.delivered))
        result, error = self.delivered[0]
        self.assertIsNone(result)
        self.assertIsInstance(error, ValueError)

    def test_nothing_to_compute_discards_the_running_one(self):
        worker = self.make()
        self.value = 1
        worker.run_now()
        worker._prepare = lambda: None           # batch of first names: nothing to compute, the window takes care of it
        worker.run_now()
        self.assertTrue(wait(self.app, lambda: not worker.busy()))
        self.assertEqual(self.delivered, [])

    def test_window_destroyed_during_a_computation(self):
        errors = []
        old_hook = threading.excepthook
        threading.excepthook = errors.append
        try:
            others = {t for t in threading.enumerate() if t.name == "preview"}   # computations of the other files
            parent = QObject()
            worker = self.make(parent=parent)
            self.value = 2
            worker.run_now()
            sip.delete(parent)                        # the window closes and disappears during the computation
            del worker, parent
            self.assertTrue(wait(self.app, lambda: not any(t.name == "preview" and t not in others
                                                           for t in threading.enumerate())))
        finally:
            threading.excepthook = old_hook
        self.assertEqual(errors, [])
        self.assertEqual(self.delivered, [])

    def test_the_thread_only_emits_on_the_relay(self):
        """Le fil de calcul n'émet jamais sur l'objet de la fenêtre, que le fil de l'interface peut détruire au même
        moment (plantage systématique chez Copr) : il passe par le relais, qui ne disparaît jamais."""
        from laser_studio.ui.widgets import background_preview
        relay = background_preview._relay_object()
        seen = []
        def spy(owner, *_rest):
            seen.append(owner)
        relay.finished.connect(spy)
        self.addCleanup(relay.finished.disconnect, spy)
        worker = self.make()
        self.value = 3
        worker.run_now()
        self.assertTrue(wait(self.app, lambda: self.delivered))
        self.assertEqual(self.delivered, [(30, None)])
        self.assertIn(worker, seen)                   # the relay is shared: another computation may have gone first
        self.assertFalse(hasattr(worker, "_finished"))


if __name__ == "__main__":
    unittest.main()
