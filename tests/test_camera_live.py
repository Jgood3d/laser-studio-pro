"""Vue caméra en direct : images lues en arrière-plan et affichées, correction de l'objectif, erreurs, et caméra
fermée à la fermeture de la fenêtre. Caméra factice : aucune webcam du poste n'est ouverte."""
import os
import sys
import time
import unittest
from types import SimpleNamespace

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PyQt6.QtWidgets import QApplication, QWidget
    from laser_studio.controllers.camera_live import CameraLiveFeed
    from laser_studio.ui.app.window_forms import WindowForms
except ImportError:
    CameraLiveFeed = None


class FakeCapture:
    def __init__(self, opens=True, frames=None):
        self.opens, self.frames, self.closed, self.reads = opens, frames, False, 0

    def open(self):
        return self.opens

    def read(self):
        self.reads += 1
        if self.frames is not None and self.reads > self.frames:
            return False, None
        return True, np.full((48, 64, 3), 128, np.uint8)

    def close(self):
        self.closed = True


def fake_camera(capture, lens=None):
    profile = SimpleNamespace(display_name="Compagnon Atelier / Webcam", device_id="x", lens=lens)
    return SimpleNamespace(profile=profile, open_capture=lambda: capture)


@unittest.skipIf(CameraLiveFeed is None, "PyQt6 non importable ici")
class CameraLiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def wait(self, predicate, timeout=5.0):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            self.app.processEvents()
            if predicate():
                return True
            time.sleep(0.01)
        return False

    def test_window_shows_frames_and_stops_the_camera_when_closed(self):
        capture = FakeCapture()
        feed = CameraLiveFeed(fake_camera(capture))
        parent = QWidget()
        forms = WindowForms(parent)
        forms.camera_live(feed)
        window = forms._camera_live
        self.assertIn("Webcam", window.windowTitle())
        self.assertFalse(window.chk_undistort.isEnabled())           # objectif pas calibré
        self.assertTrue(self.wait(lambda: window._pixmap is not None))
        self.assertIn("64 × 48", window.lbl_status.text())
        forms.camera_live(feed)                                       # déjà ouverte : pas de seconde fenêtre
        self.assertIs(forms._camera_live, window)
        window.close()
        self.assertTrue(self.wait(lambda: capture.closed))            # caméra fermée avec la fenêtre

    def test_errors_are_shown(self):
        for capture in (FakeCapture(opens=False), FakeCapture(frames=2)):
            with self.subTest(opens=capture.opens):
                feed = CameraLiveFeed(fake_camera(capture))
                errors = []
                feed.failed.connect(errors.append)
                feed.start()
                self.assertTrue(self.wait(lambda: errors))
                self.assertTrue(self.wait(lambda: capture.closed))

    def test_no_camera_chosen(self):
        feed = CameraLiveFeed(SimpleNamespace(profile=None))
        errors = []
        feed.failed.connect(errors.append)
        feed.start()
        self.assertEqual(len(errors), 1)


if __name__ == "__main__":
    unittest.main()
