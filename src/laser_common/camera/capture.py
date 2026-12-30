"""Opening a webcam and capturing images from it (OpenCV, without Qt)."""
from __future__ import annotations

import logging
import sys
from dataclasses import dataclass

import cv2
import numpy as np

log = logging.getLogger("laser_common.camera")


@dataclass
class CameraDevice:
    """Detected video device."""
    index: int
    name: str
    width: int = 0
    height: int = 0


def _windows_names(backend):
    """{index: name} of the cameras as Windows shows them, in the numbering of the OpenCV backend `backend` ("MSMF" or
    "DSHOW"); empty if the cv2_enumerate_cameras package is missing or fails."""
    try:
        from cv2_enumerate_cameras import enumerate_cameras
        return {camera.index: camera.name for camera in enumerate_cameras(getattr(cv2, f"CAP_{backend}"))}
    except Exception:   # names are a comfort: never a reason to lose the cameras
        log.warning("Noms des caméras illisibles (%s)", backend, exc_info=True)
        return {}


def _linux_name(index):
    """Name given by the kernel to /dev/video<index>, or ""; "Webcam HD: Webcam HD", often repeated and cut, is said
    once."""
    try:
        with open(f"/sys/class/video4linux/video{index}/name", encoding="utf-8", errors="replace") as file:
            name = file.read().strip()
    except OSError:
        return ""
    first, _sep, rest = name.partition(": ")
    return first if first.startswith(rest) else name


def _system_names(backends):
    """Names of the cameras in the system.

    Args:
        backends: {index: name of the OpenCV backend which opened the camera}. Each backend has its own numbering:
            the name must be looked for in the one which will be used.

    Returns:
        {index: name}, without the cameras whose name is unknown.
    """
    if sys.platform == "win32":
        known = {backend: _windows_names(backend) for backend in set(backends.values()) & {"MSMF", "DSHOW"}}
        names = {index: known.get(backend, {}).get(index, "") for index, backend in backends.items()}
    elif sys.platform.startswith("linux"):
        names = {index: _linux_name(index) for index in backends}
    else:
        names = {}
    return {index: name.strip() for index, name in names.items() if name and name.strip()}


def list_cameras(max_index: int = 8) -> list[CameraDevice]:
    """List the accessible webcams (indices 0 … max_index-1), with the name the system gives them ("Integrated
    Camera"); failing that, "Camera 0". Identical cameras are numbered: "HD Webcam", "HD Webcam (2)".

    Args:
        max_index: number of indices probed, from 0.

    Returns:
        One `CameraDevice` per webcam that opens, with its default frame size in pixels.
    """
    sizes: dict[int, tuple[int, int]] = {}
    backends: dict[int, str] = {}
    for i in range(max_index):
        cap = cv2.VideoCapture(i, cv2.CAP_ANY)
        if cap.isOpened():
            sizes[i] = (int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0))
            backends[i] = cap.getBackendName()
        cap.release()
    names = _system_names(backends) if backends else {}
    devices: list[CameraDevice] = []
    seen: dict[str, int] = {}
    for i, (width, height) in sizes.items():
        name = names.get(i, f"Camera {i}")
        seen[name] = seen.get(name, 0) + 1
        if seen[name] > 1:
            name = f"{name} ({seen[name]})"
        devices.append(CameraDevice(index=i, name=name, width=width, height=height))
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
            # MJPG: most webcams only offer 720p/1080p in this format.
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
