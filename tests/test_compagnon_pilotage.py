"""Laser Studio Compagnon, pilotage (lot 3c), avec le graveur simulé : prise d'origine en arrière-plan, JOG et
son annulation, origine de travail, cadrage, reset et déverrouillage, refus pendant une gravure, et arrêt
d'urgence qui n'attend pas la fin d'une prise d'origine."""
import io
import os
import sys
import tempfile
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from laser_common.grbl.simulator import SIMULATED_PORT
from laser_compagnon.control import MachineControl
from laser_compagnon.files import FileStore
from laser_compagnon.jobs import JobHistory, JobManager
from laser_compagnon.machines import MachineError, MachineRegistry

try:
    from laser_compagnon.app import create_app, shutdown
    from laser_compagnon.config import load_config
except ImportError:  # APIFlask absent : pip install -r requirements-compagnon.txt
    create_app = None

SIM_PORTS = [{"id": "simulation", "device": SIMULATED_PORT, "description": "Graveur simulé", "usb": False}]
LONG = b"G21\nG90\nM4 S300\n" + b"".join(b"G1 X%d Y%d F600\n" % (100 * (i % 2), i) for i in range(40)) + b"M5\n"
BOUNDS = {"xmin": 10.0, "ymin": 20.0, "xmax": 60.0, "ymax": 50.0}


def wait_for(predicate, timeout=20.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.05)
    return False


class ControlTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        env = mock.patch.dict(os.environ, {"LASER_STUDIO_SIMULATION": "50"})
        env.start()
        self.addCleanup(env.stop)
        self.registry = MachineRegistry(self.tmp.name, list_ports=lambda: SIM_PORTS)
        self.files = FileStore(self.tmp.name, 2 ** 20, 10 * 2 ** 20)
        self.jobs = JobManager(self.registry, self.files, JobHistory(self.tmp.name), self.tmp.name)
        self.control = MachineControl(self.registry)
        self.addCleanup(self.registry.shutdown)
        self.addCleanup(self.jobs.shutdown)
        self.registry.add("simulation", "Sim")
        self.machine = self.registry.connect("simulation")
        self.assertTrue(self.idle())

    def idle(self):
        return wait_for(lambda: self.machine.query_state() == "Idle")

    def x(self):
        self.machine.query_state()
        return self.machine.to_dict()["position"]["x"]

    def assertCode(self, code, action, *args):
        with self.assertRaises(MachineError) as ctx:
            action(*args)
        self.assertEqual(ctx.exception.code, code)

    def test_homing_runs_in_the_background(self):
        machine = self.control.home("simulation")
        self.assertEqual(machine.activity, "homing")
        self.assertTrue(wait_for(lambda: self.machine.to_dict()["homed"]))
        self.assertIsNone(self.machine.activity)
        self.machine.grbl_settings["$22"] = "0"
        self.assertCode("homing_disabled", self.control.home, "simulation")

    def test_jog_zero_and_back(self):
        self.control.jog("simulation", 10, 0, 3000)
        self.assertTrue(wait_for(lambda: self.x() == 10.0))
        self.control.set_work_zero("simulation")                 # G92 : origine de travail à X10
        self.assertTrue(wait_for(lambda: self.x() == 0.0))       # position de travail, plus la position machine
        self.control.jog("simulation", 5, 0, 3000)
        self.assertTrue(wait_for(lambda: self.x() == 5.0))
        self.assertTrue(self.idle())
        self.control.go_to_work_zero("simulation")
        self.assertTrue(wait_for(lambda: self.x() == 0.0))
        self.assertCode("invalid_jog", self.control.jog, "simulation", 0, 0, 1000)

    def test_jog_cancel(self):
        self.control.jog("simulation", 300, 0, 300)              # lent : 60 s réelles, 1,2 s simulées
        self.assertTrue(wait_for(lambda: self.machine.query_state() == "Jog"))
        self.control.jog_cancel("simulation")
        self.assertTrue(self.idle())
        self.assertLess(self.x(), 300.0)

    def test_frame(self):
        self.control.frame("simulation", BOUNDS, 0.5, 3000)
        self.assertTrue(self.idle())
        self.assertEqual(self.machine.to_dict()["position"]["x"], 10.0)    # retour au coin de départ
        too_big = {"xmin": 0.0, "ymin": 0.0, "xmax": 500.0, "ymax": 10.0}
        self.assertCode("out_of_bounds", self.control.frame, "simulation", too_big, 0.5, 3000)
        self.assertCode("invalid_power", self.control.frame, "simulation", BOUNDS, 50, 3000)

    def laser_on(self):
        return self.machine.usb.ser._laser_on

    def test_point_holds_the_laser_still_then_switches_it_off(self):
        """Pointage du centre : laser allumé, tête immobile au point ; éteint sur demande, ou par le Compagnon au
        bout de la durée."""
        self.control.point("simulation", 30.0, 25.0, 0.5)
        self.assertTrue(self.idle())
        self.assertEqual(self.machine.to_dict()["position"]["x"], 30.0)
        self.assertTrue(self.laser_on())
        self.control.point_off("simulation")
        self.assertFalse(self.laser_on())
        self.control.point("simulation", 20.0, 25.0, 0.5, seconds=0.2)
        self.assertTrue(self.laser_on())
        self.assertTrue(wait_for(lambda: not self.laser_on(), timeout=5))
        self.assertCode("invalid_power", self.control.point, "simulation", 0, 0, 50)
        self.assertCode("invalid_duration", self.control.point, "simulation", 0, 0, 0.5, 31)

    def test_reset_in_motion_then_unlock(self):
        self.control.home("simulation")
        self.assertTrue(wait_for(lambda: self.machine.to_dict()["homed"]))
        self.control.jog("simulation", 300, 0, 300)
        self.assertTrue(wait_for(lambda: self.machine.query_state() == "Jog"))
        self.control.reset("simulation")
        self.assertFalse(self.machine.to_dict()["homed"])        # reset en mouvement : position perdue
        self.assertTrue(wait_for(lambda: self.machine.query_state() == "Alarm"))
        self.assertCode("machine_alarm", self.control.jog, "simulation", 1, 0, 1000)
        self.control.unlock("simulation")
        self.assertTrue(self.idle())

    def test_resume_a_pause_outside_a_job(self):
        """Graveur en pause hors gravure (Hold à la connexion) : la reprise l'en sort ; refusée s'il n'est pas en
        pause."""
        self.assertCode("machine_not_idle", self.control.resume, "simulation")
        self.control.jog("simulation", 300, 0, 300)
        self.assertTrue(wait_for(lambda: self.machine.query_state() == "Jog"))
        self.machine.usb.send_raw_byte(b"!")
        self.assertTrue(wait_for(lambda: self.machine.query_state() == "Hold"))
        self.assertCode("machine_not_idle", self.control.jog, "simulation", 1, 0, 1000)
        self.machine.grbl_settings = {}                         # en pause à la connexion : $$ refusé par GRBL
        self.assertEqual(self.control.ensure_settings("simulation"), {})
        self.control.resume("simulation")
        self.assertTrue(self.idle())
        self.assertEqual(self.x(), 300.0)
        self.assertIn("$130", self.control.ensure_settings("simulation"))   # relus à la sortie de pause

    def test_refused_during_a_job(self):
        job = self.jobs.start("simulation", self.files.add(LONG)["id"])
        for action, args in ((self.control.jog, (1, 0, 1000)), (self.control.home, ()),
                             (self.control.set_work_zero, ()), (self.control.reset, ())):
            with self.subTest(action=action.__name__):
                self.assertCode("machine_busy", action, "simulation", *args)
        self.jobs.cancel("simulation")
        self.assertTrue(wait_for(lambda: self.machine.job is None))
        self.assertEqual(self.jobs.history.get(job.id)["status"], "cancelled")

    def test_emergency_stop_does_not_wait_for_homing(self):
        with mock.patch("laser_common.grbl.simulator.HOMING_SECONDS", 200.0):   # 4 s simulées
            self.control.home("simulation")
            time.sleep(0.3)
            self.assertCode("machine_busy", self.control.jog, "simulation", 1, 0, 1000)
            self.assertCode("machine_busy", self.jobs.start, "simulation", self.files.add(LONG)["id"])
            start = time.monotonic()
            self.assertTrue(self.jobs.emergency_stop("simulation"))
            self.assertLess(time.monotonic() - start, 1.0)       # pas d'attente du verrou du port
            self.assertTrue(wait_for(lambda: self.machine.activity is None, timeout=10))
        self.assertFalse(self.machine.to_dict()["homed"])


@unittest.skipIf(create_app is None, "APIFlask absent (requirements-compagnon.txt)")
class ControlApiTests(unittest.TestCase):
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
        self.addCleanup(shutdown, self.app)
        self.client = self.app.test_client()
        store = self.app.extensions["compagnon_auth"]
        code, _ = store.new_pairing_code()
        token, _ = store.pair(code, "PC")
        self.auth = {"Authorization": f"Bearer {token}"}
        registry.add("simulation", "Sim")
        self.machine = registry.connect("simulation")
        self.assertTrue(wait_for(lambda: self.machine.query_state() == "Idle"))

    def post(self, path, **kwargs):
        return self.client.post(f"/api/1/machines/simulation/{path}", headers=self.auth, **kwargs)

    def test_home_jog_frame(self):
        home = self.post("home")
        self.assertEqual((home.status_code, home.get_json()["activity"]), (202, "homing"))
        self.assertTrue(wait_for(lambda: self.machine.to_dict()["homed"]))
        self.assertEqual(self.post("jog", json={"dx": 5, "speed": 2000}).status_code, 200)
        self.assertTrue(wait_for(lambda: self.machine.query_state() == "Idle"))
        file_id = self.client.post("/api/1/files", headers=self.auth, content_type="multipart/form-data",
                                   data={"file": (io.BytesIO(LONG), "long.gcode")}).get_json()["id"]
        self.assertEqual(self.post("frame", json={"file_id": file_id}).status_code, 200)

    def test_errors(self):
        self.assertEqual(self.post("frame", json={"bounds": {"xmin": 1}}).get_json()["code"], "invalid_bounds")
        self.assertEqual(self.post("frame", json={"bounds": BOUNDS, "power_pct": 50}).status_code, 422)
        for paths in ([[[1, 1]]], [[[1, 1], [2]]]):                          # 2 points au moins, [x, y]
            self.assertEqual(self.post("frame", json={"paths": paths}).get_json()["code"], "invalid_paths")
        too_big = [[[0, 0], [500, 0], [0, 0]]]
        self.assertEqual(self.post("frame", json={"paths": too_big}).get_json()["code"], "out_of_bounds")
        self.assertEqual(self.post("jog", json={"dx": 0}).get_json()["code"], "invalid_jog")
        self.assertEqual(self.client.post("/api/1/machines/simulation/unlock").status_code, 401)


if __name__ == "__main__":
    unittest.main()
