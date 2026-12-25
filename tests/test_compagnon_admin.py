"""Laser Studio Compagnon, lot 7, avec le graveur simulé : console (administrateur, $H en arrière-plan, réglage
écrit puis relu), écriture contrôlée des réglages GRBL, macros (liste, remplacement, exécution), état du système,
archive des journaux, et refus de la mise à jour pendant une gravure (preinst du paquet)."""
import io
import os
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

try:
    from laser_compagnon.app import create_app, shutdown
    from laser_compagnon.cameras import CameraManager
    from laser_compagnon.config import load_config
    from laser_compagnon.machines import MachineRegistry
except ImportError:  # APIFlask absent : pip install -r requirements-compagnon.txt
    create_app = None

SIM_PORTS = [{"id": "simulation", "device": "SIMULATION", "description": "Graveur simulé", "usb": False}]
LONG = b"G21\nG90\nM4 S300\n" + b"".join(b"G1 X%d Y%d F600\n" % (100 * (i % 2), i) for i in range(40)) + b"M5\n"
MACROS = [{"name": "Décaler +20 X", "gcode": "G91\nG0 X20\nG90"}, {"name": "Pointeur", "gcode": "M3 S10\nG4 P0\nM5"}]


def wait_for(predicate, timeout=20.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.05)
    return False


@unittest.skipIf(create_app is None, "APIFlask absent (requirements-compagnon.txt)")
class AdminTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        env = mock.patch.dict(os.environ, {"LASER_STUDIO_SIMULATION": "50"})
        env.start()
        self.addCleanup(env.stop)
        config = load_config(None)
        config.update(data_dir=self.tmp.name)
        self.registry = MachineRegistry(self.tmp.name, list_ports=lambda: SIM_PORTS)
        self.app = create_app(config, registry=self.registry,
                              camera_manager=CameraManager(self.tmp.name, list_devices=list))
        self.addCleanup(shutdown, self.app)
        self.client = self.app.test_client()
        store = self.app.extensions["compagnon_auth"]
        self.auth = {}
        for role in ("operator", "admin"):
            code, _ = store.new_pairing_code(role)
            token, _ = store.pair(code, role)
            self.auth[role] = {"Authorization": f"Bearer {token}"}
        self.registry.add("simulation", "Sim")
        self.machine = self.registry.connect("simulation")
        self.assertTrue(wait_for(lambda: self.machine.query_state() == "Idle"))

    def post(self, path, role="admin", **kwargs):
        return self.client.post(f"/api/1{path}", headers=self.auth[role], **kwargs)

    def position(self):
        self.machine.query_state()
        return self.machine.to_dict()["position"]["x"]

    def test_console(self):
        response = self.post("/machines/simulation/command", json={"line": "G4 P0"})
        self.assertEqual(response.get_json(), {"response": "ok"})
        self.assertEqual(self.post("/machines/simulation/command", "operator", json={"line": "G4 P0"}).status_code, 403)
        self.assertEqual(self.post("/machines/simulation/command", json={"line": "G4 P0\nM3 S1000"}).get_json()["code"],
                         "invalid_command")                              # une seule ligne
        homing = self.post("/machines/simulation/command", json={"line": "$H"})
        self.assertEqual(homing.get_json(), {"response": "ok"})
        self.assertTrue(wait_for(lambda: self.machine.to_dict()["homed"]))   # passée par la prise d'origine

    def test_console_setting_write_is_read_back(self):
        self.post("/machines/simulation/command", json={"line": "$110=2345"})
        self.assertEqual(self.machine.grbl_settings["$110"], "2345")              # relu par $$ après l'écriture

    def test_write_settings(self):
        body = self.client.put("/api/1/machines/simulation/settings", headers=self.auth["admin"],
                               json={"settings": {"$110": "3000", "$111": "2500.5"}}).get_json()
        self.assertEqual((body["settings"]["$110"], body["settings"]["$111"]), ("3000", "2500.5"))
        for bad in ({"$RST": "*"}, {"$110": "3000;$RST=*"}, {"110": "3000"}, {}):
            with self.subTest(bad=bad):
                refused = self.client.put("/api/1/machines/simulation/settings", headers=self.auth["admin"],
                                          json={"settings": bad})
                self.assertEqual(refused.get_json()["code"], "invalid_setting")
        self.assertEqual(self.client.put("/api/1/machines/simulation/settings", headers=self.auth["operator"],
                                         json={"settings": {"$110": "1"}}).status_code, 403)

    def test_macros(self):
        self.assertEqual(self.client.get("/api/1/macros", headers=self.auth["operator"]).get_json(), {"macros": []})
        bad = self.client.put("/api/1/macros", headers=self.auth["admin"], json={"macros": [{"name": "Sans G-Code"}]})
        self.assertEqual(bad.get_json()["code"], "invalid_macro")
        self.assertEqual(self.client.put("/api/1/macros", headers=self.auth["operator"],
                                         json={"macros": MACROS}).status_code, 403)
        listed = self.client.put("/api/1/macros", headers=self.auth["admin"], json={"macros": MACROS}).get_json()
        self.assertEqual([(m["id"], m["name"], m["fires_laser"]) for m in listed["macros"]],
                         [(0, "Décaler +20 X", False), (1, "Pointeur", True)])
        self.assertEqual(self.post("/machines/simulation/macros/0/run", "operator").status_code, 200)
        self.assertTrue(wait_for(lambda: self.position() == 20.0))
        self.assertEqual(self.post("/machines/simulation/macros/9/run", "operator").get_json()["code"],
                         "macro_not_found")

    def test_refused_during_a_job(self):
        file_id = self.client.post("/api/1/files", headers=self.auth["admin"], content_type="multipart/form-data",
                                   data={"file": (io.BytesIO(LONG), "long.gcode")}).get_json()["id"]
        self.post("/machines/simulation/jobs", json={"file_id": file_id})
        self.assertEqual(self.post("/machines/simulation/command", json={"line": "G4 P0"}).get_json()["code"],
                         "machine_busy")
        with mock.patch("laser_compagnon.admin_api.subprocess.run") as run:          # arrêt refusé aussi
            self.assertEqual(self.post("/system/power", json={"action": "poweroff"}).get_json()["code"],
                             "job_running")
        run.assert_not_called()
        self.post("/machines/simulation/jobs/current/cancel")
        self.assertTrue(wait_for(lambda: self.machine.job is None))

    def test_system_and_logs(self):
        system = self.client.get("/api/1/system", headers=self.auth["operator"]).get_json()
        self.assertEqual((system["machines"], system["connected"], system["engraving"]), (1, 1, 0))
        self.assertGreater(system["disk_total_mb"], 0)
        self.assertIn("power", system)                    # null hors Raspberry Pi
        os.makedirs(os.path.join(self.tmp.name, "logs"), exist_ok=True)
        with open(os.path.join(self.tmp.name, "logs", "compagnon.log"), "w", encoding="utf-8") as f:
            f.write("journal du service\n")
        archive = self.client.get("/api/1/logs", headers=self.auth["admin"])
        self.assertEqual(archive.mimetype, "application/zip")
        self.assertIn("logs/compagnon.log", zipfile.ZipFile(io.BytesIO(archive.data)).namelist())
        self.assertEqual(self.client.get("/api/1/logs", headers=self.auth["operator"]).status_code, 403)

    def test_power(self):
        done = subprocess.CompletedProcess([], 0, "", "")
        with mock.patch("laser_compagnon.admin_api.sys.platform", "linux"), \
                mock.patch("laser_compagnon.admin_api.subprocess.run", return_value=done) as run:
            self.assertEqual(self.post("/system/power", "operator", json={"action": "reboot"}).status_code, 403)
            self.assertEqual(self.post("/system/power", json={"action": "suspend"}).status_code, 422)
            run.assert_not_called()
            response = self.post("/system/power", json={"action": "reboot"})
            self.assertEqual((response.status_code, response.get_json()), (202, {"action": "reboot"}))
            self.assertEqual(run.call_args.args[0], ["systemctl", "reboot"])
            run.return_value = subprocess.CompletedProcess([], 1, "", "Access denied")      # pas de règle polkit
            refused = self.post("/system/power", json={"action": "poweroff"}).get_json()
            self.assertEqual((refused["code"], refused["message"]), ("power_refused", "Access denied"))
        with mock.patch("laser_compagnon.admin_api.sys.platform", "darwin"):
            self.assertEqual(self.post("/system/power", json={"action": "poweroff"}).get_json()["code"],
                             "power_unsupported")


class PreinstTests(unittest.TestCase):
    """Le script d'installation refuse une mise à jour pendant une gravure (point de reprise présent)."""

    def run_preinst(self, data_dir, action, force=False):
        with open(os.path.join(ROOT, "packaging", "compagnon", "debian", "preinst"), encoding="utf-8") as f:
            script = f.read().replace("/var/lib/laser-compagnon", data_dir)
        env = dict(os.environ, LASER_COMPAGNON_FORCE="1" if force else "0")
        return subprocess.run(["sh", "-c", script, "preinst", action], env=env, capture_output=True).returncode

    def test_upgrade_refused_while_engraving(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "jobs", "running"))
            self.assertEqual(self.run_preinst(tmp, "upgrade"), 0)
            open(os.path.join(tmp, "jobs", "running", "simulation.json"), "w").close()
            self.assertEqual(self.run_preinst(tmp, "upgrade"), 1)
            self.assertEqual(self.run_preinst(tmp, "upgrade", force=True), 0)
            self.assertEqual(self.run_preinst(tmp, "install"), 0)


if __name__ == "__main__":
    unittest.main()
