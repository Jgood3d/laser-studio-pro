"""The downloaded library, in the data folder of the user, without Qt: which one is used, installation, return to the
one provided with the application.

    <data>/library-downloaded/
        installed.json              <- the library used: name of its folder and its manifest
        library-<date>-<random>/    <- its content, organised like resources/library/
        staging-<random>/           <- a download in progress

Everything is prepared aside, in the same folder (so on the same disk); the switch is the replacement of installed.json,
by renaming. Before it, the old library is whole; after it, the new one is: a cut, an error or a cancellation never
leave a mix. An installed library which is missing, damaged, or older than the application is ignored: the provided
one is used again (`status`). Nothing is ever written in the folder of the application.
"""
import json
import os
import shutil
import tempfile
import time
import uuid
from dataclasses import dataclass

from laser_common.files import atomic_write_json
from laser_studio.plugin_api import app_version, get_logger, paths, user_data_dir

from .catalog import load_catalog, provided_root
from .download import Task, fetch_file, fetch_json, open_url
from .package import (
    STABLE, LibraryUpdateError, Manifest, extract_archive, file_url, manifest_name, parse_manifest, parse_version,
)

log = get_logger()

DIRNAME = "library-downloaded"
STATE_FILE = "installed.json"
LANGUAGES = ("fr", "en", "de", "es")
LEFTOVER_AGE_S = 24 * 3600          # an interrupted download is removed after this time
INSTALLED, UP_TO_DATE = "installed", "up_to_date"


@dataclass(frozen=True)
class Status:
    """Downloaded library: `root`, its folder if it is used, otherwise None; `manifest`, if known; `problem`, why an
    installed library is not used: "damaged", "older" (than the application), "format"; "" otherwise.
    """

    root: str | None = None
    manifest: Manifest | None = None
    problem: str = ""


def _base():
    return os.path.join(user_data_dir(), DIRNAME)


def _writable_base():
    """The folder of the downloaded libraries, created if needed. `user_data_dir` falls back on the folder of the
    application when that of the user cannot be created: refused here.
    """
    data = os.path.realpath(user_data_dir())
    if data in (os.path.realpath(paths.get_app_dir()), os.path.realpath(paths.get_bundle_dir())):
        raise LibraryUpdateError("disk", data)
    os.makedirs(_base(), exist_ok=True)
    return _base()


def _is_older(manifest):
    return parse_version(manifest.app_version) < (parse_version(app_version()) or (0, 0, 0))


def _count_models(root, language="fr"):
    return sum(len(category.items) for category in load_catalog([root], language))


def _read_state():
    """(folder name, Manifest) of installed.json; None without this file."""
    try:
        with open(os.path.join(_base(), STATE_FILE), encoding="utf-8") as f:
            state = json.load(f)
    except FileNotFoundError:
        return None
    folder = state["folder"]
    if folder != os.path.basename(folder) or not folder.startswith("library-"):
        raise ValueError(folder)
    return folder, parse_manifest(state["manifest"])


def status():
    """State of the downloaded library. Never raises: whatever its damage, the window opens.

    Returns:
        The `Status`.
    """
    try:
        state = _read_state()
        if state is None:
            return Status()
        folder, manifest = state
        if _is_older(manifest):
            return Status(manifest=manifest, problem="older")
        root = os.path.join(_base(), folder)
        if _count_models(root) != manifest.models:
            log.warning("Bibliothèque téléchargée incomplète : celle du logiciel est utilisée")
            return Status(manifest=manifest, problem="damaged")
        return Status(root, manifest)
    except LibraryUpdateError as e:
        return Status(problem="format" if e.code == "format" else "damaged")
    except Exception as e:  # any damage of files the user can modify
        log.warning("Bibliothèque téléchargée illisible : celle du logiciel est utilisée (%s: %s)", type(e).__name__, e)
        return Status(problem="damaged")


def active_root():
    """Folder of the downloaded library to use instead of the provided one.

    Returns:
        The path, or None.
    """
    return status().root


def published(opener=open_url):
    """Ask which stable library is online. Long: in a separate thread. Only its manifest is read.

    Args:
        opener: function opening an address, replaceable for tests.

    Returns:
        The manifest as a dictionary, or None if nothing is published.

    Raises:
        LibraryUpdateError: no connection, or a manifest this version cannot read.
    """
    try:
        data = fetch_json(file_url(STABLE, manifest_name(STABLE)), Task(), opener)
    except LibraryUpdateError as e:
        if e.code == "not_found":
            return None
        raise
    return parse_manifest(data, STABLE).as_dict()


def new_designs(data):
    """Is the stable library online worth a message? It is compared with the one used:

    - downloaded from the stable channel: another content, published later;
    - provided with the application: more designs. Its content cannot be compared byte by byte (the ends of lines of
      a Windows package differ), and a new version of the application already holds the designs of its day;
    - downloaded from the development channel: no message, it is ahead.

    Args:
        data: result of `published`, maybe kept since the day before.

    Returns:
        The `Manifest` to tell about, or None.
    """
    try:
        online = parse_manifest(data, STABLE)
    except LibraryUpdateError:          # nothing online, or an answer kept by another version
        return None
    if _is_older(online):
        return None
    current = status()
    if current.root is None:
        return online if online.models > _count_models(provided_root()) else None
    used = current.manifest
    newer = used.channel == STABLE and used.sha256 != online.sha256 and used.date < online.date
    return online if newer else None


def _insist(action):
    """On Windows, an antivirus may hold for a moment the files just written: a few tries."""
    for _attempt in range(5):
        try:
            return action()
        except PermissionError:
            time.sleep(0.2)
    return action()


def _write_state(base, folder, manifest):
    state = {"folder": folder, "manifest": manifest.as_dict()}
    _insist(lambda: atomic_write_json(os.path.join(base, STATE_FILE), state, indent=2))


def _validate(root, manifest):
    """Read the whole catalogue, in every language, before using it."""
    try:
        counts = {_count_models(root, language) for language in LANGUAGES}
    except Exception as e:  # an info.json the catalogue cannot read
        raise LibraryUpdateError("invalid", e) from e
    if counts != {manifest.models}:
        raise LibraryUpdateError("invalid", f"{sorted(counts)} / {manifest.models}")


def _clean(base, keep, previous):
    """Remove the previous library, and what interrupted downloads left. Never an error: a file still open
    (Windows) is removed next time.
    """
    try:
        names = os.listdir(base)
    except OSError:
        return
    for name in names:
        path = os.path.join(base, name)
        if name == keep or not name.startswith(("library-", "staging-")):
            continue
        try:
            # A recent unknown folder may belong to another window of the application.
            if name == previous or time.time() - os.path.getmtime(path) > LEFTOVER_AGE_S:
                shutil.rmtree(path, ignore_errors=True)
        except OSError:
            continue


def _previous_folder():
    try:
        state = _read_state()
    except Exception:  # damaged state: its folder is removed later, by its age
        return None
    return state[0] if state else None


def install(channel, task, opener=open_url):
    """Download the library of a channel and use it instead of the current one. Long: in a separate thread.

    Args:
        channel: one of `package.CHANNELS`.
        task: `download.Task`.
        opener: function opening an address, replaceable for tests.

    Returns:
        INSTALLED, or UP_TO_DATE if this library is already used.

    Raises:
        LibraryUpdateError: nothing changed.
        Cancelled: the user cancelled, nothing changed.
    """
    manifest = parse_manifest(fetch_json(file_url(channel, manifest_name(channel)), task, opener), channel)
    if _is_older(manifest):
        raise LibraryUpdateError("older", manifest.app_version)
    current = status()
    if current.root and (current.manifest.channel, current.manifest.sha256) == (channel, manifest.sha256):
        return UP_TO_DATE
    try:
        base = _writable_base()
        staging = tempfile.mkdtemp(prefix="staging-", dir=base)
        try:
            archive, root = os.path.join(staging, "library.zip"), os.path.join(staging, "library")
            fetch_file(file_url(channel, manifest.file), archive, manifest.size, manifest.sha256, task, opener)
            extract_archive(archive, root, task.check)
            _validate(root, manifest)
            previous = _previous_folder()
            folder = f"library-{manifest.date[:10]}-{uuid.uuid4().hex[:8]}"
            target = os.path.join(base, folder)
            task.commit()
            _insist(lambda: os.rename(root, target))
            try:
                _write_state(base, folder, manifest)
            except BaseException:
                shutil.rmtree(target, ignore_errors=True)
                raise
        finally:
            shutil.rmtree(staging, ignore_errors=True)
        _clean(base, folder, previous)
    except OSError as e:
        raise LibraryUpdateError("disk", e.strerror or e) from e
    log.info("Bibliothèque : canal %s du %s installé (%d modèles)", channel, manifest.date, manifest.models)
    return INSTALLED


def restore():
    """Use the library provided with the application again, and remove the downloaded one.

    Raises:
        LibraryUpdateError: "disk", nothing changed.
    """
    previous = _previous_folder()
    try:
        _insist(lambda: os.unlink(os.path.join(_base(), STATE_FILE)))
    except FileNotFoundError:          # already done by another window
        return
    except OSError as e:
        raise LibraryUpdateError("disk", e.strerror or e) from e
    _clean(_base(), None, previous)
    log.info("Bibliothèque : retour à celle du logiciel")
