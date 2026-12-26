"""Web page of the Compagnon: its files (laser_compagnon/web/, served at the root) and its session entry points.

The page only uses the public API (first complete client, before a mobile app). Login by the administrator
password (laser-compagnon set-password) or by a pairing code (role given by the code): the session token is kept
in a Secure, HttpOnly, SameSite=Strict cookie (see auth.py for the protection against forged requests). Logging
out revokes this token.
"""
import os

from apiflask import APIBlueprint, Schema, abort
from apiflask.fields import String
from apiflask.validators import Length
from flask import Blueprint, current_app, request, send_from_directory
from werkzeug.http import dump_cookie

from laser_compagnon.auth import API_PREFIX, CSRF_HEADER, SESSION_COOKIE, auth, auth_store
from laser_compagnon.auth_store import PairingRefused

WEB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
SESSION_DAYS = 30
# Seulement les scripts, styles et images du Compagnon ; jamais dans un cadre d'un autre site.
SECURITY_HEADERS = {
    "Content-Security-Policy": "default-src 'self'; img-src 'self' data: blob:; object-src 'none'; "
                               "base-uri 'none'; form-action 'self'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
}

page = Blueprint("page", __name__)
web_api = APIBlueprint("web", __name__, url_prefix=f"{API_PREFIX}/web", tag="Page web")


@page.after_request
def _security_headers(response):
    response.headers.update(SECURITY_HEADERS)
    return response


@page.get("/")
def index():
    """Serve the web page.

    Returns:
        The response sending `index.html`.
    """
    return send_from_directory(WEB_DIR, "index.html")


@page.get("/web/<path:name>")
def asset(name):
    """Serve a file of the web page.

    Args:
        name: path of the file, relative to the web folder.

    Returns:
        The response sending the file.

    Raises:
        HTTPError: no such file.
    """
    return send_from_directory(WEB_DIR, name)


class LoginIn(Schema):
    """Login request."""

    password = String(metadata={"description": "Mot de passe administrateur (laser-compagnon set-password)"})
    code = String(validate=Length(equal=6), metadata={"description": "Code d'appairage (laser-compagnon pair)"})


class SessionOut(Schema):
    """Connected client."""

    id = String(required=True)
    name = String(required=True)
    role = String(required=True)


def _cookie(token, max_age):
    return dump_cookie(SESSION_COOKIE, token, max_age=max_age, path="/", secure=True, httponly=True,
                       samesite="Strict")


@web_api.post("/login")
@web_api.input(LoginIn)
@web_api.output(SessionOut)
@web_api.doc(summary="Ouvre une session de la page web (cookie)",
             description=f"Mot de passe administrateur, ou code d'appairage. En-tête « {CSRF_HEADER}: 1 » exigé.",
             responses={403: "Mot de passe ou code refusé", 429: "Trop d'essais : connexion bloquée une minute"})
def login(json_data):
    """Open a session of the web page.

    Args:
        json_data: validated request body, "password" (administrator) or "code" (pairing).

    Returns:
        The record of the client, status 200 and the session cookie.

    Raises:
        HTTPError: missing header, refused password or code, or login blocked.
    """
    if request.headers.get(CSRF_HEADER) != "1":
        abort(403, "en-tête manquant", extra_data={"code": "csrf"})
    store, password = auth_store(), current_app.extensions["compagnon_password"]
    if json_data.get("password"):
        if not password.is_set():
            abort(403, "aucun mot de passe : lancer « sudo laser-compagnon set-password »",
                  extra_data={"code": "no_password"})
        if password.locked():
            abort(429, "trop d'essais : réessayer dans une minute", extra_data={"code": "login_locked"})
        if not password.check(json_data["password"]):
            abort(403, "mot de passe refusé", extra_data={"code": "bad_password"})
        token, client = store.create_client("Page web (administrateur)", "admin")
    elif json_data.get("code"):
        try:
            token, client = store.pair(json_data["code"], "Page web")
        except PairingRefused as e:
            abort(403, str(e), extra_data={"code": "pairing_refused"})
    else:
        abort(400, "mot de passe ou code attendu", extra_data={"code": "missing_credentials"})
    return client, 200, {"Set-Cookie": _cookie(token, SESSION_DAYS * 86400)}


@web_api.get("/session")
@web_api.auth_required(auth)
@web_api.output(SessionOut)
@web_api.doc(summary="Client connecté (page web, ou tout porteur d'un token)")
def session():
    """Return the connected client.

    Returns:
        The record of the connected client.
    """
    return auth.current_user


@web_api.post("/logout")
@web_api.auth_required(auth)
@web_api.output({}, status_code=204)
@web_api.doc(summary="Ferme la session : son token est révoqué et le cookie effacé")
def logout():
    """Close the session.

    Returns:
        An empty 204 response which clears the cookie.
    """
    auth_store().revoke(auth.current_user["id"])
    return "", 204, {"Set-Cookie": _cookie("", 0)}
