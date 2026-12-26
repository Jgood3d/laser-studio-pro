"""Entry points of the machines (engravers): list, state, validation of a port, settings, connection. The work is
done by machines.py; here, the Swagger schemas and the translation of errors.
"""
from apiflask import APIBlueprint, Schema, abort
from apiflask.fields import Boolean, Dict, Float, Integer, List, Nested, String
from apiflask.validators import Length, OneOf
from flask import current_app

from laser_compagnon.auth import API_PREFIX, auth
from laser_compagnon.machines import BAUDRATES, DEFAULT_BAUDRATE, NAME_MAX, MachineError

machines = APIBlueprint("machines", __name__, url_prefix=API_PREFIX, tag="Machines")


def registry():
    """Machine registry of the application.

    Returns:
        The `MachineRegistry` of the running application.
    """
    return current_app.extensions["compagnon_machines"]


def _run(action, *args, **kwargs):
    """Call the registry; a MachineError becomes an API error with its code."""
    try:
        return action(*args, **kwargs)
    except MachineError as e:
        abort(e.status, str(e), extra_data={"code": e.code})


class PositionOut(Schema):
    """Position of a machine."""

    x = Float()
    y = Float()
    z = Float()


class MachineOut(Schema):
    """State of a machine."""

    id = String(required=True, metadata={"description": "Identifiant stable, d'après le port USB"})
    name = String(required=True)
    baudrate = Integer(required=True)
    connected = Boolean(required=True)
    device = String(allow_none=True, metadata={"description": "Port système de la connexion (/dev/ttyUSB0, COM3)"})
    state = String(allow_none=True, metadata={"description": "État GRBL : Idle, Run, Hold, Alarm, Home…"})
    position = Nested(PositionOut, allow_none=True, metadata={"description": "Position machine (mm)"})
    unresponsive = Boolean(required=True, metadata={"description": "Le graveur ne répond plus"})
    error = String(allow_none=True, metadata={"description": "connect_failed ou port_lost après un incident"})
    camera_id = String(allow_none=True, metadata={"description": "Caméra qui filme la machine"})
    job = Dict(allow_none=True, metadata={"description": "Gravure en cours (voir GET /machines/{m}/jobs/current)"})
    activity = String(allow_none=True, metadata={"description": "« homing » pendant une prise d'origine"})
    homed = Boolean(required=True, metadata={"description": "Prise d'origine réussie, position sûre"})


class MachineItemOut(MachineOut):
    """List item: a separate class, otherwise APIFlask 3.1 declares MachineOut twice in the OpenAPI schema (once
    nested, once alone).
    """


class MachinesOut(Schema):
    """List of the machines."""

    machines = List(Nested(MachineItemOut), required=True)


class PortOut(Schema):
    """One serial port."""

    id = String(required=True, metadata={"description": "Identifiant stable du port (celui de la machine)"})
    device = String(required=True)
    description = String(required=True)
    usb = Boolean(required=True)
    machine_id = String(allow_none=True, metadata={"description": "Machine validée sur ce port, sinon null"})


class PortsOut(Schema):
    """List of the ports."""

    ports = List(Nested(PortOut), required=True)


class MachineIn(Schema):
    """Validation of a port as a machine."""

    port = String(required=True, metadata={"description": "Identifiant du port, donné par GET /ports"})
    name = String(required=True, validate=Length(1, NAME_MAX), metadata={"description": "ex. « Atelier – Phecda »"})
    baudrate = Integer(load_default=DEFAULT_BAUDRATE, validate=OneOf(BAUDRATES))


class MachinePatch(Schema):
    """Changes to a machine."""

    name = String(validate=Length(1, NAME_MAX))
    baudrate = Integer(validate=OneOf(BAUDRATES))
    camera_id = String(allow_none=True, metadata={"description": "Caméra qui filme la machine (GET /cameras) ; "
                                                               "null l'enlève"})


@machines.get("/machines")
@machines.auth_required(auth)
@machines.output(MachinesOut)
@machines.doc(summary="Machines validées et leur état")
def list_machines():
    """List the machines.

    Returns:
        The JSON body with the "machines".
    """
    return {"machines": [m.to_dict() for m in registry().all()]}


@machines.get("/machines/<machine_id>")
@machines.auth_required(auth)
@machines.output(MachineOut)
@machines.doc(summary="État d'une machine", responses={404: "Machine inconnue (machine_not_found)"})
def get_machine(machine_id):
    """Return the state of a machine.

    Args:
        machine_id: identifier of the machine.

    Returns:
        The state of the machine.

    Raises:
        HTTPError: unknown machine.
    """
    return _run(registry().get, machine_id).to_dict()


class SettingsOut(Schema):
    """GRBL settings of a machine."""

    settings = Dict(keys=String(), values=String(), required=True,
                    metadata={"description": "Réglages GRBL lus à la connexion ($$) : {\"$22\": \"1\", …}"})


@machines.get("/machines/<machine_id>/settings")
@machines.auth_required(auth)
@machines.output(SettingsOut)
@machines.doc(summary="Réglages GRBL de la machine (lecture seule)",
              description="Lus à la connexion, relus s'ils manquent (machine en pause à la connexion) ; vide si "
                          "la machine n'est pas connectée ou pas au repos. Écriture : PUT (administrateur).")
def machine_settings(machine_id):
    """Return the GRBL settings of a machine.

    Args:
        machine_id: identifier of the machine.

    Returns:
        Under "settings", the GRBL settings.

    Raises:
        HTTPError: unknown machine.
    """
    return {"settings": dict(_run(current_app.extensions["compagnon_control"].ensure_settings, machine_id))}


@machines.get("/ports")
@machines.auth_required(auth, roles=["admin"])
@machines.output(PortsOut)
@machines.doc(summary="Ports série détectés (administrateur)",
              description="Une graveuse branchée mais pas encore validée a `machine_id` à null.")
def list_ports():
    """List the serial ports.

    Returns:
        The JSON body with the "ports".
    """
    return {"ports": registry().ports()}


@machines.post("/machines")
@machines.auth_required(auth, roles=["admin"])
@machines.input(MachineIn)
@machines.output(MachineOut, status_code=201)
@machines.doc(summary="Valide un port comme machine (administrateur)",
              responses={404: "Port introuvable (port_not_found)", 409: "Port déjà validé (machine_exists)"})
def add_machine(json_data):
    """Validate a port as a machine.

    Args:
        json_data: validated request body, "port", "name" and "baudrate".

    Returns:
        The new machine.

    Raises:
        HTTPError: port already used or not found, invalid name or baudrate.
    """
    return _run(registry().add, json_data["port"], json_data["name"], json_data["baudrate"]).to_dict()


@machines.patch("/machines/<machine_id>")
@machines.auth_required(auth, roles=["admin"])
@machines.input(MachinePatch)
@machines.output(MachineOut)
@machines.doc(summary="Renomme une machine ou change la vitesse du port (administrateur)",
              responses={409: "Vitesse changée sur une machine connectée (machine_connected)"})
def update_machine(machine_id, json_data):
    """Change a machine.

    Args:
        machine_id: identifier of the machine.
        json_data: validated request body, "name", "baudrate" and "camera_id", all optional.

    Returns:
        The updated machine.

    Raises:
        HTTPError: unknown machine, invalid value or machine connected.
    """
    camera = {"camera_id": json_data["camera_id"]} if "camera_id" in json_data else {}
    return _run(registry().update, machine_id, json_data.get("name"), json_data.get("baudrate"), **camera).to_dict()


@machines.delete("/machines/<machine_id>")
@machines.auth_required(auth, roles=["admin"])
@machines.output({}, status_code=204)
@machines.doc(summary="Oublie une machine (administrateur)",
              responses={409: "Machine connectée (machine_connected)"})
def remove_machine(machine_id):
    """Forget a machine.

    Args:
        machine_id: identifier of the machine.

    Returns:
        An empty body.

    Raises:
        HTTPError: unknown or connected machine.
    """
    _run(registry().remove, machine_id)
    return ""


@machines.post("/machines/<machine_id>/connect")
@machines.auth_required(auth)
@machines.output(MachineOut)
@machines.doc(summary="Ouvre la liaison série",
              responses={409: "Graveuse non branchée (machine_absent)", 502: "Connexion impossible (connect_failed)"})
def connect_machine(machine_id):
    """Open the serial link.

    Args:
        machine_id: identifier of the machine.

    Returns:
        The state of the machine.

    Raises:
        HTTPError: unknown, unplugged or unreachable machine.
    """
    return _run(registry().connect, machine_id).to_dict()


@machines.post("/machines/<machine_id>/disconnect")
@machines.auth_required(auth)
@machines.output(MachineOut)
@machines.doc(summary="Ferme la liaison série")
def disconnect_machine(machine_id):
    """Close the serial link.

    Args:
        machine_id: identifier of the machine.

    Returns:
        The state of the machine.

    Raises:
        HTTPError: unknown or busy machine.
    """
    return _run(registry().disconnect, machine_id).to_dict()
