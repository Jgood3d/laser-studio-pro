"""Alerte d'alimentation du Raspberry : l'événement system.warning « power_low » du Compagnon arrive dans la console de
Laser Studio Pro, les autres alertes système et celles d'une autre machine ne la polluent pas."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from PyQt6.QtCore import QCoreApplication

from laser_studio.controllers.remote_machine import RemoteMachine
from laser_studio.i18n import tr


class PowerWarningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QCoreApplication.instance() or QCoreApplication([])

    def setUp(self):
        self.remote = RemoteMachine(mock.Mock(), "m1", "Graveur")
        self.lines = []
        self.remote.output.connect(self.lines.append)

    def test_power_low_reaches_the_console(self):
        self.remote._dispatch("system.warning", {"code": "power_low", "undervoltage": True, "throttled": True})
        self.assertEqual(self.lines, [tr("remote.power_low")])

    def test_other_warnings_stay_quiet(self):
        self.remote._dispatch("system.warning", {"code": "cpu_hot", "temperature_c": 80.0})
        self.assertEqual(self.lines, [])

    def test_every_language_has_the_text(self):
        from laser_studio.i18n.texts.compagnon import TEXTS
        self.assertEqual(set(TEXTS["remote.power_low"]), {"fr", "en", "de", "es"})


if __name__ == "__main__":
    unittest.main()
