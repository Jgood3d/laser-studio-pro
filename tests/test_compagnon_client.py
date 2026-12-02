"""Client du Compagnon dans Laser Studio (lot 4a), contre un vrai Compagnon lancé en HTTPS dans le processus
(graveur simulé) : empreinte du certificat et refus d'un autre certificat, appairage, machines, envoi et
gravure, erreurs de l'API, flux d'événements, et Compagnons mémorisés."""
import logging
import os
import sys
import tempfile
import threading
import time
import unittest
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from laser_studio.compagnon import known  # noqa: E402
from laser_studio.compagnon.client import (  # noqa: E402
    CertificateMismatch, CompagnonClient, CompagnonError, fetch_fingerprint,
)
from laser_studio.core.preferences import MemoryStore, Preferences  # noqa: E402

try:
    from werkzeug.serving import make_server
    from laser_compagnon import tls
    from laser_compagnon.app import create_app, shutdown
    from laser_compagnon.config import load_config
    from laser_compagnon.cameras import CameraManager
    from laser_compagnon.machines import MachineRegistry
except ImportError:  # dépendances du Compagnon absentes : pip install -r requirements-compagnon.txt
    create_app = None

SIM_PORTS = [{"id": "simulation", "device": "SIMULATION", "description": "Graveur simulé", "usb": False}]
SHORT = b"G21\nG90\nM4 S300\nG1 X10 Y0 F3000\nG1 X10 Y10\nM5\n"


class GradientCapture:
    """Fausse caméra du Compagnon de test : une image 64 × 48 dont le bleu monte de gauche à droite."""

    def __init__(self, *_args):
        pass

    def open(self):
        return True

    def read(self):
        import numpy as np
        frame = np.zeros((48, 64, 3), np.uint8)
        frame[:, :, 0] = np.linspace(0, 255, 64, dtype=np.uint8)
        return True, frame

    def close(self):
        pass


class KnownCompagnonsTests(unittest.TestCase):
    def test_remember_update_forget(self):
        prefs = Preferences(MemoryStore())
        self.assertEqual(known.load(prefs), [])
        atelier = {"id": "abc", "name": "Atelier", "host": "10.0.0.5", "port": 8443, "fingerprint": "AA", "token": "t"}
        known.remember(prefs, atelier)
        known.remember(prefs, {**atelier, "name": "Atelier 2"})          # même identifiant : mis à jour
        self.assertEqual([c["name"] for c in known.load(prefs)], ["Atelier 2"])
        known.update_address(prefs, "abc", "10.0.0.9", 9443)
        self.assertEqual((known.load(prefs)[0]["host"], known.load(prefs)[0]["port"]), ("10.0.0.9", 9443))
        known.forget(prefs, "abc")
        self.assertEqual(known.load(prefs), [])

    def test_unreadable_preferences(self):
        self.assertEqual(known.load(Preferences(MemoryStore({known.PREFERENCES_KEY: "{pas du json"}))), [])


@unittest.skipIf(create_app is None, "dépendances du Compagnon absentes (requirements-compagnon.txt)")
class ClientTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Ni ligne par requête, ni « Error on request » quand un client coupe exprès son flux d'événements
        # (RemoteMachine.close) : connexion réinitialisée attendue, pas une erreur du Compagnon.
        logging.getLogger("werkzeug").setLevel(logging.CRITICAL)
        cls.tmp = tempfile.TemporaryDirectory()
        cls.env = mock.patch.dict(os.environ, {"LASER_STUDIO_SIMULATION": "50"})
        cls.env.start()
        cert, key = tls.default_paths(os.path.join(cls.tmp.name, "tls"))
        tls.ensure_certificate(cert, key)
        cls.fingerprint = tls.fingerprint(cert)
        config = load_config(None)
        config.update(name="Atelier", data_dir=os.path.join(cls.tmp.name, "data"))
        cls.registry = MachineRegistry(config["data_dir"], list_ports=lambda: SIM_PORTS)
        # Fausse caméra : le Compagnon de test ne doit jamais ouvrir les webcams du poste.
        cameras = CameraManager(config["data_dir"], list_devices=lambda: [SimpleNamespace(index=0, name="Webcam")],
                                capture_factory=GradientCapture)
        cls.app = create_app(config, cert_sha256=cls.fingerprint, registry=cls.registry, camera_manager=cameras)
        cls.server = make_server("127.0.0.1", 0, cls.app, threaded=True, ssl_context=tls.server_context(cert, key))
        cls.port = cls.server.server_port
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        store = cls.app.extensions["compagnon_auth"]
        cls.store = store

    @classmethod
    def tearDownClass(cls):
        shutdown(cls.app)
        cls.server.shutdown()
        cls.env.stop()
        cls.tmp.cleanup()

    def paired_client(self, role="admin"):
        client = CompagnonClient("127.0.0.1", self.port, fetch_fingerprint("127.0.0.1", self.port))
        code, _ = self.store.new_pairing_code(role)
        client.pair(code, "Laser Studio (tests)")
        return client

    def test_fingerprint_and_discover(self):
        self.assertEqual(fetch_fingerprint("127.0.0.1", self.port), self.fingerprint)
        info = CompagnonClient("127.0.0.1", self.port, self.fingerprint).discover()
        self.assertEqual((info["name"], info["cert_sha256"]), ("Atelier", self.fingerprint))

    def test_other_certificate_is_refused(self):
        with self.assertRaises(CertificateMismatch):
            CompagnonClient("127.0.0.1", self.port, "00:11").discover()

    def test_pairing_and_api_errors(self):
        client = self.paired_client()
        self.assertTrue(client.token)
        with self.assertRaises(CompagnonError) as ctx:
            CompagnonClient("127.0.0.1", self.port, self.fingerprint).machines()       # sans token
        self.assertEqual((ctx.exception.code, ctx.exception.status), ("unauthorized", 401))
        with self.assertRaises(CompagnonError) as ctx:
            client.start_job("simulation", "0" * 12)
        self.assertEqual((ctx.exception.code, ctx.exception.status), ("file_not_found", 404))   # code de l'API transmis

    def test_upload_and_engrave(self):
        client = self.paired_client()
        if not any(m["id"] == "simulation" for m in client.machines()):
            client.add_machine("simulation", "Sim")
        client.connect_machine("simulation")
        deadline = time.monotonic() + 10
        while client.machine("simulation")["state"] != "Idle" and time.monotonic() < deadline:
            time.sleep(0.1)
        record = client.upload(SHORT, name="Carré", estimated_seconds=12)
        self.assertEqual((record["name"], record["lines"], record["estimated_seconds"]), ("Carré", 6, 12.0))
        self.assertEqual(client.rename_file(record["id"], "Carré 40 mm")["name"], "Carré 40 mm")
        job = client.start_job("simulation", record["id"])
        while client.machine("simulation")["job"] is not None and time.monotonic() < deadline:
            time.sleep(0.1)
        history = client.jobs("simulation")
        self.assertEqual((history[0]["id"], history[0]["status"]), (job["id"], "finished"))
        client.delete_file(record["id"])
        client.disconnect_machine("simulation")

    def test_events(self):
        client = self.paired_client("operator")
        flow = client.events(read_timeout=5)
        first_type, snapshot = next(flow)
        self.assertEqual(first_type, "snapshot")
        self.assertIn("machines", snapshot)
        flow.close()

    def test_remote_camera(self):
        from laser_studio.compagnon.camera import RemoteCameraCapture
        client = self.paired_client("operator")
        self.assertEqual([c["id"] for c in client.cameras()], ["0"])
        with RemoteCameraCapture(client, "0") as camera:
            ok, frame = camera.read()
            self.assertTrue(ok)
            self.assertEqual(camera.size(), (64, 48))
            self.assertGreater(int(frame[24, 60, 0]), int(frame[24, 4, 0]))   # le dégradé a traversé le réseau
            self.assertEqual(camera.grab_average(2).shape, (48, 64, 3))
        missing = RemoteCameraCapture(client, "9")
        self.assertFalse(missing.open())
        self.assertEqual(missing.read(), (False, None))
        with self.assertRaises(RuntimeError):
            with RemoteCameraCapture(client, "9"):
                pass

    def test_unreachable(self):
        with self.assertRaises(CompagnonError) as ctx:
            fetch_fingerprint("127.0.0.1", 1, timeout=1)
        self.assertEqual(ctx.exception.code, "network")


if __name__ == "__main__":
    unittest.main()
