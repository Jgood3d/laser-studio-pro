"""Entry points of the cameras: list, JPEG photo, MJPEG stream, settings. The work is done by cameras.py."""
from apiflask import APIBlueprint, Schema, abort
from apiflask.fields import Integer, List, Nested, String
from apiflask.validators import Range
from flask import Response, current_app, request

from laser_compagnon.auth import API_PREFIX, auth
from laser_compagnon.cameras import LIMITS, MAX_VIEWERS, CameraError

cameras = APIBlueprint("cameras", __name__, url_prefix=API_PREFIX, tag="Caméras")
BOUNDARY = "frame"


def manager():
    """Camera manager of the application.

    Returns:
        The `CameraManager` of the running application.
    """
    return current_app.extensions["compagnon_cameras"]


def _run(action, *args, **kwargs):
    try:
        return action(*args, **kwargs)
    except CameraError as e:
        abort(e.status, str(e), extra_data={"code": e.code})


class CameraSettings(Schema):
    """Settings of a camera."""

    width = Integer(validate=Range(*LIMITS["width"]), metadata={"description": "Largeur demandée (px)"})
    height = Integer(validate=Range(*LIMITS["height"]), metadata={"description": "Hauteur demandée (px)"})
    fps = Integer(validate=Range(*LIMITS["fps"]), metadata={"description": "Images par seconde du flux"})
    quality = Integer(validate=Range(*LIMITS["quality"]), metadata={"description": "Qualité JPEG"})


class CameraSettingsItem(CameraSettings):
    """Settings nested in CameraOut: a separate class, otherwise APIFlask 3.1 declares CameraSettings twice."""


class CameraOut(Schema):
    """One camera."""

    id = String(required=True)
    name = String(required=True)
    settings = Nested(CameraSettingsItem, required=True)


class CamerasOut(Schema):
    """List of the cameras."""

    cameras = List(Nested(CameraOut), required=True)


@cameras.get("/cameras")
@cameras.auth_required(auth)
@cameras.output(CamerasOut)
@cameras.doc(summary="Caméras détectées",
             description="Paramètre facultatif « refresh=1 » : nouvelle détection (seulement si aucune caméra ne "
                         "filme). camera_unavailable si OpenCV est absent du Compagnon.")
def list_cameras():
    """List the detected cameras.

    Returns:
        The JSON body with the "cameras" ; the query "refresh=1" detects them again.
    """
    return {"cameras": _run(manager().cameras, refresh=request.args.get("refresh") == "1")}


@cameras.get("/cameras/<camera_id>/snapshot")
@cameras.auth_required(auth)
@cameras.doc(summary="Photo JPEG (prise après la demande)", responses={200: {"description": "image/jpeg"},
                                                                       404: "Caméra inconnue (camera_not_found)",
                                                                       503: "Pas d'image (camera_unavailable)"})
def snapshot(camera_id):
    """Return a JPEG photo of a camera.

    Args:
        camera_id: identifier of the camera.

    Returns:
        The JPEG response.

    Raises:
        HTTPError: camera unknown or unavailable.
    """
    jpeg = _run(lambda: manager().stream(camera_id).snapshot())
    return Response(jpeg, mimetype="image/jpeg", headers={"Cache-Control": "no-store"})


@cameras.get("/cameras/<camera_id>/stream")
@cameras.auth_required(auth)
@cameras.doc(summary="Flux vidéo MJPEG", description=f"multipart/x-mixed-replace ; {MAX_VIEWERS} flux au plus.",
             responses={200: {"description": "multipart/x-mixed-replace (images JPEG)"},
                        503: "Trop de flux (too_many_viewers) ou pas d'image (camera_unavailable)"})
def stream(camera_id):
    """Return the MJPEG stream of a camera.

    Args:
        camera_id: identifier of the camera.

    Returns:
        The MJPEG streaming response.

    Raises:
        HTTPError: camera unknown, unavailable or too many viewers.
    """
    camera = _run(manager().stream, camera_id)
    _run(manager().viewer_slot)

    def parts():
        for jpeg in camera.frames():
            yield (f"--{BOUNDARY}\r\nContent-Type: image/jpeg\r\nContent-Length: {len(jpeg)}\r\n\r\n".encode("ascii")
                   + jpeg + b"\r\n")

    return Response(parts(), mimetype=f"multipart/x-mixed-replace; boundary={BOUNDARY}",
                    headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})


@cameras.get("/cameras/<camera_id>/settings")
@cameras.auth_required(auth)
@cameras.output(CameraSettings)
@cameras.doc(summary="Réglages d'une caméra")
def get_settings(camera_id):
    """Return the settings of a camera.

    Args:
        camera_id: identifier of the camera.

    Returns:
        The settings of the camera.

    Raises:
        HTTPError: unknown camera.
    """
    _run(manager().stream, camera_id)                    # caméra inconnue : 404
    return manager().settings(camera_id)


@cameras.put("/cameras/<camera_id>/settings")
@cameras.auth_required(auth, roles=["admin"])
@cameras.input(CameraSettings)
@cameras.output(CameraSettings)
@cameras.doc(summary="Change les réglages d'une caméra (administrateur)",
             description="La capture repart avec les nouveaux réglages ; un flux en cours peut se couper.")
def put_settings(camera_id, json_data):
    """Change the settings of a camera.

    Args:
        camera_id: identifier of the camera.
        json_data: validated request body, the settings to change.

    Returns:
        The complete new settings.

    Raises:
        HTTPError: unknown camera or invalid value.
    """
    return _run(manager().update_settings, camera_id, **json_data)
