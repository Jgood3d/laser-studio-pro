"""Entry point of Laser Studio Pro (see __main__.py and the main.py at the repository root)."""
import atexit
import logging
import os
import sys

# Separate settings folder (--config-dir): before any other import, because a module may read a setting (the
# language of a translated text) as soon as it is loaded.
if any(arg.startswith("--config-dir") for arg in sys.argv):
    from laser_studio.core.preferences import take_config_dir_option
    take_config_dir_option(sys.argv)
if "--stencil-studio" in sys.argv:
    from stencil_studio.ui.window import main as _stencil_main
    sys.exit(_stencil_main())

from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QIcon
from PyQt6.QtCore import QElapsedTimer, QEvent, QTimer
try:
    # Before the QApplication, otherwise Qt refuses QtWebEngine (Stencil Studio). Optional: without it (macOS build,
    # missing package), the application starts and Stencil Studio opens in the browser.
    from PyQt6 import QtWebEngineWidgets  # noqa: F401
except ImportError:
    pass

from laser_studio.core.constants import SPLASH_SCREEN_DURATION
from laser_studio.core.debug_log import (enable_crash_trace, error_report, get_logger, install_error_file_log,
                                        setup_debug_logging, take_previous_crash)
from laser_studio.core.paths import find_resource
from laser_studio.core.version import APP_ID
from laser_studio.i18n import tr
from laser_studio.ui.app.error_guard import ErrorGuard, open_diagnostic_log
from laser_studio.ui.app.qt_messages import install_qt_message_filters
from laser_studio.ui.dialogs.error_report import show_error_report
from laser_studio.ui.splashscreen import StartupSplash
from laser_studio.ui.app.theme import apply_saved_theme, install_breeze_icon_theme
from laser_studio.core.preferences import ui_preferences

# Application exit code, set on normal closing (see _quit_before_pyqt_cleanup).
_exit_code = None


def _quit_before_pyqt_cleanup():
    """Terminate the process before PyQt's exit cleanup (cleanup_on_exit), which crashed about one time in four
    (segmentation fault on an already destroyed Qt object, PyQt 6.12). Registered after importing Qt, this function
    runs after the cleanups of the application (temporary files…) and before that of PyQt. The preferences are
    already written (sync on each setting) and background writes are awaited on closing.
    """
    if _exit_code is None:          # abnormal exit: Python ends as usual
        return
    logging.shutdown()
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(_exit_code)


def _startup_failed(log, splash, error):
    """Log a critical startup error and close the splash screen.

    Args:
        log: logger of the application.
        splash: splash screen.
        error: the exception.

    Returns:
        The message for the terminal: the error is also in errors.log, but the terminal must say why.
    """
    log.exception("Démarrage : erreur critique")
    splash.finish(None)
    return f"Erreur critique au lancement : {error}"


def main():
    """Start the application: splash screen, main window, then the Qt event loop."""
    # Startup stopwatch: the main window does not open before
    # SPLASH_SCREEN_DURATION seconds, to leave the splash visible.
    startup_timer = QElapsedTimer()
    startup_timer.start()

    # A G-Code computation in Python, in its thread, kept control up to 4 s in a row at startup (5 ms per
    # turn, default value, poorly shared with Qt): the window seemed frozen.
    sys.setswitchinterval(0.0002)
    install_qt_message_filters()
    # Read before faulthandler empties the file: the trace of a fatal error of the previous launch.
    previous_crash = take_previous_crash()
    enable_crash_trace()
    install_error_file_log()
    setup_debug_logging()
    app = QApplication(sys.argv)
    ErrorGuard(app).install()
    atexit.register(_quit_before_pyqt_cleanup)
    # On Linux, the window is attached to its .desktop file (dock icon under Wayland).
    app.setDesktopFileName(APP_ID)
    # Qt standard buttons (Yes / No of confirmations…) in the interface language.
    from laser_studio.i18n.language import install_qt_translator
    install_qt_translator(app)
    # Project passed by the system (double-click on a .lsp): opened once the window is ready.
    from laser_studio.ui.app.file_open import ProjectFileOpener
    project_opener = ProjectFileOpener(app)
    # Bundled fonts (resources/fonts/): library models and generators. Before any display:
    # if loaded afterwards, a font of the same name installed on the system takes precedence (the Rubik of Fedora's
    # google-rubik-fonts package, which FreeType cannot read: empty texts).
    from laser_studio.ui.fonts import load_bundled_fonts
    log = get_logger()
    if previous_crash:
        log.warning("Plantage lors du lancement précédent :\n%s", previous_crash)
    log.info("Démarrage : %d famille(s) de polices embarquées chargée(s)", len(load_bundled_fonts()))

    # 1. Show the splash screen as early as possible (it loads
    # the banner itself)
    splash = StartupSplash()
    splash.show_and_wait()

    # Icons and theme: after the splash, which does not need them, but before
    # the main window, which uses them as soon as it is built.
    install_breeze_icon_theme()
    apply_saved_theme(app)

    # After the splash is shown, so that it appears as early as possible.
    icon_path = (
        find_resource("laser_studio_pro.ico")
        or find_resource("laser_studio_pro_256.png")
        or find_resource("laser_studio_pro_512.png")
    )
    if icon_path:
        app.setWindowIcon(QIcon(icon_path))

    # Safety warning BEFORE FullLaserStudio: "Annuler" (cancel) quits
    # without closeEvent → no project save prompt. At every
    # startup, or every 30 if "Ne plus afficher" (do not show again) is checked; never
    # with the NOWARNING environment variable (see
    # controllers.startup_safety).
    from laser_studio.controllers.startup_safety import StartupSafetyPolicy
    from laser_studio.ui.dialogs.startup_safety import confirm_startup_safety
    safety = StartupSafetyPolicy(ui_preferences())
    if safety.should_show_at_launch():
        splash.hide()
        accepted, hide = confirm_startup_safety(None, safety.hidden())
        if not accepted:
            splash.close()
            sys.exit(0)
        safety.record(hide)
        splash.show()
        splash.show_progress(tr("splash.ready"))

    # Imported here and not at the top of the file: this module loads
    # almost the whole application (pyqtgraph, numba, scipy, OpenCV…).
    # It is the longest step of startup, during which the splash
    # is thus already displayed.
    from laser_studio.ui.app.main_window import FullLaserStudio
    from laser_studio.ui.dialogs.first_steps import open_first_steps

    # 2. Load the main window with error handling
    try:
        window = FullLaserStudio()
        if icon_path:
            window.setWindowIcon(QIcon(icon_path))

        # Reapplies the theme after the UI is built: some widgets
        # (especially on Windows) are born with the light system palette and
        # ignored the stylesheet set too early.
        apply_saved_theme(app)

        splash.show_progress(tr("splash.ready"))
        log.info("Démarrage : fenêtre principale prête en %.1f s", startup_timer.elapsed() / 1000)

        # The main window replaces the splash once
        # SPLASH_SCREEN_DURATION seconds have passed since the start of startup.
        # The wait goes through a QTimer: the application keeps running
        # and the splash stays displayed meanwhile.
        def show_main_window():
            try:
                window.showMaximized()
                project_opener.attach(window.project.open_path)
                if window.first_steps.should_show_at_launch():
                    open_first_steps(window, window.first_steps)
                splash.finish(window)
                if previous_crash:     # non modal: the user goes on working
                    show_error_report(window, tr("error_report.previous_crash"), error_report(previous_crash),
                                      open_diagnostic_log)
            except Exception as error:
                # Run by a timer, outside the try below: sys.exit would only reach the error hook.
                print(_startup_failed(log, splash, error), file=sys.stderr)
                app.exit(1)

        remaining_ms = round(SPLASH_SCREEN_DURATION * 1000) - startup_timer.elapsed()
        QTimer.singleShot(max(0, remaining_ms), show_main_window)

    except Exception as e:
        sys.exit(_startup_failed(log, splash, e))

    exit_code = app.exec()
    # Window destroyed BEFORE Python shuts down: otherwise PyQt's cleanup
    # at exit (cleanup_on_exit) may hit a Qt object already
    # destroyed and crash (segmentation fault) right after the window
    # is closed.
    window.deleteLater()
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    global _exit_code
    _exit_code = exit_code
    sys.exit(exit_code)
