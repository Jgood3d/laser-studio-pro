"""Données personnelles (Wi-Fi, adresses, nom d'utilisateur) masquées dans tout ce qui est journalisé,
jamais dans le dialogue avec le graveur.
Valeurs inventées."""
import io
import logging
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from laser_common.grbl.connection import LaserUSBController
from laser_common.grbl.journal import MASK, hide_private_data
from laser_common.grbl.workers import GcodeStreamer
from laser_compagnon import control, jobs

try:
    from laser_studio.core import debug_log
    from laser_studio.models import change_log
except ImportError:  # PyQt6 manquant
    debug_log = None

SECRET = "S3cr: et]'\"=#é"
INFO = f"[MSG:Mode=AP:SSDI=Atelier:IP=192.0.2.1:MAC=02-00-00-00-00-01:password={SECRET}]"


class Port:
    """Répond INFO puis « ok » à chaque ligne ; retient ce qui est reçu."""
    is_open = True

    def __init__(self):
        self.queue, self.written = [], []

    @property
    def in_waiting(self):
        return len(self.queue)

    def write(self, data):
        self.written.append(data)
        self.queue += ["<Idle|MPos:0.000,0.000>"] if data == b"?" else [INFO, "ok"]

    def readline(self):
        return (self.queue.pop(0) + "\r\n").encode() if self.queue else b""

    def reset_input_buffer(self):
        self.queue.clear()


class HidePrivateDataTests(unittest.TestCase):
    def test_only_the_value_is_replaced(self):
        self.assertEqual(hide_private_data(INFO), f"[MSG:Mode=AP:SSDI={MASK}:IP={MASK}:MAC={MASK}:password={MASK}]")
        self.assertEqual(hide_private_data(f"[MSG:password={SECRET}:IP=192.0.2.1]"), f"[MSG:password={MASK}:IP={MASK}]")

    def test_field_names_and_commands(self):
        for head in ("password=", "PassWord = ", "passwd=", "PWD=", "pass=", "psk=", "Key=", "STA_PASSWORD=",
                     "WifiPassword:", '"password": "', '"key":"', "[ESP101]", "[ESP101]P=", "[esp106]", "$ESP101=",
                     "$Sta/Password=", "$AP/Password=", "SSID=", "SSDI=", "STA SSID:", "$Sta/SSID=",
                     "$AP/SSID=", "[ESP100]", "[ESP105]", "[MSG:Connecting ", "[MSG:Connecting to "):
            with self.subTest(head=head):
                masked = hide_private_data(f"> {head}{SECRET}\n< ok")
                self.assertNotIn("S3cr", masked)
                self.assertNotIn("#é", masked)
                self.assertIn(MASK, masked)
                self.assertTrue(masked.endswith("\n< ok"))

    def test_the_mask_does_not_tell_the_length(self):
        self.assertEqual(hide_private_data("pwd=a"), hide_private_data("pwd=" + "a" * 40))

    def test_ordinary_lines_are_unchanged(self):
        for line in ("$110=6000.000", "G1 X10 Y5 S300", "<Idle|MPos:0.000,0.000|FS:0,0>", "'passes': 1", "error:9",
                     "[OPT:PHSW,64,256]",
                     "Laser Studio Pro 3.0.5", "Grbl 1.1h ['$' for help]", "[VER:1.3a.20211103:]",
                     "Python 3.12.10, Qt 6.12.0",
                     "Système : Windows-11-10.0.26300-SP0 (AMD64)", "version 4.10.0.84", "opencv-4.10.0.84",
                     "20/12/2026 11:05:48.362", "2026-12-20 11:05:48", "<Run|WPos:192.000,2.100,1.000|FS:600,300>",
                     "USB-SERIAL CH340 (COM3) [USB VID:PID=1A86:7523 SER= LOCATION=1-2.1]", "/dev/ttyUSB0",
                     "C:\\Program Files (x86)\\LaserStudioPro", "http://127.0.0.1:8080", "http://localhost:80", "::1",
                     "0.0.0.0", "AA:BB:CC:DD:EE:FF:00:11", "return {key: value for key, value in x}",
                     "points[::2]", "cv::Mat", "$RST=*", "M3 S300 ; calque 1"):
            with self.subTest(line=line):
                self.assertEqual(hide_private_data(line), line)

    def test_addresses(self):
        for address in ("192.0.2.1", "2001:db8::1", "fe80::aa:1", "02-00-00-00-00-01", "02:00:00:aa:00:01"):
            with self.subTest(address=address):
                self.assertEqual(hide_private_data(f"hôte {address}, port 80."), f"hôte {MASK}, port 80.")
        self.assertEqual(hide_private_data("http://192.0.2.1:8080/x"), f"http://{MASK}:8080/x")
        self.assertEqual(hide_private_data("MAC=02000000aa01]"), f"MAC={MASK}]")
        self.assertEqual(hide_private_data("[MSG:Local access point Mon atelier started, 192.0.2.1]"),
                         f"[MSG:Local access point {MASK} started, {MASK}]")

    def test_only_the_user_name_of_a_path(self):
        for path in (r"C:\Users\{}\AppData\Roaming\LaserStudioPro", "C:/Users/{}/Documents/a.lsp",
                     "/home/{}/.config/x",
                     "/Users/{}/Library/x", "/var/home/{}/x", "File \"/home/{}/a.py\", line 3",
                     r"C:\Users\{}", "/home/{}"):
            for user in ("camille", "Camille Martin", "l'atelier"):
                if path.endswith("{}") and "'" in user:
                    continue                # sans suite, l'apostrophe ferme peut-être le texte cité
                for shown in (path, path.replace("\\", "\\\\")):                  # repr : « \ » doublés
                    with self.subTest(path=shown, user=user):
                        self.assertEqual(hide_private_data(shown.format(user)), shown.format(MASK))

    def test_masking_twice_changes_nothing(self):
        once = hide_private_data(f"{INFO} /home/camille/x")
        self.assertEqual(hide_private_data(once), once)


class JournalTests(unittest.TestCase):
    def capture(self, *names):
        stream = io.StringIO()
        handler = logging.StreamHandler(stream)
        for name in names:
            logger = logging.getLogger(name)
            level = logger.level
            logger.addHandler(handler)
            logger.setLevel(logging.DEBUG)
            self.addCleanup(logger.setLevel, level)
            self.addCleanup(logger.removeHandler, handler)
        return stream

    def assertHidden(self, stream):
        self.assertIn(MASK, stream.getvalue())
        self.assertNotIn("S3cr", stream.getvalue())
        self.assertNotIn("#é", stream.getvalue())

    def test_commands_and_jobs(self):
        stream = self.capture("laser_studio.gravure")
        usb = LaserUSBController()
        usb.ser = port = Port()
        command = f"$Sta/Password={SECRET}"
        self.assertEqual(usb.send_command(command), f"{INFO}\nok")          # réponse et envoi intacts
        self.assertEqual(port.written, [f"{command}\n".encode()])
        self.assertTrue(GcodeStreamer(usb, "G1 X1 F100\n").run())           # RX et messages reçus pendant un job
        self.assertHidden(stream)
        self.assertIn("[MSG:Mode=AP:SSDI=", stream.getvalue())                  # le reste de la ligne reste lisible

    def test_compagnon_loggers(self):
        stream = self.capture("laser_compagnon.jobs", "laser_compagnon.control")
        jobs.log.warning("%s", f"!!! ERREUR GRBL : {INFO}")
        control.log.info("réponse %r", f"{INFO}\nok")
        self.assertHidden(stream)

    def test_error_traces(self):
        stream = self.capture("laser_studio.gravure")
        log = logging.getLogger("laser_studio.gravure")
        try:
            raise FileNotFoundError(2, "Fichier absent", "/home/camille/job.gcode")
        except FileNotFoundError as error:
            log.exception("Lecture impossible : %s", error)
        text = stream.getvalue()
        self.assertNotIn("camille", text)
        self.assertGreaterEqual(text.count(f"/home/{MASK}/job.gcode"), 2)          # message et trace
        self.assertIn("Traceback", text)
        self.assertIn("test_error_traces", text)
        self.assertIn("FileNotFoundError: [Errno 2] Fichier absent", text)

    @unittest.skipIf(debug_log is None, "PyQt6 manquant")
    def test_diagnostic_journal(self):
        debug_log.install_memory_log()
        debug_log.get_logger().info("Message : %s", f"> $I\n< {INFO}\nok")
        debug_log.get_logger().warning("Compagnon : %s", RuntimeError(f"GRBL a répondu à « pwd={SECRET} » : error:3"))
        change_log.ChangeLog.now("GRBL :", {"start": f"$AP/Password={SECRET}"}, {"start": ""})
        with mock.patch.object(debug_log, "get_autosave_dir", return_value=r"C:\Users\camille\AppData\LaserStudioPro"):
            text = debug_log.journal_text()
        self.assertIn(rf"Données : C:\Users\{MASK}\AppData\LaserStudioPro", text)                # en-tête
        self.assertNotIn("S3cr", text)
        self.assertIn(f"« pwd={MASK} » : error:3", text)
        self.assertIn(f"$AP/Password={MASK}", text)


if __name__ == "__main__":
    unittest.main()
