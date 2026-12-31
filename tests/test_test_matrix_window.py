"""Matrice de test : après « Générer », la fenêtre se ferme et l'aperçu 2D s'affiche."""
import os
import tempfile
import unittest
from unittest import mock

import support  # noqa: F401

try:
    from PyQt6.QtWidgets import QApplication, QMessageBox, QPushButton
    from laser_studio.i18n import tr
except ImportError:  # PyQt6 missing
    QApplication = None


@unittest.skipIf(QApplication is None, "PyQt6 non importable ici")
class TestMatrixWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.mkdtemp()                       # isolated preferences: nothing at the user's place
        with mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": tmp, "XDG_DATA_HOME": tmp}):
            from laser_studio.ui.app import main_window
            from laser_studio.controllers import job
            cls.gen = job
            cls.app = support.qapp()
            from job_fakes import start_memory_preferences
            start_memory_preferences(cls)           # nothing written to the user's settings
            cls.win = main_window.FullLaserStudio()
            cls.win.show()

    def open_matrix_window(self):
        win = self.win
        win.main_tabs_view.setCurrentWidget(win.tab_vector_editor)
        win.window_controller.show_settings_window("test_matrix")
        self.app.processEvents()
        window = win.tab_matrix.window()
        self.assertTrue(window.isVisible())
        return window

    def click_generate(self):
        button = next(b for b in self.win.tab_matrix.findChildren(QPushButton)
                      if b.text() == tr("ui.gen_test_matrix"))
        worker = mock.Mock()
        with mock.patch.object(self.gen, "TestMatrixWorker", return_value=worker), \
                mock.patch.object(QMessageBox, "warning") as warning:
            button.click()
            self.app.processEvents()
        return worker, warning

    def test_generation_closes_the_window_and_shows_the_2d_preview(self):
        window = self.open_matrix_window()
        self.win.tab_matrix.set_image_test_checked(False)
        worker, _ = self.click_generate()
        worker.start.assert_called_once()
        self.assertFalse(window.isVisible())
        self.assertIs(self.win.main_tabs_view.currentWidget(), self.win.tab_vector_2d)

    def test_online_generator_opens_in_the_browser(self):
        """« Autres tests en ligne » ouvre le site ; sans navigateur, l'adresse est donnée à copier."""
        from laser_studio.core.constants import TEST_GENERATOR_URL
        window = self.open_matrix_window()
        with mock.patch("laser_studio.ui.help.QDesktopServices.openUrl", side_effect=[True, False]) as opened, \
                mock.patch("laser_studio.ui.help.QMessageBox") as box:
            self.win.tab_matrix.online_button.click()
            box.assert_not_called()
            self.win.tab_matrix.online_button.click()
        self.assertEqual(opened.call_args.args[0].toString(), TEST_GENERATOR_URL)
        self.assertIn(TEST_GENERATOR_URL, box.call_args.args[2])
        self.assertFalse(self.win.tab_matrix.online_button.isDefault())      # not the Enter key of the window
        self.assertTrue(window.isVisible())
        window.close()

    def test_the_beta_generator_has_its_own_button(self):
        """Un second bouton, qui annonce la version bêta, ouvre l'autre adresse."""
        from laser_studio.core.constants import TEST_GENERATOR_BETA_URL
        self.open_matrix_window()
        button = self.win.tab_matrix.online_beta_button
        with mock.patch("laser_studio.ui.help.QDesktopServices.openUrl", return_value=True) as opened:
            button.click()
        self.assertEqual(opened.call_args.args[0].toString(), TEST_GENERATOR_BETA_URL)
        self.assertIn("bêta", button.text())
        self.assertFalse(button.isDefault())

    def test_window_stays_open_when_generation_cannot_start(self):
        window = self.open_matrix_window()
        self.win.raw_image = None
        self.win.tab_matrix.source_image = None
        self.win.tab_matrix.set_image_test_checked(True)    # test from an image, without an image
        worker, warning = self.click_generate()
        worker.start.assert_not_called()
        warning.assert_called_once()
        self.assertTrue(window.isVisible())
        self.assertIs(self.win.main_tabs_view.currentWidget(), self.win.tab_vector_editor)
        self.win.tab_matrix.set_image_test_checked(False)
        window.close()


if __name__ == "__main__":
    unittest.main()
