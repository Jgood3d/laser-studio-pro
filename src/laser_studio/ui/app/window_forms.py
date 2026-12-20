"""Fenêtres ouvertes par le contrôleur de la fenêtre (controllers/window.py) : « à propos et soutien »,
aide, historique des gravures, caméra, fenêtres de réglages, comparaison des tramages ; et ce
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
from laser_studio.ui.dialogs.action_search import ActionSearchPanel
from laser_studio.ui.help import HelpDialog
from laser_studio.ui.settings.categories import SettingsCategories
from laser_studio.ui.settings.window import SettingsWindow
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
        """« À propos et soutien » ; son lien vers la documentation ouvre l'aide."""
        AboutDialog(self.parent, on_documentation=self.help).exec()

    def diagnostic_log(self):
        """Journal de diagnostic (Aide) : lancement et connexion au graveur, à copier pour le support."""
        from laser_studio.core.debug_log import journal_text
        from laser_studio.ui.dialogs.diagnostic_log import DiagnosticLogDialog   # chargée à la première ouverture
        DiagnosticLogDialog(journal_text, self.parent).exec()

    def help(self, page="index.md"):
        """Documentation (une seule fenêtre, réutilisée), ouverte sur `page`."""
        if self._help_dialog is None:
            self._help_dialog = HelpDialog(self.parent)
        self._help_dialog.show_page(page)

    # -- outils

    def action_search(self, entries, always):
        """Recherche d'action (F3) sur `entries`, au-dessus de la fenêtre active ; les raccourcis des actions
        `always` (arrêt d'urgence, pause) y restent actifs."""
        panel = ActionSearchPanel(entries, QApplication.activeWindow() or self.parent)
        panel.addActions(always)
        panel.show()
        return panel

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
                                                                "settings", default_width=1320)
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
