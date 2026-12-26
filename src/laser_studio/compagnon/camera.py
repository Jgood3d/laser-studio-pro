"""Camera of a Compagnon seen as a local webcam (same interface as laser_common.camera.capture.CameraCapture): the
lens wizard, the bed alignment and the camera background of the canvas use it as is, and the distortion
correction is still done here, with the profile of Laser Studio.

Each image is a photo requested from the Compagnon (taken after the request, never an old one).
shortcut: one HTTPS request per image (a few images per second); read the MJPEG stream if a fluid preview becomes
necessary.
"""
import cv2
import numpy as np

from laser_studio.compagnon.client import CompagnonError

REMOTE_CAMERA_PREFIX = "compagnon-camera:"      # identifiant : « compagnon-camera:<id Compagnon>/<id caméra> »


def remote_camera_id(compagnon_id, camera_id):
    """Identifier of a camera of a Compagnon."""
    return f"{REMOTE_CAMERA_PREFIX}{compagnon_id}/{camera_id}"


def split_remote_camera_id(device_id):
    """(Compagnon id, camera id), or None if it is not a camera of a Compagnon."""
    if not str(device_id).startswith(REMOTE_CAMERA_PREFIX) or "/" not in device_id:
        return None
    compagnon_id, camera_id = device_id[len(REMOTE_CAMERA_PREFIX):].split("/", 1)
    return (compagnon_id, camera_id) if compagnon_id and camera_id else None


class RemoteCameraCapture:
    """Camera of a Compagnon, with the interface of CameraCapture."""

    def __init__(self, client, camera_id):
        self.client = client
        self.camera_id = camera_id
        self._open = False
        self._size = (0, 0)

    def open(self):
        """True if the Compagnon gives an image (at least one photo is needed to know the size)."""
        ok, _frame = self._snapshot()
        self._open = ok
        return ok

    def close(self):
        """Close the camera."""
        self._open = False

    def __enter__(self):
        if not self.open():
            raise RuntimeError(f"Impossible d'ouvrir la caméra {self.camera_id} du Compagnon")
        return self

    def __exit__(self, *_):
        self.close()

    @property
    def is_open(self):
        """True if the camera is open."""
        return self._open

    def size(self):
        """(width, height) of the images, (0, 0) when closed."""
        return self._size if self._open else (0, 0)

    def _snapshot(self):
        try:
            data = self.client.camera_snapshot(self.camera_id)
        except CompagnonError:
            return False, None
        frame = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
        if frame is None:
            return False, None
        self._size = (frame.shape[1], frame.shape[0])
        return True, frame

    def read(self):
        """BGR image, like CameraCapture.read: (False, None) on failure."""
        if not self._open:
            return False, None
        return self._snapshot()

    def grab_average(self, n=3):
        """Average of `n` photos to reduce noise (calibration)."""
        frames = [frame.astype(np.float32) for ok, frame in (self.read() for _ in range(max(1, n))) if ok]
        if not frames:
            return None
        return np.clip(np.mean(frames, axis=0), 0, 255).astype(np.uint8)
