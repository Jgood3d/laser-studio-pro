"""Projet : enregistré puis rouvert dans la vraie fenêtre, sans erreur."""
import json
import os
import tempfile
import unittest
from unittest import mock

import support  # noqa: F401

try:
    from PyQt6.QtWidgets import QApplication, QMessageBox
except ImportError:  # PyQt6 missing
    QApplication = None


@unittest.skipIf(QApplication is None, "PyQt6 non importable ici")
class ProjectRoundTripTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()               # isolated preferences: nothing at the user's place
        with mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": cls.tmp, "XDG_DATA_HOME": cls.tmp}):
            from laser_studio.ui.app import main_window
            cls.app = support.qapp()
            from job_fakes import start_memory_preferences
            start_memory_preferences(cls)           # nothing written to the user's settings
            cls.win = main_window.FullLaserStudio()

    def test_saved_project_reopens_with_its_layers(self):
        win = self.win
        win.layer_manager.add_layer()                  # layer added: free name
        win.layer_manager.layers[3].name = "Calque du projet"
        win.layer_manager.layers[0].speed = 1234
        path = os.path.join(self.tmp, "projet.lsp")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(win.project.data(encode_image=False), f)

        win.layer_manager.layers[3].name = "Autre nom"
        win.layer_manager.layers[0].speed = 500
        win.layers_tab.refresh()
        with mock.patch.object(QMessageBox, "critical") as critical, \
                mock.patch.object(QMessageBox, "information") as information, \
                mock.patch.object(win.statusBar(), "show_log") as show_log:
            win.project.open_path(path)
        critical.assert_not_called()                  # e.g. AttributeError on a renamed widget
        information.assert_not_called()               # success announced in the status bar, without a window
        show_log.assert_called_once()
        self.assertEqual(win.layer_manager.layers[3].name, "Calque du projet")
        self.assertEqual(win.layer_manager.layers[0].speed, 1234)


if __name__ == "__main__":
    unittest.main()
