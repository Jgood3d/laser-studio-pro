"""Entry points of the control: homing, unlocking, leaving a pause, JOG, framing, work origin, reset. The work is
done by control.py; here, the Swagger schemas and the translation of errors.
"""
from apiflask import APIBlueprint, Schema, abort
from apiflask.fields import Dict, Float, Integer, List, String
from apiflask.validators import Range
from flask import current_app

from laser_common.grbl.commands import FRAME_SPEED, POINT_SECONDS
from laser_compagnon.auth import API_PREFIX, auth
from laser_compagnon.control import MAX_FRAME_POWER_PCT
from laser_compagnon.files import FileError
from laser_compagnon.machines import MachineError
from laser_compagnon.machines_api import MachineOut

control = APIBlueprint("control", __name__, url_prefix=API_PREFIX, tag="Pilotage")

REFUSALS = ("Refusé pendant une gravure ou une prise d'origine (machine_busy), si la machine ne répond pas "
            "(machine_unresponsive) ou n'est pas dans le bon état (machine_alarm, machine_not_idle) ; "
            "grbl_error si GRBL refuse la commande.")


def _control():
    return current_app.extensions["compagnon_control"]


def _run(action, *args, **kwargs):
    try:
        return action(*args, **kwargs).to_dict()
    except (MachineError, FileError) as e:
        abort(e.status, str(e), extra_data={"code": e.code})


MAX_FRAME_POINTS = 20000


class JogIn(Schema):
    """Body of a JOG request."""

    dx = Float(load_default=0.0, validate=Range(-2000, 2000), metadata={"description": "mm"})
    dy = Float(load_default=0.0, validate=Range(-2000, 2000), metadata={"description": "mm"})
    speed = Integer(load_default=1000, validate=Range(1, 20000), metadata={"description": "mm/min"})


class FrameIn(Schema):
    """Body of a framing request."""

    file_id = String(metadata={"description": "Cadre du fichier (son encombrement) ; sinon `bounds`"})
    bounds = Dict(metadata={"description": "Rectangle en mm : xmin, ymin, xmax, ymax"})
    paths = List(List(List(Float())), metadata={"description": "Tour au plus près des pièces : tracés "
                                                                "[[x, y], …] en mm ; remplace bounds"})
    power_pct = Float(load_default=0.5, validate=Range(0, MAX_FRAME_POWER_PCT),
                      metadata={"description": "Puissance du laser, % du S-Max ($30)"})
    speed = Integer(load_default=FRAME_SPEED, validate=Range(100, 10000), metadata={"description": "mm/min"})


@control.post("/machines/<machine_id>/home")
@control.auth_required(auth)
@control.output(MachineOut, status_code=202)
@control.doc(summary="Prise d'origine (homing), en arrière-plan",
             description="La machine passe en activité « homing » ; résultat dans l'état (`homed`). "
                         "homing_disabled si $22=0. " + REFUSALS)
def home(machine_id):
    """Start homing.

    Args:
        machine_id: identifier of the machine.

    Returns:
        The state of the machine.

    Raises:
        HTTPError: the machine refuses the command.
    """
    return _run(_control().home, machine_id)


@control.post("/machines/<machine_id>/unlock")
@control.auth_required(auth)
@control.output(MachineOut)
@control.doc(summary="Déverrouille une alarme ($X)", description=REFUSALS)
def unlock(machine_id):
    """Unlock an alarm.

    Args:
        machine_id: identifier of the machine.

    Returns:
        The state of the machine.

    Raises:
        HTTPError: the machine refuses the command.
    """
    return _run(_control().unlock, machine_id)


@control.post("/machines/<machine_id>/resume")
@control.auth_required(auth)
@control.output(MachineOut)
@control.doc(summary="Sort d'une pause hors gravure (état Hold)",
             description="Pendant une gravure : jobs/current/resume. " + REFUSALS)
def resume(machine_id):
    """Leave a pause.

    Args:
        machine_id: identifier of the machine.

    Returns:
        The state of the machine.

    Raises:
        HTTPError: the machine refuses the command.
    """
    return _run(_control().resume, machine_id)


@control.post("/machines/<machine_id>/jog")
@control.auth_required(auth)
@control.input(JogIn)
@control.output(MachineOut)
@control.doc(summary="Déplacement relatif (JOG)", description=REFUSALS)
def jog(machine_id, json_data):
    """Move the machine.

    Args:
        machine_id: identifier of the machine.
        json_data: validated request body, "dx" and "dy" in mm and "speed" in mm/min.

    Returns:
        The state of the machine.

    Raises:
        HTTPError: the machine refuses the command.
    """
    return _run(_control().jog, machine_id, json_data["dx"], json_data["dy"], json_data["speed"])


@control.post("/machines/<machine_id>/jog/cancel")
@control.auth_required(auth)
@control.output(MachineOut)
@control.doc(summary="Arrête un JOG en cours")
def jog_cancel(machine_id):
    """Stop a JOG.

    Args:
        machine_id: identifier of the machine.

    Returns:
        The state of the machine.

    Raises:
        HTTPError: the machine refuses the command.
    """
    return _run(_control().jog_cancel, machine_id)


@control.post("/machines/<machine_id>/frame")
@control.auth_required(auth)
@control.input(FrameIn)
@control.output(MachineOut)
@control.doc(summary="Cadrage : tour de la gravure, laser à faible puissance",
             description="Rectangle d'après l'encombrement d'un fichier (`file_id`) ou `bounds` ; ou tour au plus "
                         "près des pièces (`paths`). " + REFUSALS)
def frame(machine_id, json_data):
    """Trace the frame of an engraving.

    Args:
        machine_id: identifier of the machine.
        json_data: validated request body, "power_pct", "speed" and one of "paths" (mm), "file_id" or
            "bounds".

    Returns:
        The state of the machine.

    Raises:
        HTTPError: invalid paths or bounds, unknown file or command refused.
    """
    bounds, paths = json_data.get("bounds"), json_data.get("paths")
    if paths:
        points = [p for path in paths for p in path]
        if (len(points) > MAX_FRAME_POINTS or any(len(path) < 2 for path in paths)
                or any(len(p) != 2 for p in points)):
            abort(400, f"tracés de 2 points au moins, {MAX_FRAME_POINTS} points en tout au plus, [x, y]",
                  extra_data={"code": "invalid_paths"})
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        bounds = {"xmin": min(xs), "ymin": min(ys), "xmax": max(xs), "ymax": max(ys)}
    elif json_data.get("file_id"):
        try:
            bounds = current_app.extensions["compagnon_files"].get(json_data["file_id"])["bounds"]
        except FileError as e:
            abort(e.status, str(e), extra_data={"code": e.code})
    keys = ("xmin", "ymin", "xmax", "ymax")
    try:
        bounds = {k: float(bounds[k]) for k in keys}
    except (TypeError, KeyError, ValueError):
        abort(400, "donner file_id, ou bounds avec xmin, ymin, xmax, ymax", extra_data={"code": "invalid_bounds"})
    if bounds["xmax"] < bounds["xmin"] or bounds["ymax"] < bounds["ymin"]:
        abort(400, "rectangle inversé", extra_data={"code": "invalid_bounds"})
    return _run(_control().frame, machine_id, bounds, json_data["power_pct"], json_data["speed"],
                [[tuple(p) for p in path] for path in paths] if paths else None)


class PointIn(Schema):
    """Body of a pointing request."""

    x = Float(required=True, metadata={"description": "mm"})
    y = Float(required=True, metadata={"description": "mm"})
    power_pct = Float(load_default=0.5, validate=Range(0, MAX_FRAME_POWER_PCT),
                      metadata={"description": "Puissance du laser, % du S-Max ($30)"})
    seconds = Float(load_default=POINT_SECONDS, validate=Range(0, POINT_SECONDS, min_inclusive=False),
                    metadata={"description": "Durée laser allumé, au plus 30 s"})


@control.post("/machines/<machine_id>/point")
@control.auth_required(auth)
@control.input(PointIn)
@control.output(MachineOut)
@control.doc(summary="Pointage : laser à faible puissance, immobile en un point (centre de la gravure)",
             description="Le Compagnon éteint le laser au bout de `seconds` (30 s au plus), ou avant par "
                         "`point/off`. " + REFUSALS)
def point(machine_id, json_data):
    """Point the laser at a position.

    Args:
        machine_id: identifier of the machine.
        json_data: validated request body, "x" and "y" in mm, "power_pct" and "seconds".

    Returns:
        The state of the machine.

    Raises:
        HTTPError: the machine refuses the command.
    """
    return _run(_control().point, machine_id, json_data["x"], json_data["y"], json_data["power_pct"],
                json_data["seconds"])


@control.post("/machines/<machine_id>/point/off")
@control.auth_required(auth)
@control.output(MachineOut)
@control.doc(summary="Éteint le laser du pointage (M5)", description=REFUSALS)
def point_off(machine_id):
    """Switch off the pointing laser.

    Args:
        machine_id: identifier of the machine.

    Returns:
        The state of the machine.

    Raises:
        HTTPError: unknown machine.
    """
    return _run(_control().point_off, machine_id)


@control.post("/machines/<machine_id>/zero")
@control.auth_required(auth)
@control.output(MachineOut)
@control.doc(summary="Origine de travail à la position actuelle (G92 X0 Y0)", description=REFUSALS)
def set_work_zero(machine_id):
    """Set the work origin.

    Args:
        machine_id: identifier of the machine.

    Returns:
        The state of the machine.

    Raises:
        HTTPError: the machine refuses the command.
    """
    return _run(_control().set_work_zero, machine_id)


@control.post("/machines/<machine_id>/goto-zero")
@control.auth_required(auth)
@control.output(MachineOut)
@control.doc(summary="Va à l'origine de travail (G0 X0 Y0)", description=REFUSALS)
def go_to_work_zero(machine_id):
    """Move to the work origin.

    Args:
        machine_id: identifier of the machine.

    Returns:
        The state of the machine.

    Raises:
        HTTPError: the machine refuses the command.
    """
    return _run(_control().go_to_work_zero, machine_id)


@control.post("/machines/<machine_id>/reset")
@control.auth_required(auth)
@control.output(MachineOut)
@control.doc(summary="Reset logiciel GRBL (hors gravure : pendant une gravure, /stop)",
             description="Fait machine en mouvement, il fait perdre la position (homed devient faux).")
def reset(machine_id):
    """Software reset of GRBL.

    Args:
        machine_id: identifier of the machine.

    Returns:
        The state of the machine.

    Raises:
        HTTPError: the machine refuses the command.
    """
    return _run(_control().reset, machine_id)
