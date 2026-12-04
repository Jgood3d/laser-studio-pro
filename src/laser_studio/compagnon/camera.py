"""Caméra d'un Compagnon vue comme une webcam locale (même interface que laser_common.camera.capture.CameraCapture) :
l'assistant d'objectif, l'alignement du plateau et le fond caméra du canevas l'utilisent tels quels, et la correction
de la déformation reste faite ici, avec le profil de Laser Studio.

Chaque image est une photo demandée au Compagnon (prise après la demande, jamais une ancienne).
shortcut: une requête HTTPS par image (quelques images par seconde) ; lire le flux MJPEG si un aperçu fluide
devient nécessaire.
"""
import cv2
import numpy as np

from laser_studio.compagnon.client import CompagnonError

REMOTE_CAMERA_PREFIX = "compagnon-camera:"      # identifiant : « compagnon-camera:<id Compagnon>/<id caméra> »


def remote_camera_id(compagnon_id, camera_id):
    return f"{REMOTE_CAMERA_PREFIX}{compagnon_id}/{camera_id}"


def split_remote_camera_id(device_id):
    """(id du Compagnon, id de la caméra), ou None si ce n'est pas une caméra d'un Compagnon."""
    if not str(device_id).startswith(REMOTE_CAMERA_PREFIX) or "/" not in device_id:
        return None
    compagnon_id, camera_id = device_id[len(REMOTE_CAMERA_PREFIX):].split("/", 1)
    return (compagnon_id, camera_id) if compagnon_id and camera_id else None


class RemoteCameraCapture:
    def __init__(self, client, camera_id):
        self.client = client
        self.camera_id = camera_id
        self._open = False
        self._size = (0, 0)

    def open(self):
        """Vrai si le Compagnon donne une image (il faut au moins une photo pour connaître la taille)."""
        ok, _frame = self._snapshot()
        self._open = ok
        return ok

    def close(self):
        self._open = False

    def __enter__(self):
        if not self.open():
            raise RuntimeError(f"Impossible d'ouvrir la caméra {self.camera_id} du Compagnon")
        return self

    def __exit__(self, *_):
        self.close()

    @property
    def is_open(self):
        return self._open

    def size(self):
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
        """Image BGR, comme CameraCapture.read : (False, None) en cas d'échec."""
        if not self._open:
            return False, None
        return self._snapshot()

    def grab_average(self, n=3):
        """Moyenne de `n` photos pour réduire le bruit (calibration)."""
        frames = [frame.astype(np.float32) for ok, frame in (self.read() for _ in range(max(1, n))) if ok]
        if not frames:
            return None
        return np.clip(np.mean(frames, axis=0), 0, 255).astype(np.uint8)
