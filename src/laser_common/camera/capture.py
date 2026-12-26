"""Opening a webcam and capturing images from it (OpenCV, without Qt)."""
from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np


@dataclass
class CameraDevice:
    """Detected video device."""
    index: int
    name: str
    width: int = 0
    height: int = 0


def list_cameras(max_index: int = 8) -> list[CameraDevice]:
    """List the accessible webcams (indices 0 … max_index-1).

    On Linux the name stays generic ("Camera 0") for lack of a stable API without extra dependencies; on Windows
    OpenCV sometimes returns a more telling label through the MSMF / DSHOW backends.

    Args:
        max_index: number of indices probed, from 0.

    Returns:
        One `CameraDevice` per webcam that opens, with its default frame size in pixels.
    """
    devices: list[CameraDevice] = []
    for i in range(max_index):
        cap = cv2.VideoCapture(i, cv2.CAP_ANY)
        if not cap.isOpened():
            cap.release()
            continue
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        # Tentative de lecture d'un nom (souvent vide hors Windows).
        name = f"Camera {i}"
        backend = cap.getBackendName() if hasattr(cap, "getBackendName") else ""
        if backend:
            name = f"Camera {i} ({backend})"
        devices.append(CameraDevice(index=i, name=name, width=w, height=h))
        cap.release()
    return devices


class CameraCapture:
    """Capture session on a webcam.

    Usage:
        with CameraCapture(0) as cam:
            ok, frame = cam.read()
    """

    def __init__(self, index: int = 0, width: int = 0, height: int = 0):
        self.index = index
        self._requested_size = (width, height)
        self._cap: cv2.VideoCapture | None = None

    def open(self) -> bool:
        """Open the camera (no effect if it already is) and ask for the requested resolution, which the webcam may not
        follow. False if it does not open.

        Returns:
            True if the camera is open, False if it does not open.
        """
        if self._cap is not None and self._cap.isOpened():
            return True
        self._cap = cv2.VideoCapture(self.index, cv2.CAP_ANY)
        if not self._cap.isOpened():
            self._cap = None
            return False
        w, h = self._requested_size
        if w > 0 or h > 0:
            # MJPG : la plupart des webcams n'offrent le 720p/1080p que dans ce format.
            self._cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        if w > 0:
            self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, w)
        if h > 0:
            self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, h)
        return True

    def close(self) -> None:
        """Release the camera; no effect if it is already closed."""
        if self._cap is not None:
            self._cap.release()
            self._cap = None

    def __enter__(self) -> CameraCapture:
        if not self.open():
            raise RuntimeError(f"Impossible d'ouvrir la caméra {self.index}")
        return self

    def __exit__(self, *_) -> None:
        self.close()

    @property
    def is_open(self) -> bool:
        """True if the camera is open."""
        return self._cap is not None and self._cap.isOpened()

    def size(self) -> tuple[int, int]:
        """(width, height) in pixels actually obtained; (0, 0) if the camera is closed.

        Returns:
            (width, height) in pixels.
        """
        if not self.is_open:
            return (0, 0)
        w = int(self._cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        h = int(self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        return (w, h)

    def read(self) -> tuple[bool, np.ndarray | None]:
        """Read a BGR frame. Return (False, None) on failure.

        Returns:
            The pair (ok, frame): the BGR frame, or (False, None) if the camera is closed or the read fails.
        """
        if not self.is_open:
            return False, None
        ok, frame = self._cap.read()
        if not ok or frame is None:
            return False, None
        return True, frame

    def grab_average(self, n: int = 3) -> np.ndarray | None:
        """Average of n frames to reduce noise (useful for calibration).

        Args:
            n: number of frames to read; at least one is read.

        Returns:
            The mean BGR frame as uint8, None if no frame could be read.
        """
        frames = []
        for _ in range(max(1, n)):
            ok, frame = self.read()
            if ok and frame is not None:
                frames.append(frame.astype(np.float32))
        if not frames:
            return None
        avg = np.mean(frames, axis=0)
        return np.clip(avg, 0, 255).astype(np.uint8)


def open_camera(index: int = 0, width: int = 0, height: int = 0) -> CameraCapture:
    """Shortcut: open and return an already opened CameraCapture.

    Args:
        index: camera index.
        width: requested width in pixels, 0 for the camera default.
        height: requested height in pixels, 0 for the camera default.

    Returns:
        The opened camera.

    Raises:
        RuntimeError: the camera does not open.
    """
    cam = CameraCapture(index, width, height)
    if not cam.open():
        raise RuntimeError(f"Impossible d'ouvrir la caméra {index}")
    return cam
