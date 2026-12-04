"""Caméra d'un Compagnon dans la fenêtre Caméra de Laser Studio (lot 5b) : identifiants, liste des caméras
(webcams locales puis celles des Compagnons) et choix de la capture par CameraController.open_capture."""
import os
import sys
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from PyQt6.QtWidgets import QApplication, QWidget
    from job_fakes import memory_preferences
    from laser_common.camera.capture import CameraCapture, CameraDevice
    from laser_studio.compagnon.camera import remote_camera_id, split_remote_camera_id
    from laser_studio.controllers.camera import CameraController
except ImportError:  # PyQt6 ou OpenCV absent
    CameraController = None


@unittest.skipIf(CameraController is None, "PyQt6 ou OpenCV absent")
class CameraChoiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        memory_preferences(self)
        self.remote_device = CameraDevice(index=remote_camera_id("abc", "0"), name="Compagnon Atelier / Webcam")
        self.opened = []
        self.controller = CameraController(QWidget(), bed_size=lambda: (400, 400), dialogs=mock.Mock(),
                                           remote_cameras=lambda: [self.remote_device],
                                           remote_capture=lambda device_id: self.opened.append(device_id) or "distante")

    def test_ids(self):
        self.assertEqual(remote_camera_id("abc", "0"), "compagnon-camera:abc/0")
        self.assertEqual(split_remote_camera_id("compagnon-camera:abc/0"), ("abc", "0"))
        for other in ("0", "compagnon:abc/m1", "compagnon-camera:abc", "compagnon-camera:/0"):
            self.assertIsNone(split_remote_camera_id(other))

    def test_remote_cameras_follow_the_local_ones(self):
        local = CameraDevice(index=0, name="Camera 0")
        with mock.patch("laser_studio.controllers.camera.list_cameras", return_value=[local]):
            self.assertEqual(self.controller.list_devices(), [local, self.remote_device])

    def test_open_capture_picks_the_right_camera(self):
        self.controller.set_active_device(self.remote_device.index, self.remote_device.name)
        self.assertEqual(self.controller.open_capture(), "distante")
        self.assertEqual(self.opened, ["compagnon-camera:abc/0"])
        self.controller.set_active_device("2", "Camera 2")
        capture = self.controller.open_capture()                       # webcam locale, pas encore ouverte
        self.assertIsInstance(capture, CameraCapture)
        self.assertEqual((capture.index, capture.is_open), (2, False))


if __name__ == "__main__":
    unittest.main()
