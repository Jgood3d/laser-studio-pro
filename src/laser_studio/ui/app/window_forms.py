"""Windows opened by the window controller (controllers/window.py): "about and support", help, engraving history,
camera, settings windows, comparison of ditherings; and what touches Qt directly (theme of the application, wait
cursor). The controller decides what to open, this object builds the windows.

    forms = WindowForms(window)
    forms.help("aide/")
    forms.job_history(history, on_export=..., on_clear=...)
"""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication

from laser_studio.core.constants import HELP_HOME
from laser_studio.ui.about import AboutDialog
from laser_studio.ui.app.theme import apply_app_theme
from laser_studio.ui.dialogs.action_search import ActionSearchPanel
from laser_studio.ui.help import open_documentation, open_videos
from laser_studio.ui.settings.categories import SettingsCategories
from laser_studio.ui.settings.window import SettingsWindow
from laser_studio.ui.utils import busy_cursor


class WindowForms:
    """Windows of the main window `parent`. History and settings only open once: a new request brings the window to
    the front.
    """

    def __init__(self, parent):
        self.parent = parent
        self._history_dialog = None
        self._camera_live = None
        self._settings_windows = {}

    # -- information windows

    def about(self):
        """"About and support"; its link to the documentation opens the help."""
        AboutDialog(self.parent, on_documentation=self.help).exec()

    def diagnostic_log(self):
        """Diagnostic log (Help): launch and connection to the engraver, to copy for the support."""
        from laser_studio.core.debug_log import journal_text
        from laser_studio.ui.dialogs.diagnostic_log import DiagnosticLogDialog   # loaded on first opening
        DiagnosticLogDialog(journal_text, self.parent).exec()

    def help(self, page=HELP_HOME):
        """Online documentation, opened on `page` (link relative to the site) in the browser.

        Args:
            page: page of the documentation site, as a relative link.
        """
        open_documentation(page, self.parent)

    def videos(self):
        """YouTube channel of the project (presentation videos), in the browser."""
        open_videos(self.parent)

    # -- tools

    def action_search(self, entries, always):
        """Action search (F3) on `entries`, above the active window; the shortcuts of the actions `always`
        (emergency stop, pause) remain active there.

        Args:
            entries: search entries to offer.
            always: actions whose shortcuts stay active in the panel.

        Returns:
            The panel, already shown.
        """
        panel = ActionSearchPanel(entries, QApplication.activeWindow() or self.parent)
        panel.addActions(always)
        panel.show()
        return panel

    def job_history(self, history, on_export, on_clear):
        """Engraving history (not modal, only one at a time); its buttons call `on_export()` and `on_clear()`.

        Args:
            history: engraving history to display.
            on_export: function called by the export button.
            on_clear: function called by the clear button.
        """
        from laser_studio.ui.dialogs.job_history import JobHistoryDialog   # loaded on first opening

        dialog = self._history_dialog
        try:
            if dialog is not None and dialog.isVisible():
                dialog.raise_()
                dialog.activateWindow()
                return
        except RuntimeError:          # window already destroyed (closed)
            pass
        self._history_dialog = JobHistoryDialog(history, self.parent)
        self._history_dialog.export_requested.connect(on_export)
        self._history_dialog.clear_requested.connect(on_clear)
        self._history_dialog.show()

    def camera_live(self, feed):
        """Live camera view (not modal, only one at a time), fed by `feed` (CameraLiveFeed), which starts on opening
        and stops on closing.

        Args:
            feed: CameraLiveFeed that supplies the images.
        """
        from laser_studio.ui.dialogs.camera.live_view import CameraLiveWindow

        window = self._camera_live
        try:
            if window is not None and window.isVisible():
                window.raise_()
                window.activateWindow()
                return
        except RuntimeError:          # window already destroyed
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
        """Settings window `kind` (created at the first request with `title` and `page`, then reused), brought to
        the front.

        Args:
            kind: key of the window, one window per kind.
            title: window title.
            page: widget shown, used only at creation.
        """
        if kind not in self._settings_windows:
            self._settings_windows[kind] = SettingsWindow(self.parent, title, page, kind)
        self._settings_windows[kind].bring_to_front()

    def settings_categories(self, title, pages, current):
        """"Settings" window: the pages `pages` ((key, title, page)) with the list of categories on the left,
        created at the first request then reused, opened on the page `current`.

        Args:
            title: window title.
            pages: list of (key, title, page widget), used only at creation.
            current: key of the page to open.
        """
        if "settings" not in self._settings_windows:
            self._settings_windows["settings"] = SettingsWindow(self.parent, title, SettingsCategories(pages),
                                                                "settings", default_width=1320)
        window = self._settings_windows["settings"]
        window.page.show_page(current)
        window.bring_to_front()

    # -- Qt

    @staticmethod
    def apply_theme(theme_name):
        """Apply the theme `theme_name` to the whole application.

        Args:
            theme_name: theme code or alias.
        """
        apply_app_theme(QApplication.instance(), theme_name)

    @staticmethod
    def busy():
        """Wait cursor for the time of a `with` block.

        Returns:
            The context manager.
        """
        return busy_cursor()


def _disconnect(links):
    """Cut the connections (signal, slot); an already cut connection is ignored."""
    for signal, slot in links:
        try:
            signal.disconnect(slot)
        except TypeError:        # already disconnected (object destroyed): nothing to do
            pass
