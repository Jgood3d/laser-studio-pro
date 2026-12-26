"""Cameras connected to the Compagnon: list, JPEG photo, MJPEG stream, settings (data_dir/cameras.json).

A single capture per camera, shared by all viewers of the stream and by the photos; it only runs if someone is
watching, and stops IDLE_STOP_SECONDS seconds after the last one. The frame rate is limited (fps setting):
sending G-Code to the engravers keeps priority.

shortcut: the capture runs in a thread of the service, not in a lower priority process as the specification
plans; move to a separate process if the sending of G-Code suffers from it on a Raspberry Pi.

OpenCV is optional: without it, available() is false and the camera routes answer camera_unavailable. The
distortion correction is still done by Laser Studio, with its profile.
"""
import json
import logging
import os
import threading
import time

from laser_common.files import atomic_write_text

try:
    import cv2
    from laser_common.camera.capture import CameraCapture, list_cameras
except ImportError:                                  # OpenCV absent : pas de caméra
    cv2 = CameraCapture = list_cameras = None

log = logging.getLogger("laser_compagnon.cameras")

CAMERAS_FILE = "cameras.json"
DEFAULT_SETTINGS = {"width": 1280, "height": 720, "fps": 10, "quality": 80}
LIMITS = {"width": (160, 3840), "height": (120, 2160), "fps": (1, 30), "quality": (30, 95)}
IDLE_STOP_SECONDS = 5.0
FRAME_TIMEOUT = 5.0                  # secondes d'attente d'une image fraîche (photo, flux)
WARMUP_FRAMES = 5                    # premières images jetées : exposition automatique pas encore réglée
MAX_VIEWERS = 4                      # flux MJPEG simultanés : chacun occupe un fil du serveur (server.THREADS)


class CameraError(Exception):
    """`code` (stable, translated by the client) and HTTP `status` for the API."""

    def __init__(self, code, message, status=409):
        super().__init__(message)
        self.code = code
        self.status = status


class CameraStream:
    """Shared capture of a camera: last JPEG image, numbered, and viewers of the stream."""

    def __init__(self, camera_id, index, settings, capture_factory):
        self.camera_id = camera_id
        self.index = index
        self.settings = settings
        self._factory = capture_factory
        self._cond = threading.Condition()
        self._jpeg = None
        self._seq = 0
        self._running = False
        self._stop = False
        self.viewers = 0
        self._last_used = time.monotonic()
        self.error = None

    def _ensure_running(self):
        with self._cond:
            self._last_used = time.monotonic()
            if self._running:
                return
            self._running, self._stop, self.error = True, False, None
        threading.Thread(target=self._run, name=f"camera-{self.camera_id}", daemon=True).start()

    def stop(self):
        """Ask the capture thread to stop."""
        with self._cond:
            self._stop = True
            self._cond.notify_all()

    def _run(self):
        settings = self.settings
        capture = self._factory(self.index, settings["width"], settings["height"])
        try:
            if not capture.open():
                self.error = "camera_unavailable"
                log.warning("Caméra %s : ouverture impossible", self.camera_id)
                return
            for _ in range(WARMUP_FRAMES):
                capture.read()
            period, failures = 1.0 / settings["fps"], 0
            while True:
                with self._cond:
                    idle = self.viewers == 0 and time.monotonic() - self._last_used > IDLE_STOP_SECONDS
                    if self._stop or idle:
                        return
                started = time.monotonic()
                ok, frame = capture.read()
                if not ok:
                    failures += 1
                    if failures >= 10:                       # caméra débranchée
                        self.error = "camera_unavailable"
                        log.warning("Caméra %s : plus d'image", self.camera_id)
                        return
                    time.sleep(0.1)
                    continue
                failures = 0
                ok, data = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, settings["quality"]])
                if ok:
                    with self._cond:
                        self._jpeg, self._seq = data.tobytes(), self._seq + 1
                        self._cond.notify_all()
                time.sleep(max(0.0, period - (time.monotonic() - started)))
        finally:
            capture.close()
            with self._cond:
                self._running = False
                self._cond.notify_all()

    def _next_frame(self, after):
        """First image numbered beyond `after`: (number, JPEG); CameraError if nothing comes."""
        deadline = time.monotonic() + FRAME_TIMEOUT
        with self._cond:
            while self._seq <= after:
                remaining = deadline - time.monotonic()
                if remaining <= 0 or (not self._running and self.error):
                    raise CameraError("camera_unavailable", f"pas d'image de la caméra {self.camera_id}", 503)
                self._cond.wait(remaining)
            return self._seq, self._jpeg

    def snapshot(self):
        """JPEG image taken after the request (never an old image).

        Returns:
            The JPEG bytes.
        """
        with self._cond:
            after = self._seq
        self._ensure_running()
        return self._next_frame(after)[1]

    def frames(self):
        """Successive JPEG images of the stream, as long as the viewer stays; a silent camera ends the stream.

        Yields:
            JPEG bytes of each new image, until the camera goes silent.
        """
        with self._cond:
            self.viewers += 1
            seq = self._seq
        try:
            while True:
                self._ensure_running()
                try:
                    seq, jpeg = self._next_frame(seq)
                except CameraError:
                    return
                yield jpeg
        finally:
            with self._cond:
                self.viewers -= 1
                self._last_used = time.monotonic()


class CameraManager:
    """`list_devices` and `capture_factory` can be replaced in the tests."""

    def __init__(self, data_dir, list_devices=None, capture_factory=None):
        self.path = os.path.join(data_dir, CAMERAS_FILE)
        os.makedirs(data_dir, mode=0o700, exist_ok=True)
        self._list_devices = list_devices or list_cameras
        self._factory = capture_factory or CameraCapture
        self._lock = threading.Lock()
        self._devices = None
        self._streams = {}
        self._settings = self._load()

    def available(self):
        """True if OpenCV is there.

        Returns:
            True if OpenCV is there.
        """
        return self._list_devices is not None and self._factory is not None

    def _check_available(self):
        if not self.available():
            raise CameraError("camera_unavailable", "OpenCV absent : pas de caméra sur ce Compagnon", 503)

    def _load(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            return {}

    def settings(self, camera_id):
        """Settings of a camera, defaults included.

        Args:
            camera_id: identifier of the camera.

        Returns:
            The dictionary of its settings.
        """
        return {**DEFAULT_SETTINGS, **self._settings.get(camera_id, {})}

    def cameras(self, refresh=False):
        """Detected cameras: [{id, name, settings}]. The detection opens each device: it is only redone (refresh) if
        no capture is running.

        Args:
            refresh: True detects the devices again, ignored while a capture is running.

        Returns:
            The list of dictionaries with "id", "name" and "settings".
        """
        self._check_available()
        with self._lock:
            busy = any(stream._running for stream in self._streams.values())
            if self._devices is None or (refresh and not busy):
                self._devices = {str(d.index): d for d in self._list_devices()}
            devices = dict(self._devices)
        return [{"id": cid, "name": d.name, "settings": self.settings(cid)} for cid, d in devices.items()]

    def stream(self, camera_id):
        """Capture of a camera, started if needed.

        Args:
            camera_id: identifier of the camera.

        Returns:
            Its `CameraStream`.

        Raises:
            CameraError: OpenCV is missing or unknown camera.
        """
        self._check_available()
        if self._devices is None:
            self.cameras()
        with self._lock:
            if camera_id not in self._devices:
                raise CameraError("camera_not_found", f"caméra inconnue : {camera_id}", 404)
            if camera_id not in self._streams:
                self._streams[camera_id] = CameraStream(camera_id, self._devices[camera_id].index,
                                                        self.settings(camera_id), self._factory)
            return self._streams[camera_id]

    def viewer_slot(self):
        """Refuse one more stream beyond MAX_VIEWERS (they occupy the threads of the server)."""
        if sum(stream.viewers for stream in self._streams.values()) >= MAX_VIEWERS:
            raise CameraError("too_many_viewers", f"déjà {MAX_VIEWERS} flux caméra en cours", 503)

    def update_settings(self, camera_id, **values):
        """Change resolution, frame rate or quality (bounds LIMITS); the capture starts again with the new settings.

        Args:
            camera_id: identifier of the camera.
            values: settings to change, keys of `LIMITS` ; None keeps the current value.

        Returns:
            The complete new settings.

        Raises:
            CameraError: unknown camera or value out of bounds.
        """
        stream = self.stream(camera_id)
        settings = self.settings(camera_id)
        for key, value in values.items():
            if value is None:
                continue
            low, high = LIMITS[key]
            if not isinstance(value, int) or isinstance(value, bool) or not low <= value <= high:
                raise CameraError("invalid_setting", f"{key} : entier de {low} à {high}", 400)
            settings[key] = value
        with self._lock:
            self._settings[camera_id] = settings
            atomic_write_text(self.path, json.dumps(self._settings, indent=1))
            stream.settings = settings
            stream.stop()                                  # repart avec les nouveaux réglages à la demande suivante
        return settings

    def shutdown(self):
        """Stop all captures."""
        for stream in list(self._streams.values()):
            stream.stop()
