"""Search for an action by its name (F3, Ctrl+Shift+P): opens the list, then launches the chosen entry.

search = ActionSearchController(SearchEntries(window).all, forms.action_search,
status=window.show_status_message)
actions.search_requested.connect(search.toggle)
"""
from PyQt6.QtCore import QObject

from laser_studio.i18n import tr


class ActionSearchController(QObject):
    """`collect()`: the entries (models/action_search.Entry), gathered at each opening; `open_panel(entries)`: opens
    the window (ui/dialogs/action_search.py); `status(text)`: status bar.
    """

    def __init__(self, collect, open_panel, status, parent=None):
        super().__init__(parent)
        self._collect = collect
        self._open_panel = open_panel
        self._status = status
        self.panel = None

    def toggle(self):
        """Open the search; close it if it is already open."""
        if self.panel is not None:
            self.panel.reject()
            return
        self.panel = self._open_panel(self._collect())
        self.panel.finished.connect(self._closed)
        self.panel.chosen.connect(self.run)

    def _closed(self, _result):
        self.panel = None

    def run(self, entry):
        """Launch `entry`, if it is still possible: the state may have changed since the list was displayed
        (engraver unplugged, engraving finished…). False, with the reason in the status bar, otherwise.

        Args:
            entry: entry of the action search.

        Returns:
            True if the action was launched.
        """
        reason = entry.why()
        if reason:
            self._status(tr("search.refused").format(name=entry.label, reason=reason))
            return False
        entry.run()
        return True
