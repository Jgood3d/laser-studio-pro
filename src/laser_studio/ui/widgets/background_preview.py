"""Calcul d'un aperçu en arrière-plan, pour les fenêtres des générateurs (porte-clés ; plus tard dessous de verre,
guirlande) : la fenêtre ne fige plus pendant le calcul.

- délai anti-rafale : une rafale de changements (frappe, molette) ne lance qu'un calcul ;
- un seul fil de calcul à la fois : un changement pendant un calcul devient le « suivant », et seul le dernier
  est gardé, les intermédiaires ne sont jamais calculés ;
- chaque calcul porte un ticket : un résultat dont le ticket n'est plus le dernier est jeté, un vieux résultat
  n'écrase jamais un récent ;
- le résultat revient au fil de l'interface par un signal Qt ; `busy_changed` permet d'afficher « Calcul… ».

Le calcul doit lâcher le verrou de Python (GIL) pour que la fenêtre reste fluide : OpenCV et numpy le font,
PyQt6 le garde pendant les opérations QPainterPath (à garder courtes). Un calcul lancé ne s'interrompt pas : s'il
devient inutile, il va à son terme et son résultat est jeté. La fenêtre fermée et détruite pendant un calcul, le
résultat est perdu sans erreur.
"""
import threading

from PyQt6 import sip
from PyQt6.QtCore import QCoreApplication, QObject, QTimer, pyqtSignal

# Fils encore en vie : attendus avant que QApplication disparaisse. Pas de fil « daemon » : Python le tuerait à la
# sortie en plein calcul Qt (police, tracé), ce qui fait avorter le programme (voir GeneratorsController.preload).
_threads = set()
_join_connected = False


def _join_all():
    for thread in list(_threads):
        thread.join()


class _Relay(QObject):
    """Objet Qt jamais détruit par lequel un fil de calcul rend son résultat au fil de l'interface. Émettre depuis le
    fil sur un objet de la fenêtre pendant que le fil de l'interface détruit cette fenêtre abîme la mémoire (plantage
    au hasard, systématique chez Copr) : ici, le fil n'émet que sur ce relais, et c'est le fil de l'interface, celui
    qui détruit, qui regarde si le destinataire existe encore."""

    finished = pyqtSignal(object, int, object, object)   # destinataire (BackgroundPreview), ticket, résultat, erreur

    def __init__(self):
        super().__init__()
        self.finished.connect(self._deliver)

    def _deliver(self, owner, ticket, result, error):
        if not sip.isdeleted(owner):
            owner._on_finished(ticket, result, error)


_relay = None


def _relay_object():
    """Le relais, créé au premier calcul (dans le fil de l'interface, dont il dépend)."""
    global _relay
    if _relay is None:
        _relay = _Relay()
    return _relay


class BackgroundPreview(QObject):
    """`prepare()` est appelé dans le fil de l'interface, après le délai : il lit les réglages et renvoie la
    fonction sans argument à calculer dans le fil, ou None s'il n'y a rien à calculer (il a alors mis la fenêtre à
    jour lui-même). `deliver(résultat, erreur)` reçoit dans le fil de l'interface le résultat du dernier calcul
    demandé, ou l'exception qu'il a levée (erreur à None sinon)."""

    busy_changed = pyqtSignal(bool)

    def __init__(self, prepare, deliver, delay_ms=180, parent=None):
        super().__init__(parent)
        self._prepare = prepare
        self._deliver = deliver
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(delay_ms)
        self._timer.timeout.connect(self.run_now)
        self._ticket = 0
        self._running = False
        self._next = None                 # (ticket, calcul) demandé pendant le calcul en cours

    def schedule(self, *_args):
        """Un réglage a changé : calcul après le délai anti-rafale (relancé à chaque appel)."""
        self._timer.start()

    def run_now(self):
        """Calcul tout de suite, sans attendre le délai (ouverture de la fenêtre, « Réinitialiser »)."""
        self._timer.stop()
        job = self._prepare()
        self._ticket += 1                 # un calcul en cours ne doit plus rien afficher
        self._next = None
        if job is None:
            return
        if self._running:
            self._next = (self._ticket, job)
        else:
            self._start(self._ticket, job)

    def busy(self) -> bool:
        """Vrai tant qu'un calcul attend (délai) ou tourne : l'aperçu affiché n'est peut-être plus à jour."""
        return self._timer.isActive() or self._running

    def cancel(self):
        """Oublie le calcul attendu et jette le résultat de celui en cours."""
        self._timer.stop()
        self._ticket += 1
        self._next = None

    def _start(self, ticket, job):
        global _join_connected
        if not self._running:
            self._running = True
            self.busy_changed.emit(True)
        thread = threading.Thread(target=self._work, args=(_relay_object(), ticket, job), name="preview")
        _threads.add(thread)
        app = QCoreApplication.instance()
        if app is not None and not _join_connected:
            app.aboutToQuit.connect(_join_all)
            _join_connected = True
        thread.start()

    def _work(self, relay, ticket, job):
        try:
            try:
                result, error = job(), None
            except Exception as e:        # rendue au fil de l'interface, qui l'affiche ou la relance
                result, error = None, e
            relay.finished.emit(self, ticket, result, error)     # jamais sur self : voir _Relay
        finally:
            _threads.discard(threading.current_thread())

    def _on_finished(self, ticket, result, error):
        if self._next is not None:
            next_ticket, job = self._next
            self._next = None
            self._start(next_ticket, job)
        else:
            self._running = False
            self.busy_changed.emit(False)
        if ticket == self._ticket:
            self._deliver(result, error)
