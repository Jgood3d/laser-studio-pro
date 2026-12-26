"""Entry points of lot 7: console and GRBL settings of a machine (administrator), macros of the Compagnon, state of
the system, logs, and shutdown or restart of the computer. The work is done by control.py, macros.py and
events.py.
"""
import io
import logging
import os
import platform
import shutil
import subprocess
import sys
import time
import zipfile

from apiflask import APIBlueprint, Schema, abort
from apiflask.fields import Boolean, Dict, Float, Integer, List, Nested, String
from apiflask.validators import Length, OneOf
from flask import current_app, send_file

from laser_compagnon import API_VERSION, __version__
from laser_compagnon.auth import API_PREFIX, auth
from laser_compagnon.events import cpu_temperature, cpu_throttled, power_state, supply_voltage
from laser_compagnon.machines import MachineError
from laser_compagnon.machines_api import MachineOut

admin = APIBlueprint("admin", __name__, url_prefix=API_PREFIX, tag="Console, réglages, macros, système")
LOGS_DIR = "logs"                      # journal du service (cli.py), dans data_dir
MAX_JOB_LOGS = 50                      # journaux de gravure joints à l'archive, les plus récents
# Arrêt et redémarrage de l'ordinateur. Linux : par logind, permis à l'utilisateur du service par la règle polkit
# du paquet (50-laser-studio-compagnon.rules) ; Windows : dans 5 s, le temps de répondre.
POWER_COMMANDS = {
    "poweroff": {"linux": ["systemctl", "poweroff"], "win32": ["shutdown", "/s", "/t", "5"]},
    "reboot": {"linux": ["systemctl", "reboot"], "win32": ["shutdown", "/r", "/t", "5"]},
}
POWER_TIMEOUT_S = 15

log = logging.getLogger("laser_compagnon.admin")


def _run(action, *args, **kwargs):
    try:
        return action(*args, **kwargs)
    except MachineError as e:
        abort(e.status, str(e), extra_data={"code": e.code})


def control():
    """Machine control of the application.

    Returns:
        The `MachineControl` of the running application.
    """
    return current_app.extensions["compagnon_control"]


def macro_store():
    """Macro store of the application.

    Returns:
        The `MacroStore` of the running application.
    """
    return current_app.extensions["compagnon_macros"]


class CommandIn(Schema):
    """Body of a console command."""

    line = String(required=True, validate=Length(1, 256), metadata={"description": "Une ligne G-Code ou $"})


class CommandOut(Schema):
    """Response to a console command."""

    response = String(required=True, metadata={"description": "Réponse de GRBL"})


class SettingsIn(Schema):
    """GRBL settings to write."""

    settings = Dict(keys=String(), values=String(), required=True,
                    metadata={"description": "Réglages numériques : {\"$110\": \"3000\"}"})


class SettingsOut(Schema):
    """GRBL settings read."""

    settings = Dict(keys=String(), values=String(), required=True)


class MacroOut(Schema):
    """One macro."""

    id = Integer(required=True, metadata={"description": "Rang de la macro"})
    name = String(required=True)
    tooltip = String()
    confirm = Boolean()
    machines = List(String())
    gcode = String(required=True)
    fires_laser = Boolean(required=True, metadata={"description": "Allume le laser : confirmer avant l'envoi"})


class MacrosOut(Schema):
    """List of the macros."""

    macros = List(Nested(MacroOut), required=True)


class MacrosIn(Schema):
    """New list of the macros."""

    macros = List(Dict(), required=True, metadata={"description": "Liste complète : name, gcode, tooltip, confirm"})


class SystemOut(Schema):
    """State of the Compagnon computer."""

    version = String(required=True)
    api_version = Integer(required=True)
    python = String(required=True)
    uptime_s = Float(required=True)
    disk_free_mb = Integer(required=True)
    disk_total_mb = Integer(required=True)
    temperature_c = Float(allow_none=True)
    power = Dict(allow_none=True,
                 metadata={"description": "Raspberry Pi : undervoltage, throttled (en ce moment), "
                                          "undervoltage_since_boot, raw (get_throttled), "
                                          "voltage_v (Pi 5) ; null ailleurs"})
    load = List(Float(), allow_none=True, metadata={"description": "Charge moyenne sur 1, 5 et 15 minutes"})
    machines = Integer(required=True)
    connected = Integer(required=True)
    engraving = Integer(required=True)


class PowerIn(Schema):
    """Power action requested."""

    action = String(required=True, validate=OneOf(list(POWER_COMMANDS)),
                    metadata={"description": "poweroff (arrêt) ou reboot (redémarrage)"})


class PowerOut(Schema):
    """Power action accepted."""

    action = String(required=True)


@admin.post("/machines/<machine_id>/command")
@admin.auth_required(auth, roles=["admin"])
@admin.input(CommandIn)
@admin.output(CommandOut)
@admin.doc(summary="Console : envoie une ligne G-Code brute (administrateur)",
           description="Dans tout état de GRBL ; refusée pendant une gravure ou une prise d'origine (machine_busy). "
                       "« $H » lance la prise d'origine en arrière-plan.")
def command(machine_id, json_data):
    """Send one raw G-Code line to a machine.

    Args:
        machine_id: identifier of the machine.
        json_data: validated request body, "line" is the G-Code line.

    Returns:
        The JSON body with the "response" of GRBL.

    Raises:
        HTTPError: the command is refused by the machine.
    """
    return {"response": _run(control().console, machine_id, json_data["line"])}


@admin.put("/machines/<machine_id>/settings")
@admin.auth_required(auth, roles=["admin"])
@admin.input(SettingsIn)
@admin.output(SettingsOut)
@admin.doc(summary="Écrit des réglages GRBL (administrateur)",
           description="Réglages numériques seulement (jamais $RST, $N0…), machine au repos ou en alarme ; renvoie "
                       "les réglages relus.")
def write_settings(machine_id, json_data):
    """Write GRBL settings and return them as read again.

    Args:
        machine_id: identifier of the machine.
        json_data: validated request body, "settings" maps "$N" to a number.

    Returns:
        The JSON body with the "settings" read again.

    Raises:
        HTTPError: the machine refuses the change.
    """
    return {"settings": _run(control().write_settings, machine_id, json_data["settings"])}


@admin.get("/macros")
@admin.auth_required(auth)
@admin.output(MacrosOut)
@admin.doc(summary="Macros enregistrées sur le Compagnon")
def list_macros():
    """List the macros.

    Returns:
        The JSON body with the "macros".
    """
    return {"macros": macro_store().listing()}


@admin.put("/macros")
@admin.auth_required(auth, roles=["admin"])
@admin.input(MacrosIn)
@admin.output(MacrosOut)
@admin.doc(summary="Remplace la liste des macros (administrateur)", responses={400: "Macro invalide (invalid_macro)"})
def replace_macros(json_data):
    """Replace the list of macros.

    Args:
        json_data: validated request body, "macros" is the new complete list.

    Returns:
        The JSON body with the saved "macros".

    Raises:
        HTTPError: a macro is invalid.
    """
    return {"macros": _run(macro_store().replace, json_data["macros"])}


@admin.post("/machines/<machine_id>/macros/<int:index>/run")
@admin.auth_required(auth)
@admin.output(MachineOut)
@admin.doc(summary="Exécute une macro sur une machine",
           description="Machine au repos. Une macro qui allume le laser (fires_laser) doit être confirmée "
                       "par le client avant l'appel.")
def run_macro(machine_id, index):
    """Run a macro on a machine.

    Args:
        machine_id: identifier of the machine.
        index: position of the macro in the list.

    Returns:
        The state of the machine as a dictionary.

    Raises:
        HTTPError: unknown macro or command refused by the machine.
    """
    macro = _run(macro_store().get, index)
    return _run(control().run_macro, machine_id, macro).to_dict()


@admin.get("/system")
@admin.auth_required(auth)
@admin.output(SystemOut)
@admin.doc(summary="État du Compagnon : version, disque, température, charge, machines")
def system():
    """Return the state of the Compagnon.

    Returns:
        Version, uptime, disk space in MB, CPU temperature, power state, load and machine counts.
    """
    usage = shutil.disk_usage(current_app.config["COMPAGNON"]["data_dir"])
    machines = current_app.extensions["compagnon_machines"].all()
    return {"version": __version__, "api_version": API_VERSION, "python": platform.python_version(),
            "uptime_s": round(time.monotonic() - current_app.config["STARTED"], 1),
            "disk_free_mb": usage.free // 2 ** 20, "disk_total_mb": usage.total // 2 ** 20,
            "temperature_c": cpu_temperature(), "power": power_state(cpu_throttled(), supply_voltage()),
            "load": list(os.getloadavg()) if hasattr(os, "getloadavg") else None,
            "machines": len(machines), "connected": sum(m.connected for m in machines),
            "engraving": sum(m.job is not None for m in machines)}


@admin.post("/system/power")
@admin.auth_required(auth, roles=["admin"])
@admin.input(PowerIn)
@admin.output(PowerOut, status_code=202)
@admin.doc(summary="Éteint ou redémarre l'ordinateur du Compagnon (administrateur)",
           description="Refusé pendant une gravure (l'arrêt couperait le laser au milieu de la pièce). La réponse "
                       "part avant l'arrêt ; le Compagnon ne répond plus ensuite.",
           responses={409: "Gravure en cours (job_running)",
                      500: "Arrêt refusé par le système (power_refused) : règle polkit absente, par exemple",
                      501: "Système non pris en charge (power_unsupported)"})
def power(json_data):
    """Shut down or restart the computer.

    Args:
        json_data: validated request body, "action" is the key of `POWER_COMMANDS`.

    Returns:
        The JSON body with the "action" started.

    Raises:
        HTTPError: an engraving is running, unsupported system or refused command.
    """
    action = json_data["action"]
    if any(m.job is not None for m in current_app.extensions["compagnon_machines"].all()):
        abort(409, "Gravure en cours : attendre la fin ou l'annuler", extra_data={"code": "job_running"})
    system = "win32" if sys.platform == "win32" else "linux" if sys.platform.startswith("linux") else None
    command = POWER_COMMANDS[action].get(system)
    if command is None:
        abort(501, f"Arrêt non pris en charge sur {sys.platform}", extra_data={"code": "power_unsupported"})
    log.warning("%s demandé par %s", action, auth.current_user.get("name", "?"))
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=POWER_TIMEOUT_S)
    except (OSError, subprocess.TimeoutExpired) as e:
        abort(500, str(e), extra_data={"code": "power_refused"})
    if result.returncode != 0:
        message = (result.stderr or result.stdout).strip() or f"code {result.returncode}"
        log.error("%s refusé : %s", action, message)
        abort(500, message, extra_data={"code": "power_refused"})
    return {"action": action}


@admin.get("/logs")
@admin.auth_required(auth, roles=["admin"])
@admin.doc(summary="Archive ZIP des journaux (administrateur)",
           description=f"Journal du service et journaux des {MAX_JOB_LOGS} dernières gravures.",
           responses={200: {"description": "application/zip"}})
def logs():
    """Return a ZIP archive of the logs.

    Returns:
        The response sending the ZIP archive as an attachment.
    """
    data_dir = current_app.config["COMPAGNON"]["data_dir"]
    files = []
    for folder, limit in ((os.path.join(data_dir, LOGS_DIR), None), (os.path.join(data_dir, "jobs", "logs"),
                                                                      MAX_JOB_LOGS)):
        if os.path.isdir(folder):
            names = sorted((n for n in os.listdir(folder) if ".log" in n),
                           key=lambda n: os.path.getmtime(os.path.join(folder, n)), reverse=True)
            files += [(folder, n) for n in names[:limit]]
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zf:
        for folder, name in files:
            zf.write(os.path.join(folder, name), os.path.join(os.path.basename(folder), name))
    archive.seek(0)
    return send_file(archive, mimetype="application/zip", as_attachment=True, download_name="compagnon-journaux.zip")
