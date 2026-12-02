"""Authentification de l'API : « Authorization: Bearer <token> » (tokens de auth_store.py), et rôles.
Partagé par les blueprints de l'application (app.py, machines_api.py)."""
from apiflask import HTTPTokenAuth
from flask import current_app

from laser_compagnon import API_VERSION

API_PREFIX = f"/api/{API_VERSION}"

auth = HTTPTokenAuth(scheme="Bearer", description="Token obtenu par POST /api/1/pair")


def auth_store():
    return current_app.extensions["compagnon_auth"]


@auth.verify_token
def _verify_token(token):
    return auth_store().verify(token)


@auth.get_user_roles
def _roles(client):
    # Un administrateur a aussi tous les droits de l'opérateur.
    return ["operator", "admin"] if client["role"] == "admin" else ["operator"]
