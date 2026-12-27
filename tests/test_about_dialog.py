"""Aide › À propos et soutien : une seule entrée du menu, une fenêtre qui regroupe présentation, support, communauté
WhatsApp et ko-fi."""
import unittest
from unittest import mock

import support  # noqa: F401

try:
    from PyQt6.QtWidgets import QApplication
    from laser_studio.core.constants import COMMUNITY_URL, KOFI_URL, SUPPORT_EMAIL
    from laser_studio.core.version import APP_VERSION
    from laser_studio.i18n import tr
    from laser_studio.ui.about import AboutDialog
    from laser_studio.ui.app.menu import AppActions
    from laser_studio.ui.app.menu.help_menu import HelpMenu
except ImportError:  # PyQt6 missing
    QApplication = None


@unittest.skipIf(QApplication is None, "PyQt6 non importable ici")
class AboutDialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()

    def test_help_menu_has_one_entry_for_about_and_support(self):
        actions = AppActions()
        menu = HelpMenu(actions)
        entries = [a.text() for a in menu.actions() if not a.isSeparator()]
        self.assertEqual(entries[-1], tr("menu.help.about"))
        # version, search, documentation, videos, first steps, diagnostic log, about
        self.assertEqual(len(entries), 7)
        received = []
        actions.about_requested.connect(lambda: received.append(True))
        actions.about.trigger()
        self.assertEqual(received, [True])

    def test_videos_entry_opens_the_youtube_channel(self):
        """Help › Videos (YouTube) opens the channel of the project in the browser."""
        from laser_studio.core.constants import YOUTUBE_URL
        from laser_studio.ui.help import open_videos
        actions = AppActions()
        menu = HelpMenu(actions)
        self.assertIn(tr("menu.help.videos"), [a.text() for a in menu.actions()])
        with mock.patch("laser_studio.ui.help.QDesktopServices.openUrl", return_value=True) as opened:
            self.assertTrue(open_videos())
        self.assertEqual(opened.call_args.args[0].toString(), YOUTUBE_URL)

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
        self.assertNotIn("<a ", AboutDialog().doc_label.text())     # without help to open: no link


if __name__ == "__main__":
    unittest.main()
