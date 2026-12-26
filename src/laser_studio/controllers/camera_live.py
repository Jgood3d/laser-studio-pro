"""Live view of the active camera (webcam of the computer or camera of a Compagnon): the images are read in a thread
(a Compagnon camera needs one HTTPS request per image) and handed to the view through the frame_ready signal. The
camera is opened at start and closed at stop: nothing runs when the window is closed.
"""
import threading
import time

import cv2
from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtGui import QImage

from laser_studio.camera.lens_calibration import undistort
from laser_studio.core.debug_log import get_logger
from laser_studio.i18n import tr

log = get_logger()

FRAME_INTERVAL = 0.1        # 10 images par seconde au plus (une webcam locale) ; un Compagnon en donne moins


def bgr_to_qimage(frame):
    """BGR (OpenCV) image as a QImage independent of the numpy array.

    Args:
        frame: BGR array of the camera.

    Returns:
        A copy as an RGB `QImage`.
    """
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    h, w, ch = rgb.shape
    return QImage(rgb.data, w, h, ch * w, QImage.Format.Format_RGB888).copy()


class CameraLiveFeed(QObject):
    """Live images of the active camera, read in a thread (see the module)."""

    frame_ready = pyqtSignal(QImage, float)     # image, images par seconde
    failed = pyqtSignal(str)

    def __init__(self, camera, parent=None):
        """`camera`: CameraController (camera of the active profile, lens correction).

        Args:
            camera: camera controller.
            parent: Qt parent.
        """
        super().__init__(parent)
        self.camera = camera
        self.undistort = False
        self._stop = None

    @property
    def lens_available(self):
        """True if the active camera has a lens calibration."""
        profile = self.camera.profile
        return bool(profile and profile.lens)

    @property
    def camera_name(self):
        """Displayed name of the active camera ("" without profile)."""
        profile = self.camera.profile
        return (profile.display_name or profile.device_id) if profile else ""

    def start(self):
        """Open the camera and start reading images; emits failed without camera."""
        self.stop()
        if self.camera.profile is None:
            self.failed.emit(tr("camera.err.no_device"))
            return
        self._stop = threading.Event()
        threading.Thread(target=self._run, args=(self.camera.open_capture(), self._stop), name="camera-direct",
                         daemon=True).start()

    def stop(self):
        """Stop reading images."""
        if self._stop is not None:
            self._stop.set()
            self._stop = None

    def _run(self, capture, stop):
        try:
            if not capture.open():
                self.failed.emit(tr("camera.live.open_failed").format(name=self.camera_name))
                return
            last = time.monotonic()
            while not stop.is_set():
                ok, frame = capture.read()
                if not ok:
                    self.failed.emit(tr("camera.live.read_failed"))
                    return
                lens = self.camera.profile.lens if self.camera.profile else None
                if self.undistort and lens is not None:
                    frame = undistort(frame, lens)
                now = time.monotonic()
                fps = 1.0 / max(now - last, 1e-3)
                last = now
                if not stop.is_set():
                    self.frame_ready.emit(bgr_to_qimage(frame), fps)
                stop.wait(max(0.0, FRAME_INTERVAL - (time.monotonic() - now)))
        except Exception as e:
            log.warning("Vue caméra : lecture impossible", exc_info=True)
            self.failed.emit(tr("camera.err.capture").format(error=e))
        finally:
            capture.close()
