"""Laser Studio Compagnon, événements temps réel (lot 3d) : différences publiées (machines, position, gravures,
ports, fichiers, alertes), flux SSE (état complet d'abord, maintien de la connexion), limite de clients,
client trop lent, et API. Échantillonnage appelé à la main : résultats sans dépendre du rythme du thread."""
import json
import os
import queue
import sys
import tempfile
import time
import threading
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from laser_common.grbl.simulator import SIMULATED_PORT
from laser_compagnon import events as ev
from laser_compagnon.files import FileStore
from laser_compagnon.jobs import JobHistory, JobManager
from laser_compagnon.machines import MachineRegistry

try:
    from laser_compagnon.app import create_app, shutdown
    from laser_compagnon.config import load_config
except ImportError:  # APIFlask absent : pip install -r requirements-compagnon.txt
    create_app = None

SIM = {"id": "simulation", "device": SIMULATED_PORT, "description": "Graveur simulé", "usb": False}
SHORT = b"G21\nG90\nM4 S300\nG1 X10 Y0 F3000\nG1 X10 Y10\nM5\n"


def parse(message):
    """Message SSE -> (type, données)."""
    fields = dict(line.split(": ", 1) for line in message.strip().splitlines() if not line.startswith(":"))
    return fields["event"], json.loads(fields["data"])


def wait_for(predicate, timeout=20.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.05)
    return False


class EventBusTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        env = mock.patch.dict(os.environ, {"LASER_STUDIO_SIMULATION": "50"})
        env.start()
        self.addCleanup(env.stop)
        self.ports = [dict(SIM)]
        self.registry = MachineRegistry(self.tmp.name, list_ports=lambda: self.ports)
        self.files = FileStore(self.tmp.name, 2 ** 20, 10 * 2 ** 20)
        self.jobs = JobManager(self.registry, self.files, JobHistory(self.tmp.name), self.tmp.name)
        self.addCleanup(self.registry.shutdown)
        self.addCleanup(self.jobs.shutdown)
        self.temperature = 40.0
        self.throttled = 0
        self.bus = ev.EventBus(self.registry, self.files, self.jobs, self.tmp.name,
                               temperature=lambda: self.temperature, throttled=lambda: self.throttled)
        self.inbox = queue.Queue()
        self.bus._subscribers.append(self.inbox)          # abonné sans thread : sample() appelé à la main
        self.clock = 1000.0

    def sample(self, advance=0.3):
        self.clock += advance
        self.bus.sample(self.clock)
        received = []
        while not self.inbox.empty():
            received.append(parse(self.inbox.get()))
        return received

    def types(self, received):
        return [event_type for event_type, _ in received]

    def test_machines_and_position(self):
        self.registry.add("simulation", "Sim")
        added = self.sample()
        self.assertEqual(added[0], ("machine.added", added[0][1]))
        self.assertNotIn("position", added[0][1])
        machine = self.registry.connect("simulation")
        self.assertTrue(wait_for(lambda: machine.to_dict()["state"] == "Idle"))
        received = self.sample()
        self.assertIn("machine.state", self.types(received))
        position = dict(received)["machine.position"]
        self.assertEqual(position, {"machine_id": "simulation", "x": 0.0, "y": 0.0, "z": 0.0})
        self.assertEqual(self.sample(), [])                     # rien n'a changé : rien n'est publié
        self.registry.disconnect("simulation")
        self.registry.remove("simulation")
        self.assertEqual(self.types(self.sample()), ["machine.removed"])

    def test_job_progress_then_finished(self):
        self.registry.add("simulation", "Sim")
        machine = self.registry.connect("simulation")
        self.assertTrue(wait_for(lambda: machine.query_state() == "Idle"))
        self.sample()
        job = self.jobs.start("simulation", self.files.add(SHORT)["id"])
        received = self.sample()
        self.assertEqual(dict(received)["job.progress"]["id"], job.id)
        self.assertTrue(wait_for(lambda: machine.job is None))
        finished = dict(self.sample(advance=1.1))["job.finished"]
        self.assertEqual((finished["id"], finished["status"]), (job.id, "finished"))
        self.assertNotIn("job.finished", self.types(self.sample(advance=1.1)))    # une seule fois

    def test_job_ended_between_two_samples_is_finished_once(self):
        """Gravure commencée et finie entre deux relevés (jamais vue en cours) : son job.finished part quand même."""
        self.registry.add("simulation", "Sim")
        machine = self.registry.connect("simulation")
        self.assertTrue(wait_for(lambda: machine.query_state() == "Idle"))
        self.sample()
        job = self.jobs.start("simulation", self.files.add(SHORT)["id"])
        self.assertTrue(wait_for(lambda: machine.job is None))
        finished = [data for event_type, data in self.sample() if event_type == "job.finished"]
        self.assertEqual([(f["id"], f["status"]) for f in finished], [(job.id, "finished")])

    def test_ports_and_files(self):
        self.sample()
        self.ports.append({"id": "abc123", "device": "/dev/ttyUSB0", "description": "CH340", "usb": True})
        self.assertEqual(self.types(self.sample(advance=2.1)), ["port.added"])
        self.ports.pop()
        removed = self.sample(advance=2.1)
        self.assertEqual(removed, [("port.removed", {"id": "abc123", "device": "/dev/ttyUSB0",
                                                     "description": "CH340", "usb": True})])
        record = self.files.add(SHORT, {"name": "Carré"})
        self.assertEqual(dict(self.sample(advance=2.1))["file.added"]["name"], "Carré")
        self.files.delete(record["id"])
        self.assertEqual(self.sample(advance=2.1), [("file.removed", {"id": record["id"]})])

    def test_system_warning_once(self):
        self.sample(advance=31)
        self.temperature = 80.0
        warnings = self.sample(advance=31)
        self.assertEqual(warnings, [("system.warning", {"code": "cpu_hot", "temperature_c": 80.0})])
        self.assertEqual(self.sample(advance=31), [])           # toujours chaud : pas de répétition

    def test_power_warning_once_while_undervoltage(self):
        self.sample(advance=31)
        self.throttled = 0x50005                     # valeur relevée sur le Raspberry de Julien
        warnings = self.sample(advance=31)
        self.assertEqual(warnings, [("system.warning", {"code": "power_low", "undervoltage": True,
                                                        "throttled": True})])
        self.assertEqual(self.sample(advance=31), [])
        self.throttled = 0x50000                     # revenu à la normale : survenu seulement (pas d'alerte)
        self.assertEqual(self.sample(advance=31), [])
        self.throttled = 0x1
        self.assertEqual(dict(self.sample(advance=31))["system.warning"]["throttled"], False)

    def test_no_power_warning_outside_raspberry(self):
        self.throttled = None
        self.assertEqual(self.sample(advance=31), [])


class PowerStateTests(unittest.TestCase):
    def test_flags(self):
        self.assertIsNone(ev.power_state(None))
        self.assertEqual(ev.power_state(0x50005), {"undervoltage": True, "throttled": True,
                                                   "undervoltage_since_boot": True, "raw": "0x50005",
                                                   "voltage_v": None})
        self.assertEqual(ev.power_state(0, 5.1)["voltage_v"], 5.1)
        self.assertEqual(ev.power_state(0)["undervoltage"], False)

    def test_reads_the_status_word(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "get_throttled")
            with open(path, "w", encoding="ascii") as f:
                f.write("0x50005\n")
            self.assertEqual(ev.cpu_throttled(path), 0x50005)
            self.assertIsNone(ev.cpu_throttled(os.path.join(tmp, "absent")))


class ThrottledFallbackTests(unittest.TestCase):
    def test_falls_back_to_vcgencmd(self):
        done = mock.Mock(stdout="throttled=0x50005\n")
        with mock.patch.object(ev, "THROTTLED_FILES", ("/absent/one", "/absent/two")), \
                mock.patch("laser_compagnon.events.subprocess.run", return_value=done):
            self.assertEqual(ev.cpu_throttled(), 0x50005)

    def test_none_when_nothing_answers(self):
        with mock.patch.object(ev, "THROTTLED_FILES", ("/absent/one",)), \
                mock.patch("laser_compagnon.events.subprocess.run", side_effect=FileNotFoundError):
            self.assertIsNone(ev.cpu_throttled())


class SupplyVoltageTests(unittest.TestCase):
    def run_with(self, **kwargs):
        with mock.patch("laser_compagnon.events.subprocess.run", **kwargs):
            return ev.supply_voltage()

    def test_reads_the_pmic_voltage(self):
        done = mock.Mock(stdout="EXT5V_V volt(24)=4.91650000V\n")
        self.assertEqual(self.run_with(return_value=done), 4.92)

    def test_none_without_the_command_or_the_measure(self):
        self.assertIsNone(self.run_with(side_effect=FileNotFoundError))
        self.assertIsNone(self.run_with(return_value=mock.Mock(stdout="error=1 error_msg=\"Command not registered\"")))


class StreamTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.registry = MachineRegistry(self.tmp.name, list_ports=list)
        files = FileStore(self.tmp.name, 2 ** 20, 10 * 2 ** 20)
        self.bus = ev.EventBus(self.registry, files, JobManager(self.registry, files, JobHistory(self.tmp.name),
                                                                self.tmp.name), self.tmp.name,
                               # pas la vraie température : un poste chargé (suite en parallèle) dépasse 75 °C
                               temperature=lambda: None, throttled=lambda: None)
        self.addCleanup(self.bus.close)                        # le thread d'échantillonnage s'arrête avec le test

    def test_snapshot_first_then_events_and_keepalive(self):
        subscriber = self.bus.subscribe()
        flow = ev.stream(self.bus, subscriber, keepalive=0.1)
        self.assertEqual(next(flow), "retry: 3000\n\n")
        self.assertEqual(parse(next(flow)), ("snapshot", {"machines": []}))
        self.bus.publish("machine.added", {"id": "x"})
        self.assertEqual(parse(next(flow)), ("machine.added", {"id": "x"}))
        self.assertEqual(next(flow), ": keepalive\n\n")
        flow.close()                                            # client parti
        self.assertEqual(self.bus._subscribers, [])

    def test_subscriber_limit(self):
        subscribers = [self.bus.subscribe() for _ in range(ev.MAX_SUBSCRIBERS)]
        with self.assertRaises(ev.TooManySubscribers):
            self.bus.subscribe()
        self.bus.unsubscribe(subscribers[0])
        self.bus.subscribe()

    def test_slow_client_is_dropped(self):
        with mock.patch.object(ev, "QUEUE_SIZE", 3):
            subscriber = self.bus.subscribe()
        flow = ev.stream(self.bus, subscriber, keepalive=0.1)
        next(flow), next(flow)
        for i in range(5):
            self.bus.publish("machine.added", {"id": i})
        self.assertNotIn(subscriber, self.bus._subscribers)
        rest = list(flow)                                       # le flux se termine
        self.assertTrue(all(message.startswith("id:") for message in rest))

    def test_close_ends_every_stream_and_the_sampling_thread(self):
        subscriber = self.bus.subscribe()
        thread = self.bus._thread
        self.bus.close()                                        # arrêt du service
        self.assertIsNone(subscriber.get(timeout=1))            # fin du flux
        thread.join(timeout=2)
        self.assertFalse(thread.is_alive())

    def test_a_stream_closed_by_the_garbage_collector_does_not_lock_the_bus(self):
        """Le ramasse-miettes ferme un flux abandonné (unsubscribe) dans un fil qui tient déjà le verrou
        (pendant subscribe ou publish) : rien ne doit se bloquer."""
        subscriber = self.bus.subscribe()
        done = threading.Event()

        def gc_during_subscribe():
            with self.bus._lock:
                self.bus.unsubscribe(subscriber)
                self.bus.publish("job.progress", {})
            done.set()

        threading.Thread(target=gc_during_subscribe, daemon=True).start()
        if not done.wait(2):
            self.bus._lock = threading.RLock()       # verrou perdu : un neuf, pour que la suite ne se bloque pas
            self.fail("verrou du flux d'événements bloqué")


@unittest.skipIf(create_app is None, "APIFlask absent (requirements-compagnon.txt)")
class EventsApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        config = load_config(None)
        config.update(data_dir=self.tmp.name)
        self.app = create_app(config, registry=MachineRegistry(self.tmp.name, list_ports=list))
        self.addCleanup(shutdown, self.app)
        self.client = self.app.test_client()
        store = self.app.extensions["compagnon_auth"]
        code, _ = store.new_pairing_code()
        token, _ = store.pair(code, "PC")
        self.auth = {"Authorization": f"Bearer {token}"}

    def test_stream_over_http(self):
        response = self.client.get("/api/1/events", headers=self.auth, buffered=False)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "text/event-stream")
        chunks = response.iter_encoded()
        self.assertEqual(next(chunks), b"retry: 3000\n\n")
        self.assertEqual(parse(next(chunks).decode())[0], "snapshot")
        response.close()
        self.assertTrue(wait_for(lambda: self.app.extensions["compagnon_events"]._subscribers == []))

    def test_refusals(self):
        self.assertEqual(self.client.get("/api/1/events").status_code, 401)
        with mock.patch.object(ev, "MAX_SUBSCRIBERS", 0):
            response = self.client.get("/api/1/events", headers=self.auth)
        self.assertEqual((response.status_code, response.get_json()["code"]), (503, "too_many_listeners"))


if __name__ == "__main__":
    unittest.main()
