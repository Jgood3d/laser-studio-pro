"""Après le reset d'un arrêt d'urgence, plus aucune ligne de l'envoi arrêté ne part : gravure, suite de commandes,
prise d'origine ou gravure en cours de lancement sur le Compagnon. Ordre forcé par des événements, sans attente au
hasard."""
import os
import sys
import tempfile
import threading
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from laser_common.grbl.commands import SOFT_RESET
from laser_common.grbl.connection import LaserUSBController
from laser_common.grbl.simulator import SIMULATED_PORT, SimulatedGrblSerial
from laser_common.grbl.workers import GcodeStreamer, send_commands
from laser_compagnon.control import MachineControl
from laser_compagnon.files import FileStore
from laser_compagnon.jobs import JobHistory, JobManager
from laser_compagnon.machines import MachineError, MachineRegistry

try:
    from laser_studio.controllers import remote_machine
    from laser_studio.controllers.workers import CommandThread
except ImportError:  # PyQt6 manquant
    remote_machine = None

WAIT = 10.0


class Port:
    """Retient ce qui est écrit, répond « ok » à chaque ligne."""
    is_open = True

    def __init__(self):
        self.written, self.queue = [], []

    @property
    def in_waiting(self):
        return len(self.queue)

    def write(self, data):
        self.written.append(bytes(data))
        if data == b"?":
            self.queue.append(b"<Idle|MPos:0.000,0.000>\r\n")
        elif data.endswith(b"\n"):
            self.queue.append(b"ok\r\n")
        return len(data)

    def readline(self):
        return self.queue.pop(0) if self.queue else b""

    def reset_input_buffer(self):
        self.queue.clear()

    def flush(self):
        pass


class WatchedLock:
    """Verrou qui signale (`waiting`) qu'un thread l'attend."""

    def __init__(self):
        self.lock, self.waiting = threading.Lock(), threading.Event()

    def __enter__(self):
        if not self.lock.acquire(blocking=False):
            self.waiting.set()
            self.lock.acquire()

    def __exit__(self, *_exc):
        self.lock.release()


def lines_after_reset(written):
    return [data for data in written[written.index(SOFT_RESET) + 1:] if data.endswith(b"\n")]


class StreamerTests(unittest.TestCase):
    def test_line_waiting_for_the_port_is_dropped(self):
        usb = LaserUSBController()
        usb.ser, usb._lock = port, lock = Port(), WatchedLock()
        sent = []
        streamer = GcodeStreamer(usb, "G1 X1 F100\nG1 X2\n", on_lines_sent=sent.extend)
        ready, held = threading.Event(), threading.Event()
        next_to_send = streamer.stream.next_to_send

        def paused():                                   # la ligne est choisie, le port est pris entre-temps
            if not held.is_set():
                ready.set()
                held.wait(WAIT)
            return next_to_send()

        streamer.stream.next_to_send = paused
        thread = threading.Thread(target=streamer.run, daemon=True)
        thread.start()
        self.assertTrue(ready.wait(WAIT))
        with lock:
            lock.waiting.clear()
            held.set()
            self.assertTrue(lock.waiting.wait(WAIT))    # l'envoi est bloqué, sa ligne en main
            streamer.stop()
            port.write(SOFT_RESET)
        thread.join(WAIT)
        self.assertFalse(thread.is_alive())
        self.assertEqual(lines_after_reset(port.written), [])
        self.assertEqual((sent, streamer.stream.next_index, streamer.stream.pending), ([], 0, 0))

    def test_reset_before_the_start_stops_the_stream(self):
        usb = LaserUSBController()
        usb.ser = port = Port()
        streamer = GcodeStreamer(usb, "G1 X1 F100\n", since=usb.last_reset)
        usb.send_raw_byte(SOFT_RESET)
        self.assertFalse(streamer.run())
        self.assertTrue(streamer.position_lost)
        self.assertEqual(lines_after_reset(port.written), [])


class CommandsTests(unittest.TestCase):
    def test_reset_cancels_the_remaining_commands(self):
        """Reset demandé pendant l'attente d'une réponse : l'attente cesse, le reset part, la suite non."""
        usb = LaserUSBController()
        usb.ser = port = Port()
        before, threads = usb.last_reset, []

        def readline():                                 # première réponse attendue : arrêt depuis un autre thread
            if not threads:
                threads.append(threading.Thread(target=usb.send_raw_byte, args=(SOFT_RESET,), daemon=True))
                threads[0].start()
                while usb.last_reset is before:
                    threads[0].join(0.001)
            return b""

        port.readline = readline
        responses = send_commands(usb, ["$H", "M3 S5", "G1 X10 F100"])
        threads[0].join(WAIT)
        self.assertEqual(len(responses), 1)
        self.assertEqual(port.written, [b"$H\n", SOFT_RESET])

    def test_late_command_is_not_sent(self):
        usb = LaserUSBController()
        usb.ser = port = Port()
        since = usb.last_reset
        usb.send_raw_byte(SOFT_RESET)
        self.assertNotEqual(usb.send_command("M3 S5", since=since), "ok")
        self.assertEqual(port.written, [SOFT_RESET])
        self.assertEqual(usb.send_command("$X"), "ok")                      # une commande demandée après passe

    @unittest.skipIf(remote_machine is None, "PyQt6 manquant")
    def test_reset_before_the_command_thread_starts(self):
        usb = LaserUSBController()
        usb.ser = port = Port()
        thread = CommandThread(usb, ["M3 S5", "G1 X10 F100"])
        usb.send_raw_byte(SOFT_RESET)
        thread.run()
        self.assertEqual(port.written, [SOFT_RESET])


class CompagnonTests(unittest.TestCase):
    """Arrêt d'urgence entre les vérifications et le premier envoi."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env = mock.patch.dict(os.environ, {"LASER_STUDIO_SIMULATION": "50"})
        env.start()
        self.addCleanup(env.stop)
        ports = [{"id": "simulation", "device": SIMULATED_PORT, "description": "", "usb": False}]
        self.registry = MachineRegistry(tmp.name, list_ports=lambda: ports)
        self.files = FileStore(tmp.name, 2 ** 20, 10 * 2 ** 20)
        self.jobs = JobManager(self.registry, self.files, JobHistory(tmp.name), tmp.name)
        self.control = MachineControl(self.registry)
        self.addCleanup(self.registry.shutdown)
        self.addCleanup(self.jobs.shutdown)
        self.registry.add("simulation", "Sim")
        self.machine = self.registry.connect("simulation")
        self.written = []
        write = SimulatedGrblSerial.write
        spy = mock.patch.object(SimulatedGrblSerial, "write",
                                lambda port, data: (self.written.append(bytes(data)), write(port, data))[1])
        spy.start()
        self.addCleanup(spy.stop)

    def stop_after(self, owner, name):
        """`owner.name` suivi d'un arrêt d'urgence."""
        action = getattr(owner, name)

        def stopped(*args):
            result = action(*args)
            self.assertTrue(self.jobs.emergency_stop("simulation"))
            return result
        return mock.patch.object(owner, name, stopped)

    def test_job_being_launched(self):
        file_id = self.files.add(b"G1 X10 F100\nG1 X0\n", {"name": "x"})["id"]
        with self.stop_after(self.jobs, "_check"):
            job = self.jobs.start("simulation", file_id)
            job.thread.join(WAIT)
        self.assertEqual(lines_after_reset(self.written), [])
        record = self.jobs.history.get(job.id)
        self.assertEqual((record["status"], record["acked"], record["position_lost"]), ("interrupted", 0, True))

    def test_commands_and_homing(self):
        with self.stop_after(self.control, "_ready"):
            with self.assertRaises(MachineError):
                self.control.go_to_work_zero("simulation")
            self.assertEqual(lines_after_reset(self.written), [])
            self.written.clear()
            done = threading.Event()
            homing = self.control._run_homing
            with mock.patch.object(self.control, "_run_homing", lambda *args: (homing(*args), done.set())):
                self.control.home("simulation")
                self.assertTrue(done.wait(WAIT))
        self.assertEqual(lines_after_reset(self.written), [])
        self.assertFalse(self.machine.to_dict()["homed"])


class _SyncThread:
    def __init__(self, target, **_options):
        self.start = target


@unittest.skipIf(remote_machine is None, "PyQt6 manquant")
class RemoteMachineTests(unittest.TestCase):
    """Laser Studio relié à un Compagnon : ce qui attend encore sur ce poste est annulé aussi."""

    def setUp(self):
        patch = mock.patch.object(remote_machine.threading, "Thread", _SyncThread)
        patch.start()
        self.addCleanup(patch.stop)
        self.client = mock.Mock()
        self.remote = remote_machine.RemoteMachine(self.client, "m", "Machine")

    def stopping(self, result):
        return lambda *_args, **_options: (self.remote.emergency_stop(), result)[1]

    def test_console_lines(self):
        self.client.command.side_effect = self.stopping({"response": "ok"})
        self.remote.console(["M3 S5", "G1 X10 F100"])
        self.assertEqual(self.client.command.call_count, 1)

    def test_job_whose_file_is_being_uploaded(self):
        self.client.upload.side_effect = self.stopping({"id": "f"})
        started, refused = mock.Mock(), mock.Mock()
        self.remote.start_job("G1 X1", "x", started, refused)
        self.client.start_job.assert_not_called()
        started.assert_not_called()
        refused.assert_called_once()

    def test_job_started_while_stopping_is_stopped_again(self):
        self.client.start_job.side_effect = self.stopping({"id": "j"})
        self.client.upload.return_value = {"id": "f"}
        self.remote.start_job("G1 X1", "x", mock.Mock(), mock.Mock())
        self.assertEqual(self.client.emergency_stop.call_count, 2)
        self.client.resume_from.side_effect = self.stopping(None)
        self.remote.resume_from("j", mock.Mock())
        self.assertEqual(self.client.emergency_stop.call_count, 4)


if __name__ == "__main__":
    unittest.main()
