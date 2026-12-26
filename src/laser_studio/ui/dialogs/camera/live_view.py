""""Live camera view" window (not modal): the image of the active camera, at the size of the window. The images come
from CameraLiveFeed (controllers/camera_live.py), started on opening and stopped on closing.
"""
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import QCheckBox, QDialog, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QVBoxLayout

from laser_studio.i18n import tr


class CameraLiveWindow(QDialog):
    """Window of the live camera view."""

    closed = pyqtSignal()
    undistort_toggled = pyqtSignal(bool)
    restart_requested = pyqtSignal()

    def __init__(self, camera_name, lens_available, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("camera.live.title").format(name=camera_name))
        self.setModal(False)
        self.resize(800, 560)
        self._pixmap = None

        self.image = QLabel(tr("camera.live.waiting"))
        self.image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image.setMinimumSize(320, 240)
        self.image.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self.image.setStyleSheet("background: #111; color: #aaa;")

        self.chk_undistort = QCheckBox(tr("camera.live.undistort"))
        self.chk_undistort.setEnabled(lens_available)
        self.chk_undistort.setToolTip(tr("camera.live.undistort_tip"))
        self.chk_undistort.toggled.connect(self.undistort_toggled)
        self.lbl_status = QLabel()
        self.btn_restart = QPushButton(tr("camera.live.restart"))
        self.btn_restart.clicked.connect(self.restart_requested)
        self.btn_restart.hide()

        bottom = QHBoxLayout()
        bottom.addWidget(self.chk_undistort)
        bottom.addStretch(1)
        bottom.addWidget(self.lbl_status)
        bottom.addWidget(self.btn_restart)
        layout = QVBoxLayout(self)
        layout.addWidget(self.image, stretch=1)
        layout.addLayout(bottom)

    def show_frame(self, image, fps):
        """Show an image and the frame rate.

        Args:
            image: QImage of the camera.
            fps: measured frames per second.
        """
        self._pixmap = QPixmap.fromImage(image)
        self.btn_restart.hide()
        self.lbl_status.setText(tr("camera.live.status").format(width=image.width(), height=image.height(),
                                                                fps=fps))
        self._fit()

    def show_error(self, message):
        """Show an error message and the restart button.

        Args:
            message: translated error message.
        """
        self._pixmap = None
        self.image.setText(message)
        self.lbl_status.clear()
        self.btn_restart.show()

    def _fit(self):
        if self._pixmap is not None:
            self.image.setPixmap(self._pixmap.scaled(self.image.size(), Qt.AspectRatioMode.KeepAspectRatio,
                                                     Qt.TransformationMode.SmoothTransformation))

    def resizeEvent(self, event):
        """Fit the image to the new size.

        Args:
            event: Qt resize event.
        """
        super().resizeEvent(event)
        self._fit()

    def done(self, result):            # fermeture (bouton, Échap) : la caméra doit s'arrêter
        """Close the window, emitting closed so that the camera stops.

        Args:
            result: Qt dialog result code.
        """
        self.closed.emit()
        super().done(result)
