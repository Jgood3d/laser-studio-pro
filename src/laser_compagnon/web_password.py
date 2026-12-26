"""Administrator password of the web page (laser-compagnon set-password), in data_dir/web_password.json.

Only its salted scrypt digest is written. After MAX_FAILURES wrong attempts, login by password is blocked for
LOCK_SECONDS seconds (against serial attempts from the local network).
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
    """Administrator password of the web page, with lock after failures."""

    def __init__(self, data_dir, clock=time.monotonic):
        self.path = os.path.join(data_dir, PASSWORD_FILE)
        self.clock = clock
        self._failures = 0
        self._locked_until = 0.0
        self._lock = threading.Lock()

    def is_set(self):
        """True if a password is set.

        Returns:
            True if a password is set.
        """
        return os.path.exists(self.path)

    def set(self, password):
        """Set the password; ValueError if too short.

        Args:
            password: new password, at least `MIN_LENGTH` characters.

        Raises:
            ValueError: password too short.
        """
        if len(password) < MIN_LENGTH:
            raise ValueError(f"mot de passe trop court ({MIN_LENGTH} caractères au moins)")
        salt = secrets.token_bytes(16)
        record = {"salt": salt.hex(), **SCRYPT, "hash": _digest(password, salt, **SCRYPT).hex()}
        os.makedirs(os.path.dirname(self.path) or ".", mode=0o700, exist_ok=True)
        atomic_write_text(self.path, json.dumps(record))

    def locked(self):
        """True while login by password is blocked.

        Returns:
            True while login by password is blocked.
        """
        return self.clock() < self._locked_until

    def check(self, password):
        """True if `password` is the right one; false also during the block, or without a password set.

        Args:
            password: password typed.

        Returns:
            True if it is right ; always False while blocked or without password.
        """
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
