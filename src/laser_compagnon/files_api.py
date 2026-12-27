"""Entry points of the G-Code files: upload (multipart), list, information, renaming, content, thumbnail, deletion.
The work is done by files.py; here, the Swagger schemas and the translation of errors.
"""
from apiflask import APIBlueprint, Schema, abort
from apiflask.fields import Boolean, Dict, File, Float, Integer, List, Nested, String
from apiflask.validators import Length, Range
from flask import current_app, send_file

from laser_compagnon.auth import API_PREFIX, auth
from laser_compagnon.files import NAME_MAX, FileError

files = APIBlueprint("files", __name__, url_prefix=API_PREFIX, tag="Fichiers")


def store():
    """File store of the application.

    Returns:
        The `FileStore` of the running application.
    """
    return current_app.extensions["compagnon_files"]


def _run(action, *args, **kwargs):
    try:
        return action(*args, **kwargs)
    except FileError as e:
        abort(e.status, str(e), extra_data={"code": e.code})


class FileOut(Schema):
    """Information of a G-Code file."""

    id = String(required=True)
    name = String(required=True)
    created = String(required=True, metadata={"description": "Date d'envoi (ISO 8601, UTC)"})
    size = Integer(required=True, metadata={"description": "Octets"})
    lines = Integer(required=True, metadata={"description": "Lignes envoyées à GRBL"})
    sha256 = String(required=True)
    bounds = Dict(allow_none=True, metadata={"description": "Encombrement lu dans le G-Code (mm) : xmin, ymin, "
                                                            "xmax, ymax"})
    burn_mm = Float(required=True, metadata={"description": "Distance gravée (mm)"})
    travel_mm = Float(required=True, metadata={"description": "Distance à vide (mm)"})
    estimated_seconds = Float(allow_none=True, metadata={"description": "Durée estimée par le client"})
    material = String(allow_none=True)
    mode = String(allow_none=True, metadata={"description": "image, vecteur… (affichage)"})
    machine = String(allow_none=True, metadata={"description": "Machine visée par le client (affichage)"})
    has_thumbnail = Boolean(required=True)


class FileItemOut(FileOut):
    """List item: a separate class, otherwise APIFlask 3.1 declares FileOut twice in the OpenAPI schema (once
    nested, once alone).
    """


class FilesOut(Schema):
    """List of the files."""

    files = List(Nested(FileItemOut), required=True)


class FileUploadIn(Schema):
    """Upload of a G-Code file."""

    file = File(required=True, metadata={"description": "Fichier G-Code (texte UTF-8)"})
    thumbnail = File(metadata={"description": "Miniature PNG (1 Mo au plus)"})
    name = String(validate=Length(max=NAME_MAX), metadata={"description": "Nom affiché (défaut : nom du fichier)"})
    sha256 = String(validate=Length(equal=64), metadata={"description": "Empreinte SHA-256, vérifiée à la réception"})
    estimated_seconds = Float(validate=Range(min=0))
    material = String(validate=Length(max=NAME_MAX))
    mode = String(validate=Length(max=40))
    machine = String(validate=Length(max=NAME_MAX))


class FilePatch(Schema):
    """Changes to a file."""

    name = String(validate=Length(1, NAME_MAX))
    material = String(validate=Length(max=NAME_MAX))


@files.get("/files")
@files.auth_required(auth)
@files.output(FilesOut)
@files.doc(summary="Fichiers enregistrés, les plus récents d'abord")
def list_files():
    """List the saved files.

    Returns:
        The JSON body with the "files", most recent first.
    """
    return {"files": store().all()}


@files.post("/files")
@files.auth_required(auth)
@files.input(FileUploadIn, location="form_and_files")
@files.output(FileOut, status_code=201)
@files.doc(summary="Envoie un fichier G-Code et ses informations",
           description="Le Compagnon lit lui-même la taille, les lignes et l'encombrement du G-Code.",
           responses={400: "Pas du G-Code, miniature invalide, empreinte différente (checksum_mismatch)",
                      413: "Fichier trop gros (file_too_large)", 507: "Plus de place (storage_full)"})
def upload_file(form_and_files_data):
    """Save an uploaded G-Code file.

    Args:
        form_and_files_data: validated form, see `store_upload()`.

    Returns:
        The information of the saved file.

    Raises:
        HTTPError: the file is refused.
    """
    return store_upload(form_and_files_data)


def store_upload(data):
    """Save the file of a FileUploadIn form; returns its information (also used by POST /machines/{m}/gcode).

    Args:
        data: FileUploadIn form, "file" and the optional "thumbnail", "name", "sha256",
            "estimated_seconds", "material", "mode" and "machine".

    Returns:
        The information of the saved file.

    Raises:
        HTTPError: the file is refused.
    """
    upload = data["file"]
    thumbnail = data.get("thumbnail")
    info = {k: data.get(k) for k in ("estimated_seconds", "material", "mode", "machine")}
    info["name"] = data.get("name") or (upload.filename or "").rsplit(".", 1)[0]
    return _run(store().add, upload.read(), info, thumbnail.read() if thumbnail else None, data.get("sha256"))


@files.get("/files/<file_id>")
@files.auth_required(auth)
@files.output(FileOut)
@files.doc(summary="Informations d'un fichier", responses={404: "Fichier inconnu (file_not_found)"})
def get_file(file_id):
    """Return the information of a file.

    Args:
        file_id: identifier of the file.

    Returns:
        The information of the file.

    Raises:
        HTTPError: unknown file.
    """
    return _run(store().get, file_id)


@files.patch("/files/<file_id>")
@files.auth_required(auth)
@files.input(FilePatch)
@files.output(FileOut)
@files.doc(summary="Renomme un fichier ou change sa matière")
def update_file(file_id, json_data):
    """Rename a file or change its material.

    Args:
        file_id: identifier of the file.
        json_data: validated request body, "name" and "material", both optional.

    Returns:
        The updated information.

    Raises:
        HTTPError: unknown file or empty name.
    """
    return _run(store().update, file_id, json_data.get("name"), json_data.get("material"))


@files.delete("/files/<file_id>")
@files.auth_required(auth)
@files.output({}, status_code=204)
@files.doc(summary="Supprime un fichier", responses={409: "Fichier en cours de gravure (file_in_use)"})
def delete_file(file_id):
    """Delete a file.

    Args:
        file_id: identifier of the file.

    Returns:
        An empty body.

    Raises:
        HTTPError: unknown file or file being engraved.
    """
    _run(store().delete, file_id)
    return ""


@files.get("/files/<file_id>/content")
@files.auth_required(auth)
@files.doc(summary="Télécharge le G-Code", responses={200: {"description": "G-Code (text/plain)"}})
def file_content(file_id):
    """Download the G-Code.

    Args:
        file_id: identifier of the file.

    Returns:
        The G-Code as an attachment.

    Raises:
        HTTPError: unknown file.
    """
    record = _run(store().get, file_id)
    return send_file(_run(store().content_path, file_id), mimetype="text/plain", as_attachment=True,
                     download_name=f"{record['name']}.gcode")


@files.get("/files/<file_id>/thumbnail")
@files.auth_required(auth)
@files.doc(summary="Miniature PNG", responses={200: {"description": "image/png"},
                                               404: "Pas de miniature (no_thumbnail)"})
def file_thumbnail(file_id):
    """Return the thumbnail.

    Args:
        file_id: identifier of the file.

    Returns:
        The PNG response.

    Raises:
        HTTPError: unknown file or no thumbnail.
    """
    return send_file(_run(store().thumbnail_path, file_id), mimetype="image/png")
