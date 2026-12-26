"""Pairing and tokens of the clients, saved in the data folder (data_dir).

1. On the Compagnon, the administrator runs "laser-compagnon pair": new_pairing_code() creates a 6 digit code
   valid for PAIRING_TTL seconds. Having access to the console of the Compagnon proves that one is its owner:
   nobody pairs alone from the Wi-Fi.
2. The client sends this code to POST /api/1/pair: pair() checks it and creates a token specific to this client.
   After MAX_FAILURES wrong codes, the code is cancelled ("pair" must be run again).
3. Each request carries "Authorization: Bearer <token>": verify() finds the client again.

Only the SHA-256 digest of codes and tokens is saved (256 bit random tokens: no need for a slow hash). The
service and the command line write the same files: each read-modify-write is done under a file lock, otherwise a
revocation could be lost.
"""
import contextlib
import datetime
import hashlib
import hmac
import json
import os
import secrets
import time
import uuid

from laser_common.files import atomic_write_text

PAIRING_FILE = "pairing.json"
TOKENS_FILE = "tokens.json"
LOCK_FILE = "auth.lock"
PAIRING_TTL = 300            # secondes de validité d'un code d'appairage
MAX_FAILURES = 5             # codes faux avant annulation du code
ROLES = ("operator", "admin")
NAME_MAX = 64


class PairingRefused(Exception):
    """Wrong, expired or cancelled code, or no pairing in progress."""


def _sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@contextlib.contextmanager
def _file_lock(path):
    """Exclusive lock between processes (service and command line)."""
    with open(path, "a+b") as f:
        if os.name == "nt":
            import msvcrt                                  # import local : Windows seulement
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
            try:
                yield
            finally:
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl                                   # import local : Linux, macOS
            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)


class AuthStore:
    """Pairing codes and client tokens saved in the data folder."""

    def __init__(self, data_dir, clock=time.time):
        self.data_dir = data_dir
        self.clock = clock                                 # remplaçable dans les tests
        os.makedirs(data_dir, mode=0o700, exist_ok=True)

    def _path(self, name):
        return os.path.join(self.data_dir, name)

    def _read(self, name, default):
        try:
            with open(self._path(name), encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            return default

    def _write(self, name, value):
        atomic_write_text(self._path(name), json.dumps(value, ensure_ascii=False, indent=1))

    def _locked(self):
        return _file_lock(self._path(LOCK_FILE))

    # --- appairage

    def new_pairing_code(self, role="operator"):
        """New 6 digit code (replaces the previous one); returns (code, expiry in epoch seconds).

        Args:
            role: role of the client that will use the code, one of `ROLES`.

        Returns:
            The tuple (code, expiry in epoch seconds).

        Raises:
            ValueError: unknown role.
        """
        if role not in ROLES:
            raise ValueError(f"rôle inconnu : {role}")
        code = f"{secrets.randbelow(10 ** 6):06d}"
        expires = self.clock() + PAIRING_TTL
        with self._locked():
            self._write(PAIRING_FILE, {"code_sha256": _sha256(code), "role": role, "expires": expires,
                                       "failures": 0})
        return code, expires

    def pair(self, code, client_name):
        """Exchange a valid code for a token; returns (token, record of the client). The code is used only once.
        Raises PairingRefused otherwise.

        Args:
            code: 6 digit code typed by the user.
            client_name: name of the client, 1 to `NAME_MAX` characters.

        Returns:
            The tuple (token, record of the client).

        Raises:
            PairingRefused: no pairing in progress, expired or wrong code.
            ValueError: empty or too long client name.
        """
        client_name = (client_name or "").strip()
        if not client_name or len(client_name) > NAME_MAX:
            raise ValueError(f"nom du client : 1 à {NAME_MAX} caractères")
        with self._locked():
            pending = self._read(PAIRING_FILE, None)
            if not pending or self.clock() > pending["expires"]:
                raise PairingRefused("aucun appairage en cours, ou code expiré")
            if not hmac.compare_digest(_sha256(str(code)), pending["code_sha256"]):
                pending["failures"] += 1
                if pending["failures"] >= MAX_FAILURES:
                    os.remove(self._path(PAIRING_FILE))
                    raise PairingRefused("trop d'essais : code annulé, relancer « laser-compagnon pair »")
                self._write(PAIRING_FILE, pending)
                raise PairingRefused("code faux")
            os.remove(self._path(PAIRING_FILE))
            return self._add_client(client_name, pending["role"])

    def create_client(self, client_name, role):
        """New client without pairing code (login to the web page with the administrator password); returns (token,
        record of the client).

        Args:
            client_name: name of the client.
            role: one of `ROLES`.

        Returns:
            The tuple (token, record of the client).

        Raises:
            ValueError: unknown role.
        """
        if role not in ROLES:
            raise ValueError(f"rôle inconnu : {role}")
        with self._locked():
            return self._add_client(client_name, role)

    def _add_client(self, client_name, role):
        """To call under the lock."""
        token = secrets.token_urlsafe(32)
        client = {"id": uuid.uuid4().hex[:12], "name": client_name, "role": role,
                  "created": datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds"),
                  "token_sha256": _sha256(token)}
        tokens = self._read(TOKENS_FILE, [])
        tokens.append(client)
        self._write(TOKENS_FILE, tokens)
        return token, _public(client)

    # --- tokens

    def verify(self, token):
        """Public record of the client which carries `token`, or None (read again at each request: a revocation by
        the command line applies at once).

        Args:
            token: token sent by the client.

        Returns:
            The public record of the client, or None.
        """
        if not token:
            return None
        digest = _sha256(token)
        for client in self._read(TOKENS_FILE, []):
            if hmac.compare_digest(digest, client["token_sha256"]):
                return _public(client)
        return None

    def clients(self):
        """Public records of the clients.

        Returns:
            The list of public records.
        """
        return [_public(c) for c in self._read(TOKENS_FILE, [])]

    def revoke(self, client_id):
        """Delete the token of the client `client_id`; True if it existed.

        Args:
            client_id: identifier of the client.

        Returns:
            True if a token was deleted.
        """
        with self._locked():
            tokens = self._read(TOKENS_FILE, [])
            kept = [c for c in tokens if c["id"] != client_id]
            if len(kept) == len(tokens):
                return False
            self._write(TOKENS_FILE, kept)
        return True


def _public(client):
    """Record of a client without the digest of its token."""
    return {k: v for k, v in client.items() if k != "token_sha256"}
