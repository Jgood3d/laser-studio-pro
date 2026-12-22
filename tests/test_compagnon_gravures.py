"""Laser Studio Compagnon, gravures (lot 3b), avec le graveur simulé et de vrais threads : gravure complète,
vérifications avant lancement, pause et reprise, annulation propre, arrêt d'urgence puis reprise après
interruption, arrêt du service pendant une gravure, reprise au redémarrage, et API."""
import io
import json
import os
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from laser_common.grbl.simulator import SIMULATED_PORT
from laser_compagnon.files import FileError, FileStore
from laser_compagnon.jobs import JobHistory, JobManager
from laser_compagnon.machines import MachineError, MachineRegistry

try:
    from laser_compagnon.app import create_app
    from laser_compagnon.config import load_config
except ImportError:  # APIFlask absent : pip install -r requirements-compagnon.txt
    create_app = None

SIM_PORTS = [{"id": "simulation", "device": SIMULATED_PORT, "description": "Graveur simulé", "usb": False}]
SHORT = b"G21\nG90\nM4 S300\nG1 X10 Y0 F3000\nG1 X10 Y10\nG1 X0 Y10\nG1 X0 Y0\nM5\n"
# Environ 8 s au facteur 50 : le temps d'agir pendant la gravure.
LONG = b"G21\nG90\nM4 S300\n" + b"".join(b"G1 X%d Y%d F600\n" % (100 * (i % 2), i) for i in range(40)) + b"M5\n"
WIDE = b"G21\nG90\nG0 X0 Y0\nG1 X500 Y10 F3000\n"           # 500 mm : plus large que le simulateur (400)


def wait_for(predicate, timeout=20.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.05)
    return False


class JobsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        env = mock.patch.dict(os.environ, {"LASER_STUDIO_SIMULATION": "50"})
        env.start()
        self.addCleanup(env.stop)
        self.registry = MachineRegistry(self.tmp.name, list_ports=lambda: SIM_PORTS)
        self.files = FileStore(self.tmp.name, 2 ** 20, 10 * 2 ** 20)
        self.jobs = JobManager(self.registry, self.files, JobHistory(self.tmp.name), self.tmp.name)
        self.addCleanup(self.registry.shutdown)
        self.addCleanup(self.jobs.shutdown)
        self.registry.add("simulation", "Sim")
        self.machine = self.registry.connect("simulation")
        self.assertTrue(wait_for(lambda: self.machine.to_dict()["state"] == "Idle"))

    def add(self, data, **info):
        return self.files.add(data, info)["id"]

    def wait_end(self, job):
        self.assertTrue(wait_for(lambda: self.machine.job is None), "gravure jamais terminée")
        return self.jobs.history.get(job.id)

    def assertCode(self, code, action, *args):
        with self.assertRaises((MachineError, FileError)) as ctx:
            action(*args)
        self.assertEqual(ctx.exception.code, code)

    def test_complete_job(self):
        job = self.jobs.start("simulation", self.add(SHORT, name="Carré"))
        self.assertEqual(job.total, 8)
        record = self.wait_end(job)
        self.assertEqual((record["status"], record["acked"], record["error"]), ("finished", 8, None))
        self.assertGreater(record["duration_s"], 0)
        with open(self.jobs.log_path(job.id), encoding="utf-8") as f:
            self.assertIn("Streamer", f.read())                  # journal de la gravure : messages de l'envoi
        self.assertTrue(wait_for(lambda: self.machine.to_dict()["state"] == "Idle"))   # sondage repris

    def test_sleep_blocked_while_engraving(self):
        """Mise en veille (et capot fermé) bloquée pendant la gravure, puis libérée à la fin."""
        handle = mock.Mock()
        with mock.patch("laser_compagnon.jobs.inhibit_sleep", return_value=handle) as inhibit:
            job = self.jobs.start("simulation", self.add(SHORT, name="Carré"))
            self.wait_end(job)
        inhibit.assert_called_once_with("Gravure Carré", keep_display=True, who="Laser Studio Compagnon")
        self.assertTrue(wait_for(lambda: handle.release.called))

    def test_checks_before_launch(self):
        self.assertCode("out_of_bounds", self.jobs.start, "simulation", self.add(WIDE))
        self.assertCode("file_not_found", self.jobs.start, "simulation", "0" * 12)
        long_id = self.add(LONG)
        self.jobs.start("simulation", long_id)
        self.assertCode("machine_busy", self.jobs.start, "simulation", self.add(SHORT))
        self.assertCode("file_in_use", self.files.delete, long_id)
        self.assertCode("machine_busy", self.registry.disconnect, "simulation")
        self.jobs.cancel("simulation")
        self.wait_end(self.machine.job)
        with mock.patch.object(self.machine.usb, "query_status", return_value=("Alarm", 0.0, 0.0, 0.0)):
            self.assertCode("machine_alarm", self.jobs.start, "simulation", self.add(SHORT))
        with mock.patch.object(self.machine.usb, "query_status", return_value=None):
            self.assertCode("machine_unresponsive", self.jobs.start, "simulation", self.add(SHORT))
        self.registry.disconnect("simulation")
        self.assertCode("machine_not_connected", self.jobs.start, "simulation", self.add(SHORT))

    def test_pause_resume_then_cancel_keeps_the_position(self):
        job = self.jobs.start("simulation", self.add(LONG))
        self.assertTrue(wait_for(lambda: job.acked > 5))
        self.jobs.pause("simulation")
        self.assertEqual(job.summary()["status"], "paused")
        self.assertTrue(wait_for(lambda: (self.machine.to_dict()["state"] or "").startswith("Hold")))
        self.jobs.resume("simulation")
        self.assertTrue(wait_for(lambda: self.machine.to_dict()["state"] == "Run"))
        self.jobs.cancel("simulation")
        record = self.wait_end(job)
        self.assertEqual(record["status"], "cancelled")
        self.assertFalse(record["position_lost"])                # arrêt complet avant le reset
        self.assertCode("not_resumable", self.jobs.resume_from, "simulation", job.id)

    def test_emergency_stop_then_resume_from(self):
        file_id = self.add(LONG)
        job = self.jobs.start("simulation", file_id)
        self.assertTrue(wait_for(lambda: job.acked > 10))
        self.assertTrue(self.jobs.emergency_stop("simulation"))
        record = self.wait_end(job)
        self.assertEqual((record["status"], record["error"], record["position_lost"]),
                         ("interrupted", "emergency_stop", True))
        self.assertIsNotNone(record["head"])
        self.assertGreater(record["acked"], 10)
        # Reset en mouvement : GRBL en alarme (état relevé après l'arrêt) et position perdue. La machine gère
        # l'origine ($22=1 dans le simulateur) : déverrouiller ne suffit pas, il faut refaire l'origine.
        self.assertEqual(self.machine.to_dict()["state"], "Alarm")
        self.assertFalse(self.machine.to_dict()["homed"])
        self.assertCode("homing_required", self.jobs.resume_from, "simulation", job.id)
        self.machine.usb.send_command("$X")
        self.assertCode("homing_required", self.jobs.resume_from, "simulation", job.id)
        self.home()
        self.machine.usb.ser.speed = 1000                      # la fin de la reprise n'a rien à tester : vite
        resumed = self.jobs.resume_from("simulation", job.id)
        self.assertEqual(resumed.resumed_from, job.id)
        self.assertGreater(resumed.start_line, 1)
        self.assertEqual(self.jobs.history.get(job.id)["resumed_by"], resumed.id)
        self.assertEqual(self.wait_end(resumed)["status"], "finished")
        self.assertCode("already_resumed", self.jobs.resume_from, "simulation", job.id)

    def home(self):
        """Prise d'origine comme MachineControl.home (homed vrai si GRBL répond ok)."""
        self.assertIn("ok", self.machine.usb.send_command("$H"))
        self.machine.set_status(homed=True)

    def interrupted_job(self):
        """Gravure arrêtée en urgence (position perdue), machine déverrouillée."""
        job = self.jobs.start("simulation", self.add(LONG))
        self.assertTrue(wait_for(lambda: job.acked > 10))
        self.assertTrue(self.jobs.emergency_stop("simulation"))
        self.assertTrue(self.wait_end(job)["position_lost"])
        self.machine.usb.send_command("$X")
        self.machine.usb.ser.speed = 1000
        return job

    def test_resume_without_homing_allowed_when_machine_has_none(self):
        # $22=0 : pas d'origine possible, reprise permise (Laser Studio avertit, comme en USB).
        job = self.interrupted_job()
        self.machine.grbl_settings = {**self.machine.read_missing_settings(), "$22": "0"}
        resumed = self.jobs.resume_from("simulation", job.id)
        self.assertEqual(self.wait_end(resumed)["status"], "finished")

    def test_resume_without_readable_settings_requires_homing(self):
        # Réglages illisibles ou pas lus : dans le doute, l'origine est exigée.
        job = self.interrupted_job()
        for settings in ({}, {"$22": "abc"}):
            with self.subTest(settings=settings), \
                    mock.patch.object(self.machine, "read_missing_settings", return_value=settings):
                self.assertCode("homing_required", self.jobs.resume_from, "simulation", job.id)

    def test_two_clients_resume_at_once_only_one_wins(self):
        job = self.interrupted_job()
        self.home()
        results = []

        def click():
            try:
                results.append(self.jobs.resume_from("simulation", job.id).id)
            except MachineError as error:
                results.append(error.code)

        threads = [threading.Thread(target=click) for _ in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(10)
        resumed_by = self.jobs.history.get(job.id)["resumed_by"]
        self.assertEqual(sorted(results), sorted([resumed_by, "already_resumed"]))
        self.assertTrue(wait_for(lambda: self.machine.job is None))

    def test_emergency_stop_without_job_is_never_refused(self):
        self.assertTrue(self.jobs.emergency_stop("simulation"))
        self.registry.disconnect("simulation")
        self.assertFalse(self.jobs.emergency_stop("simulation"))   # rien à arrêter, pas d'erreur

    def test_service_shutdown_stops_the_laser(self):
        job = self.jobs.start("simulation", self.add(LONG))
        self.assertTrue(wait_for(lambda: job.acked > 5))
        self.jobs.shutdown()
        record = self.jobs.history.get(job.id)
        self.assertEqual((record["status"], record["error"]), ("interrupted", "emergency_stop"))


class RecoveryTests(unittest.TestCase):
    def test_same_second_newest_first(self):
        # Une reprise lancée dans la même seconde que l'arrêt doit passer devant : les clients reprennent jobs[0].
        with tempfile.TemporaryDirectory() as tmp:
            history = JobHistory(tmp)
            for job_id in ("old", "new"):
                history.add({"id": job_id, "machine_id": "m", "file_id": "f", "name": "x", "status": "finished",
                             "started": "2026-12-01T10:00:00+00:00", "acked": 0, "head": None})
            self.assertEqual([r["id"] for r in history.all("m")], ["new", "old"])

    def test_running_job_becomes_interrupted_at_startup(self):
        with tempfile.TemporaryDirectory() as tmp:
            history = JobHistory(tmp)
            history.add({"id": "abc", "machine_id": "m", "file_id": "f", "name": "x", "status": "running",
                         "started": "2026-12-01T10:00:00+00:00", "acked": 0, "head": None})
            history.add({"id": "def", "machine_id": "n", "file_id": "f", "name": "y", "status": "running",
                         "started": "2026-12-01T10:00:01+00:00", "acked": 0, "head": None})
            history.save_running("m", {"job_id": "abc", "acked": 120, "head": [12.5, 3.0]})
            reopened = JobHistory(tmp)                             # redémarrage du service
            abc, other = reopened.get("abc"), reopened.get("def")
            self.assertEqual((abc["status"], abc["acked"], abc["head"], abc["error"]),
                             ("interrupted", 120, [12.5, 3.0], "service_stopped"))
            self.assertEqual(other["status"], "interrupted")      # sans point de reprise : interrompue aussi
            self.assertEqual(os.listdir(reopened.running_dir), [])


@unittest.skipIf(create_app is None, "APIFlask absent (requirements-compagnon.txt)")
class JobsApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        env = mock.patch.dict(os.environ, {"LASER_STUDIO_SIMULATION": "50"})
        env.start()
        self.addCleanup(env.stop)
        config = load_config(None)
        config.update(data_dir=self.tmp.name)
        registry = MachineRegistry(self.tmp.name, list_ports=lambda: SIM_PORTS)
        self.app = create_app(config, registry=registry)
        self.addCleanup(lambda: __import__("laser_compagnon.app", fromlist=["shutdown"]).shutdown(self.app))
        self.client = self.app.test_client()
        store = self.app.extensions["compagnon_auth"]
        code, _ = store.new_pairing_code()
        token, _ = store.pair(code, "PC")
        self.auth = {"Authorization": f"Bearer {token}"}
        registry.add("simulation", "Sim")
        self.machine = registry.connect("simulation")
        self.assertTrue(wait_for(lambda: self.machine.to_dict()["state"] == "Idle"))

    def test_upload_and_engrave_then_history(self):
        response = self.client.post("/api/1/machines/simulation/gcode", headers=self.auth,
                                    data={"file": (io.BytesIO(SHORT), "carre.gcode")},
                                    content_type="multipart/form-data")
        self.assertEqual(response.status_code, 201, response.get_json())
        job = response.get_json()
        self.assertEqual((job["name"], job["total"]), ("carre", 8))
        self.assertTrue(wait_for(lambda: self.machine.job is None))
        current = self.client.get("/api/1/machines/simulation/jobs/current", headers=self.auth).get_json()
        self.assertEqual(current["code"], "no_current_job")
        history = self.client.get("/api/1/jobs?machine=simulation", headers=self.auth).get_json()["jobs"]
        self.assertEqual([(j["id"], j["status"]) for j in history], [(job["id"], "finished")])
        log = self.client.get(f"/api/1/jobs/{job['id']}/log", headers=self.auth)
        self.assertEqual(log.mimetype, "text/plain")
        self.assertIn(b"Streamer", log.data)

    def test_clear_history_is_admin_only_and_keeps_the_running_job(self):
        store = self.app.extensions["compagnon_auth"]
        code, _ = store.new_pairing_code(role="admin")
        token, _ = store.pair(code, "Admin")
        admin = {"Authorization": f"Bearer {token}"}

        def upload(data):
            return self.client.post("/api/1/machines/simulation/gcode", headers=self.auth,
                                    data={"file": (io.BytesIO(data), "piece.gcode")},
                                    content_type="multipart/form-data").get_json()

        done = upload(SHORT)
        self.assertTrue(wait_for(lambda: self.machine.job is None))
        logs = self.app.extensions["compagnon_jobs"].logs_dir
        running = upload(LONG)
        self.assertEqual(self.client.delete("/api/1/jobs", headers=self.auth).status_code, 403)
        self.assertEqual(self.client.delete("/api/1/jobs", headers=admin).get_json(), {"removed": 1})
        history = self.client.get("/api/1/jobs", headers=self.auth).get_json()["jobs"]
        self.assertEqual([j["id"] for j in history], [running["id"]])
        self.assertFalse(os.path.exists(os.path.join(logs, f"{done['id']}.log")))
        self.client.post("/api/1/machines/simulation/jobs/current/cancel", headers=self.auth)
        self.assertTrue(wait_for(lambda: self.machine.job is None))

    def test_follow_cancel_and_stop(self):
        file_id = self.client.post("/api/1/files", headers=self.auth, content_type="multipart/form-data",
                                   data={"file": (io.BytesIO(LONG), "long.gcode")}).get_json()["id"]
        started = self.client.post("/api/1/machines/simulation/jobs", json={"file_id": file_id}, headers=self.auth)
        self.assertEqual(started.status_code, 201)
        machine = self.client.get("/api/1/machines/simulation", headers=self.auth).get_json()
        self.assertEqual(machine["job"]["id"], started.get_json()["id"])
        busy = self.client.post("/api/1/machines/simulation/jobs", json={"file_id": file_id}, headers=self.auth)
        self.assertEqual(busy.get_json()["code"], "machine_busy")
        paused = self.client.post("/api/1/machines/simulation/jobs/current/pause", headers=self.auth).get_json()
        self.assertEqual(paused["status"], "paused")
        self.client.post("/api/1/machines/simulation/jobs/current/cancel", headers=self.auth)
        self.assertTrue(wait_for(lambda: self.machine.job is None))
        stop_all = self.client.post("/api/1/stop", headers=self.auth).get_json()
        self.assertEqual(stop_all, {"machines": {"simulation": True}})
        self.assertEqual(self.client.post("/api/1/machines/inconnue/stop", headers=self.auth).get_json()["code"],
                         "machine_not_found")
        json.dumps(stop_all)

    def test_resume_refusals_reach_the_client(self):
        file_id = self.client.post("/api/1/files", headers=self.auth, content_type="multipart/form-data",
                                   data={"file": (io.BytesIO(LONG), "long.gcode")}).get_json()["id"]
        job = self.client.post("/api/1/machines/simulation/jobs", json={"file_id": file_id},
                               headers=self.auth).get_json()
        self.assertTrue(wait_for(lambda: self.machine.job is not None and self.machine.job.acked > 10))
        self.client.post("/api/1/machines/simulation/stop", headers=self.auth)
        self.assertTrue(wait_for(lambda: self.machine.job is None))
        self.machine.usb.send_command("$X")
        url = f"/api/1/machines/simulation/jobs/{job['id']}/resume-from"
        refused = self.client.post(url, headers=self.auth)
        self.assertEqual((refused.status_code >= 400, refused.get_json()["code"]), (True, "homing_required"))
        self.machine.usb.send_command("$H")
        self.machine.set_status(homed=True)
        self.machine.usb.ser.speed = 1000
        resumed = self.client.post(url, headers=self.auth)
        self.assertEqual(resumed.status_code, 201, resumed.get_json())
        self.assertTrue(wait_for(lambda: self.machine.job is None))
        history = {j["id"]: j for j in self.client.get("/api/1/jobs", headers=self.auth).get_json()["jobs"]}
        self.assertEqual(history[job["id"]]["resumed_by"], resumed.get_json()["id"])
        self.assertEqual(self.client.post(url, headers=self.auth).get_json()["code"], "already_resumed")


if __name__ == "__main__":
    unittest.main()
