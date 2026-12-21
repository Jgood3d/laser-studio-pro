"""Fermeture de la fenêtre : suite donnée à la question sur le projet modifié."""
import importlib
import os
import sys
import unittest
from unittest import mock

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(REPO, "src", "laser_studio")
sys.path.insert(0, os.path.dirname(ROOT))


class QuitTests(unittest.TestCase):
    def setUp(self):
        try:
            self.mod = importlib.import_module("laser_studio.ui.app.main_window")
        except ImportError:
            self.skipTest("main_window non importable ici")
        self.win, self.event = mock.Mock(), mock.Mock()

    def close_with(self, accepted):
        self.win.project.confirm_leave.return_value = accepted
        self.mod.FullLaserStudio.closeEvent(self.win, self.event)

    def test_refused_everything_stays_open(self):
        """Annuler : la fenêtre reste ouverte, l'état du graveur continue d'arriver, la sauvegarde reste."""
        self.close_with(False)
        self.event.ignore.assert_called_once()
        self.event.accept.assert_not_called()
        self.win.connection.shutdown.assert_not_called()
        self.win.project.discard_autosave.assert_not_called()

    def test_accepted_the_window_closes_and_the_autosave_is_forgotten(self):
        self.close_with(True)
        self.event.accept.assert_called_once()
        self.win.project.discard_autosave.assert_called_once()
        self.win._flush_background_writes.assert_called_once()
        self.win.connection.shutdown.assert_called_once()
        self.win.follows.shutdown.assert_called_once()       # onglets de suivi : les gravures continuent seules


if __name__ == "__main__":
    unittest.main()
