"""Arrêt propre d'un long calcul lancé dans un thread (sans Qt).

Le thread donne la question « faut-il s'arrêter ? » ; les boucles longues passent de temps en temps par
checkpoint(), qui lève Cancelled si la réponse est oui. Hors d'un bloc cancellable, checkpoint() ne fait rien :
les mêmes fonctions s'appellent sans précaution depuis l'interface, le Compagnon ou les tests.

    with cancellable(thread.isInterruptionRequested):
        build_job_gcode(...)                      # lève Cancelled si l'arrêt est demandé
    for line in checked(lines): ...               # checkpoint() toutes les quelques milliers de lignes
"""
import threading
from contextlib import contextmanager
from itertools import islice

_local = threading.local()


class Cancelled(Exception):
    """L'arrêt du calcul a été demandé."""


@contextmanager
def cancellable(wanted):
    """Dans ce bloc et ce thread, checkpoint() lève Cancelled dès que `wanted()` est vrai."""
    _local.wanted = wanted
    try:
        yield
    finally:
        _local.wanted = None


def checkpoint():
    """Lève Cancelled si l'arrêt est demandé dans ce thread ; sans effet hors d'un bloc cancellable."""
    wanted = getattr(_local, "wanted", None)
    if wanted is not None and wanted():
        raise Cancelled


def checked(items, every=4096):
    """Les éléments de `items`, avec un checkpoint() tous les `every`."""
    items = iter(items)
    while chunk := list(islice(items, every)):
        checkpoint()
        yield from chunk
