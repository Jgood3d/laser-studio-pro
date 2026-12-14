"""Projet ouvert depuis le système (double-clic sur un .lsp) : en argument sous Windows et Linux, par
QFileOpenEvent sous macOS ; gardé jusqu'à ce que la fenêtre soit prête."""
import os
import sys
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from PyQt6.QtCore import QEvent  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

from laser_studio.ui.app.file_open import ProjectFileOpener, is_project_file  # noqa: E402


def file_open_event(path):
    """QFileOpenEvent ne se construit pas depuis Python : un double avec ses deux méthodes utiles."""
    return mock.Mock(type=lambda: QEvent.Type.FileOpen, file=lambda: path)


class ProjectFileOpenerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.project = os.path.join(self.dir.name, "atelier.lsp")
        with open(self.project, "w", encoding="utf-8") as f:
            f.write("{}")

    def test_only_existing_projects(self):
        self.assertTrue(is_project_file(self.project))
        self.assertFalse(is_project_file(os.path.join(self.dir.name, "absent.lsp")))
        self.assertFalse(is_project_file(__file__))

    def test_argument_waits_for_the_window(self):
        with mock.patch.object(self.app, "arguments", return_value=["laser-studio-pro", self.project, "--x"]):
            opener = ProjectFileOpener(self.app)
        self.addCleanup(self.app.removeEventFilter, opener)
        opened = []
        opener.attach(opened.append)
        self.assertEqual(opened, [self.project])

    def test_finder_event_before_and_after_the_window(self):
        with mock.patch.object(self.app, "arguments", return_value=["laser-studio-pro"]):
            opener = ProjectFileOpener(self.app)
        self.addCleanup(self.app.removeEventFilter, opener)
        self.assertTrue(opener.eventFilter(self.app, file_open_event(self.project)))
        opened = []
        opener.attach(opened.append)
        opener.eventFilter(self.app, file_open_event(self.project))
        self.assertEqual(opened, [self.project, self.project])
        self.assertFalse(opener.eventFilter(self.app, QEvent(QEvent.Type.KeyPress)))


if __name__ == "__main__":
    unittest.main()
