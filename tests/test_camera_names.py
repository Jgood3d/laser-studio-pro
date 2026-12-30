"""Noms des caméras (laser_common/camera/capture.py) : ceux du système, dans la numérotation d'OpenCV."""
import os
import sys
import tempfile
import types
import unittest
from unittest import mock

import support

try:
    from laser_common.camera import capture
except ImportError:  # OpenCV missing
    capture = None

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class FakeCapture:
    """Webcam factice : `opened` = {index: backend} des caméras qui s'ouvrent."""
    opened = {}

    def __init__(self, index, _api):
        self.backend = self.opened.get(index)

    def isOpened(self):
        return self.backend is not None

    def get(self, _prop):
        return 640

    def getBackendName(self):
        return self.backend

    def release(self):
        pass


@unittest.skipIf(capture is None, "OpenCV absent")
class CameraNamesTests(unittest.TestCase):
    def names(self, opened, platform="win32", package=None):
        with mock.patch.object(FakeCapture, "opened", opened), \
                mock.patch.object(capture.cv2, "VideoCapture", FakeCapture), \
                mock.patch.object(capture.sys, "platform", platform), \
                mock.patch.dict(sys.modules, {"cv2_enumerate_cameras": package}):
            return {device.index: device.name for device in capture.list_cameras()}

    @staticmethod
    def package(**by_backend):
        """Faux paquet cv2_enumerate_cameras : noms par backend, dans l'ordre des index."""
        lists = {getattr(capture.cv2, f"CAP_{backend}"): names for backend, names in by_backend.items()}
        return types.SimpleNamespace(enumerate_cameras=lambda api: [
            types.SimpleNamespace(index=index, name=name) for index, name in enumerate(lists[api])])

    def test_windows_names(self):
        package = self.package(MSMF=["Integrated Camera", "InnoMaker USB"], DSHOW=["InnoMaker USB", "OBS"])
        self.assertEqual(self.names({0: "MSMF", 1: "MSMF"}, package=package),
                         {0: "Integrated Camera", 1: "InnoMaker USB"})

    def test_each_name_comes_from_the_numbering_of_its_backend(self):
        """MSMF et DSHOW ne numérotent pas pareil ; une caméra occupée (index 0) ne décale pas les autres."""
        package = self.package(MSMF=["Integrated Camera", "InnoMaker USB"], DSHOW=["InnoMaker USB", "A", "OBS"])
        self.assertEqual(self.names({1: "MSMF", 2: "DSHOW"}, package=package), {1: "InnoMaker USB", 2: "OBS"})

    def test_identical_cameras_are_numbered(self):
        package = self.package(MSMF=["HD Webcam", "HD Webcam"])
        self.assertEqual(self.names({0: "MSMF", 1: "MSMF"}, package=package), {0: "HD Webcam", 1: "HD Webcam (2)"})

    def test_cameras_stay_listed_without_their_names(self):
        broken = types.SimpleNamespace(enumerate_cameras=mock.Mock(side_effect=OSError("COM")))
        for package in (None, broken, self.package(MSMF=[""])):
            with self.assertLogs("laser_common.camera") if package in (None, broken) else mock.MagicMock():
                self.assertEqual(self.names({0: "MSMF"}, package=package), {0: "Camera 0"})
        self.assertEqual(self.names({0: "AVFOUNDATION"}, platform="darwin"), {0: "Camera 0"})

    def test_linux_names(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        for index, name in enumerate(("Integrated Camera: Integrated C\n", "InnoMaker-U20CAM\n", "USB: Micro\n")):
            path = os.path.join(folder.name, f"video{index}")
            os.makedirs(path)
            with open(os.path.join(path, "name"), "w", encoding="utf-8") as file:
                file.write(name)
        real_open = open

        def fake_open(path, *args, **kwargs):
            return real_open(path.replace("/sys/class/video4linux", folder.name), *args, **kwargs)
        with mock.patch.object(capture, "open", fake_open, create=True):
            names = self.names(dict.fromkeys(range(4), "V4L2"), platform="linux")
        self.assertEqual(names, {0: "Integrated Camera", 1: "InnoMaker-U20CAM", 2: "USB: Micro", 3: "Camera 3"})

    def test_the_windows_package_is_installed_with_the_program(self):
        for name in ("requirements-windows.txt", "requirements-compagnon.txt", "requirements_principal.txt",
                     "pyproject.toml"):
            with open(os.path.join(REPO, name), encoding="utf-8") as file:
                self.assertIn("cv2-enumerate-cameras", file.read(), name)

    def test_an_existing_profile_takes_the_real_name(self):
        try:
            from PyQt6.QtWidgets import QWidget
            from job_fakes import memory_preferences
            from laser_studio.camera.storage import CameraProfile
            from laser_studio.controllers import camera
        except ImportError:
            self.skipTest("PyQt6 absent")
        support.qapp()
        memory_preferences(self)
        profile = CameraProfile(device_id="0", display_name="Camera 0 (MSMF)")
        parent = QWidget()
        self.addCleanup(parent.deleteLater)
        with mock.patch.object(camera, "load_profile", return_value=profile), \
                mock.patch.object(camera, "save_profile") as save:
            controller = camera.CameraController(parent, bed_size=lambda: (400, 400), dialogs=mock.Mock())
            controller.set_active_device("0", "Integrated Camera")
            controller.set_active_device("0", "Integrated Camera")
            controller.set_active_device("0")
        self.assertEqual(profile.display_name, "Integrated Camera")
        save.assert_called_once_with(profile)


if __name__ == "__main__":
    unittest.main()
