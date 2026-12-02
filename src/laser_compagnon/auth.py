"""Authentification de l'API, et rôles. Partagé par les blueprints de l'application.

- Clients (Laser Studio, appli, curl) : « Authorization: Bearer <token> » (tokens de auth_store.py).
- Page web : le même token, dans le cookie de session SESSION_COOKIE (le navigateur ne sait pas ajouter
  d'en-tête aux flux d'événements ni aux images). Ce cookie part tout seul avec chaque requête vers le
  Compagnon : une requête qui modifie quelque chose doit donc aussi porter l'en-tête CSRF_HEADER, qu'un autre
  site ne peut pas ajouter (pas de CORS) ; sans lui, elle est refusée (protection contre les requêtes forgées).
"""
from apiflask import HTTPTokenAuth
from flask import current_app, request

from laser_compagnon import API_VERSION

API_PREFIX = f"/api/{API_VERSION}"
SESSION_COOKIE = "compagnon_session"
CSRF_HEADER = "X-Compagnon"
SAFE_METHODS = ("GET", "HEAD", "OPTIONS")


class CompagnonAuth(HTTPTokenAuth):
    def authenticate(self, auth, stored_password):
        token = getattr(auth, "token", None)
        if not token:
            token = request.cookies.get(SESSION_COOKIE)
            if token and request.method not in SAFE_METHODS and request.headers.get(CSRF_HEADER) != "1":
                return None                               # cookie sans l'en-tête : requête peut-être forgée
        if token and self.verify_token_callback:
            return self.ensure_sync(self.verify_token_callback)(token)
        return None


auth = CompagnonAuth(scheme="Bearer", description="Token obtenu par POST /api/1/pair")


def auth_store():
    return current_app.extensions["compagnon_auth"]


@auth.verify_token
def _verify_token(token):
    return auth_store().verify(token)


@auth.get_user_roles
def _roles(client):
    # Un administrateur a aussi tous les droits de l'opérateur.
    return ["operator", "admin"] if client["role"] == "admin" else ["operator"]
