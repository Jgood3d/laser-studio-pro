"""Laser Studio Compagnon, machines (lot 2c) : identifiant stable des ports, validation, réglages,
connexion au graveur simulé avec sondage d'état dans un thread, port perdu, et API."""
import os
import sys
import tempfile
import time
import unittest
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from laser_common.grbl.simulator import SIMULATED_PORT  # noqa: E402
from laser_compagnon.machines import MachineError, MachineRegistry, port_id  # noqa: E402

try:
    from laser_compagnon.app import create_app
    from laser_compagnon.config import load_config
except ImportError:  # APIFlask absent : pip install -r requirements-compagnon.txt
    create_app = None

SIM_PORTS = [{"id": "simulation", "device": SIMULATED_PORT, "description": "Graveur simulé", "usb": False}]


def wait_for(predicate, timeout=5.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.05)
    return False


class PortIdTests(unittest.TestCase):
    def info(self, device, vid=None, pid=None, serial_number=None, location=None):
        return SimpleNamespace(device=device, vid=vid, pid=pid, serial_number=serial_number, location=location)

    def test_serial_number_survives_a_new_device_name(self):
        a = self.info("/dev/ttyUSB0", 0x1A86, 0x7523, serial_number="ABC")
        b = self.info("/dev/ttyUSB3", 0x1A86, 0x7523, serial_number="ABC")
        self.assertEqual(port_id(a), port_id(b))

    def test_without_serial_number_the_usb_socket_is_used(self):
        a = self.info("/dev/ttyUSB0", 0x1A86, 0x7523, location="1-1.2")
        self.assertEqual(port_id(a), port_id(self.info("/dev/ttyUSB1", 0x1A86, 0x7523, location="1-1.2")))
        self.assertNotEqual(port_id(a), port_id(self.info("/dev/ttyUSB0", 0x1A86, 0x7523, location="1-1.3")))

    def test_simulated_port(self):
        self.assertEqual(port_id(self.info(SIMULATED_PORT)), "simulation")


class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        env = mock.patch.dict(os.environ, {"LASER_STUDIO_SIMULATION": "100"})
        env.start()
        self.addCleanup(env.stop)
        self.ports = list(SIM_PORTS)
        self.registry = MachineRegistry(self.tmp.name, list_ports=lambda: self.ports)
        self.addCleanup(self.registry.shutdown)

    def test_add_is_saved_and_reloaded(self):
        self.registry.add("simulation", "Atelier", 115200)
        reloaded = MachineRegistry(self.tmp.name, list_ports=lambda: self.ports)
        self.assertEqual(reloaded.get("simulation").settings(),
                         {"id": "simulation", "name": "Atelier", "baudrate": 115200, "camera_id": None})
        self.assertEqual(self.registry.ports()[0]["machine_id"], "simulation")

    def test_add_errors(self):
        for args, code in ((("absent", "X"), "port_not_found"), (("simulation", " "), "invalid_name"),
                           (("simulation", "X", 1234), "invalid_baudrate")):
            with self.subTest(code=code), self.assertRaises(MachineError) as ctx:
                self.registry.add(*args)
            self.assertEqual(ctx.exception.code, code)
        self.registry.add("simulation", "Atelier")
        with self.assertRaises(MachineError) as ctx:
            self.registry.add("simulation", "Encore")
        self.assertEqual(ctx.exception.code, "machine_exists")

    def test_connect_polls_the_state_then_disconnects(self):
        self.registry.add("simulation", "Atelier")
        machine = self.registry.connect("simulation")
        self.assertTrue(wait_for(lambda: machine.to_dict()["state"] == "Idle"), machine.to_dict())
        status = machine.to_dict()
        self.assertEqual((status["connected"], status["device"]), (True, SIMULATED_PORT))
        self.assertEqual(status["position"], {"x": 0.0, "y": 0.0, "z": 0.0})
        self.registry.disconnect("simulation")
        self.assertFalse(machine.to_dict()["connected"])
        self.assertFalse(machine.usb)

    def test_connected_machine_keeps_its_baudrate_and_is_not_forgotten(self):
        self.registry.add("simulation", "Atelier")
        self.registry.connect("simulation")
        for action in (lambda: self.registry.update("simulation", baudrate=9600),
                       lambda: self.registry.remove("simulation")):
            with self.assertRaises(MachineError) as ctx:
                action()
            self.assertEqual(ctx.exception.code, "machine_connected")
        self.registry.update("simulation", name="Atelier 2")              # le nom, lui, peut changer
        self.registry.disconnect("simulation")
        self.registry.remove("simulation")
        self.assertEqual(self.registry.all(), [])

    def test_unplugged_engraver(self):
        self.registry.add("simulation", "Atelier")
        self.ports.clear()
        with self.assertRaises(MachineError) as ctx:
            self.registry.connect("simulation")
        self.assertEqual(ctx.exception.code, "machine_absent")

    def test_port_lost_while_connected(self):
        self.registry.add("simulation", "Atelier")
        machine = self.registry.connect("simulation")
        machine._on_lost()                                     # rappel du sondage : câble débranché
        status = machine.to_dict()
        self.assertEqual((status["connected"], status["error"]), (False, "port_lost"))
        self.registry.connect("simulation")                    # rebranché : on peut se reconnecter
        self.assertTrue(machine.connected)

    def test_connect_failure(self):
        failing = SimpleNamespace(connect=lambda *_: False)
        registry = MachineRegistry(self.tmp.name, list_ports=lambda: self.ports, usb_factory=lambda: failing)
        registry.add("simulation", "Atelier")
        with self.assertRaises(MachineError) as ctx:
            registry.connect("simulation")
        self.assertEqual((ctx.exception.code, ctx.exception.status), ("connect_failed", 502))
        self.assertEqual(registry.get("simulation").to_dict()["error"], "connect_failed")


@unittest.skipIf(create_app is None, "APIFlask absent (requirements-compagnon.txt)")
class MachinesApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        env = mock.patch.dict(os.environ, {"LASER_STUDIO_SIMULATION": "100"})
        env.start()
        self.addCleanup(env.stop)
        config = load_config(None)
        config.update(data_dir=self.tmp.name)
        registry = MachineRegistry(self.tmp.name, list_ports=lambda: SIM_PORTS)
        self.addCleanup(registry.shutdown)
        self.client = create_app(config, registry=registry).test_client()
        store = self.client.application.extensions["compagnon_auth"]
        self.admin = self.token(store, "admin")
        self.operator = self.token(store, "operator")

    def token(self, store, role):
        code, _ = store.new_pairing_code(role)
        token, _ = store.pair(code, role)
        return {"Authorization": f"Bearer {token}"}

    def test_operator_cannot_validate_ports(self):
        self.assertEqual(self.client.get("/api/1/ports", headers=self.operator).status_code, 403)
        response = self.client.post("/api/1/machines", json={"port": "simulation", "name": "X"}, headers=self.operator)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.client.get("/api/1/machines").status_code, 401)

    def test_admin_validates_then_operator_connects(self):
        ports = self.client.get("/api/1/ports", headers=self.admin).get_json()["ports"]
        self.assertEqual((ports[0]["id"], ports[0]["machine_id"]), ("simulation", None))
        response = self.client.post("/api/1/machines", json={"port": "simulation", "name": "Atelier"},
                                    headers=self.admin)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.get_json()["baudrate"], 115200)
        body = self.client.post("/api/1/machines/simulation/connect", headers=self.operator).get_json()
        self.assertTrue(body["connected"])
        self.assertTrue(wait_for(lambda: self.client.get("/api/1/machines/simulation", headers=self.operator)
                                 .get_json()["state"] == "Idle"))
        listed = self.client.get("/api/1/machines", headers=self.operator).get_json()["machines"]
        self.assertEqual([m["name"] for m in listed], ["Atelier"])
        conflict = self.client.delete("/api/1/machines/simulation", headers=self.admin).get_json()
        self.assertEqual(conflict["code"], "machine_connected")
        body = self.client.post("/api/1/machines/simulation/disconnect", headers=self.operator).get_json()
        self.assertFalse(body["connected"])
        renamed = self.client.patch("/api/1/machines/simulation", json={"name": "Phecda"}, headers=self.admin)
        self.assertEqual(renamed.get_json()["name"], "Phecda")
        self.assertEqual(self.client.delete("/api/1/machines/simulation", headers=self.admin).status_code, 204)

    def test_errors_have_their_code(self):
        self.assertEqual(self.client.get("/api/1/machines/inconnue", headers=self.operator).get_json()["code"],
                         "machine_not_found")
        response = self.client.post("/api/1/machines", json={"port": "simulation", "name": "X", "baudrate": 1},
                                    headers=self.admin)
        self.assertEqual(response.status_code, 422)                   # vitesse refusée par le schéma


if __name__ == "__main__":
    unittest.main()
