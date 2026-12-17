"""Pastille d'état du graveur (models/engraver_badge.py, controllers/engraver_badge.py, AppHeader) : sorte d'après
les états connus, priorités entre le graveur du panneau et les gravures suivies, coupure et graveur muet avec le
graveur simulé, largeur stable."""
import os
import sys
import unittest
from unittest import mock

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from laser_studio.models import engraver_badge as eb        # noqa: E402
from laser_studio.models import machine_state as ms         # noqa: E402

try:
    from PyQt6.QtCore import QObject, pyqtSignal
    from PyQt6.QtWidgets import QApplication
    from laser_studio.controllers import machine_connection as mc
    from laser_studio.controllers.engraver_badge import EngraverBadgeController
    from laser_studio.controllers.workers import StatusPollThread
    from laser_common.grbl.connection import LaserUSBController
    from test_machine_lost import _Board
except ImportError:  # PyQt6, pyserial... manquants
    QApplication = None


def badge(state, hold=False, percent=None, follows=()):
    return eb.engraver_badge(state, hold=hold, percent=percent, follows=list(follows))


class EngraverBadgeTests(unittest.TestCase):
    def test_each_situation(self):
        for expected, args in (
                (None, (ms.DISCONNECTED,)),
                ((eb.CONNECTED, None, None), (ms.READY,)),
                ((eb.PAUSED, None, None), (ms.READY, True)),
                ((eb.ENGRAVING, 42, None), (ms.STREAMING, False, 42)),
                ((eb.PAUSED, 42, None), (ms.STREAMING, True, 42)),
                ((eb.ALARM, None, None), (ms.ALARM,)),
                ((eb.UNRESPONSIVE, None, None), (ms.UNRESPONSIVE,)),
                ((eb.RECONNECTING, None, None), (ms.RECONNECTING,)),
                ((eb.HOMING, None, None), (ms.HOMING,)),
                ((eb.BUSY, None, None), (ms.COMMANDS,))):
            with self.subTest(args=args):
                self.assertEqual(badge(*args), expected)

    def test_followed_engravings(self):
        """Panneau libre : la première gravure suivie ; une alarme du panneau passe avant ; la gravure du
        panneau aussi."""
        follows = [("finished", 100), ("paused", 10), ("running", 50)]
        self.assertEqual(badge(ms.DISCONNECTED, follows=follows[1:]), (eb.PAUSED, 10, 0))
        self.assertEqual(badge(ms.READY, follows=[("running", 50)]), (eb.ENGRAVING, 50, 0))
        self.assertEqual(badge(ms.ALARM, follows=[("running", 50)]), (eb.ALARM, None, None))
        self.assertEqual(badge(ms.STREAMING, percent=5, follows=[("running", 50)]), (eb.ENGRAVING, 5, None))


@unittest.skipIf(QApplication is None, "PyQt6 ou pyserial manquant")
class EngraverBadgeControllerTests(unittest.TestCase):
    """Avec le graveur simulé, sondé à la main : coupure du câble et graveur muet."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        class Follows(QObject):
            changed = pyqtSignal()
            opened = pyqtSignal(object)
        self.follows = Follows()
        self.follows.follows = []
        usb = LaserUSBController()
        usb.ser = self.board = _Board(timeout=0.05, speed=50.0)
        usb.last_port = self.board.port
        self.connection = mc.MachineConnection(usb=usb)
        with mock.patch.object(StatusPollThread, "start"):
            self.connection.start_status_poll()
        self.poll = self.connection._status_poll
        self.badge = EngraverBadgeController(self.connection, self.follows, machine_name=lambda: "Phecda")
        self.shown = []
        self.badge.changed.connect(self.shown.append)

    def test_mute_then_unplugged(self):
        self.assertTrue(self.poll.poll_once())
        self.badge.refresh()
        kind, _percent, tooltip = self.shown[-1]
        self.assertEqual(kind, eb.CONNECTED)
        self.assertIn("Phecda", tooltip)
        self.assertIn(self.board.port, tooltip)
        self.board.mute = True
        for _ in range(StatusPollThread.MISSED_REPLIES_LIMIT):
            self.poll.poll_once()
        self.assertEqual(self.shown[-1][0], eb.UNRESPONSIVE)
        self.board.mute = False
        self.poll.poll_once()
        self.assertEqual(self.shown[-1][0], eb.CONNECTED)
        self.board.unplugged = True                                  # câble coupé
        self.poll.poll_once()
        self.assertIsNone(self.shown[-1])                            # plus de graveur : cachée

    def test_a_followed_engraving_shows_and_is_the_click_target(self):
        follow = mock.Mock(state="running", acked=25, total=100, label="Ray5 (Compagnon)", active=True)
        self.follows.follows = [follow]
        self.follows.changed.emit()
        self.assertEqual(self.shown[-1][:2], (eb.ENGRAVING, 25))
        self.assertIn("Ray5", self.shown[-1][2])
        self.assertIs(self.badge.shown_follow(), follow)


@unittest.skipIf(QApplication is None, "PyQt6 non importable ici")
class HeaderBadgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_text_for_every_kind_and_a_stable_width(self):
        from laser_studio.ui.app.header import AppHeader, badge_text
        header = AppHeader()
        self.addCleanup(header.deleteLater)
        button = header.engraver_badge
        self.assertTrue(button.isHidden())
        width = button.width()
        for kind in eb.KINDS:
            header.set_engraver_badge((kind, 100, "infobulle"))
            with self.subTest(kind=kind):
                self.assertEqual(button.text(), badge_text(kind, 100))
                self.assertTrue(button.text())                       # un texte, pas seulement une couleur
                self.assertEqual(button.width(), width)
                self.assertLessEqual(button.fontMetrics().horizontalAdvance(button.text()) + 12, width)  # tient
                self.assertIn(button.text(), button.accessibleName())
        clicks = []
        header.badge_clicked.connect(lambda: clicks.append(True))
        button.click()
        self.assertEqual(clicks, [True])
        header.set_engraver_badge(None)
        self.assertTrue(button.isHidden())


if __name__ == "__main__":
    unittest.main()
