"""F1 des pages Caméra et Macros et de trois dialogues, adresse dans macros.yaml, langue du journal."""
import unittest
from unittest import mock

import support

try:
    from PyQt6.QtGui import QShortcut
    from PyQt6.QtWidgets import QWidget

    from laser_common.grbl import macros
    from laser_studio.core import debug_log
    from laser_studio.core.constants import HELP_HOME
    from laser_studio.i18n import language
    from laser_studio.ui.dialogs.diagnostic_log import DiagnosticLogDialog
    from laser_studio.ui.dialogs.jig.dialog import JigDialog
    from laser_studio.ui.dialogs.serial_duplicate.dialog import SerialDuplicateDialog
    from laser_studio.ui.help import doc_url
    from laser_studio.ui.settings.camera_page import CameraPage
    from laser_studio.ui.settings.categories import SettingsCategories
    from laser_studio.ui.settings.macros_page import MacrosPage
    from laser_studio.ui.settings.window import SettingsWindow
except ImportError:
    QShortcut = None


@unittest.skipIf(QShortcut is None, "PyQt6 manquant")
class HelpLinksTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()

    def f1(self, window):
        """Adresse ouverte par F1 dans `window` (jamais de vrai navigateur)."""
        shortcut, = [s for s in window.findChildren(QShortcut) if s.key().toString() == "F1"]
        with mock.patch("PyQt6.QtGui.QDesktopServices.openUrl", return_value=True) as open_url:
            shortcut.activated.emit()
        return open_url.call_args.args[0].toString()

    def test_dialogs(self):
        for dialog, page in [
                (SerialDuplicateDialog(None, [], 1, 10, 10, 400, 400), "aide/serie-et-csv/"),
                (JigDialog(None, [], 10, 10, False, 400, 400), "aide/gabarit/"),
                (DiagnosticLogDialog(lambda: ""), "aide/journal-de-diagnostic/")]:
            self.addCleanup(dialog.deleteLater)
            self.assertEqual(self.f1(dialog), doc_url(page))

    def test_settings_pages(self):
        categories = SettingsCategories([("camera", "Caméra", CameraPage(lambda: None)),
                                         ("macros", "Macros", MacrosPage(None, None)),
                                         ("other", "Autre", QWidget())])
        window = SettingsWindow(None, "Paramètres", categories, "test_help")
        self.addCleanup(window.deleteLater)
        for key, page in [("camera", "aide/camera/"), ("macros", "aide/macros/"), ("other", HELP_HOME)]:
            categories.show_page(key)
            self.assertEqual(self.f1(window), doc_url(page))

    def test_macros_file_header_gives_the_help_address(self):
        self.assertIn(doc_url("aide/macros/", "fr"), macros.FILE_HEADER)

    def test_journal_header_follows_the_interface_language(self):
        with mock.patch.object(language, "_current_lang", "en"):
            text = "\n".join(debug_log.startup_report())
        self.assertIn("Data: ", text)
        self.assertIn("Program: ", text)
        self.assertNotIn("Données", text)


if __name__ == "__main__":
    unittest.main()
