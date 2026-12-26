"""G-Code files saved on the Compagnon (data_dir/files/): <id>.gcode, <id>.json (information) and, if there is one,
<id>.png (thumbnail).

The information comes from two sources:
- the client (Laser Studio): name, estimated duration, material, mode, targeted machine: the Compagnon does not
  generate G-Code, it cannot guess them;
- the Compagnon itself, which reads the G-Code: size, lines sent to GRBL, extent (mm), distances, SHA-256 digest.
  The extent is used to check the travel of the machine before an engraving: it is never taken from the client.

Atomic write (neighbour file then replacement): an interrupted upload never leaves a half written file. The
G-Code is saved before its information: a file without .json is not listed.
"""
import datetime
import hashlib
import json
import os
import threading
import uuid

from laser_common.files import atomic_write_text
from laser_common.gcode.stats import gcode_statistics
from laser_common.grbl.streaming import gcode_lines

FILES_DIR = "files"
NAME_MAX = 120
THUMBNAIL_MAX = 1024 * 1024                # 1 Mo
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
CLIENT_FIELDS = ("name", "estimated_seconds", "material", "mode", "machine")


class FileError(Exception):
    """Impossible request; `code` (stable, translated by the client) and HTTP `status` for the API."""

    def __init__(self, code, message, status=400):
        super().__init__(message)
        self.code = code
        self.status = status


def _write_bytes(path, data):
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


class FileStore:
    """`in_use(file_id)`: true if an engraving uses the file (it cannot be deleted then)."""

    def __init__(self, data_dir, max_file_bytes, max_storage_bytes, in_use=lambda _file_id: False):
        self.dir = os.path.join(data_dir, FILES_DIR)
        os.makedirs(self.dir, mode=0o700, exist_ok=True)
        self.max_file_bytes = max_file_bytes
        self.max_storage_bytes = max_storage_bytes
        self.in_use = in_use
        self._lock = threading.Lock()

    def _path(self, file_id, ext):
        return os.path.join(self.dir, f"{file_id}.{ext}")

    def _check_id(self, file_id):
        # Identifiant venu de l'URL : jamais de chemin (« ../ »).
        if not (isinstance(file_id, str) and len(file_id) == 12 and all(c in "0123456789abcdef" for c in file_id)):
            raise FileError("file_not_found", f"fichier inconnu : {file_id}", 404)

    def used_bytes(self):
        """Room taken by the G-Code files and thumbnails (bytes).

        Returns:
            The size in bytes.
        """
        return sum(os.path.getsize(os.path.join(self.dir, n)) for n in os.listdir(self.dir)
                   if n.endswith((".gcode", ".png")))

    def add(self, data, info=None, thumbnail=None, sha256=None):
        """Save the G-Code `data` (bytes); returns its information. `info`: fields of the client (CLIENT_FIELDS);
        `sha256`: digest announced by the client, checked.

        Args:
            data: content of the G-Code file.
            info: fields of the client, keys of `CLIENT_FIELDS`.
            thumbnail: PNG bytes, or None.
            sha256: digest announced by the client, checked when given.

        Returns:
            The information of the saved file.

        Raises:
            FileError: file too large, not G-Code, wrong checksum, invalid thumbnail or storage full.
        """
        info = dict(info or {})
        if len(data) > self.max_file_bytes:
            raise FileError("file_too_large", f"fichier de plus de {self.max_file_bytes // 2**20} Mo", 413)
        digest = hashlib.sha256(data).hexdigest()
        if sha256 and sha256.lower() != digest:
            raise FileError("checksum_mismatch", "empreinte SHA-256 différente : fichier abîmé en route")
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError as e:
            raise FileError("not_gcode", "ce n'est pas un fichier texte G-Code (UTF-8 ou ASCII)") from e
        lines = len(gcode_lines(text))
        if lines == 0:
            raise FileError("not_gcode", "aucune ligne G-Code à envoyer au graveur")
        if thumbnail is not None and (len(thumbnail) > THUMBNAIL_MAX or not thumbnail.startswith(PNG_SIGNATURE)):
            raise FileError("invalid_thumbnail", "miniature : image PNG de 1 Mo au plus")
        name = str(info.get("name") or "").strip()[:NAME_MAX] or "Sans nom"
        stats = gcode_statistics(text)
        record = {k: info.get(k) for k in CLIENT_FIELDS}
        record.update(
            id=uuid.uuid4().hex[:12], name=name, size=len(data), lines=lines, sha256=digest,
            created=datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds"),
            bounds=dict(zip(("xmin", "ymin", "xmax", "ymax"), stats["bounds"])) if stats.get("bounds") else None,
            burn_mm=stats["burn_mm"], travel_mm=stats["travel_mm"],
            has_thumbnail=thumbnail is not None)
        with self._lock:
            needed = len(data) + len(thumbnail or b"")
            if self.used_bytes() + needed > self.max_storage_bytes:
                raise FileError("storage_full", "plus de place : supprimer des fichiers sur le Compagnon", 507)
            file_id = record["id"]
            _write_bytes(self._path(file_id, "gcode"), data)
            if thumbnail is not None:
                _write_bytes(self._path(file_id, "png"), thumbnail)
            atomic_write_text(self._path(file_id, "json"), json.dumps(record, ensure_ascii=False, indent=1))
        return record

    def get(self, file_id):
        """Information of a file.

        Args:
            file_id: identifier of the file.

        Returns:
            Its information as a dictionary.

        Raises:
            FileError: invalid or unknown identifier.
        """
        self._check_id(file_id)
        try:
            with open(self._path(file_id, "json"), encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            raise FileError("file_not_found", f"fichier inconnu : {file_id}", 404) from None

    def all(self):
        """Files, the most recent first.

        Returns:
            The list of information dictionaries, most recent first.
        """
        records = []
        for name in os.listdir(self.dir):
            if name.endswith(".json"):
                with open(os.path.join(self.dir, name), encoding="utf-8") as f:
                    records.append(json.load(f))
        return sorted(records, key=lambda r: r["created"], reverse=True)

    def content_path(self, file_id):
        """Path of the G-Code of a file.

        Args:
            file_id: identifier of the file.

        Returns:
            The path of the G-Code.

        Raises:
            FileError: unknown file.
        """
        self.get(file_id)
        return self._path(file_id, "gcode")

    def thumbnail_path(self, file_id):
        """Path of the thumbnail of a file.

        Args:
            file_id: identifier of the file.

        Returns:
            The path of the PNG.

        Raises:
            FileError: unknown file or no thumbnail.
        """
        if not self.get(file_id)["has_thumbnail"]:
            raise FileError("no_thumbnail", "ce fichier n'a pas de miniature", 404)
        return self._path(file_id, "png")

    def read_text(self, file_id):
        """G-Code of a file, as text.

        Args:
            file_id: identifier of the file.

        Returns:
            The G-Code text.

        Raises:
            FileError: unknown file.
        """
        with open(self.content_path(file_id), encoding="utf-8") as f:
            return f.read()

    def update(self, file_id, name=None, material=None):
        """Rename a file or change its material.

        Args:
            file_id: identifier of the file.
            name: new name, cut to `NAME_MAX` characters, None to keep it.
            material: new material, None to keep it.

        Returns:
            The updated information.

        Raises:
            FileError: unknown file or empty name.
        """
        with self._lock:
            record = self.get(file_id)
            if name is not None:
                name = name.strip()[:NAME_MAX]
                if not name:
                    raise FileError("invalid_name", "nom vide")
                record["name"] = name
            if material is not None:
                record["material"] = material
            atomic_write_text(self._path(file_id, "json"), json.dumps(record, ensure_ascii=False, indent=1))
        return record

    def delete(self, file_id):
        """Delete a file, unless it is being engraved.

        Args:
            file_id: identifier of the file.

        Raises:
            FileError: unknown file or file being engraved.
        """
        with self._lock:
            self.get(file_id)
            if self.in_use(file_id):
                raise FileError("file_in_use", "fichier en cours de gravure", 409)
            os.remove(self._path(file_id, "json"))          # d'abord : le fichier disparaît de la liste
            for ext in ("gcode", "png"):
                try:
                    os.remove(self._path(file_id, ext))
                except FileNotFoundError:
                    pass
