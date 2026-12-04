"""Service HTTPS de production : Gunicorn (Linux, macOS ; absent sous Windows).

Un seul processus de travail, avec des fils d'exécution (gthread) : un seul processus possède les ports
série (deux processus ne doivent jamais écrire sur la même graveuse), et les connexions longues à venir (flux
d'événements, caméra) ne bloquent pas les autres requêtes.

L'annonce mDNS vit dans le processus principal : démarrée quand le service écoute (when_ready, avant la
création du processus de travail), retirée à l'arrêt du service (on_exit). Les liaisons série sont fermées
par le processus de travail à sa sortie (worker_exit).
"""
import ssl

from gunicorn.app.base import BaseApplication

# Fils d'exécution : jusqu'à events.MAX_SUBSCRIBERS (8) pris par les flux d'événements, le reste pour les requêtes.
THREADS = 16


def _tls_context(_config, default_factory):
    """Contexte TLS de Gunicorn, limité à TLS 1.2 et 1.3."""
    context = default_factory()
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    return context


class _Server(BaseApplication):
    def __init__(self, app, options):
        self.application = app
        self.options = options
        super().__init__()

    def load_config(self):
        for key, value in self.options.items():
            self.cfg.set(key, value)

    def load(self):
        return self.application


def server_options(host, port, cert, key, announce=None, on_exit=None, on_worker_exit=None):
    """Réglages de Gunicorn (dictionnaire), séparés pour être vérifiés sans lancer de serveur."""
    return {
        "bind": f"{host}:{port}",
        "workers": 1,
        "worker_class": "gthread",
        "threads": THREADS,
        "certfile": cert,
        "keyfile": key,
        "ssl_context": _tls_context,
        "proc_name": "laser-compagnon",
        "errorlog": "-",
        "when_ready": lambda _server: announce and announce(),
        "on_exit": lambda _server: on_exit and on_exit(),
        "worker_exit": lambda _server, _worker: on_worker_exit and on_worker_exit(),
    }


def run_gunicorn(app, host, port, cert, key, announce=None, on_exit=None, on_worker_exit=None):
    """Lance Gunicorn au premier plan jusqu'à l'arrêt du service (SIGTERM, SIGINT)."""
    _Server(app, server_options(host, port, cert, key, announce, on_exit, on_worker_exit)).run()
