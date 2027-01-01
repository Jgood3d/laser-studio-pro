"""Download of the library files over HTTPS, without Qt: called in a separate thread (update_dialog.py), only after a
click of the user.

Every address is HTTPS, redirects included (GitHub sends to its file server). The size is bounded, the fingerprint
computed while receiving. `Task` carries the progress and the cancellation between the window and the thread.
"""
import hashlib
import http.client
import json
import os
import ssl
import sys
import threading
import urllib.error
import urllib.request
from urllib.parse import urlsplit

from .package import MAX_MANIFEST_BYTES, LibraryUpdateError

TIMEOUT_S = 20                      # without any data received
_BLOCK = 1 << 16
# Certificate authorities of the system. The Python of an installed version (AppImage, macOS) looks for them where
# they were on the machine which built it: this place may not exist on that of the user.
CA_BUNDLES = (
    "/etc/ssl/cert.pem",                                        # macOS, Alpine
    "/etc/ssl/certs/ca-certificates.crt",                       # Debian, Ubuntu, Arch
    "/etc/pki/ca-trust/extracted/pem/tls-ca-bundle.pem",        # Fedora, RHEL
    "/etc/pki/tls/certs/ca-bundle.crt",
    "/etc/ssl/ca-bundle.pem",                                   # openSUSE
)


class Cancelled(Exception):
    """The user cancelled."""


class Task:
    """A download in progress: `done` / `total` bytes (total 0: unknown), cancellation. `cancel()` and `commit()`
    exclude each other: either nothing changes, or the installation goes to its end.
    """

    def __init__(self):
        self.done = 0
        self.total = 0
        self._lock = threading.Lock()
        self._cancelled = False
        self._committed = False

    def cancel(self):
        """Ask to stop.

        Returns:
            False if it is too late: the library is being switched.
        """
        with self._lock:
            if not self._committed:
                self._cancelled = True
            return self._cancelled

    def check(self):
        """Stop here if cancelled.

        Raises:
            Cancelled: the user cancelled.
        """
        if self._cancelled:
            raise Cancelled

    def commit(self):
        """From now on, no more cancellation.

        Raises:
            Cancelled: the user cancelled before.
        """
        with self._lock:
            self.check()
            self._committed = True


def _require_https(url):
    if urlsplit(url).scheme.lower() != "https":
        raise LibraryUpdateError("insecure")


class HttpsRedirects(urllib.request.HTTPRedirectHandler):
    """Follows a redirect only towards another HTTPS address."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        """Check the new address, then do as usual.

        Args:
            req: current request.
            fp: response.
            code: HTTP status.
            msg: HTTP message.
            headers: headers of the response.
            newurl: address to follow.

        Returns:
            The next request.
        """
        _require_https(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def ssl_context():
    """Usual verification of the certificates, with the authorities of the system (CA_BUNDLES) when those
    expected by Python do not exist. Windows: its own store, read by Python.

    Returns:
        The `SSLContext`.
    """
    context = ssl.create_default_context()
    if sys.platform != "win32" and ssl.get_default_verify_paths().cafile is None:
        bundle = next((path for path in CA_BUNDLES if os.path.isfile(path)), None)
        if bundle:
            context.load_verify_locations(cafile=bundle)
    return context


def open_url(url):
    """Open an HTTPS address.

    Args:
        url: address.

    Returns:
        The response, to be read then closed.
    """
    _require_https(url)
    opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ssl_context()), HttpsRedirects())
    request = urllib.request.Request(url, headers={"User-Agent": "LaserStudioPro", "Cache-Control": "no-cache"})
    return opener.open(request, timeout=TIMEOUT_S)


def _receive(url, limit, task, sink, opener):
    """Give each received block to `sink`; "too_big" beyond `limit` bytes. Returns the number of bytes."""
    received = 0
    try:
        with opener(url) as response:
            while True:
                task.check()
                block = response.read1(_BLOCK)         # what has arrived: cancellation stays quick
                if not block:
                    return received
                received += len(block)
                if received > limit:
                    raise LibraryUpdateError("too_big", received)
                sink(block)
    except urllib.error.HTTPError as e:
        e.close()
        raise LibraryUpdateError("not_found" if e.code == 404 else "network", f"HTTP {e.code}") from e
    except urllib.error.URLError as e:
        raise LibraryUpdateError("network", getattr(e.reason, "strerror", None) or e.reason) from e
    except (OSError, http.client.HTTPException) as e:          # cut, timeout
        raise LibraryUpdateError("network", str(e) or type(e).__name__) from e


def fetch_json(url, task, opener=open_url):
    """Download a small JSON file.

    Args:
        url: address.
        task: `Task`.
        opener: function opening an address, replaceable for tests.

    Returns:
        The content read.

    Raises:
        LibraryUpdateError: network, size or content.
        Cancelled: the user cancelled.
    """
    blocks = []
    _receive(url, MAX_MANIFEST_BYTES, task, blocks.append, opener)
    try:
        return json.loads(b"".join(blocks).decode("utf-8"))
    except (ValueError, RecursionError) as e:
        raise LibraryUpdateError("manifest", "JSON") from e


def fetch_file(url, path, size, sha256, task, opener=open_url):
    """Download a file and check its size and its fingerprint.

    Args:
        url: address.
        path: file to create.
        size: expected size, in bytes.
        sha256: expected fingerprint.
        task: `Task`, whose progress is updated.
        opener: function opening an address, replaceable for tests.

    Raises:
        LibraryUpdateError: network, size, fingerprint or disk.
        Cancelled: the user cancelled.
    """
    digest = hashlib.sha256()
    task.done, task.total = 0, size
    with open(path, "xb") as f:

        def sink(block):
            try:
                f.write(block)
            except OSError as e:          # full disk: not a network error
                raise LibraryUpdateError("disk", e.strerror or e) from e
            digest.update(block)
            task.done += len(block)

        received = _receive(url, size, task, sink, opener)
    if received < size:
        raise LibraryUpdateError("network", f"{received} / {size}")
    if digest.hexdigest() != sha256:
        raise LibraryUpdateError("checksum")
