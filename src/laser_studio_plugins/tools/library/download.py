"""Download of the library files over HTTPS, without Qt: called in a separate thread (update_dialog.py) after a click of
the user. Only the manifest is also read without a click, to tell about new designs (installed.new_designs).

Every address is HTTPS, redirects included (laser_common/https.py). The size is bounded, the fingerprint computed
while receiving. `Task` carries the progress and the cancellation between the window and the thread.
"""
import hashlib
import http.client
import json
import threading
import urllib.error

from laser_common import https

from .package import MAX_MANIFEST_BYTES, LibraryUpdateError

_BLOCK = 1 << 16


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


def open_url(url):
    """Open an HTTPS address (laser_common/https.py).

    Args:
        url: address.

    Returns:
        The response, to be read then closed.

    Raises:
        LibraryUpdateError: "insecure", address or redirect which is not HTTPS.
    """
    try:
        return https.open_url(url)
    except https.InsecureAddress as e:
        raise LibraryUpdateError("insecure") from e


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
