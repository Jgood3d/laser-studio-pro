"""Connexion USB façon LaserGRBL : port ouvert sans DTR ni RTS, Ctrl-X, puis « ? » jusqu'au premier état ;
échec net si rien ne répond. Et le journal de diagnostic (Aide) qui en garde la trace."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from laser_common.grbl import connection as connection_module  # noqa: E402
from laser_common.grbl.connection import LaserUSBController  # noqa: E402
from laser_studio.core import debug_log  # noqa: E402


class FakePort:
    """Carte GRBL lente à démarrer : ne répond à « ? » qu'à partir de la `answer_from`-ième demande."""
    instances = []

    def __init__(self, answer_from=3, welcome=True):
        self.port = self.baudrate = None
        self.timeout = None
        self.dtr = self.rts = True
        self.dtr_at_open = self.rts_at_open = None
        self.is_open = False
        self.written = []
        self.queue = []
        self.questions = 0
        self.answer_from = answer_from
        self.welcome = welcome
        FakePort.instances.append(self)

    def open(self):
        self.dtr_at_open, self.rts_at_open = self.dtr, self.rts
        self.is_open = True

    def close(self):
        self.is_open = False

    def reset_input_buffer(self):
        self.queue.clear()

    def write(self, data):
        self.written.append(bytes(data))
        if data == b"\x18" and self.welcome:
            self.queue += [b"Grbl 1.3a ['$' for help]\r\n", b"[MSG:LGT LASER RAY5]\r\n"]
        elif data == b"?":
            self.questions += 1
            if self.answer_from is not None and self.questions >= self.answer_from:
                self.queue.append(b"<Idle|MPos:0.000,0.000,0.000|FS:0,0>\r\n")
        elif data.startswith(b"$I"):
            self.queue += [b"[VER:1.3a.20240101:]\r\n", b"ok\r\n"]
        return len(data)

    def readline(self):
        return self.queue.pop(0) if self.queue else b""

    def flush(self):
        pass


class ConnectHandshakeTest(unittest.TestCase):
    def setUp(self):
        FakePort.instances.clear()
        debug_log.install_memory_log()
        patches = [mock.patch.object(connection_module, "simulation_speed", return_value=None),
                   mock.patch.object(connection_module.serial.tools.list_ports, "comports", return_value=[]),
                   mock.patch.object(LaserUSBController, "_STATUS_POLL_INTERVAL", 0.0)]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)

    def connect(self, **port_options):
        usb = LaserUSBController()
        with mock.patch.object(connection_module.serial, "Serial", lambda: FakePort(**port_options)):
            return usb, usb.connect("/dev/ttyUSB0", 115200)

    def test_waits_for_the_first_status_without_resetting_the_board(self):
        usb, connected = self.connect(answer_from=3)
        port = FakePort.instances[0]
        self.assertTrue(connected)
        self.assertEqual((port.dtr_at_open, port.rts_at_open), (False, False))
        self.assertEqual(port.written[0], b"\x18")
        self.assertEqual(port.questions, 3)
        self.assertEqual(usb.last_state, "Idle")
        self.assertEqual((usb.last_port, usb.last_baudrate), ("/dev/ttyUSB0", 115200))
        journal = debug_log.journal_text()
        self.assertIn("[MSG:LGT LASER RAY5]", journal)
        self.assertIn("[VER:1.3a", journal)

    def test_fails_and_closes_the_port_when_nothing_answers(self):
        with mock.patch.object(LaserUSBController, "CONNECT_TIMEOUT", 0.05):
            usb, connected = self.connect(answer_from=None, welcome=False)
        self.assertFalse(connected)
        self.assertFalse(FakePort.instances[0].is_open)
        self.assertIsNone(usb.ser)
        self.assertIn("aucune réponse de GRBL sur /dev/ttyUSB0", debug_log.journal_text())


class DiagnosticJournalTest(unittest.TestCase):
    def test_journal_starts_with_the_installation(self):
        debug_log.install_memory_log()
        debug_log.get_logger().info("Démarrage : essai du journal")
        text = debug_log.journal_text()
        self.assertTrue(text.startswith("Laser Studio Pro "))
        self.assertIn("Système : ", text)
        self.assertIn("Démarrage : essai du journal", text)

    def test_memory_keeps_only_the_last_lines(self):
        handler = debug_log.MemoryLogHandler(capacity=2)
        logger = debug_log.logging.getLogger("test.journal.memoire")
        logger.addHandler(handler)
        logger.setLevel(debug_log.logging.INFO)
        for i in range(3):
            logger.info("ligne %d", i)
        self.assertNotIn("ligne 0", handler.text())
        self.assertIn("ligne 2", handler.text())

    def test_dialog_copies_the_journal(self):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        from laser_studio.ui.dialogs.diagnostic_log import DiagnosticLogDialog
        dialog = DiagnosticLogDialog(lambda: "Laser Studio Pro 9.9\nUSB : essai")
        dialog.copy()
        self.assertEqual(app.clipboard().text(), "Laser Studio Pro 9.9\nUSB : essai")
        dialog.deleteLater()


class BaudrateChoiceTest(unittest.TestCase):
    def test_common_values_and_a_typed_one(self):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt6.QtGui import QStandardItemModel
        from PyQt6.QtWidgets import QApplication
        self.app = QApplication.instance() or QApplication([])   # gardée : sinon détruite aussitôt
        from laser_studio.ui.machine.connection.panel import ConnectionPanel
        panel = ConnectionPanel(QStandardItemModel())
        self.assertEqual(panel.selected_baudrate(), 115200)
        self.assertIn("250000", [panel.baud_combo.itemText(i) for i in range(panel.baud_combo.count())])
        panel.set_baudrate(74880)                       # valeur hors liste, tapée par l'utilisateur
        self.assertEqual(panel.selected_baudrate(), 74880)
        panel.baud_combo.setEditText("")
        self.assertEqual(panel.selected_baudrate(), 115200)
        panel.deleteLater()


if __name__ == "__main__":
    unittest.main()
