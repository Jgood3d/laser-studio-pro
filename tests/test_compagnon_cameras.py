"""Laser Studio Compagnon, caméras (lot 5a) : photo prise après la demande, capture partagée par les spectateurs,
arrêt sans spectateur, limite de flux, caméra absente ou muette, réglages, caméra associée à une machine, et API.
Fausse caméra qui produit des images numérotées (la valeur des pixels)."""
import os
import sys
import tempfile
import time
import unittest
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

try:
    import cv2
    import numpy as np
    from laser_compagnon import cameras
    from laser_compagnon.cameras import CameraError, CameraManager
except ImportError:  # OpenCV absent
    cameras = None

try:
    from laser_compagnon.app import create_app, shutdown
    from laser_compagnon.config import load_config
    from laser_compagnon.machines import MachineRegistry
except ImportError:  # APIFlask absent
    create_app = None


class FakeCapture:
    opened = 0

    def __init__(self, index, width, height, working=True):
        self.working = working
        self.count = 0

    def open(self):
        FakeCapture.opened += 1
        return self.working

    def read(self):
        time.sleep(0.01)
        self.count += 1
        return True, np.full((24, 32, 3), self.count % 250, np.uint8)

    def close(self):
        pass


def pixel(jpeg):
    return int(cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_GRAYSCALE)[12, 16])


def wait_for(predicate, timeout=5.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.02)
    return False


@unittest.skipIf(cameras is None, "OpenCV absent")
class CameraManagerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        FakeCapture.opened = 0
        self.manager = CameraManager(self.tmp.name, list_devices=lambda: [SimpleNamespace(index=0, name="Webcam")],
                                     capture_factory=FakeCapture)
        self.addCleanup(self.manager.shutdown)
        for name, value in (("IDLE_STOP_SECONDS", 0.3), ("FRAME_TIMEOUT", 1.0)):
            patcher = mock.patch.object(cameras, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_list_and_snapshot(self):
        self.assertEqual(self.manager.cameras(), [{"id": "0", "name": "Webcam", "settings": cameras.DEFAULT_SETTINGS}])
        stream = self.manager.stream("0")
        first = stream.snapshot()
        self.assertTrue(first.startswith(b"\xff\xd8"))                    # JPEG
        self.assertGreater(pixel(stream.snapshot()), pixel(first))       # une nouvelle image, jamais l'ancienne
        with self.assertRaises(CameraError) as ctx:
            self.manager.stream("9")
        self.assertEqual(ctx.exception.code, "camera_not_found")

    def test_shared_capture_stops_without_viewers(self):
        stream = self.manager.stream("0")
        flow_a, flow_b = stream.frames(), stream.frames()
        next(flow_a), next(flow_b), next(flow_a)
        self.assertEqual(FakeCapture.opened, 1)                          # une seule capture pour deux spectateurs
        self.assertEqual(stream.viewers, 2)
        flow_a.close(), flow_b.close()
        self.assertEqual(stream.viewers, 0)
        self.assertTrue(wait_for(lambda: not stream._running))           # plus personne : la caméra s'éteint
        stream.snapshot()                                                # et repart à la demande
        self.assertEqual(FakeCapture.opened, 2)

    def test_viewer_limit(self):
        with mock.patch.object(cameras, "MAX_VIEWERS", 1):
            flow = self.manager.stream("0").frames()
            next(flow)
            with self.assertRaises(CameraError) as ctx:
                self.manager.viewer_slot()
            self.assertEqual((ctx.exception.code, ctx.exception.status), ("too_many_viewers", 503))
            flow.close()
            self.manager.viewer_slot()

    def test_camera_that_does_not_open(self):
        manager = CameraManager(self.tmp.name, list_devices=lambda: [SimpleNamespace(index=0, name="Webcam")],
                                capture_factory=lambda *args: FakeCapture(*args, working=False))
        with self.assertRaises(CameraError) as ctx:
            manager.stream("0").snapshot()
        self.assertEqual(ctx.exception.code, "camera_unavailable")
        self.assertEqual(list(manager.stream("0").frames()), [])          # le flux se termine, sans planter

    def test_settings(self):
        settings = self.manager.update_settings("0", fps=5, quality=60, width=None)
        self.assertEqual((settings["fps"], settings["quality"], settings["width"]), (5, 60, 1280))
        reloaded = CameraManager(self.tmp.name, list_devices=lambda: [], capture_factory=FakeCapture)
        self.assertEqual(reloaded.settings("0")["fps"], 5)
        with self.assertRaises(CameraError) as ctx:
            self.manager.update_settings("0", fps=100)
        self.assertEqual(ctx.exception.code, "invalid_setting")

    def test_without_opencv(self):
        manager = CameraManager(self.tmp.name, list_devices=None, capture_factory=None)
        with mock.patch.object(manager, "_list_devices", None):
            with self.assertRaises(CameraError) as ctx:
                manager.cameras()
        self.assertEqual(ctx.exception.code, "camera_unavailable")


@unittest.skipIf(cameras is None or create_app is None, "OpenCV ou APIFlask absent")
class CamerasApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        config = load_config(None)
        config.update(data_dir=self.tmp.name)
        manager = CameraManager(self.tmp.name, list_devices=lambda: [SimpleNamespace(index=0, name="Webcam")],
                                capture_factory=FakeCapture)
        registry = MachineRegistry(self.tmp.name, list_ports=lambda: [
            {"id": "simulation", "device": "SIMULATION", "description": "", "usb": False}])
        registry.add("simulation", "Sim")
        self.app = create_app(config, registry=registry, camera_manager=manager)
        self.addCleanup(shutdown, self.app)
        self.client = self.app.test_client()
        store = self.app.extensions["compagnon_auth"]
        self.auth = {}
        for role in ("operator", "admin"):
            code, _ = store.new_pairing_code(role)
            token, _ = store.pair(code, role)
            self.auth[role] = {"Authorization": f"Bearer {token}"}

    def test_snapshot_and_stream(self):
        listed = self.client.get("/api/1/cameras", headers=self.auth["operator"]).get_json()["cameras"]
        self.assertEqual([c["id"] for c in listed], ["0"])
        photo = self.client.get("/api/1/cameras/0/snapshot", headers=self.auth["operator"])
        self.assertEqual(photo.mimetype, "image/jpeg")
        self.assertTrue(photo.data.startswith(b"\xff\xd8"))
        stream = self.client.get("/api/1/cameras/0/stream", headers=self.auth["operator"], buffered=False)
        self.assertEqual(stream.mimetype, "multipart/x-mixed-replace")
        part = next(stream.iter_encoded())
        self.assertTrue(part.startswith(b"--frame\r\nContent-Type: image/jpeg\r\n"))
        stream.close()
        self.assertEqual(self.client.get("/api/1/cameras/0/snapshot").status_code, 401)

    def test_settings_need_admin(self):
        self.assertEqual(self.client.put("/api/1/cameras/0/settings", json={"fps": 5},
                                         headers=self.auth["operator"]).status_code, 403)
        body = self.client.put("/api/1/cameras/0/settings", json={"fps": 5}, headers=self.auth["admin"]).get_json()
        self.assertEqual(body["fps"], 5)
        self.assertEqual(self.client.put("/api/1/cameras/0/settings", json={"fps": 99},
                                         headers=self.auth["admin"]).status_code, 422)

    def test_camera_of_a_machine(self):
        machine = self.client.patch("/api/1/machines/simulation", json={"camera_id": "0"},
                                    headers=self.auth["admin"]).get_json()
        self.assertEqual(machine["camera_id"], "0")
        cleared = self.client.patch("/api/1/machines/simulation", json={"camera_id": None},
                                    headers=self.auth["admin"]).get_json()
        self.assertIsNone(cleared["camera_id"])


if __name__ == "__main__":
    unittest.main()
