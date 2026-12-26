"""Écran de démarrage (StartupSplash) : affichage réel avant de poursuivre,
messages, et fenêtre principale montrée seulement une fois la durée minimale
écoulée."""
import time
import unittest

import support  # noqa: F401

try:
    from PyQt6.QtGui import QPixmap
    from laser_studio.ui.splashscreen import StartupSplash
    from laser_studio.core.constants import SPLASH_SCREEN_WIDTH
    from laser_studio.i18n import tr
except ImportError:  # PyQt6 missing
    StartupSplash = None


@unittest.skipIf(StartupSplash is None, "PyQt6 non importable ici")
class StartupSplashTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()

    def make(self):
        pixmap = QPixmap(60, 30)
        splash = StartupSplash(pixmap)
        self.addCleanup(splash.close)
        return splash

    def test_show_and_wait_never_blocks_the_start(self):
        # Neither the internal wait of QSplashScreen (1 s, always vain under
        # Wayland), nor ours beyond timeout_s. Off screen (tests), Qt
        # never reports the window as exposed: the wait goes up to the
        # timeout; on screen, it stops as soon as it is really shown (≈ 0.02 s
        # under Wayland).
        splash = self.make()
        start = time.monotonic()
        splash.show_and_wait(timeout_s=0.2)
        self.assertTrue(splash.isVisible())
        self.assertLess(time.monotonic() - start, 0.5)

    def test_default_banner_is_the_application_banner(self):
        # Without a pixmap: the project banner, SPLASH_SCREEN_WIDTH wide.
        splash = StartupSplash()
        self.addCleanup(splash.close)
        pixmap = splash.pixmap()
        logical_width = pixmap.width() / pixmap.devicePixelRatio()
        self.assertEqual(round(logical_width), SPLASH_SCREEN_WIDTH)

    def test_missing_banner_is_replaced_by_a_grey_rectangle(self):
        from unittest import mock
        with mock.patch("laser_studio.ui.splashscreen.splash.find_resource", return_value=None):
            pixmap = StartupSplash.banner()
        self.assertEqual((pixmap.width(), pixmap.height()), (500, 250))

    def test_default_message(self):
        # Without a call to show_progress(): translated welcome message.
        splash = self.make()
        self.assertEqual(splash.message(), tr("splash.initializing"))

    def test_progress_message(self):
        splash = self.make()
        splash.show_and_wait(timeout_s=0.05)
        splash.show_progress("Prêt !")
        self.assertEqual(splash.message(), "Prêt !")

if __name__ == "__main__":
    unittest.main()
