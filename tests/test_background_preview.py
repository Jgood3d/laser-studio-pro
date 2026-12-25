"""BackgroundPreview (plugin_ui) : aperçu calculé dans un fil, seul le dernier changement calculé, vieux résultats
jetés, fenêtre détruite pendant un calcul sans erreur."""
import os
import sys
import threading
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

try:
    from PyQt6 import sip
    from PyQt6.QtCore import QObject
    from PyQt6.QtWidgets import QApplication

    from laser_studio.plugin_ui import BackgroundPreview
    HAS_QT = True
except ImportError:  # pragma: no cover - sans Qt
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
        cls.app = QApplication.instance() or QApplication([])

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
        for value in range(1, 6):                     # 5 changements pendant le premier calcul
            self.value = value
            worker.run_now()
        self.assertTrue(wait(self.app, lambda: not worker.busy()))
        self.assertEqual(self.computed, [1, 5])       # le premier (déjà parti) et le dernier, rien entre
        self.assertEqual(self.delivered, [(50, None)])  # le résultat du premier, périmé, est jeté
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
        worker._prepare = lambda: None                # lot de prénoms : rien à calculer, la fenêtre s'en charge
        worker.run_now()
        self.assertTrue(wait(self.app, lambda: not worker.busy()))
        self.assertEqual(self.delivered, [])

    def test_window_destroyed_during_a_computation(self):
        errors = []
        old_hook = threading.excepthook
        threading.excepthook = errors.append
        try:
            others = {t for t in threading.enumerate() if t.name == "preview"}   # calculs des autres fichiers
            parent = QObject()
            worker = self.make(parent=parent)
            self.value = 2
            worker.run_now()
            sip.delete(parent)                        # la fenêtre se ferme et disparaît pendant le calcul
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
        self.assertIn(worker, seen)                   # le relais est commun : un autre calcul a pu passer avant
        self.assertFalse(hasattr(worker, "_finished"))


if __name__ == "__main__":
    unittest.main()
