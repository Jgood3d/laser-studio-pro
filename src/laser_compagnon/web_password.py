"""Mot de passe administrateur de la page web (laser-compagnon set-password), dans data_dir/web_password.json.

Seule son empreinte scrypt salée est écrite. Après MAX_FAILURES essais faux, la connexion par mot de passe est
bloquée LOCK_SECONDS secondes (contre les essais en série depuis le réseau local).
"""
import hashlib
import hmac
import json
import os
import secrets
import threading
import time

from laser_common.files import atomic_write_text

PASSWORD_FILE = "web_password.json"
MIN_LENGTH = 8
SCRYPT = {"n": 2 ** 14, "r": 8, "p": 1}
MAX_FAILURES = 5
LOCK_SECONDS = 60


def _digest(password, salt, n, r, p):
    return hashlib.scrypt(password.encode("utf-8"), salt=salt, n=n, r=r, p=p, dklen=32)


class WebPassword:
    def __init__(self, data_dir, clock=time.monotonic):
        self.path = os.path.join(data_dir, PASSWORD_FILE)
        self.clock = clock
        self._failures = 0
        self._locked_until = 0.0
        self._lock = threading.Lock()

    def is_set(self):
        return os.path.exists(self.path)

    def set(self, password):
        if len(password) < MIN_LENGTH:
            raise ValueError(f"mot de passe trop court ({MIN_LENGTH} caractères au moins)")
        salt = secrets.token_bytes(16)
        record = {"salt": salt.hex(), **SCRYPT, "hash": _digest(password, salt, **SCRYPT).hex()}
        os.makedirs(os.path.dirname(self.path) or ".", mode=0o700, exist_ok=True)
        atomic_write_text(self.path, json.dumps(record))

    def locked(self):
        return self.clock() < self._locked_until

    def check(self, password):
        """Vrai si `password` est le bon ; faux aussi pendant le blocage, ou sans mot de passe défini."""
        with self._lock:
            if self.locked() or not self.is_set():
                return False
            with open(self.path, encoding="utf-8") as f:
                record = json.load(f)
            ok = hmac.compare_digest(
                _digest(password, bytes.fromhex(record["salt"]), record["n"], record["r"], record["p"]).hex(),
                record["hash"])
            if ok:
                self._failures = 0
            else:
                self._failures += 1
                if self._failures >= MAX_FAILURES:
                    self._failures = 0
                    self._locked_until = self.clock() + LOCK_SECONDS
            return ok
