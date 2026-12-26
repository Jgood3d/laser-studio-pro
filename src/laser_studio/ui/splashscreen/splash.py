"""Startup screen of Laser Studio Pro."""

import time

from PyQt6.QtCore import QEvent, Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import QApplication, QSplashScreen, QWidget

from laser_studio.core.constants import (
    BANNER_FILENAME,
    SPLASH_SCREEN_SLEEP_INTERVAL,
    SPLASH_SCREEN_WIDTH,
)
from laser_studio.core.paths import find_resource
from laser_studio.i18n import tr
from laser_studio.ui.utils import scaled_to_width_hidpi


class StartupSplash(QSplashScreen):
    """Startup screen: banner and progress message.

    By default, it shows the banner of the application and the message "Initialisation de Laser Studio Pro..."
    (initializing). The display duration is managed by main.py. Usage:

        splash = StartupSplash()
        splash.show_and_wait()
        splash.show_progress("Prêt !")      # optional
        splash.finish(window)               # closed when window opens
    """

    def __init__(self, pixmap=None):
        if pixmap is None:
            pixmap = self.banner()
        super().__init__(pixmap, Qt.WindowType.WindowStaysOnTopHint)
        self.show_progress(tr("splash.initializing"))

    @staticmethod
    def banner():
        """Banner of the application, SPLASH_SCREEN_WIDTH pixels wide.

        It stays sharp on a high resolution screen: the scale kept is the highest of the screens, as the splash
        may open on either. Without a readable banner, a grey rectangle replaces it.

        Returns:
            The QPixmap of the banner, or a grey rectangle.
        """
        path = find_resource(BANNER_FILENAME)
        pixmap = QPixmap(path) if path else QPixmap()
        if pixmap.isNull():
            pixmap = QPixmap(500, 250)
            pixmap.fill(Qt.GlobalColor.darkGray)
            return pixmap
        ratio = max(
            screen.devicePixelRatio() for screen in QApplication.screens()
        )
        return scaled_to_width_hidpi(pixmap, SPLASH_SCREEN_WIDTH, ratio)

    def event(self, event):
        """Skip the wait of QSplashScreen on show (it always fails under Wayland).

        Args:
            event: Qt event, the show event skipping the wait of QSplashScreen.

        Returns:
            The result of the Qt handler.
        """
        # Quand il est affiché, QSplashScreen attend jusqu'à 1 s qu'il soit
        # à l'écran. Sous Wayland, cette attente échoue toujours et bloque
        # pour rien : on la saute, show_and_wait() fait la sienne.
        if event.type() == QEvent.Type.Show:
            return QWidget.event(self, event)
        return super().event(event)

    def show_and_wait(self, timeout_s=1.0):
        """Show the splash and wait until it is really on screen.

        Under Wayland, the window only appears after a few exchanges with the compositor. Without this wait,
        loading the main window would block the application before the splash is seen. The wait lasts `timeout_s`
        seconds at most.

        Args:
            timeout_s: longest wait in seconds.
        """
        self.show()
        start = time.monotonic()
        while (
            not self.windowHandle().isExposed()
            and time.monotonic() - start < timeout_s
        ):
            QApplication.processEvents()
            time.sleep(SPLASH_SCREEN_SLEEP_INTERVAL)
        QApplication.processEvents()

    def show_progress(self, message):
        """Show a progress message at the bottom of the splash.

        Args:
            message: translated progress message.
        """
        self.showMessage(
            message,
            Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignHCenter,
            Qt.GlobalColor.white,
        )
        QApplication.processEvents()
