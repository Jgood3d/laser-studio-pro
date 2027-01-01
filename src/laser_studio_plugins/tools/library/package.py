"""The downloadable library: manifest, addresses and archive, without Qt or network.

Shared by the application, which downloads the library (download.py, installed.py), and by tools/library_release.py,
which publishes it: what the second one builds goes through the checks of the first one.

A channel (CHANNELS) is a GitHub release, always the same, which holds:

    bibliotheque-<channel>-<date>-<fingerprint>.zip   the content of resources/library/ (the last ones are kept)
    SHA256SUMS                                        fingerprints of these archives (sha256sum -c)
    <channel>.json                                    the manifest: which archive to download, its size, its
                                                      fingerprint. Replaced last: it never announces an archive
                                                      which is not there.
"""
import os
import re
import stat
import zipfile
import zlib
from dataclasses import dataclass

REPOSITORY = "Jgood3d/laser-studio-pro"
STABLE, DEV = "stable", "dev"
CHANNELS = (STABLE, DEV)

# Organisation of the archive and of the manifest. To be raised only if an older application could no longer read the
# library at all: it then refuses the whole archive. What one model alone asks for goes in its info.json
# (catalog.MODEL_FORMAT).
LIBRARY_FORMAT = 1

# What the catalogue reads (catalog.py). Nothing that could be run.
ALLOWED_EXTENSIONS = (".svg", ".json", ".txt", ".md", ".png", ".jpg", ".jpeg", ".webp")
# Well above the real size (about 4 MB at the end of 2026): only there to stop an aberrant archive.
MAX_MANIFEST_BYTES = 64 * 1024
MAX_ARCHIVE_BYTES = 100 * 1024 * 1024
MAX_UNPACKED_BYTES = 300 * 1024 * 1024
MAX_FILES = 5000
MAX_DEPTH = 3                   # category / model / file
MAX_NAME = 120

_BLOCK = 1 << 16
_PART = re.compile(r"[A-Za-z0-9_](?:[A-Za-z0-9._ -]*[A-Za-z0-9_-])?")
_RESERVED = re.compile(r"(?:con|prn|aux|nul|com\d|lpt\d)(?:\..*)?", re.IGNORECASE)     # Windows devices
_ARCHIVE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*(?:\.[A-Za-z0-9_-]+)*\.zip")
_VERSION = re.compile(r"(\d+)\.(\d+)\.(\d+)(?!\d)")
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}(?:T[0-9:]+Z)?")


class LibraryUpdateError(Exception):
    """The library was not updated. `code`: reason, translated by "library.update.err.<code>"; `detail`: technical
    precision (fills {detail}).
    """

    def __init__(self, code, detail=""):
        super().__init__(f"{code}: {detail}" if detail else code)
        self.code = code
        self.detail = str(detail)


@dataclass(frozen=True)
class Manifest:
    """Content of <channel>.json, checked by `parse_manifest`."""

    channel: str
    date: str               # YYYY-MM-DD, maybe followed by the UTC time
    app_version: str        # version of the application the library was published with
    file: str               # name of the archive, in the same release
    size: int
    sha256: str
    models: int

    def as_dict(self):
        """Dictionary to write as JSON, read back by `parse_manifest`.

        Returns:
            The dictionary.
        """
        return {"format": LIBRARY_FORMAT, "channel": self.channel, "date": self.date,
                "app_version": self.app_version, "file": self.file, "size": self.size, "sha256": self.sha256,
                "models": self.models}


def parse_version(text):
    """Comparable version: "3.0.9" or "3.0.9-dev" -> (3, 0, 9).

    Args:
        text: version number.

    Returns:
        The tuple of three numbers, or None if unreadable.
    """
    match = _VERSION.match(text) if isinstance(text, str) else None
    return tuple(int(n) for n in match.groups()) if match else None


def _is_count(value):
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def parse_manifest(data, channel=None):
    """Check a manifest. The format is read first: the other fields may change in a later format.

    Args:
        data: content of the JSON file.
        channel: expected channel, None for any.

    Returns:
        The `Manifest`.

    Raises:
        LibraryUpdateError: "format" (too recent), "too_big" or "manifest".
    """
    if not isinstance(data, dict) or not _is_count(data.get("format")):
        raise LibraryUpdateError("manifest", "format")
    if data["format"] > LIBRARY_FORMAT:
        raise LibraryUpdateError("format", data["format"])
    checks = {
        "channel": data.get("channel") in CHANNELS and channel in (None, data.get("channel")),
        "date": isinstance(data.get("date"), str) and bool(_DATE.fullmatch(data["date"])),
        "app_version": parse_version(data.get("app_version")) is not None,
        "file": isinstance(data.get("file"), str) and bool(_ARCHIVE_NAME.fullmatch(data["file"])),
        "size": _is_count(data.get("size")),
        "sha256": isinstance(data.get("sha256"), str) and bool(re.fullmatch(r"[0-9a-f]{64}", data["sha256"])),
        "models": _is_count(data.get("models")),
    }
    wrong = [name for name, valid in checks.items() if not valid]
    if wrong:
        raise LibraryUpdateError("manifest", ", ".join(wrong))
    if data["size"] > MAX_ARCHIVE_BYTES:
        raise LibraryUpdateError("too_big", data["size"])
    return Manifest(**{name: data[name] for name in checks})


def release_tag(channel):
    """Tag of the release of a channel. Never starts with "v": such a tag launches the build of a version.

    Args:
        channel: one of CHANNELS.

    Returns:
        The tag.
    """
    return f"bibliotheque-{channel}"


def manifest_name(channel):
    """File name of the manifest of a channel.

    Args:
        channel: one of CHANNELS.

    Returns:
        The file name.
    """
    return f"{channel}.json"


def file_url(channel, name):
    """Address of a file of the release of a channel. The manifest only gives a name: it cannot send the
    application elsewhere.

    Args:
        channel: one of CHANNELS.
        name: file name.

    Returns:
        The HTTPS address.
    """
    return f"https://github.com/{REPOSITORY}/releases/download/{release_tag(channel)}/{name}"


def name_problem(name):
    """Why a path of the archive is refused: absolute or going up, strange characters, name reserved by Windows,
    too deep, type not in ALLOWED_EXTENSIONS.

    Args:
        name: path in the archive, with "/".

    Returns:
        The reason, "" if the path is accepted.
    """
    parts = name.split("/")
    if len(parts) > MAX_DEPTH:
        return "depth"
    if len(name) > MAX_NAME or any(not _PART.fullmatch(part) or _RESERVED.fullmatch(part) for part in parts):
        return "name"
    return "" if parts[-1].lower().endswith(ALLOWED_EXTENSIONS) else "type"


def check_archive(archive):
    """Check the table of contents before writing anything: names, types, links, duplicates (without case, as on
    Windows and macOS), number of files and unpacked size.

    Args:
        archive: open `ZipFile`.

    Returns:
        The list of `ZipInfo`.

    Raises:
        LibraryUpdateError: "archive" or "too_big".
    """
    entries = archive.infolist()
    if len(entries) > MAX_FILES or sum(entry.file_size for entry in entries) > MAX_UNPACKED_BYTES:
        raise LibraryUpdateError("too_big", len(entries))
    files, folders = set(), set()
    for entry in entries:
        name = entry.orig_filename          # as written: `filename` is already cleaned by zipfile
        problem = name_problem(name)
        kind = stat.S_IFMT(entry.external_attr >> 16)
        if not problem and kind not in (0, stat.S_IFREG):
            problem = "link"
        if not problem and entry.flag_bits & 0x1:
            problem = "encrypted"
        key = name.lower()
        if not problem and key in files:
            problem = "duplicate"
        if problem:
            raise LibraryUpdateError("archive", f"{name[:MAX_NAME]!r} ({problem})")
        files.add(key)
        parts = key.split("/")
        folders.update("/".join(parts[:i]) for i in range(1, len(parts)))
    if files & folders:
        raise LibraryUpdateError("archive", "duplicate")
    return entries


def extract_archive(path, folder, check=lambda: None):
    """Extract a whole archive into a new folder, after `check_archive`. Each file is written to the disk before
    returning: a power cut does not leave empty files behind an installation that looks complete.

    Args:
        path: archive, whose fingerprint is already checked.
        folder: folder to create.
        check: called before each file, raises to stop.

    Raises:
        LibraryUpdateError: "archive" or "too_big".
    """
    try:
        with zipfile.ZipFile(path) as archive:
            entries = check_archive(archive)
            os.mkdir(folder)
            for entry in entries:
                check()
                target = os.path.join(folder, *entry.orig_filename.split("/"))
                os.makedirs(os.path.dirname(target), exist_ok=True)
                written = 0
                with archive.open(entry) as source, open(target, "xb") as f:
                    while block := source.read(_BLOCK):
                        written += len(block)
                        if written > entry.file_size:
                            raise LibraryUpdateError("archive", "size")
                        f.write(block)
                    f.flush()
                    os.fsync(f.fileno())
                if written != entry.file_size:
                    raise LibraryUpdateError("archive", "size")
    except (zipfile.BadZipFile, zlib.error, EOFError, NotImplementedError, RuntimeError, ValueError) as e:
        raise LibraryUpdateError("archive", e) from e
