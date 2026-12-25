"""Graveurs GRBL pas tout à fait standard : rapport d'état à deux axes, position absente ou illisible, champs
inconnus. Tolérant sur la forme, jamais sur la sécurité : un vrai silence et une alarme restent détectés, une
position inconnue le reste (NaN, jamais 0)."""
import json
import math
import os
import sys
import tempfile
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from laser_common.grbl.commands import homing_support, parse_grbl_settings, read_grbl_settings
from laser_common.grbl.connection import LaserUSBController
from laser_common.grbl.simulator import SIMULATED_PORT, SimulatedGrblSerial
from laser_common.grbl.streaming import resume_gcode
from laser_common.grbl.workers import GcodeStreamer, StatusPoller, hold_then_reset
from laser_compagnon.control import MachineControl
from laser_compagnon.files import FileStore
from laser_compagnon.jobs import JobHistory, JobManager
from laser_compagnon.machines import MachineError, MachineRegistry

try:
    from PyQt6.QtWidgets import QApplication, QWidget
    from laser_studio.controllers.workers import StatusPollThread
    from laser_studio.ui.machine.status.position import NO_VALUE, AxisPositionRow
    from laser_studio.ui.statusbar.status_bar import StatusBar
    from laser_studio.ui.tabs.preview_2d.tab import Preview2DTab
except ImportError:  # PyQt6, pyqtgraph... manquants
    QApplication = None

# Premier état envoyé par une Longer Ray5 : pas d'axe Z.
TWO_AXES = "<Idle|MPos:0.000,0.000|FS:0,0|WCO:-3.000,0.000|Heap:89916>"
NO_POSITION = "<Idle|FS:0,0>"
JOB = "G21\nG90\nM4 S300\n" + "".join(f"G1 X{100 * (i % 2)} Y{i} F600\n" for i in range(40)) + "M5\n"


def wait_for(predicate, timeout=20.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.02)
    return False


class ScriptedPort:
    """Port série qui répond toujours `report` à « ? » (None : muet) et `replies` aux autres lignes."""
    is_open = True

    def __init__(self, report, replies=("ok",)):
        self.report = report
        self.replies = replies
        self.queue = []

    @property
    def in_waiting(self):
        return len(self.queue)

    def write(self, data):
        if data == b"?":
            self.queue += [self.report] if self.report else []
        elif data.endswith(b"\n"):
            self.queue += self.replies
        return len(data)

    def readline(self):
        return (self.queue.pop(0) + "\r\n").encode() if self.queue else b""

    def reset_input_buffer(self):
        self.queue.clear()


def controller(report, **options):
    usb = LaserUSBController()
    usb.ser = ScriptedPort(report, **options)
    return usb


class StatusLineTests(unittest.TestCase):
    def status(self, line):
        return LaserUSBController().update_last_status(line)

    def test_two_axes_and_their_work_offset(self):
        self.assertEqual(self.status(TWO_AXES), ("Idle", 3.0, 0.0, 0.0))
        self.assertEqual(self.status("<Run|WPos:1.500,-2.000|FS:0,0>"), ("Run", 1.5, -2.0, 0.0))

    def test_other_shapes(self):
        for line, expected in {
            "<Run|MPos:1.000,2.000,3.000,4.000,5.000|FS:0,0>": ("Run", 1.0, 2.0, 3.0),     # axes suivants ignorés
            "<Hold:0|Bf:15,128|FS:0,0|X:1,2|MPos:1.000,2.000>": ("Hold", 1.0, 2.0, 0.0),    # ordre, champ inconnu
            "<Door:1|MPos:1.000,2.000,0.000>": ("Door", 1.0, 2.0, 0.0),
            "<Bizarre|MPos:1.000,2.000>": ("Bizarre", 1.0, 2.0, 0.0),
            "< Idle | MPos: 1.000, 2.000 | FS: 0, 0 >": ("Idle", 1.0, 2.0, 0.0),
            # Grbl 0.9 : champs séparés par des virgules, les deux positions à la fois.
            "<Idle,MPos:5.000,0.500,7.000,WPos:1.000,-5.500,0.000>": ("Idle", 1.0, -5.5, 0.0),
        }.items():
            with self.subTest(line=line):
                self.assertEqual(self.status(line), expected)

    def test_alive_without_a_readable_position(self):
        """Le graveur a répondu, sa position reste inconnue : NaN, surtout pas 0."""
        for line in (NO_POSITION, "<Idle>", "<Idle|MPos:|FS:0,0>", "<Idle|MPos:1.000|FS:0,0>",
                     "<Idle|MPos:1.000,2.|FS:0,0>", "<Idle|MPos:1.000,-|FS:0,0>", "<Idle|MPos:1.000,2.000,|FS:0,0>",
                     "<Idle|MPos:12.345,67|FS:0,0>", "<Idle|MPos:12.34567.890,0.000|FS:0,0>",
                     "<Idle|MPos:1.000,2.000|WCO:-3.000,->"):
            with self.subTest(line=line):
                state, x, y, _z = self.status(line)
                self.assertEqual(state, "Idle")
                self.assertTrue(math.isnan(x) and math.isnan(y))

    def test_truncated_line_is_not_a_report(self):
        for line in ("<Idle|MPos:1.000,2.0", "<Idle|MPos:1.000,2.000,3.0", "<Idle|MP<Idle|MPos:1.000,2.000>",
                     "MPos:1.000,2.000|FS:0,0>", "ok", ""):
            with self.subTest(line=line):
                usb = LaserUSBController()
                self.assertIsNone(usb.update_last_status(line))
                self.assertIsNone(usb.last_state)

    def test_unreadable_offset_hides_the_position_until_the_next_one(self):
        usb = LaserUSBController()
        usb.update_last_status(TWO_AXES)
        usb.update_last_status("<Idle|MPos:0.000,0.000|WCO:-3.0x0,0.000>")
        self.assertTrue(math.isnan(usb.update_last_status("<Idle|MPos:0.000,0.000>")[1]))
        self.assertEqual(usb.update_last_status(TWO_AXES)[1], 3.0)


class SettingsTests(unittest.TestCase):
    def test_comments_spaces_and_stray_lines(self):
        settings = parse_grbl_settings(",63,1024]\n$22=1 (homing cycle, bool)\n $32 = 1\n[MSG:x=1]\nok")
        self.assertEqual(settings, {"$22": "1", "$32": "1"})
        self.assertEqual(homing_support(settings), (True, None))

    def test_incomplete_settings_are_not_settings(self):
        """Sans « ok » final, un $22 absent ne prouve pas que la machine n'a pas de prise d'origine."""
        for response in ("$0=10\n$21=1", "$0=10\n$2", "error:8", "Pas de réponse", ""):
            with self.subTest(response=response):
                self.assertEqual(read_grbl_settings(response), {})
                self.assertIsNone(homing_support(read_grbl_settings(response)))
        self.assertEqual(homing_support(read_grbl_settings("$0=10\n$32=1\nok")), (False, "unsupported"))

    def test_uppercase_error_ends_a_command(self):
        """« ERROR: » de certains clones : sans attendre la fin du délai (90 s pour $H)."""
        usb = controller(None, replies=("ERROR: 5",))
        start = time.monotonic()
        self.assertEqual(usb.send_command("$H", timeout=2.0), "ERROR: 5")
        self.assertLess(time.monotonic() - start, 1.0)


class PollerTests(unittest.TestCase):
    def poll(self, report, times=5):
        silences, states = [], []
        poller = StatusPoller(controller(report), on_unresponsive=silences.append,
                              on_status=lambda *status: states.append(status[0]))
        with mock.patch.object(LaserUSBController.query_status, "__defaults__", (0.02,)):
            for _ in range(times):
                self.assertTrue(poller.poll_once())
        return silences, states

    def test_any_complete_report_proves_the_engraver_is_alive(self):
        for report in (TWO_AXES, NO_POSITION, "<Idle|MPos:1.000,->"):
            with self.subTest(report=report):
                self.assertEqual(self.poll(report), ([], ["Idle"] * 5))

    def test_alarm_without_position_is_reported(self):
        self.assertEqual(self.poll("<Alarm>"), ([], ["Alarm"] * 5))

    def test_silence_and_truncated_lines_are_still_detected(self):
        for report in (None, "<Idle|MPos:1.000,2.0"):
            with self.subTest(report=report):
                self.assertEqual(self.poll(report), ([True], []))

    def test_job_ends_on_an_engraver_without_position(self):
        statuses = []
        streamer = GcodeStreamer(controller(NO_POSITION), "G1 X1 F100\n",
                                 on_status=lambda *status: statuses.append(status))
        streamer._idle_reply_timeout = 0.5
        self.assertTrue(streamer.run())
        self.assertTrue(math.isnan(statuses[-1][1]))

    def test_resume_with_an_unknown_position_restarts_before_the_stop(self):
        unknown = resume_gcode(JOB, 18, head=(math.nan, math.nan))
        self.assertEqual(unknown, resume_gcode(JOB, 18, head=None))
        self.assertNotIn("nan", unknown[0].lower())


class TwoAxesEndToEndTests(unittest.TestCase):
    """Compagnon et graveur simulé sans Z, avec de vrais threads."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for patch in (mock.patch.dict(os.environ, {"LASER_STUDIO_SIMULATION": "50"}),
                      mock.patch.object(SimulatedGrblSerial, "axes", 2)):
            patch.start()
            self.addCleanup(patch.stop)
        ports = [{"id": "simulation", "device": SIMULATED_PORT, "description": "", "usb": False}]
        self.registry = MachineRegistry(tmp.name, list_ports=lambda: ports)
        self.files = FileStore(tmp.name, 2 ** 20, 10 * 2 ** 20)
        self.jobs = JobManager(self.registry, self.files, JobHistory(tmp.name), tmp.name)
        self.control = MachineControl(self.registry)
        self.addCleanup(self.registry.shutdown)
        self.addCleanup(self.jobs.shutdown)
        self.registry.add("simulation", "Sim")
        self.machine = self.registry.connect("simulation")

    def state(self):
        return self.machine.to_dict()["state"]

    def start(self):
        return self.jobs.start("simulation", self.files.add(JOB.encode(), {"name": "x"})["id"])

    def end(self, job):
        self.assertTrue(wait_for(lambda: self.machine.job is None), "gravure jamais terminée")
        return self.jobs.history.get(job.id)

    def test_ready_then_job_with_pause(self):
        self.machine.usb.ser.write(b"?")
        self.assertRegex(self.machine.usb.ser.readline().decode(), r"^<Idle\|MPos:0\.000,0\.000\|")
        with mock.patch.object(self.machine, "_on_status", wraps=self.machine._on_status) as polled:
            self.machine._poller.on_status = polled
            self.assertTrue(wait_for(lambda: polled.call_count >= 6))            # deux fois la limite des silences
        status = self.machine.to_dict()
        self.assertEqual((status["state"], status["unresponsive"]), ("Idle", False))
        job = self.start()
        self.assertTrue(wait_for(lambda: job.acked > 5))
        self.jobs.pause("simulation")
        self.assertTrue(wait_for(lambda: self.state() == "Hold"))
        self.jobs.resume("simulation")
        self.assertTrue(wait_for(lambda: self.state() == "Run"))
        self.machine.usb.ser.speed = 5000                      # la fin de la gravure n'a rien à tester : vite
        record = self.end(job)
        self.assertEqual((record["status"], record["acked"]), ("finished", job.total))

    def test_emergency_stop_then_unlock(self):
        job = self.start()
        self.assertTrue(wait_for(lambda: job.acked > 5))
        self.assertTrue(self.jobs.emergency_stop("simulation"))
        record = self.end(job)
        self.assertEqual((record["status"], record["position_lost"]), ("interrupted", True))
        self.assertEqual(len(record["head"]), 2)
        self.assertEqual(self.state(), "Alarm")
        self.control.unlock("simulation")
        self.assertTrue(wait_for(lambda: self.state() == "Idle"))

    def test_unknown_position_stays_unknown_for_resume_and_clients(self):
        job = self.start()
        self.assertTrue(wait_for(lambda: job.acked > 5 and job.head))
        unknown = SimulatedGrblSerial._status_report
        with mock.patch.object(SimulatedGrblSerial, "_status_report",
                               lambda port: unknown(port).replace("MPos:", "Perdu:")):
            self.jobs.emergency_stop("simulation")
            record = self.end(job)
            self.assertIsNone(record["head"])
            self.assertIsNone(self.machine.to_dict()["position"])
            json.dumps(self.machine.to_dict(), allow_nan=False)

    def test_incomplete_settings_require_homing_then_are_read_again(self):
        job = self.start()
        self.assertTrue(wait_for(lambda: job.acked > 5))
        self.jobs.emergency_stop("simulation")
        self.assertTrue(self.end(job)["position_lost"])
        self.control.unlock("simulation")
        self.registry.disconnect("simulation")
        send = LaserUSBController.send_command

        def cut(usb, cmd, *args, **kwargs):
            response = send(usb, cmd, *args, **kwargs)
            return response.split("$22")[0] if cmd == "$$" else response

        with mock.patch.object(LaserUSBController, "send_command", cut):
            self.machine = self.registry.connect("simulation")
            self.assertEqual(self.machine.grbl_settings, {})
            with self.assertRaises(MachineError) as refused:
                self.jobs.resume_from("simulation", job.id)
            self.assertEqual(refused.exception.code, "homing_required")
        self.assertEqual(self.machine.read_missing_settings()["$22"], "1")

    def test_homing_allowed_when_the_setting_is_not_exactly_one(self):
        self.machine.grbl_settings["$22"] = "3"                       # options du homing en bits (grblHAL)
        self.control.home("simulation")
        self.assertTrue(wait_for(lambda: self.machine.to_dict()["homed"]))


class HoldTests(unittest.TestCase):
    def test_stop_is_confirmed_without_position(self):
        usb = controller("<Hold:0|FS:0,0>")
        self.assertTrue(hold_then_reset(usb, usb.ser, hold_timeout=0.3))

    def test_stop_is_not_confirmed_by_a_silent_engraver(self):
        usb = controller(None)
        self.assertFalse(hold_then_reset(usb, usb.ser, hold_timeout=0.1))


@unittest.skipIf(QApplication is None, "PyQt6 ou pyqtgraph manquant")
class UnknownPositionDisplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        from job_fakes import start_memory_preferences
        start_memory_preferences(cls)           # rien d'écrit dans les réglages de l'utilisateur

    def test_signal_and_views_accept_an_unknown_position(self):
        poll, received = StatusPollThread(controller(NO_POSITION)), []
        poll.status_updated.connect(lambda *status: received.append(status))
        self.assertTrue(poll.poll_once())
        state, x, y, z = received[0]
        row, bar, preview = AxisPositionRow(), StatusBar(), Preview2DTab(QWidget())
        row.set_position(x, y, z)
        self.assertIn(NO_VALUE, row.x_label.text())
        bar.set_machine(state, x, y)
        self.assertNotIn("nan", bar.machine_label.text().lower())
        preview.set_head_position(1.0, 2.0)
        preview.set_head_position(x, y)
        self.assertEqual(len(preview.position_marker.getData()[0]), 0)


if __name__ == "__main__":
    unittest.main()
