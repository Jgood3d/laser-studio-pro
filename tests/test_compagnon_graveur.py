"""Machine d'un Compagnon utilisée comme graveur dans Laser Studio (lot 4c) : la vraie MachineConnection, en mode
distant, contre un vrai Compagnon lancé en HTTPS dans le processus (graveur simulé). Connexion, état suivi par le
flux d'événements, JOG, prise d'origine, gravure complète, arrêt d'urgence pendant une gravure, cadrage,
réglages, commandes non prises en charge, port inconnu."""
import logging
import os
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

try:
    from PyQt6.QtWidgets import QApplication
    from werkzeug.serving import make_server
    from laser_compagnon import tls
    from laser_compagnon.app import create_app, shutdown
    from laser_compagnon.config import load_config
    from laser_compagnon.cameras import CameraManager
    from laser_compagnon.machines import MachineRegistry
    from laser_studio.compagnon import known
    from laser_studio.compagnon.client import CompagnonClient
    from laser_studio.controllers.compagnon import CompagnonController
    from laser_studio.controllers.engraver import EngraverController
    from laser_studio.controllers.machine_connection import MachineConnection, RemoteStream
    from laser_studio.core.preferences import MemoryStore, Preferences
    from laser_studio.i18n import tr
    from laser_studio.models import machine_state as ms
    from laser_studio.models.grbl import GrblConfig
    from job_fakes import FakeDialogs, memory_preferences
except ImportError:  # PyQt6 ou dépendances du Compagnon absentes
    create_app = None

SIM_PORTS = [{"id": "simulation", "device": "SIMULATION", "description": "Graveur simulé", "usb": False}]
SHORT = "G21\nG90\nM4 S300\nG1 X10 Y0 F3000\nG1 X10 Y10\nM5\n"
LONG = "G21\nG90\nM4 S300\n" + "".join(f"G1 X{100 * (i % 2)} Y{i} F600\n" for i in range(40)) + "M5\n"


try:
    from laser_studio.i18n import language
    language._current_lang = "fr"  # les tests lisent les textes français, quelle que soit la langue du poste
except ImportError:  # PyQt6 manquant : les tests sont ignorés
    pass


@unittest.skipIf(create_app is None, "PyQt6 ou dépendances du Compagnon absentes")
class RemoteEngraverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        # Ni ligne par requête, ni « Error on request » quand un client coupe exprès son flux d'événements
        # (RemoteMachine.close) : connexion réinitialisée attendue, pas une erreur du Compagnon.
        logging.getLogger("werkzeug").setLevel(logging.CRITICAL)
        cls.tmp = tempfile.TemporaryDirectory()
        cls.env = mock.patch.dict(os.environ, {"LASER_STUDIO_SIMULATION": "50"})
        cls.env.start()
        cert, key = tls.default_paths(os.path.join(cls.tmp.name, "tls"))
        tls.ensure_certificate(cert, key)
        config = load_config(None)
        config.update(name="Atelier", data_dir=os.path.join(cls.tmp.name, "data"))
        registry = MachineRegistry(config["data_dir"], list_ports=lambda: SIM_PORTS)
        registry.add("simulation", "Sim")
        cls.registry = registry
        # Aucune caméra : le Compagnon de test ne doit jamais ouvrir les webcams du poste.
        cls.server_app = create_app(config, cert_sha256=tls.fingerprint(cert), registry=registry,
                                    camera_manager=CameraManager(config["data_dir"], list_devices=list))
        cls.server = make_server("127.0.0.1", 0, cls.server_app, threaded=True,
                                 ssl_context=tls.server_context(cert, key))
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        port = cls.server.server_port
        code, _ = cls.server_app.extensions["compagnon_auth"].new_pairing_code("admin")
        client = CompagnonClient("127.0.0.1", port, tls.fingerprint(cert))
        client.pair(code, "tests")
        cls.prefs = Preferences(MemoryStore())
        known.remember(cls.prefs, {"id": client.discover()["id"], "name": "Atelier", "host": "127.0.0.1",
                                   "port": port, "fingerprint": client.fingerprint, "token": client.token})
        cls.client = client

    @classmethod
    def tearDownClass(cls):
        shutdown(cls.server_app)
        cls.server.shutdown()
        cls.env.stop()
        cls.tmp.cleanup()

    def setUp(self):
        self.compagnon = CompagnonController(self.prefs, dialogs=None)
        refreshed = []
        self.compagnon.machines_changed.connect(lambda: refreshed.append(True))
        self.compagnon.refresh_machines()
        self.assertTrue(self.wait(lambda: refreshed))
        self.connection = MachineConnection()
        self.connection.remote_factory = self.compagnon.remote_for
        self.logs = []
        self.connection.log.connect(self.logs.append)
        self.port = self.compagnon.remote_ports()[0].split(" - ")[0]

    def tearDown(self):
        if self.connection.is_connected():
            self.connection.disconnect()
        self.wait(lambda: not self.client.machine("simulation")["connected"])

    def wait(self, condition, timeout=20.0):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            self.app.processEvents()
            if condition():
                return True
            time.sleep(0.02)
        return False

    def connect(self):
        self.assertTrue(self.connection.connect(self.port), self.logs)
        self.assertTrue(self.wait(lambda: self.connection.last_state == "Idle"))

    def test_port_label_and_connection(self):
        self.assertEqual(self.compagnon.remote_ports(), [f"{self.port} - Compagnon Atelier / Sim"])
        positions = []
        self.connection.status_updated.connect(lambda *status: positions.append(status))
        self.connect()
        self.assertEqual(self.connection.state, ms.READY)
        self.assertEqual(self.connection.port, self.port)
        self.assertTrue(self.wait(lambda: positions))
        self.assertTrue(self.connection.read_settings()["$22"], "1")
        self.assertIn("$130=", self.connection.send_command("$$"))            # « Lire » de la configuration GRBL
        self.connection.disconnect()
        self.assertFalse(self.connection.is_connected())
        self.assertTrue(self.wait(lambda: not self.client.machine("simulation")["connected"]))
        # Le flux d'événements est fermé aussitôt : son thread ne traîne pas jusqu'au maintien suivant (15 s).
        self.assertTrue(self.wait(lambda: not any(t.name == "compagnon-simulation" for t in threading.enumerate()),
                                  timeout=2.0))

    def test_jog_and_homing(self):
        self.connect()
        positions = []
        self.connection.status_updated.connect(lambda state, x, y, z: positions.append(x))
        self.connection.jog(10, 0, 3000)
        self.assertTrue(self.wait(lambda: positions and positions[-1] == 10.0))
        self.assertTrue(self.connection.home())
        self.assertTrue(self.wait(lambda: self.connection.homed and self.connection.state == ms.READY))

    def test_engraving_through_the_compagnon(self):
        self.connect()
        results, acked = [], []
        self.connection.stream_lines_acked.connect(acked.append)
        png = b"\x89PNG\r\n\x1a\n" + b"\0" * 16
        self.connection.remote_upload_info = lambda text: {"thumbnail": png, "estimated_seconds": 33.0}
        streamer = self.connection.start_stream(SHORT, results.append)
        self.assertIsInstance(streamer, RemoteStream)
        self.assertEqual(self.connection.state, ms.STREAMING)
        self.assertIsNone(self.connection.start_stream(SHORT, results.append))   # une gravure à la fois
        self.assertTrue(self.wait(lambda: results))
        self.assertEqual(results, [True])
        self.assertEqual(acked[-1], len(streamer.lines))
        self.assertFalse(self.connection.is_busy())
        record = next(j for j in self.client.jobs("simulation") if j["id"] == streamer.job_id)
        self.assertEqual(record["status"], "finished")
        sent = next(f for f in self.client.files() if f["id"] == record["file_id"])
        self.assertEqual((sent["has_thumbnail"], sent["estimated_seconds"]), (True, 33.0))   # joints à l'envoi
        self.assertTrue(sent["name"].startswith("Laser Studio "))

    def test_job_running_at_connection_is_followed(self):
        """Gravure lancée, Laser Studio fermé puis rouvert : la nouvelle connexion télécharge son G-Code pour
        l'aperçu 2D, rattrape les lignes déjà gravées puis suit la gravure jusqu'à la fin."""
        self.connect()
        acked = []
        self.connection.stream_lines_acked.connect(acked.append)
        self.connection.start_stream(LONG, lambda _clean: None)
        self.assertTrue(self.wait(lambda: acked and acked[-1] > 3))
        self.connection.shutdown()                                         # Laser Studio fermé
        reopened = MachineConnection()
        reopened.remote_factory = self.compagnon.remote_for
        self.connection = reopened                                         # déconnecté par tearDown
        found, results, acked = [], [], []
        reopened.remote_job_running.connect(lambda job, text, offset: found.append((job, text, offset)))
        reopened.stream_lines_acked.connect(acked.append)
        self.assertTrue(reopened.connect(self.port))
        self.assertTrue(self.wait(lambda: found))
        job, text, offset = found[0]
        self.assertEqual((text, offset), (LONG, 0))
        reopened.follow_remote_job(job, text, offset, results.append)
        self.assertEqual(reopened.state, ms.STREAMING)
        self.assertTrue(acked and acked[0] > 3)                            # déjà gravé : tout de suite
        for machine in self.server_app.extensions["compagnon_machines"].all():    # la fin n'a rien à tester : vite
            if getattr(machine.usb, "ser", None) is not None:
                machine.usb.ser.speed = 5000
        self.assertTrue(self.wait(lambda: results))
        self.assertEqual(results, [True])
        self.assertEqual(acked[-1], len(reopened.streamer.lines))
        self.assertEqual(len(found), 1)                                    # fichier demandé une seule fois

    def test_emergency_stop_during_a_job(self):
        self.connect()
        results, acked = [], []
        self.connection.stream_lines_acked.connect(acked.append)
        streamer = self.connection.start_stream(LONG, results.append)
        self.assertTrue(self.wait(lambda: acked and acked[-1] > 3))
        self.assertTrue(self.connection.soft_reset())                        # position perdue
        self.assertTrue(self.wait(lambda: results))
        self.assertEqual(results, [False])
        self.assertTrue(streamer.stopped_by_user)
        self.assertTrue(streamer.position_lost)
        self.assertTrue(self.connection.check_position_after_stream())

    def test_frame(self):
        """Rectangle et tour au plus près : route de cadrage du Compagnon, permise à un simple opérateur."""
        self.connect()
        code, _ = self.server_app.extensions["compagnon_auth"].new_pairing_code("operator")
        self.connection.remote.client.pair(code, "opérateur")
        positions = []
        self.connection.status_updated.connect(lambda state, x, y, z: positions.append((x, y)))
        self.connection.frame_remote([[(20.0, 20.0), (60.0, 20.0), (60.0, 40.0), (20.0, 40.0), (20.0, 20.0)]], 0.5)
        self.assertTrue(self.wait(lambda: positions and positions[-1] == (20.0, 20.0)))   # retour au coin de départ
        self.connection.frame_remote([[(30.0, 30.0), (35.0, 30.0), (32.0, 34.0), (30.0, 30.0)],
                                      [(40.0, 30.0), (45.0, 30.0), (45.0, 33.0), (40.0, 30.0)]], 0.5)
        self.assertTrue(self.wait(lambda: positions and positions[-1] == (40.0, 30.0)))   # fin du second tracé
        self.assertFalse([line for line in self.logs if "refusé" in line or "administrateur" in line])

    def test_point_center(self):
        """Pointage du centre par le Compagnon : permis à un simple opérateur."""
        self.connect()
        code, _ = self.server_app.extensions["compagnon_auth"].new_pairing_code("operator")
        self.connection.remote.client.pair(code, "opérateur")
        positions = []
        self.connection.status_updated.connect(lambda state, x, y, z: positions.append((x, y)))
        self.connection.point_remote(25.0, 15.0, 0.5)
        self.assertTrue(self.wait(lambda: positions and positions[-1] == (25.0, 15.0)))
        self.assertTrue(self.connection.point_off())
        self.assertFalse([line for line in self.logs if "refusé" in line or "administrateur" in line])

    def test_console_and_settings(self):
        self.connect()
        self.assertTrue(self.connection.run_commands("G4 P0"))               # console directe
        self.assertTrue(self.wait(lambda: "> G4 P0\n< ok" in self.logs))
        self.assertEqual(self.connection.send_command("$110=2468"), "ok")   # « Envoyer » de la configuration GRBL
        self.assertEqual(self.connection.read_settings()["$110"], "2468")   # relu par le Compagnon

    def test_console_needs_an_administrator(self):
        self.connect()
        code, _ = self.server_app.extensions["compagnon_auth"].new_pairing_code("operator")
        self.connection.remote.client.pair(code, "opérateur")             # ce client devient simple opérateur
        self.connection.run_commands("G4 P0")
        self.assertTrue(self.wait(lambda: any("administrateur" in line for line in self.logs)))
        self.connection.jog(5, 0, 3000)                                    # le JOG, lui, reste permis
        self.assertFalse(self.wait(lambda: len([line for line in self.logs if "administrateur" in line]) > 1,
                                   timeout=1.0))

    def interrupted_job(self):
        """Gravure lancée par un autre client puis arrêtée en urgence : interrompue, position perdue."""
        self.client.connect_machine("simulation")
        file_id = self.client.upload(LONG.encode(), name="reprise")["id"]
        job = self.client.start_job("simulation", file_id)
        self.assertTrue(self.wait(lambda: self.client.current_job("simulation").get("acked", 0) > 3))
        self.client.emergency_stop("simulation")
        self.assertTrue(self.wait(lambda: self.client.jobs("simulation")[0]["status"] == "interrupted"))
        self.registry.get("simulation").usb.ser.speed = 1000          # la fin de la reprise n'a rien à tester
        return job

    def panel(self):
        """Panneau « Graver » connecté à la machine comme par « Reprendre depuis Graver » (connect_to : la liste
        des ports montre la machine choisie, puis connexion) ; il relit la gravure interrompue."""
        memory_preferences(self)                     # la connexion retient le dernier port : jamais chez l'utilisateur
        dialogs, shown = FakeDialogs(), [""]
        engraver = EngraverController(self.connection, GrblConfig(), dialogs, selected_port=lambda: shown[0],
                                      remote_ports=self.compagnon.remote_ports)
        engraver.ports_changed.connect(lambda labels, index: shown.__setitem__(0, labels[index]))
        engraver.grbl.update(countdown_s=0)
        self.assertFalse(engraver.connect_to("compagnon:eteint/simulation"))     # jamais un autre port à la place
        self.assertFalse(self.connection.is_connected())
        self.assertTrue(engraver.connect_to(self.port))
        self.assertTrue(self.wait(lambda: isinstance(engraver.resume_point, dict)))
        return engraver, dialogs

    def test_interrupted_job_resumed_from_the_panel(self):
        """Dernière gravure interrompue de la machine : point de reprise du panneau ; F8 la fait reprendre par le
        Compagnon, qui exige l'origine (position perdue) et une seule reprise."""
        job = self.interrupted_job()
        engraver, dialogs = self.panel()
        self.assertEqual(engraver.resume_point["id"], job["id"])
        self.assertTrue(self.wait(lambda: self.connection.state == ms.ALARM))
        self.assertFalse(engraver.resume())                                # alarme : comme en USB
        self.assertEqual(dialogs.calls[-1][2], tr("laser.resume_alarm"))
        self.connection.unlock()
        self.assertTrue(self.wait(lambda: self.connection.state == ms.READY))
        self.assertTrue(engraver.resume_job())
        self.assertTrue(self.wait(lambda: dialogs.calls[-1][2] == tr("remote.homing_required")))
        self.assertTrue(self.wait(lambda: isinstance(engraver.resume_point, dict)))   # toujours reprenable
        self.connection.home()
        self.assertTrue(self.wait(lambda: self.connection.homed and self.connection.state == ms.READY))
        ended = []
        engraver.stream_ended.connect(ended.append)
        self.assertTrue(engraver.resume_job())
        self.assertTrue(self.wait(lambda: ended), "reprise jamais suivie jusqu'au bout")
        self.assertEqual(ended, [True])
        self.assertIsNone(engraver.resume_point)
        resumed_by = next(j for j in self.client.jobs("simulation") if j["id"] == job["id"])["resumed_by"]
        self.assertEqual(self.client.jobs("simulation")[0]["id"], resumed_by)

    def test_old_compagnon_resume_needs_homing_from_laser_studio(self):
        """Compagnon sans « resume_checks » : Laser Studio exige lui-même l'origine et propose la mise à jour."""
        self.interrupted_job()
        discover = CompagnonClient.discover
        with mock.patch.object(CompagnonClient, "discover",
                               lambda client: {**discover(client), "features": []}):
            engraver, dialogs = self.panel()
        # Connexion finie (alarme lue, réglages relus) avant de déverrouiller, comme le ferait l'utilisateur.
        self.assertTrue(self.wait(lambda: self.connection.state == ms.ALARM and engraver.homing_supported is not None))
        self.connection.unlock()
        self.assertTrue(self.wait(lambda: self.connection.state == ms.READY), self.logs)   # le refus y est écrit
        self.assertFalse(engraver.resume_job())
        self.assertEqual(dialogs.calls[-1][2], tr("remote.outdated_home"))
        self.assertEqual(self.client.jobs("simulation")[0]["status"], "interrupted")     # rien n'est parti
        engraver._homing_supported = None                                  # $$ illisible : dans le doute, l'origine
        self.assertFalse(engraver.resume_job())
        self.assertEqual(dialogs.calls[-1][2], tr("remote.outdated_home"))
        engraver._homing_supported = False                                 # $22=0 lu : reprise permise
        dialogs.answer = False                                             # confirmation refusée : rien ne part
        self.assertFalse(engraver.resume_job())
        self.assertEqual(dialogs.calls[-1][0], "confirm_default_no")

    def test_unknown_compagnon(self):
        self.assertFalse(self.connection.connect("compagnon:inconnu/simulation"))
        self.assertFalse(self.connection.is_connected())


if __name__ == "__main__":
    unittest.main()
