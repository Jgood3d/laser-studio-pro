"""Entry points of the engravings: start (saved file, or upload and start in one call), follow-up, pause, resume,
cancellation, emergency stop (one machine or all), resume after interruption, history, log. The work is done by
jobs.py; here, the Swagger schemas and the translation of errors.
"""
from apiflask import APIBlueprint, Schema, abort
from apiflask.fields import Boolean, Dict, Float, Integer, List, Nested, String
from flask import current_app, request, send_file

from laser_compagnon.auth import API_PREFIX, auth
from laser_compagnon.files import FileError
from laser_compagnon.files_api import FileUploadIn, store_upload
from laser_compagnon.machines import MachineError

jobs = APIBlueprint("jobs", __name__, url_prefix=API_PREFIX, tag="Gravures")

CHECK_ERRORS = ("Refusée si la machine n'est pas prête : machine_not_connected, machine_busy, "
                "machine_unresponsive, machine_alarm, machine_not_idle, out_of_bounds (dimensions plus grandes "
                "que les courses $130 / $131).")


def manager():
    """Job manager of the application.

    Returns:
        The `JobManager` of the running application.
    """
    return current_app.extensions["compagnon_jobs"]


def _run(action, *args, **kwargs):
    try:
        return action(*args, **kwargs)
    except (MachineError, FileError) as e:
        abort(e.status, str(e), extra_data={"code": e.code})


class JobOut(Schema):
    """Progress of a running engraving."""

    id = String(required=True)
    machine_id = String(required=True)
    file_id = String(required=True)
    name = String(required=True)
    status = String(required=True, metadata={"description": "running ou paused"})
    sent = Integer(required=True, metadata={"description": "Lignes envoyées"})
    acked = Integer(required=True, metadata={"description": "Lignes acceptées par GRBL"})
    total = Integer(required=True)
    percent = Float(required=True)
    started = String(required=True)
    elapsed_s = Float(required=True)
    remaining_s = Float(allow_none=True, metadata={"description": "Estimation d'après l'avancement"})
    resumed_from = String(allow_none=True, metadata={"description": "Gravure interrompue reprise"})
    start_line = Integer(required=True, metadata={"description": "Ligne du fichier où commence l'envoi"})


class JobRecordOut(Schema):
    """One engraving of the history."""

    id = String(required=True)
    machine_id = String(required=True)
    file_id = String(required=True)
    name = String(required=True)
    status = String(required=True, metadata={"description": "running, finished, cancelled, interrupted"})
    started = String(required=True)
    ended = String(allow_none=True)
    duration_s = Float(allow_none=True)
    total = Integer(required=True)
    acked = Integer(required=True)
    head = List(Float(), allow_none=True, metadata={"description": "Position (x, y) de la tête à l'arrêt"})
    position_lost = Boolean(required=True, metadata={"description": "Prise d'origine conseillée avant de reprendre"})
    error = String(allow_none=True, metadata={"description": "emergency_stop, port_lost, grbl_error, "
                                                             "service_stopped…"})
    resumed_from = String(allow_none=True)
    resumed_by = String(allow_none=True, metadata={"description": "Gravure qui l'a reprise (une seule reprise)"})
    start_line = Integer(required=True)


class JobsOut(Schema):
    """History of the engravings."""

    jobs = List(Nested(JobRecordOut), required=True)


class ClearOut(Schema):
    """Result of clearing the history."""

    removed = Integer(required=True, metadata={"description": "Gravures effacées de l'historique"})


class JobIn(Schema):
    """Request to engrave a file."""

    file_id = String(required=True, metadata={"description": "Fichier enregistré (GET /files)"})


class StopOut(Schema):
    """Result of an emergency stop."""

    machine_id = String(required=True)
    sent = Boolean(required=True, metadata={"description": "Faux : machine déconnectée, rien à arrêter"})


class StopAllOut(Schema):
    """Result of the emergency stop of all machines."""

    machines = Dict(keys=String(), values=Boolean(), required=True)


@jobs.post("/machines/<machine_id>/jobs")
@jobs.auth_required(auth)
@jobs.input(JobIn)
@jobs.output(JobOut, status_code=201)
@jobs.doc(summary="Lance la gravure d'un fichier enregistré", description=CHECK_ERRORS)
def start_job(machine_id, json_data):
    """Engrave a saved file.

    Args:
        machine_id: identifier of the machine.
        json_data: validated request body with "file_id".

    Returns:
        The progress of the engraving.

    Raises:
        HTTPError: unknown file or machine not available.
    """
    return _run(manager().start, machine_id, json_data["file_id"]).summary()


@jobs.post("/machines/<machine_id>/gcode")
@jobs.auth_required(auth)
@jobs.input(FileUploadIn, location="form_and_files")
@jobs.output(JobOut, status_code=201)
@jobs.doc(summary="Envoie un G-Code et le grave en un appel",
          description="Le fichier est enregistré (comme POST /files) puis gravé. " + CHECK_ERRORS)
def upload_and_start(machine_id, form_and_files_data):
    """Save a G-Code file and engrave it.

    Args:
        machine_id: identifier of the machine.
        form_and_files_data: validated form, see `files_api.store_upload()`.

    Returns:
        The progress of the engraving.

    Raises:
        HTTPError: unknown machine, refused file or engraving refused.
    """
    _run(manager().registry.get, machine_id)                # machine inconnue : rien n'est enregistré
    record = store_upload(form_and_files_data)
    return _run(manager().start, machine_id, record["id"]).summary()


@jobs.get("/machines/<machine_id>/jobs/current")
@jobs.auth_required(auth)
@jobs.output(JobOut)
@jobs.doc(summary="Gravure en cours : avancement", responses={404: "Aucune gravure en cours (no_current_job)"})
def current_job(machine_id):
    """Return the progress of the running engraving.

    Args:
        machine_id: identifier of the machine.

    Returns:
        The progress of the engraving.

    Raises:
        HTTPError: unknown machine or no engraving running.
    """
    return _run(manager().current, machine_id).summary()


@jobs.post("/machines/<machine_id>/jobs/current/pause")
@jobs.auth_required(auth)
@jobs.output(JobOut)
@jobs.doc(summary="Pause (feed hold)", description="Possible pour tout client, quelle que soit la personne qui a "
                                                   "lancé la gravure.")
def pause_job(machine_id):
    """Pause the engraving.

    Args:
        machine_id: identifier of the machine.

    Returns:
        The progress of the engraving.

    Raises:
        HTTPError: no engraving running.
    """
    return _run(manager().pause, machine_id).summary()


@jobs.post("/machines/<machine_id>/jobs/current/resume")
@jobs.auth_required(auth)
@jobs.output(JobOut)
@jobs.doc(summary="Reprise après une pause")
def resume_job(machine_id):
    """Resume after a pause.

    Args:
        machine_id: identifier of the machine.

    Returns:
        The progress of the engraving.

    Raises:
        HTTPError: no engraving running.
    """
    return _run(manager().resume, machine_id).summary()


@jobs.post("/machines/<machine_id>/jobs/current/cancel")
@jobs.auth_required(auth)
@jobs.output(JobOut)
@jobs.doc(summary="Annule proprement la gravure",
          description="Pause, attente de l'arrêt complet, puis reset : laser coupé, position conservée.")
def cancel_job(machine_id):
    """Cancel the engraving.

    Args:
        machine_id: identifier of the machine.

    Returns:
        The progress of the engraving.

    Raises:
        HTTPError: no engraving running.
    """
    return _run(manager().cancel, machine_id).summary()


@jobs.post("/machines/<machine_id>/jobs/<job_id>/resume-from")
@jobs.auth_required(auth)
@jobs.output(JobOut, status_code=201)
@jobs.doc(summary="Reprend une gravure interrompue là où elle s'était arrêtée",
          description="Refusée si la gravure n'est pas interrompue (not_resumable), si elle a déjà été reprise "
                      "(already_resumed), ou si sa position a été perdue et que la machine ne l'a pas refaite, sauf "
                      "si ses réglages lus disent qu'elle n'a pas de prise d'origine ($22) (homing_required). "
                      + CHECK_ERRORS)
def resume_from(machine_id, job_id):
    """Resume an interrupted engraving.

    Args:
        machine_id: identifier of the machine.
        job_id: identifier of the interrupted engraving.

    Returns:
        The progress of the new engraving.

    Raises:
        HTTPError: the engraving cannot be resumed.
    """
    return _run(manager().resume_from, machine_id, job_id).summary()


@jobs.post("/machines/<machine_id>/stop")
@jobs.auth_required(auth)
@jobs.output(StopOut)
@jobs.doc(summary="Arrêt d'urgence d'une machine",
          description="Reset immédiat : laser coupé tout de suite, position probablement perdue. Jamais refusé.")
def emergency_stop(machine_id):
    """Emergency stop of a machine.

    Args:
        machine_id: identifier of the machine.

    Returns:
        The "machine_id" and "sent", False if the machine is disconnected.

    Raises:
        HTTPError: unknown machine.
    """
    return {"machine_id": machine_id, "sent": _run(manager().emergency_stop, machine_id)}


@jobs.post("/stop")
@jobs.auth_required(auth)
@jobs.output(StopAllOut)
@jobs.doc(summary="Arrêt d'urgence de toutes les machines")
def emergency_stop_all():
    """Emergency stop of all machines.

    Returns:
        Under "machines", whether the reset was sent, by machine identifier.
    """
    return {"machines": manager().emergency_stop_all()}


@jobs.get("/jobs")
@jobs.auth_required(auth)
@jobs.output(JobsOut)
@jobs.doc(summary="Historique des gravures, les plus récentes d'abord",
          description="Paramètre facultatif « machine » : une seule machine.")
def list_jobs():
    """Return the history.

    Returns:
        Under "jobs", the history, filtered by the query parameter "machine".
    """
    return {"jobs": manager().history.all(request.args.get("machine"))}


@jobs.delete("/jobs")
@jobs.auth_required(auth, roles=["admin"])
@jobs.output(ClearOut)
@jobs.doc(summary="Efface l'historique des gravures (administrateur)",
          description="Les gravures en cours sont gardées, les fichiers G-Code aussi. Les journaux des gravures "
                      "effacées sont supprimés ; une gravure interrompue effacée ne peut plus être reprise.")
def clear_jobs():
    """Clear the history.

    Returns:
        Under "removed", the number of deleted engravings.
    """
    return {"removed": manager().clear_history()}


@jobs.get("/jobs/<job_id>/log")
@jobs.auth_required(auth)
@jobs.doc(summary="Journal d'une gravure", responses={200: {"description": "text/plain"}})
def job_log(job_id):
    """Return the log of an engraving.

    Args:
        job_id: identifier of the engraving.

    Returns:
        The log as text.

    Raises:
        HTTPError: unknown engraving or no log.
    """
    path = _run(manager().log_path, job_id)
    try:
        return send_file(path, mimetype="text/plain")
    except FileNotFoundError:
        abort(404, "pas de journal pour cette gravure", extra_data={"code": "no_log"})
