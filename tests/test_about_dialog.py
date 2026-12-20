"""Aide › À propos et soutien : une seule entrée du menu, une fenêtre qui regroupe présentation, support, communauté
WhatsApp et ko-fi."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

try:
    from PyQt6.QtWidgets import QApplication
    from laser_studio.core.constants import COMMUNITY_URL, KOFI_URL, SUPPORT_EMAIL
    from laser_studio.core.version import APP_VERSION
    from laser_studio.i18n import tr
    from laser_studio.ui.about import AboutDialog
    from laser_studio.ui.app.menu import AppActions
    from laser_studio.ui.app.menu.help_menu import HelpMenu
except ImportError:  # PyQt6 manquant
    QApplication = None


@unittest.skipIf(QApplication is None, "PyQt6 non importable ici")
class AboutDialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_help_menu_has_one_entry_for_about_and_support(self):
        actions = AppActions()
        menu = HelpMenu(actions)
        entries = [a.text() for a in menu.actions() if not a.isSeparator()]
        self.assertEqual(entries[-1], tr("menu.help.about"))
        # version, recherche, documentation, premiers pas, journal de diagnostic, à propos
        self.assertEqual(len(entries), 6)
        received = []
        actions.about_requested.connect(lambda: received.append(True))
        actions.about.trigger()
        self.assertEqual(received, [True])

    def test_window_shows_version_and_qr_code(self):
        dialog = AboutDialog()
        texts = " ".join(label.text() for label in dialog.findChildren(type(dialog.doc_label)))
        self.assertIn(APP_VERSION, texts)
        self.assertIn(SUPPORT_EMAIL, texts)
        self.assertFalse(dialog.qr_label.pixmap().isNull())

    def test_buttons_open_mail_whatsapp_and_kofi(self):
        dialog = AboutDialog()
        with mock.patch.object(AboutDialog, "open_url") as opened:
            dialog.email_button.click()
            dialog.community_button.click()
            dialog.coffee_button.click()
        self.assertEqual([c.args[0] for c in opened.call_args_list],
                         [f"mailto:{SUPPORT_EMAIL}", COMMUNITY_URL, KOFI_URL])

    def test_copy_puts_the_address_in_the_clipboard(self):
        dialog = AboutDialog()
        dialog.copy_button.click()
        self.assertEqual(QApplication.clipboard().text(), SUPPORT_EMAIL)

    def test_documentation_link_opens_help(self):
        opened = []
        dialog = AboutDialog(on_documentation=lambda: opened.append(True))
        dialog.doc_label.linkActivated.emit("doc")
        self.assertEqual(opened, [True])
        self.assertNotIn("<a ", AboutDialog().doc_label.text())     # sans aide à ouvrir : pas de lien


if __name__ == "__main__":
    unittest.main()
