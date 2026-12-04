"""Fermeture de la fenêtre : sort de la sauvegarde automatique selon la réponse."""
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
        self.win = type("Window", (), {})()
        self.calls = []
        self.win._flush_background_writes = lambda: self.calls.append("_flush_background_writes")
        self.win.state = mock.Mock(save_machine_settings=lambda: self.calls.append("save_machine_settings"))
        self.win.tabs = mock.Mock(save_splitter_sizes=lambda: self.calls.append("save_splitter_sizes"))
        self.win.project = mock.Mock()
        self.win.connection = mock.Mock()
        self.win.connection.shutdown = lambda: self.calls.append("shutdown")
        self.win.follows = mock.Mock(shutdown=lambda: self.calls.append("follows_shutdown"))
        self.win.project.discard_autosave = lambda: self.calls.append("discard_autosave")
        self.event = mock.Mock()

    def close_with(self, answer, saved=True):
        self.win.project.save = lambda: self.calls.append("save_project") or saved
        button = getattr(self.mod.QMessageBox.StandardButton, answer)
        with mock.patch.object(self.mod.QMessageBox, "question", return_value=button):
            self.mod.FullLaserStudio.closeEvent(self.win, self.event)

    def test_status_poll_stops_only_when_the_window_really_closes(self):
        """Annuler : la fenêtre reste ouverte, l'état du graveur continue d'arriver."""
        self.close_with("Cancel")
        self.assertNotIn("shutdown", self.calls)
        self.close_with("No")
        self.assertIn("shutdown", self.calls)
        self.assertIn("follows_shutdown", self.calls)       # onglets de suivi : les gravures continuent seules

    def test_quit_without_saving_clears_the_autosave(self):
        self.close_with("No")
        self.assertIn("discard_autosave", self.calls)
        self.event.accept.assert_called_once()

    def test_cancelled_save_keeps_the_window_open(self):
        self.close_with("Yes", saved=False)
        self.event.ignore.assert_called_once()
        self.event.accept.assert_not_called()

    def test_successful_save_quits(self):
        self.close_with("Yes")
        self.assertIn("save_project", self.calls)
        self.event.accept.assert_called_once()

    def test_cancel_keeps_the_window_open_and_the_autosave(self):
        self.close_with("Cancel")
        self.event.ignore.assert_called_once()
        self.assertNotIn("discard_autosave", self.calls)


if __name__ == "__main__":
    unittest.main()
