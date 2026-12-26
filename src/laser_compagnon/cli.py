"""laser-compagnon command (python -m laser_compagnon).

    laser-compagnon serve              # start the HTTPS API (certificate created at the first start)
    laser-compagnon pair [--admin]     # show a 6 digit pairing code and the certificate fingerprint
    laser-compagnon tokens             # list the paired clients
    laser-compagnon set-password       # administrator password of the web page
    laser-compagnon fingerprint        # fingerprint of the HTTPS certificate (created if missing)
    laser-compagnon revoke <id>        # revoke a client

Always over HTTPS: never plain HTTP. Each command accepts --config (default: /etc/laser-compagnon/config.toml).
"""
import argparse
import atexit
import datetime
import getpass
import logging
import logging.handlers
import os
import signal
import sys

from laser_common.grbl.journal import hide_in_record
from laser_compagnon.announce import Announcer
from laser_compagnon.auth_store import PAIRING_TTL, AuthStore
from laser_compagnon.config import DEFAULT_CONFIG_PATH, ConfigError, load_config
from laser_compagnon.web_password import WebPassword
from laser_compagnon.tls import TlsError, default_paths, ensure_certificate, fingerprint, server_context


def _cert_paths(args, config):
    """Certificate and key: those given by --cert / --key, otherwise those of tls_dir."""
    default_cert, default_key = default_paths(config["tls_dir"])
    return getattr(args, "cert", None) or default_cert, getattr(args, "key", None) or default_key


def _announce(announcer):
    """Start the mDNS announcement; True if it is in place. A failure does not prevent the service from running:
    Laser Studio can type the address by hand.

    Args:
        announcer: `Announcer` of the service.

    Returns:
        True if the service is announced.
    """
    try:
        if announcer.start():
            print(f"Annoncé sur le réseau (mDNS) : {announcer.announced_name}", flush=True)
            return True
    except Exception as e:
        print(f"laser-compagnon : annonce mDNS impossible ({e}) ; saisir l'adresse à la main", file=sys.stderr)
    return False


def _serve(args, config):
    from laser_compagnon.app import create_app, shutdown     # import local : APIFlask n'est utile qu'à « serve »
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s : %(message)s")
    # Journal du service dans data_dir/logs, téléchargeable par GET /logs (en plus de journalctl).
    logs_dir = os.path.join(config["data_dir"], "logs")
    os.makedirs(logs_dir, mode=0o700, exist_ok=True)
    handler = logging.handlers.RotatingFileHandler(os.path.join(logs_dir, "compagnon.log"), maxBytes=1_000_000,
                                                   backupCount=3, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s : %(message)s"))
    logging.getLogger().addHandler(handler)
    for output in logging.getLogger().handlers:      # tous les modules du service, bibliothèques comprises
        output.addFilter(hide_in_record)
    cert, key = _cert_paths(args, config)
    if ensure_certificate(cert, key):
        print(f"Certificat HTTPS créé : {cert}")
    sha256 = fingerprint(cert)
    context = server_context(cert, key)             # vérifie aussi que certificat et clé vont ensemble
    app = create_app(config, cert_sha256=sha256)
    announcer = Announcer(app.config["COMPAGNON_ID"], config["name"], config["port"])
    print(f"Empreinte du certificat (SHA-256) : {sha256}", flush=True)
    try:
        from laser_compagnon.server import run_gunicorn     # import local : Gunicorn n'existe pas sous Windows
    except ImportError:
        run_gunicorn = None
    if run_gunicorn is not None:
        run_gunicorn(app, args.host, config["port"], cert, key, announce=lambda: _announce(announcer),
                     on_exit=announcer.stop, on_worker_exit=lambda: shutdown(app))
        return 0
    # shortcut: sans Gunicorn (Windows), serveur de développement de Flask ; prévoir un serveur WSGI avec TLS
    # (cheroot…) avec l'installateur Windows.
    atexit.register(shutdown, app)                  # gravures arrêtées, liaisons série fermées à l'arrêt
    if _announce(announcer):
        atexit.register(announcer.stop)
    # Arrêt par SIGTERM : sortie normale, pour que les actions atexit s'exécutent.
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    app.run(host=args.host, port=config["port"], ssl_context=context)
    return 0


def _fingerprint(args, config):
    cert, key = _cert_paths(args, config)
    if ensure_certificate(cert, key):
        print(f"Certificat HTTPS créé : {cert}")
    print(fingerprint(cert))
    return 0


def _pair(args, config):
    cert, key = _cert_paths(args, config)
    ensure_certificate(cert, key)                    # même certificat que celui que servira « serve »
    code, expires = AuthStore(config["data_dir"]).new_pairing_code("admin" if args.admin else "operator")
    until = datetime.datetime.fromtimestamp(expires).strftime("%H:%M:%S")
    print(f"Code d'appairage : {code}")
    print(f"Valable {PAIRING_TTL // 60} minutes (jusqu'à {until}), une seule fois, "
          f"rôle : {'administrateur' if args.admin else 'opérateur'}.")
    print(f"Empreinte du certificat à vérifier sur le client : {fingerprint(cert)}")
    return 0


def _set_password(_args, config):
    first = getpass.getpass("Nouveau mot de passe de la page web : ")
    if getpass.getpass("Le même, encore une fois : ") != first:
        print("laser-compagnon : les deux saisies diffèrent, rien n'a changé", file=sys.stderr)
        return 1
    try:
        WebPassword(config["data_dir"]).set(first)
    except ValueError as e:
        print(f"laser-compagnon : {e}", file=sys.stderr)
        return 1
    print("Mot de passe de la page web enregistré.")
    return 0


def _tokens(_args, config):
    clients = AuthStore(config["data_dir"]).clients()
    if not clients:
        print("Aucun client appairé.")
    for client in clients:
        print(f"{client['id']}  {client['role']:<8}  {client['created']}  {client['name']}")
    return 0


def _revoke(args, config):
    if AuthStore(config["data_dir"]).revoke(args.client_id):
        print(f"Client {args.client_id} révoqué.")
        return 0
    print(f"laser-compagnon : client inconnu : {args.client_id}", file=sys.stderr)
    return 1


def main(argv=None):
    """Run the laser-compagnon command; returns the exit code.

    Args:
        argv: command line arguments, None for those of the process.

    Returns:
        The exit code.
    """
    parser = argparse.ArgumentParser(prog="laser-compagnon", description="Laser Studio Compagnon")
    parser.add_argument("--config", default=DEFAULT_CONFIG_PATH, help=f"fichier TOML (défaut : {DEFAULT_CONFIG_PATH})")
    commands = parser.add_subparsers(dest="command", required=True)

    serve = commands.add_parser("serve", help="lance l'API HTTPS")
    serve.add_argument("--cert", help="certificat HTTPS (PEM) ; défaut : tls_dir/cert.pem, créé s'il manque")
    serve.add_argument("--key", help="clé privée du certificat (PEM) ; défaut : tls_dir/key.pem")
    serve.add_argument("--host", default="0.0.0.0", help="adresse d'écoute (défaut : toutes)")
    serve.set_defaults(handler=_serve)

    pair = commands.add_parser("pair", help="affiche un code d'appairage pour un nouveau client")
    pair.add_argument("--admin", action="store_true", help="le client aura le rôle administrateur")
    pair.set_defaults(handler=_pair)

    commands.add_parser("tokens", help="liste les clients appairés").set_defaults(handler=_tokens)
    password_cmd = commands.add_parser("set-password", help="définit le mot de passe administrateur de la page web")
    password_cmd.set_defaults(handler=_set_password)
    fingerprint_cmd = commands.add_parser(
        "fingerprint", help="affiche l'empreinte du certificat HTTPS (le crée s'il manque)")
    fingerprint_cmd.set_defaults(handler=_fingerprint)

    revoke = commands.add_parser("revoke", help="révoque un client appairé")
    revoke.add_argument("client_id", help="identifiant donné par « tokens »")
    revoke.set_defaults(handler=_revoke)

    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
        return args.handler(args, config)
    except (ConfigError, TlsError, OSError) as e:
        print(f"laser-compagnon : {e}", file=sys.stderr)
        return 2
