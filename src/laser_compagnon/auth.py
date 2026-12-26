"""Authentication of the API, and roles. Shared by the blueprints of the application.

- Clients (Laser Studio, app, curl): "Authorization: Bearer <token>" (tokens of auth_store.py).
- Web page: the same token, in the session cookie SESSION_COOKIE (the browser cannot add a header to event
  streams nor to images). This cookie goes by itself with each request to the Compagnon: a request which modifies
  something must therefore also carry the CSRF_HEADER header, which another site cannot add (no CORS); without
  it, it is refused (protection against forged requests).
"""
from apiflask import HTTPTokenAuth
from flask import current_app, request

from laser_compagnon import API_VERSION

API_PREFIX = f"/api/{API_VERSION}"
SESSION_COOKIE = "compagnon_session"
CSRF_HEADER = "X-Compagnon"
SAFE_METHODS = ("GET", "HEAD", "OPTIONS")


class CompagnonAuth(HTTPTokenAuth):
    """Token authentication by header or by session cookie."""

    def authenticate(self, auth, stored_password):
        """Check the token of the header, or of the cookie with the CSRF header.

        Args:
            auth: credentials of the header, or None.
            stored_password: argument of the Flask-HTTPAuth interface, not used.

        Returns:
            The client returned by the token verification, or None if refused.
        """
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
    """Authentication store of the application.

    Returns:
        The `AuthStore` of the running application.
    """
    return current_app.extensions["compagnon_auth"]


@auth.verify_token
def _verify_token(token):
    return auth_store().verify(token)


@auth.get_user_roles
def _roles(client):
    # Un administrateur a aussi tous les droits de l'opérateur.
    return ["operator", "admin"] if client["role"] == "admin" else ["operator"]
