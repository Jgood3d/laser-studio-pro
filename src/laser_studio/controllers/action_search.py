"""Recherche d'une action par son nom (F3, Ctrl+Maj+P) : ouvre la liste, puis lance l'entrée choisie.

    search = ActionSearchController(SearchEntries(window).all, forms.action_search, status=window.show_status_message)
    actions.search_requested.connect(search.toggle)
"""
from PyQt6.QtCore import QObject

from laser_studio.i18n import tr


class ActionSearchController(QObject):
    """`collect()` : les entrées (models/action_search.Entry), relevées à chaque ouverture ; `open_panel(entrées)` :
    ouvre la fenêtre (ui/dialogs/action_search.py) ; `status(texte)` : barre d'état."""

    def __init__(self, collect, open_panel, status, parent=None):
        super().__init__(parent)
        self._collect = collect
        self._open_panel = open_panel
        self._status = status
        self.panel = None

    def toggle(self):
        """Ouvre la recherche ; la ferme si elle est déjà ouverte."""
        if self.panel is not None:
            self.panel.reject()
            return
        self.panel = self._open_panel(self._collect())
        self.panel.finished.connect(self._closed)
        self.panel.chosen.connect(self.run)

    def _closed(self, _result):
        self.panel = None

    def run(self, entry):
        """Lance `entry`, si elle est encore possible : l'état a pu changer depuis l'affichage de la liste (graveur
        débranché, gravure finie…). Faux, avec la raison dans la barre d'état, sinon."""
        reason = entry.why()
        if reason:
            self._status(tr("search.refused").format(name=entry.label, reason=reason))
            return False
        entry.run()
        return True
