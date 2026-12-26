"""APIFlask application of the Compagnon: versioned REST API under /api/1/, documented by Swagger.

- Swagger UI: /api/1/docs; OpenAPI schema: /api/1/openapi.json;
- errors in the format {"code": "...", "message": "...", "details": {...}}: `code` is stable and translated by
  the client; a route can specify it with abort(409, extra_data={"code": "machine_busy"});
- authentication: "Authorization: Bearer <token>", token obtained by POST /api/1/pair (auth_store.py). Roles:
  operator (engrave, drive) and administrator (everything, including the paired clients).
"""
import time
from http import HTTPStatus

from apiflask import APIBlueprint, APIFlask, Schema, abort
from apiflask.fields import Integer, List, Nested, String
from apiflask.validators import Length
from flask import current_app

from laser_compagnon import API_VERSION, FEATURES, __version__
from laser_compagnon.auth import API_PREFIX, auth, auth_store
from laser_compagnon.auth_store import NAME_MAX, AuthStore, PairingRefused
from laser_compagnon.cameras import CameraManager
from laser_compagnon.cameras_api import cameras
from laser_compagnon.config import compagnon_id
from laser_compagnon.control import MachineControl
from laser_compagnon.control_api import control
from laser_compagnon.events import EventBus
from laser_compagnon.events_api import events
from laser_compagnon.files import FileStore
from laser_compagnon.files_api import files
from laser_compagnon.jobs import JobHistory, JobManager
from laser_compagnon.jobs_api import jobs
from laser_compagnon.admin_api import admin
from laser_compagnon.machines import MachineRegistry
from laser_compagnon.macros import MacroStore
from laser_compagnon.web import page, web_api
from laser_compagnon.web_password import WebPassword
from laser_compagnon.machines_api import machines

class DiscoverOut(Schema):
    """Public information of the Compagnon."""

    id = String(required=True, metadata={"description": "Identifiant unique et stable du Compagnon"})
    name = String(required=True, metadata={"description": "Nom affiché dans Laser Studio"})
    version = String(required=True, metadata={"description": "Version du logiciel Compagnon"})
    api_version = Integer(required=True, metadata={"description": "Version de l'API (préfixe /api/<n>/)"})
    features = List(String(), required=True, metadata={
        "description": "Possibilités ajoutées sans changer l'API, que les clients testent : resume_checks "
                       "(reprise refusée sans prise d'origine, et une seule fois)"})
    cert_sha256 = String(allow_none=True, metadata={
        "description": "Empreinte SHA-256 du certificat HTTPS, à comparer à celle affichée par "
                       "« laser-compagnon pair » puis à mémoriser"})


class HealthOut(Schema):
    """Health of the service."""

    status = String(required=True, metadata={"description": "« ok » quand le service répond"})


class PairIn(Schema):
    """Pairing request."""

    code = String(required=True, validate=Length(equal=6), metadata={"description": "Code à 6 chiffres"})
    client_name = String(required=True, validate=Length(1, NAME_MAX),
                         metadata={"description": "Nom du client, ex. « PC atelier »"})


class ClientOut(Schema):
    """One paired client."""

    id = String(required=True)
    name = String(required=True)
    role = String(required=True, metadata={"description": "operator ou admin"})
    created = String(required=True, metadata={"description": "Date d'appairage (ISO 8601, UTC)"})


class PairOut(Schema):
    """Result of a pairing: token and client."""

    token = String(required=True, metadata={"description": "À envoyer dans « Authorization: Bearer … »"})
    client = Nested(ClientOut, required=True)


class ClientsOut(Schema):
    """List of the paired clients."""

    clients = List(Nested(ClientOut), required=True)

info = APIBlueprint("info", __name__, url_prefix=API_PREFIX, tag="Informations")
pairing = APIBlueprint("pairing", __name__, url_prefix=API_PREFIX, tag="Appairage")


@info.get("/discover")
@info.output(DiscoverOut)
@info.doc(summary="Informations publiques du Compagnon",
          description="Sans authentification : sert à confirmer un Compagnon trouvé sur le réseau. "
                      "Ne révèle ni fichiers ni état des machines.")
def discover():
    """Return the public information of the Compagnon.

    Returns:
        Identifier, name, version, API version, features and certificate fingerprint (None if unknown).
    """
    config = current_app.config["COMPAGNON"]
    return {"id": current_app.config["COMPAGNON_ID"], "name": config["name"], "version": __version__,
            "api_version": API_VERSION, "features": FEATURES, "cert_sha256": current_app.config["CERT_SHA256"]}


@info.get("/health")
@info.output(HealthOut)
@info.doc(summary="Le service répond", description="Sans authentification, pour la supervision.")
def health():
    """Say that the service answers.

    Returns:
        The JSON body {"status": "ok"}.
    """
    return {"status": "ok"}


@pairing.post("/pair")
@pairing.input(PairIn)
@pairing.output(PairOut, status_code=201)
@pairing.doc(summary="Échange le code d'appairage contre un token",
             description="Code affiché par « laser-compagnon pair » sur le Compagnon, valable 5 minutes et "
                         "une seule fois ; annulé après 5 essais faux.",
             responses={403: "Code faux, expiré ou annulé (code : pairing_refused)"})
def pair(json_data):
    """Exchange the pairing code for a token.

    Args:
        json_data: validated request body, with "code" and "client_name".

    Returns:
        The JSON body with the "token" and the record of the "client".

    Raises:
        HTTPError: wrong or expired code (403) or invalid client name (400).
    """
    try:
        token, client = auth_store().pair(json_data["code"], json_data["client_name"])
    except PairingRefused as e:
        abort(403, str(e), extra_data={"code": "pairing_refused"})
    except ValueError as e:
        abort(400, str(e), extra_data={"code": "invalid_client_name"})
    return {"token": token, "client": client}


@pairing.get("/tokens")
@pairing.auth_required(auth, roles=["admin"])
@pairing.output(ClientsOut)
@pairing.doc(summary="Clients appairés (administrateur)")
def list_tokens():
    """List the paired clients.

    Returns:
        The JSON body with the "clients".
    """
    return {"clients": auth_store().clients()}


@pairing.delete("/tokens/<client_id>")
@pairing.auth_required(auth, roles=["admin"])
@pairing.output({}, status_code=204)
@pairing.doc(summary="Révoque un client (administrateur)", responses={404: "Client inconnu"})
def revoke_token(client_id):
    """Revoke a client.

    Args:
        client_id: identifier of the client.

    Returns:
        An empty body.

    Raises:
        HTTPError: unknown client (404).
    """
    if not auth_store().revoke(client_id):
        abort(404, "client inconnu", extra_data={"code": "client_not_found"})
    return ""


# Codes par défaut qui disent mieux la cause que le libellé HTTP.
DEFAULT_CODES = {413: "file_too_large"}


def _error_code(status_code):
    """404 -> "not_found", 409 -> "conflict": default code when the route gives none."""
    if status_code in DEFAULT_CODES:
        return DEFAULT_CODES[status_code]
    try:
        return HTTPStatus(status_code).phrase.lower().replace(" ", "_").replace("-", "_")
    except ValueError:
        return "error"


def create_app(config, cert_sha256=None, registry=None, camera_manager=None):
    """Application for the configuration `config` (config.load_config); `cert_sha256`: fingerprint of the served
    certificate (tls.fingerprint), announced by /discover; `registry`: machines (MachineRegistry, created from
    data_dir if absent); `camera_manager`: cameras (CameraManager, likewise).

    Args:
        config: configuration returned by `config.load_config`.
        cert_sha256: fingerprint of the served certificate, or None.
        registry: MachineRegistry, None to create it from the data directory.
        camera_manager: CameraManager, None to create it.

    Returns:
        The APIFlask application.
    """
    app = APIFlask("laser_compagnon", title="Laser Studio Compagnon", version=__version__,
                   docs_path=f"{API_PREFIX}/docs", spec_path=f"{API_PREFIX}/openapi.json")
    app.config["COMPAGNON"] = config
    app.config["COMPAGNON_ID"] = compagnon_id(config["data_dir"])
    app.config["CERT_SHA256"] = cert_sha256
    app.config["INFO"] = {"description": "API de Laser Studio Compagnon : machines, fichiers, gravures, caméras."}
    app.extensions["compagnon_auth"] = AuthStore(config["data_dir"])
    app.extensions["compagnon_password"] = WebPassword(config["data_dir"])
    app.extensions["compagnon_macros"] = MacroStore(config["data_dir"])
    app.config["STARTED"] = time.monotonic()
    app.extensions["compagnon_machines"] = registry or MachineRegistry(config["data_dir"])
    app.extensions["compagnon_files"] = FileStore(config["data_dir"], config["max_file_mb"] * 2**20,
                                                  config["max_storage_mb"] * 2**20)
    app.extensions["compagnon_jobs"] = JobManager(app.extensions["compagnon_machines"],
                                                  app.extensions["compagnon_files"],
                                                  JobHistory(config["data_dir"]), config["data_dir"])
    app.extensions["compagnon_control"] = MachineControl(app.extensions["compagnon_machines"])
    app.extensions["compagnon_cameras"] = camera_manager or CameraManager(config["data_dir"])
    app.extensions["compagnon_events"] = EventBus(app.extensions["compagnon_machines"],
                                                  app.extensions["compagnon_files"],
                                                  app.extensions["compagnon_jobs"], config["data_dir"])
    # Requête plus grosse qu'un fichier permis (plus la miniature et les champs) : refusée avant lecture.
    app.config["MAX_CONTENT_LENGTH"] = (config["max_file_mb"] + 2) * 2**20

    @app.error_processor
    def error_body(error):
        extra = dict(error.extra_data or {})
        code = extra.pop("code", None) or _error_code(error.status_code)
        details = error.detail or {}
        if extra:
            details = {**details, **extra} if isinstance(details, dict) else {"detail": details, **extra}
        return {"code": code, "message": error.message, "details": details}, error.status_code, error.headers

    app.register_blueprint(info)
    app.register_blueprint(pairing)
    app.register_blueprint(machines)
    app.register_blueprint(files)
    app.register_blueprint(jobs)
    app.register_blueprint(control)
    app.register_blueprint(events)
    app.register_blueprint(cameras)
    app.register_blueprint(admin)
    app.register_blueprint(web_api)
    app.register_blueprint(page)
    return app


def shutdown(app):
    """Stop of the service: engravings stopped as an emergency (never a laser left on), then links closed.

    Args:
        app: application returned by `create_app`.
    """
    app.extensions["compagnon_jobs"].shutdown()
    app.extensions["compagnon_events"].close()
    app.extensions["compagnon_machines"].shutdown()
    app.extensions["compagnon_cameras"].shutdown()
