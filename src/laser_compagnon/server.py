"""Production HTTPS service: Gunicorn (Linux, macOS; absent on Windows).

A single worker process, with threads (gthread): a single process owns the serial ports (two processes must never
write to the same engraver), and the long connections to come (event stream, camera) do not block the other
requests.

The mDNS announcement lives in the main process: started when the service listens (when_ready, before the worker
process is created), withdrawn when the service stops (on_exit). The serial links are closed by the worker
process when it exits (worker_exit).
"""
import ssl

from gunicorn.app.base import BaseApplication

# Fils d'exécution : jusqu'à events.MAX_SUBSCRIBERS (8) pris par les flux d'événements, le reste pour les requêtes.
THREADS = 16


def _tls_context(_config, default_factory):
    """TLS context of Gunicorn, limited to TLS 1.2 and 1.3."""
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
    """Settings of Gunicorn (dictionary), separate to be checked without starting a server.

    Args:
        host: listening address.
        port: listening port.
        cert: path of the certificate.
        key: path of the private key.
        announce: called when the server is ready, or None.
        on_exit: called when the server exits, or None.
        on_worker_exit: called when the worker exits, or None.

    Returns:
        The dictionary of Gunicorn settings.
    """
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
    """Run Gunicorn in the foreground until the service stops (SIGTERM, SIGINT).

    Args:
        app: WSGI application.
        host: listening address.
        port: listening port.
        cert: path of the certificate.
        key: path of the private key.
        announce: called when the server is ready, or None.
        on_exit: called when the server exits, or None.
        on_worker_exit: called when the worker exits, or None.
    """
    _Server(app, server_options(host, port, cert, key, announce, on_exit, on_worker_exit)).run()
