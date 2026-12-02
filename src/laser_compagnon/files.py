"""Fichiers G-Code enregistrés sur le Compagnon (data_dir/files/) : <id>.gcode, <id>.json (informations) et,
s'il y en a une, <id>.png (miniature).

Les informations viennent de deux sources :
- le client (Laser Studio) : nom, durée estimée, matière, mode, machine visée — le Compagnon ne génère pas de
  G-Code, il ne peut pas les deviner ;
- le Compagnon lui-même, qui lit le G-Code : taille, lignes envoyées à GRBL, encombrement (mm), distances,
  empreinte SHA-256. L'encombrement sert à vérifier les courses de la machine avant une gravure : il n'est
  jamais repris du client.

Écriture atomique (fichier voisin puis remplacement) : un envoi coupé ne laisse jamais de fichier à moitié
écrit. Le G-Code est enregistré avant ses informations : un fichier sans .json n'est pas listé.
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
    """Demande impossible ; `code` (stable, traduit par le client) et `status` HTTP pour l'API."""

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
    """`in_use(file_id)` : vrai si une gravure utilise le fichier (il ne peut alors pas être supprimé)."""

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
        return sum(os.path.getsize(os.path.join(self.dir, n)) for n in os.listdir(self.dir)
                   if n.endswith((".gcode", ".png")))

    def add(self, data, info=None, thumbnail=None, sha256=None):
        """Enregistre le G-Code `data` (octets) ; renvoie ses informations. `info` : champs du client
        (CLIENT_FIELDS) ; `sha256` : empreinte annoncée par le client, vérifiée."""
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
        if thumbnail is not None:
            if len(thumbnail) > THUMBNAIL_MAX or not thumbnail.startswith(PNG_SIGNATURE):
                raise FileError("invalid_thumbnail", "miniature : image PNG de 1 Mo au plus")
        name = str(info.get("name") or "").strip()[:NAME_MAX] or "Sans nom"
        stats = gcode_statistics(text)
        record = {k: info.get(k) for k in CLIENT_FIELDS}
        record.update(
            id=uuid.uuid4().hex[:12], name=name, size=len(data), lines=lines, sha256=digest,
            created=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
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
        self._check_id(file_id)
        try:
            with open(self._path(file_id, "json"), encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            raise FileError("file_not_found", f"fichier inconnu : {file_id}", 404) from None

    def all(self):
        """Fichiers, les plus récents d'abord."""
        records = []
        for name in os.listdir(self.dir):
            if name.endswith(".json"):
                with open(os.path.join(self.dir, name), encoding="utf-8") as f:
                    records.append(json.load(f))
        return sorted(records, key=lambda r: r["created"], reverse=True)

    def content_path(self, file_id):
        self.get(file_id)
        return self._path(file_id, "gcode")

    def thumbnail_path(self, file_id):
        if not self.get(file_id)["has_thumbnail"]:
            raise FileError("no_thumbnail", "ce fichier n'a pas de miniature", 404)
        return self._path(file_id, "png")

    def read_text(self, file_id):
        with open(self.content_path(file_id), encoding="utf-8") as f:
            return f.read()

    def update(self, file_id, name=None, material=None):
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
