"""Appairage et tokens des clients, enregistrés dans le dossier de données (data_dir).

1. Sur le Compagnon, l'administrateur lance « laser-compagnon pair » : new_pairing_code() crée un code à
   6 chiffres valable PAIRING_TTL secondes. Avoir accès à la console du Compagnon prouve qu'on en est le
   propriétaire : personne ne s'appaire seul depuis le Wi-Fi.
2. Le client envoie ce code à POST /api/1/pair : pair() le vérifie et crée un token propre à ce client.
   Après MAX_FAILURES codes faux, le code est annulé (il faut relancer « pair »).
3. Chaque requête porte « Authorization: Bearer <token> » : verify() retrouve le client.

Seule l'empreinte SHA-256 des codes et des tokens est enregistrée (tokens de 256 bits tirés au hasard : pas
besoin d'un hachage lent). Le service et la ligne de commande écrivent les mêmes fichiers : chaque
lecture-modification-écriture se fait sous un verrou de fichier, sinon une révocation pourrait être perdue.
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
    """Code faux, expiré, annulé, ou aucun appairage en cours."""


def _sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@contextlib.contextmanager
def _file_lock(path):
    """Verrou exclusif entre processus (service et ligne de commande)."""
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
        """Nouveau code à 6 chiffres (remplace le précédent) ; renvoie (code, échéance en secondes epoch)."""
        if role not in ROLES:
            raise ValueError(f"rôle inconnu : {role}")
        code = f"{secrets.randbelow(10 ** 6):06d}"
        expires = self.clock() + PAIRING_TTL
        with self._locked():
            self._write(PAIRING_FILE, {"code_sha256": _sha256(code), "role": role, "expires": expires,
                                       "failures": 0})
        return code, expires

    def pair(self, code, client_name):
        """Échange un code valide contre un token ; renvoie (token, fiche du client). Le code ne sert qu'une
        fois. Lève PairingRefused sinon."""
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
        """Nouveau client sans code d'appairage (connexion à la page web par le mot de passe administrateur) ;
        renvoie (token, fiche du client)."""
        if role not in ROLES:
            raise ValueError(f"rôle inconnu : {role}")
        with self._locked():
            return self._add_client(client_name, role)

    def _add_client(self, client_name, role):
        """À appeler sous le verrou."""
        token = secrets.token_urlsafe(32)
        client = {"id": uuid.uuid4().hex[:12], "name": client_name, "role": role,
                  "created": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                  "token_sha256": _sha256(token)}
        tokens = self._read(TOKENS_FILE, [])
        tokens.append(client)
        self._write(TOKENS_FILE, tokens)
        return token, _public(client)

    # --- tokens

    def verify(self, token):
        """Fiche publique du client qui porte `token`, ou None (relu à chaque requête : une révocation par
        la ligne de commande s'applique tout de suite)."""
        if not token:
            return None
        digest = _sha256(token)
        for client in self._read(TOKENS_FILE, []):
            if hmac.compare_digest(digest, client["token_sha256"]):
                return _public(client)
        return None

    def clients(self):
        return [_public(c) for c in self._read(TOKENS_FILE, [])]

    def revoke(self, client_id):
        """Supprime le token du client `client_id` ; True s'il existait."""
        with self._locked():
            tokens = self._read(TOKENS_FILE, [])
            kept = [c for c in tokens if c["id"] != client_id]
            if len(kept) == len(tokens):
                return False
            self._write(TOKENS_FILE, kept)
        return True


def _public(client):
    """Fiche d'un client sans l'empreinte de son token."""
    return {k: v for k, v in client.items() if k != "token_sha256"}
