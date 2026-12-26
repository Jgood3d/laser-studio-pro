"""Entry point of Laser Studio Pro (see __main__.py and the main.py at the repository root)."""
import atexit
import logging
import os
import sys

# Dossier de réglages à part (--config-dir) : avant tout autre import, car un module peut lire un réglage (la
# langue d'un texte traduit) dès son chargement.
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
    # Avant la QApplication, sinon Qt refuse QtWebEngine (Stencil Studio). Facultatif : sans lui (build macOS,
    # paquet absent), l'application démarre et Stencil Studio s'ouvre dans le navigateur.
    from PyQt6 import QtWebEngineWidgets  # noqa: F401
except ImportError:
    pass

from laser_studio.core.constants import SPLASH_SCREEN_DURATION
from laser_studio.core.debug_log import get_logger, setup_debug_logging
from laser_studio.core.paths import find_resource
from laser_studio.core.version import APP_ID
from laser_studio.i18n import tr
from laser_studio.ui.app.qt_messages import install_qt_message_filters
from laser_studio.ui.splashscreen import StartupSplash
from laser_studio.ui.app.theme import apply_saved_theme, install_breeze_icon_theme
from laser_studio.core.preferences import ui_preferences

# Code de sortie de l'application, posé à la fermeture normale (voir _quit_before_pyqt_cleanup).
_exit_code = None


def _quit_before_pyqt_cleanup():
    """Terminate the process before PyQt's exit cleanup (cleanup_on_exit), which crashed about one time in four
    (segmentation fault on an already destroyed Qt object, PyQt 6.12). Registered after importing Qt, this function
    runs after the cleanups of the application (temporary files…) and before that of PyQt. The preferences are
    already written (sync on each setting) and background writes are awaited on closing.
    """
    if _exit_code is None:          # sortie anormale : Python se termine comme d'habitude
        return
    logging.shutdown()
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(_exit_code)


def main():
    """Start the application: splash screen, main window, then the Qt event loop."""
    # Chronomètre du démarrage : la fenêtre principale ne s'ouvre pas avant
    # SPLASH_SCREEN_DURATION secondes, pour laisser le splash visible.
    startup_timer = QElapsedTimer()
    startup_timer.start()

    # Un calcul de G-Code en Python, dans son thread, gardait la main jusqu'à 4 s d'affilée au démarrage (5 ms par
    # tour, valeur par défaut, mal partagées avec Qt) : la fenêtre paraissait figée.
    sys.setswitchinterval(0.0002)
    install_qt_message_filters()
    setup_debug_logging()
    app = QApplication(sys.argv)
    atexit.register(_quit_before_pyqt_cleanup)
    # Sous Linux, la fenêtre est rattachée à son fichier .desktop (icône du dock sous Wayland).
    app.setDesktopFileName(APP_ID)
    # Boutons standard de Qt (Oui / Non des confirmations…) dans la langue de l'interface.
    from laser_studio.i18n.language import install_qt_translator
    install_qt_translator(app)
    # Projet passé par le système (double-clic sur un .lsp) : ouvert une fois la fenêtre prête.
    from laser_studio.ui.app.file_open import ProjectFileOpener
    project_opener = ProjectFileOpener(app)
    # Polices embarquées (resources/fonts/) : modèles de la bibliothèque et générateurs. Avant tout affichage :
    # chargée après, une police du même nom installée sur le système passe devant (le Rubik du paquet
    # google-rubik-fonts de Fedora, que FreeType ne sait pas lire : textes vides).
    from laser_studio.ui.fonts import load_bundled_fonts
    log = get_logger()
    log.info("Démarrage : %d famille(s) de polices embarquées chargée(s)", len(load_bundled_fonts()))

    # 1. Afficher l'écran de démarrage le plus tôt possible (il charge
    # lui-même la bannière)
    splash = StartupSplash()
    splash.show_and_wait()

    # Icônes et thème : après le splash, qui n'en a pas besoin, mais avant
    # la fenêtre principale, qui les utilise dès sa construction.
    install_breeze_icon_theme()
    apply_saved_theme(app)

    # Après l'affichage du splash, pour qu'il apparaisse le plus tôt possible.
    icon_path = (
        find_resource("laser_studio_pro.ico")
        or find_resource("laser_studio_pro_256.png")
        or find_resource("laser_studio_pro_512.png")
    )
    if icon_path:
        app.setWindowIcon(QIcon(icon_path))

    # Avertissement de sécurité AVANT FullLaserStudio : « Annuler » quitte
    # sans closeEvent → pas de demande d'enregistrement de projet. À chaque
    # démarrage, ou tous les 30 si « Ne plus afficher » est coché ; jamais
    # avec la variable d'environnement NOWARNING (voir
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

    # Importé ici et non en tête de fichier : ce module charge la
    # quasi-totalité de l'application (pyqtgraph, numba, scipy, OpenCV…).
    # C'est l'étape la plus longue du démarrage, pendant laquelle le splash
    # est ainsi déjà affiché.
    from laser_studio.ui.app.main_window import FullLaserStudio
    from laser_studio.ui.dialogs.first_steps import open_first_steps

    # 2. Charger la fenêtre principale avec gestion des erreurs
    try:
        window = FullLaserStudio()
        if icon_path:
            window.setWindowIcon(QIcon(icon_path))

        # Réapplique le thème après construction de l'UI : certains widgets
        # (surtout sous Windows) naissent avec la palette système claire et
        # ignoraient le stylesheet posé trop tôt.
        apply_saved_theme(app)

        splash.show_progress(tr("splash.ready"))
        log.info("Démarrage : fenêtre principale prête en %.1f s", startup_timer.elapsed() / 1000)

        # La fenêtre principale remplace le splash une fois écoulées
        # SPLASH_SCREEN_DURATION secondes depuis le début du démarrage.
        # L'attente passe par un QTimer : l'application continue de tourner
        # et le splash d'être affiché pendant ce temps.
        def show_main_window():
            window.showMaximized()
            project_opener.attach(window.project.open_path)
            if window.first_steps.should_show_at_launch():
                open_first_steps(window, window.first_steps)
            splash.finish(window)

        remaining_ms = round(SPLASH_SCREEN_DURATION * 1000) - startup_timer.elapsed()
        QTimer.singleShot(max(0, remaining_ms), show_main_window)

    except Exception as e:
        log.exception("Démarrage : erreur critique")
        splash.finish(None)
        # Le journal reste en mémoire sans LASER_STUDIO_DEBUG : le terminal doit aussi dire pourquoi.
        sys.exit(f"Erreur critique au lancement : {e}")

    exit_code = app.exec()
    # Fenêtre détruite AVANT la fermeture de Python : sinon le nettoyage de
    # PyQt à la sortie (cleanup_on_exit) peut tomber sur un objet Qt déjà
    # détruit et planter (erreur de segmentation) juste après la fermeture
    # de la fenêtre.
    window.deleteLater()
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    global _exit_code
    _exit_code = exit_code
    sys.exit(exit_code)
