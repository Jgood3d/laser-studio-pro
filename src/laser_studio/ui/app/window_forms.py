"""Fenêtres ouvertes par le contrôleur de la fenêtre (controllers/window.py) : à propos, support, communauté, café,
aide, historique des gravures, Laser Studio Compagnon, caméra, fenêtres de réglages, comparaison des tramages ; et ce
qui touche
Qt directement (thème de l'application, curseur d'attente). Le contrôleur décide quoi ouvrir, cet objet
construit les fenêtres.

    forms = WindowForms(window)
    forms.help("index.md")
    forms.job_history(history, on_export=..., on_clear=...)
"""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication

from laser_studio.ui.about import AboutDialog
from laser_studio.ui.app.theme import apply_app_theme
from laser_studio.ui.buy_me_a_coffee import BuyMeACoffeeDialog
from laser_studio.ui.community import CommunityDialog
from laser_studio.ui.help import HelpDialog
from laser_studio.ui.settings.categories import SettingsCategories
from laser_studio.ui.settings.window import SettingsWindow
from laser_studio.ui.support import SupportDialog
from laser_studio.ui.utils import busy_cursor


class WindowForms:
    """Fenêtres de la fenêtre principale `parent`. Aide, historique et réglages ne s'ouvrent qu'une fois :
    une nouvelle demande ramène la fenêtre au premier plan."""

    def __init__(self, parent):
        self.parent = parent
        self._help_dialog = None
        self._history_dialog = None
        self._camera_live = None
        self._settings_windows = {}

    # -- fenêtres d'information

    def about(self):
        AboutDialog(self.parent).exec()

    def support(self):
        SupportDialog(self.parent).exec()

    def community(self):
        CommunityDialog(self.parent).exec()

    def coffee(self):
        BuyMeACoffeeDialog(self.parent).exec()

    def help(self, page="index.md"):
        """Documentation (une seule fenêtre, réutilisée), ouverte sur `page`."""
        if self._help_dialog is None:
            self._help_dialog = HelpDialog(self.parent)
        self._help_dialog.show_page(page)

    # -- outils

    def job_history(self, history, on_export, on_clear):
        """Historique des gravures (non modale, une seule à la fois) ; ses boutons appellent `on_export()`
        et `on_clear()`."""
        from laser_studio.ui.dialogs.job_history import JobHistoryDialog   # chargée à la première ouverture

        dialog = self._history_dialog
        try:
            if dialog is not None and dialog.isVisible():
                dialog.raise_()
                dialog.activateWindow()
                return
        except RuntimeError:          # fenêtre déjà détruite (fermée)
            pass
        self._history_dialog = JobHistoryDialog(history, self.parent)
        self._history_dialog.export_requested.connect(on_export)
        self._history_dialog.clear_requested.connect(on_clear)
        self._history_dialog.show()

    def compagnon(self, controller):
        """Laser Studio Compagnon : appairage et Compagnons connus, branchée sur `controller`
        (CompagnonController) ; la recherche sur le réseau démarre à l'ouverture."""
        from laser_studio.ui.dialogs.compagnon import CompagnonDialog     # chargée à la première ouverture

        dialog = CompagnonDialog(self.parent)
        dialog.set_known(controller.known())
        dialog.refresh_requested.connect(lambda: (dialog.show_searching(), controller.refresh()))
        dialog.check_requested.connect(controller.check)
        dialog.pair_requested.connect(controller.pair)
        dialog.forget_requested.connect(controller.forget)
        # Connexions coupées à la fermeture : un résultat réseau tardif ne vise pas une fenêtre détruite.
        links = [(controller.known_changed, dialog.set_known), (controller.discovered, dialog.set_discovered),
                 (controller.fingerprint_ready, dialog.show_fingerprint), (controller.paired, dialog.show_paired),
                 (controller.failed, dialog.show_error)]
        for signal, slot in links:
            signal.connect(slot)
        dialog.destroyed.connect(lambda: _disconnect(links))
        if controller.discovery_available():
            dialog.refresh_requested.emit()
        else:
            dialog.set_discovery_unavailable()
        dialog.show()
        return dialog

    def camera(self, controller):
        """Caméra (choix de l'appareil, état, actions), sur le contrôleur `controller`."""
        from laser_studio.ui.dialogs.camera import CameraDialog          # OpenCV : chargé à la demande

        CameraDialog(controller, self.parent).exec()

    def camera_live(self, feed):
        """Vue caméra en direct (non modale, une seule à la fois), alimentée par `feed` (CameraLiveFeed), qui
        démarre à l'ouverture et s'arrête à la fermeture."""
        from laser_studio.ui.dialogs.camera.live_view import CameraLiveWindow

        window = self._camera_live
        try:
            if window is not None and window.isVisible():
                window.raise_()
                window.activateWindow()
                return
        except RuntimeError:          # fenêtre déjà détruite
            pass
        window = self._camera_live = CameraLiveWindow(feed.camera_name, feed.lens_available, self.parent)
        window.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        links = [(feed.frame_ready, window.show_frame), (feed.failed, window.show_error)]
        for signal, slot in links:
            signal.connect(slot)
        window.undistort_toggled.connect(lambda on: setattr(feed, "undistort", on))
        window.restart_requested.connect(feed.start)
        window.closed.connect(feed.stop)
        window.closed.connect(lambda: _disconnect(links))
        window.show()
        feed.start()

    def dither_comparison(self, thumbnails, on_choose):
        """Vignettes des algorithmes de tramage ; un clic appelle `on_choose(algorithme)`."""
        from laser_studio.ui.dialogs.dither_comparison import DitherComparisonDialog

        dialog = DitherComparisonDialog(self.parent, thumbnails)
        dialog.algorithm_chosen.connect(on_choose)
        dialog.exec()

    def settings_window(self, kind, title, page):
        """Fenêtre de réglages `kind` (créée à la première demande avec `title` et `page`, puis
        réutilisée), ramenée au premier plan."""
        if kind not in self._settings_windows:
            self._settings_windows[kind] = SettingsWindow(self.parent, title, page, kind)
        self._settings_windows[kind].bring_to_front()

    def settings_categories(self, title, pages, current):
        """Fenêtre « Paramètres » : les pages `pages` ((clé, titre, page)) avec la liste des catégories à gauche,
        créée à la première demande puis réutilisée, ouverte sur la page `current`."""
        if "settings" not in self._settings_windows:
            self._settings_windows["settings"] = SettingsWindow(self.parent, title, SettingsCategories(pages),
                                                                "settings", default_width=1240)
        window = self._settings_windows["settings"]
        window.page.show_page(current)
        window.bring_to_front()

    # -- Qt

    @staticmethod
    def apply_theme(theme_name):
        """Applique le thème `theme_name` à toute l'application."""
        apply_app_theme(QApplication.instance(), theme_name)

    @staticmethod
    def busy():
        """Curseur d'attente le temps d'un bloc `with`."""
        return busy_cursor()


def _disconnect(links):
    """Coupe les connexions (signal, slot) ; une connexion déjà coupée est ignorée."""
    for signal, slot in links:
        try:
            signal.disconnect(slot)
        except TypeError:        # déjà coupée (objet détruit) : rien à faire
            pass
