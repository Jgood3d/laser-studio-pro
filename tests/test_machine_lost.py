"""Graveur perdu hors gravure (issue #196), avec le graveur simulé : câble débranché (le port lève une erreur),
graveur muet (plus de réponse), puis retour des réponses."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from laser_studio.models import machine_state as ms  # noqa: E402

try:
    from PyQt6.QtWidgets import QApplication
    from laser_studio.controllers import machine_connection as mc
    from laser_studio.controllers.workers import StatusPollThread
    from laser_common.grbl.connection import LaserUSBController
    from laser_common.grbl.simulator import SimulatedGrblSerial
except ImportError:  # PyQt6, pyserial... manquants
    mc = None


if mc is not None:
    class _Board(SimulatedGrblSerial):
        """Graveur simulé qu'on peut débrancher (erreur du port) ou rendre muet (le « ? » reste sans réponse)."""
        unplugged = False
        mute = False

        def write(self, data):
            if self.unplugged:
                raise OSError("périphérique débranché")
            if self.mute:
                return len(data)
            return super().write(data)


@unittest.skipIf(mc is None, "PyQt6 ou pyserial manquant")
class MachineLostTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        usb = LaserUSBController()
        usb.ser = self.board = _Board(timeout=0.05, speed=50.0)
        usb.last_port = self.board.port
        self.connection = mc.MachineConnection(usb=usb)
        # Sondage appelé à la main (poll_once), sans thread.
        with mock.patch.object(StatusPollThread, "start"):
            self.connection.start_status_poll()
        self.poll = self.connection._status_poll
        self.connection.homed = True
        self.events = []
        self.connection.port_lost.connect(lambda: self.events.append("lost"))
        self.connection.unresponsive_changed.connect(lambda silent: self.events.append(("silent", silent)))

    def test_unplugged_cable_closes_the_port_and_forgets_homing(self):
        self.assertTrue(self.poll.poll_once())
        self.assertEqual(self.connection.state, ms.READY)
        self.board.unplugged = True
        self.assertFalse(self.poll.poll_once())                 # le sondage s'arrête
        self.assertEqual(self.events, ["lost"])
        self.assertFalse(self.connection.is_connected())
        self.assertEqual(self.connection.state, ms.DISCONNECTED)
        self.assertFalse(self.connection.homed)

    def test_port_missing_from_the_system_list_closes_the_port(self):
        """Sous Windows, le port débranché reste « ouvert » : seule la liste du système le dit."""
        self.poll.core._last_port_check = 0.0
        with mock.patch.object(self.connection.usb, "port_present", return_value=False):
            self.assertFalse(self.poll.poll_once())
        self.assertEqual(self.events, ["lost"])
        self.assertFalse(self.connection.is_connected())

    def test_mute_engraver_is_unresponsive_then_comes_back(self):
        self.board.mute = True
        for _ in range(StatusPollThread.MISSED_REPLIES_LIMIT - 1):
            self.assertTrue(self.poll.poll_once())
        self.assertEqual(self.connection.state, ms.READY)       # quelques réponses manquées : rien encore
        self.assertTrue(self.poll.poll_once())
        self.assertEqual(self.events, [("silent", True)])
        self.assertEqual(self.connection.state, ms.UNRESPONSIVE)
        self.assertFalse(self.connection.can(ms.JOG))
        self.assertTrue(self.connection.can(ms.DISCONNECT))
        self.assertFalse(self.connection.homed)
        self.board.mute = False
        self.assertTrue(self.poll.poll_once())
        self.assertEqual(self.events, [("silent", True), ("silent", False)])
        self.assertEqual(self.connection.state, ms.READY)
        self.assertFalse(self.connection.homed)                 # homing à refaire
        self.assertTrue(self.connection.is_connected())

    def test_signal_from_an_old_poll_is_ignored(self):
        """Déconnexion puis reconnexion : un signal resté en file de l'ancien sondage ne ferme pas la nouvelle."""
        self.connection._on_port_lost(object())
        self.connection._on_unresponsive(object(), True)
        self.assertEqual(self.events, [])
        self.assertEqual(self.connection.state, ms.READY)


class TableTests(unittest.TestCase):
    def test_unresponsive_only_allows_disconnecting(self):
        self.assertEqual(ms.machine_state(True, None, "Idle", unresponsive=True), ms.UNRESPONSIVE)
        self.assertEqual(ms.machine_state(False, unresponsive=True), ms.DISCONNECTED)
        self.assertEqual(ms.ALLOWED[ms.UNRESPONSIVE], {ms.DISCONNECT})


if __name__ == "__main__":
    unittest.main()
