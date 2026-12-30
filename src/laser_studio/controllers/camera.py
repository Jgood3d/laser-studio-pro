"""Camera controller: active profile, capture, calibration and overlay.

The pure logic lives in `laser_studio.camera.*`; here the calls, user messages and signals to the interface are
orchestrated.
"""
from __future__ import annotations

import json
from collections.abc import Callable

import numpy as np
from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QWidget

from laser_common.camera.capture import CameraDevice, list_cameras, CameraCapture
from laser_studio.compagnon.camera import split_remote_camera_id
from laser_studio.camera.lens_calibration import LensCalibration, undistort
from laser_studio.camera.storage import (
    CameraProfile,
    load_profile,
    save_profile,
)
from laser_studio.camera.workspace_alignment import (
    WorkspaceAlignment,
    camera_height_mm,
    warp_to_bed,
)
from laser_studio.i18n import tr
from laser_studio.core.preferences import app_preferences


class CameraController(QObject):
    """Camera state of the session + actions exposed to the UI.

    Signals:
        overlay_ready(image_bgr, bed_w, bed_h)  image already projected onto the bed
        status_changed(message)
        profile_changed()
    """

    overlay_ready = pyqtSignal(object, float, float)  # np.ndarray, bed_w, bed_h
    overlay_cleared = pyqtSignal()                    # remove the camera image from the vector editor
    overlay_opacity_changed = pyqtSignal(float)       # 0.05 … 1
    status_changed = pyqtSignal(str)
    profile_changed = pyqtSignal()

    SETTINGS_KEY = "camera/active_device_id"
    THICKNESS_KEY = "camera/overlay_thickness_mm"
    OFFSET_KEYS = ("camera/overlay_offset_x_mm", "camera/overlay_offset_y_mm")
    PRESETS_KEY = "camera/overlay_offset_presets"     # JSON: {"5": [x, y], …}, one correction per whole thickness

    def __init__(
        self,
        parent: QWidget,
        bed_size: Callable[[], tuple],
        *,
        px_per_mm: float = 5.0,
        dialogs=None,
        remote_cameras: Callable[[], list] = list,
        remote_capture: Callable | None = None,
        editor=None,
    ):
        """parent     : parent widget (and of the default dialog boxes)
        bed_size   : callable → (bed_w_mm, bed_h_mm)
        px_per_mm  : resolution of the generated overlay image
        dialogs    : UserDialogs (by default, those of `parent`)
        remote_cameras : callable → cameras of the Compagnons (CameraDevice), added to the local webcams
        remote_capture : callable(device_id) → capture of a Compagnon camera (same interface)
        editor     : VectorEditorController where to add the tags and their template (None: no editor)

        Args:
            parent: parent widget.
            bed_size: gives (width, height) of the bed in mm.
            px_per_mm: resolution of the overlay.
            dialogs: dialogs of the application, None for those of `parent`.
            remote_cameras: gives the cameras of the Compagnons.
            remote_capture: gives the capture of a Compagnon camera, or None.
            editor: vector editor controller, or None.
        """
        super().__init__(parent)
        self._parent = parent
        # Dialogs (UserDialogs): those of the window, or an object
        # that answers in place of the user in tests.
        if dialogs is None:
            from laser_studio.ui.user_dialogs import UserDialogs
            dialogs = UserDialogs(parent)
        self._dialogs = dialogs
        self._bed_size = bed_size
        self._remote_cameras = remote_cameras
        self._remote_capture = remote_capture
        self._px_per_mm = px_per_mm
        self._editor = editor
        self.last_overlay_status = ""             # message of the last background placed (thickness, corrected offset…)
        self._profile: CameraProfile | None = None
        self._load_active_profile()

    def add_targets_to_editor(self, targets, template: bool = False, negative: bool = False) -> bool:
        """Add to the vector editor, on the engraving layer and selected, the AprilTags to engrave or (`template`)
        their laying template: a frame of the size of the tag and its number, to mark with the laser on the bed.
        `negative`: engrave the outline of the tag (white cells and ring) and not its black cells. Return True if
        done.

        Args:
            targets: AprilTags to add.
            template: True for the laying template.
            negative: True to engrave the outline of the tags.

        Returns:
            True if done.
        """
        # Imported here: the vector importers module is only useful at this moment.
        from laser_studio.vector.importers import apriltag_template_to_objects, apriltags_to_objects

        title = tr("camera.template.title" if template else "camera.align_wizard.title")
        targets = list(targets)
        if not targets:
            self._dialogs.warning(title, tr("camera.align_wizard.bad_grid"))
            return False
        if self._editor is None:
            self._dialogs.warning(title, tr("camera.align_wizard.tags_unavailable"))
            return False
        if not self._editor.require_layers():
            return False
        layer = self._editor.layers.engrave_layer()
        if template:
            objects = apriltag_template_to_objects(targets, layer.id, bed_w_mm=self._bed_size()[0])
            done = tr("camera.template.added").format(n=len(targets), size=f"{targets[0].size_mm:g}",
                                                      layer=layer.name)
        else:
            objects = apriltags_to_objects(targets, layer.id, negative)
            done = tr("camera.align_wizard.tags_added_negative" if negative else "camera.align_wizard.tags_added")
            done = done.format(n=len(targets), layer=layer.name, size=f"{targets[0].size_mm:.0f}")
        if not objects:
            self._dialogs.warning(title, tr("camera.align_wizard.tags_unavailable"))
            return False
        self._editor.add_objects(objects, show=False, select=True)
        self._dialogs.info(title, done)
        return True

    # ------------------------------------------------------------------
    # Active profile
    # ------------------------------------------------------------------

    @property
    def profile(self) -> CameraProfile | None:
        """Profile of the active camera, or None."""
        return self._profile

    def _load_active_profile(self) -> None:
        device_id = str(app_preferences().get(self.SETTINGS_KEY, "") or "")
        if device_id:
            self._profile = load_profile(device_id)
        else:
            self._profile = None

    def set_active_device(self, device_id: str, display_name: str = "") -> CameraProfile:
        """Choose the active camera (creates an empty profile if needed).

        Args:
            device_id: identifier of the camera.
            display_name: name shown, empty for the identifier.

        Returns:
            The profile of the camera.
        """
        profile = load_profile(device_id)
        if profile is None:
            profile = CameraProfile(device_id=device_id, display_name=display_name or device_id)
            save_profile(profile)
        elif display_name and profile.display_name != display_name:
            profile.display_name = display_name         # profile created before the real names were known
            save_profile(profile)
        self._profile = profile
        app_preferences().set(self.SETTINGS_KEY, device_id)
        self.profile_changed.emit()
        self.status_changed.emit(tr("camera.status.active").format(name=profile.display_name))
        return profile

    def save_current_profile(self) -> None:
        """Save the active profile and emit profile_changed."""
        if self._profile is not None:
            save_profile(self._profile)
            self.profile_changed.emit()

    def list_devices(self) -> list[CameraDevice]:
        """Local webcams and cameras of the Compagnons.

        Returns:
            The camera devices.
        """
        return list_cameras() + list(self._remote_cameras())

    def open_capture(self):
        """Capture (not opened yet) of the camera of the active profile: local webcam, or camera of a Compagnon. The
        only place that chooses: the controller and the wizards (lens, alignment) go through here.

        Returns:
            The capture.
        """
        device_id = str(self._profile.device_id)
        if split_remote_camera_id(device_id) and self._remote_capture is not None:
            return self._remote_capture(device_id)
        index = int(device_id) if device_id.isdigit() else 0
        return CameraCapture(index, self._profile.preferred_width, self._profile.preferred_height)

    # ------------------------------------------------------------------
    # One-off capture
    # ------------------------------------------------------------------

    def capture_frame(self) -> np.ndarray | None:
        """Open the active camera, read a frame (average of 3), close.

        Returns:
            The BGR image, or None with a warning.
        """
        if self._profile is None:
            self._warn(tr("camera.err.no_device"))
            return None
        try:
            with self.open_capture() as cam:
                frame = cam.grab_average(3)
        except Exception as e:
            self._warn(tr("camera.err.capture").format(error=e))
            return None
        if frame is None:
            self._warn(tr("camera.err.capture").format(error="empty frame"))
            return None
        return frame

    # ------------------------------------------------------------------
    # Overlay
    # ------------------------------------------------------------------

    @property
    def overlay_thickness_mm(self) -> float:
        """Last material thickness (from the bed) used for the camera background; failing that, the height of the
        tags of the alignment (material on which they are engraved).
        """
        prefs = app_preferences()
        if prefs.get(self.THICKNESS_KEY) is not None:
            return max(0.0, prefs.get_float(self.THICKNESS_KEY, 0.0))
        alignment = self._profile.alignment if self._profile is not None else None
        return float(alignment.tag_height_mm) if alignment is not None else 0.0

    def set_overlay_thickness_mm(self, value: float) -> None:
        """Remember the material thickness (mm, never negative).

        Args:
            value: thickness in mm.
        """
        app_preferences().set(self.THICKNESS_KEY, max(0.0, float(value)))

    @property
    def overlay_offset_mm(self) -> tuple[float, float]:
        """Offset correction (X, Y in mm) applied to the camera background: the offset remaining after alignment and
        thickness correction; (0, 0) as long as none has been set.
        """
        prefs = app_preferences()
        return tuple(float(prefs.get_float(key, 0.0)) for key in self.OFFSET_KEYS)

    def set_overlay_offset_mm(self, x_mm: float, y_mm: float) -> None:
        """Remember the offset correction (mm).

        Args:
            x_mm: correction along X in mm.
            y_mm: correction along Y in mm.
        """
        prefs = app_preferences()
        for key, value in zip(self.OFFSET_KEYS, (x_mm, y_mm)):
            prefs.set(key, float(value))

    def overlay_summary(self) -> str:
        """Settings of the camera background on one line, to see them without opening the window: "5 mm · X +2.25 ·
        Y +1.7".

        Returns:
            The text.
        """
        thickness, (x, y) = self.overlay_thickness_mm, self.overlay_offset_mm
        if abs(x) < 1e-9 and abs(y) < 1e-9:
            return tr("camera.summary_none").format(t=f"{thickness:g}")
        return tr("camera.summary").format(t=f"{thickness:g}", x=f"{x:+g}", y=f"{y:+g}")

    def overlay_offset_presets(self) -> dict[int, tuple[float, float]]:
        """Offset corrections remembered per whole part thickness (mm): {5: (2.25, 1.7), …}.

        Returns:
            Offset (x, y) by thickness in mm.
        """
        raw = app_preferences().get(self.PRESETS_KEY)
        try:
            data = json.loads(raw) if raw else {}
            return {int(mm): (float(xy[0]), float(xy[1])) for mm, xy in data.items()}
        except (TypeError, ValueError, IndexError, AttributeError):
            return {}

    def set_overlay_offset_presets(self, presets: dict[int, tuple[float, float]]) -> None:
        """Remember the offset corrections per thickness.

        Args:
            presets: offset (x, y) in mm by thickness in mm.
        """
        data = {str(int(mm)): [float(x), float(y)] for mm, (x, y) in presets.items()}
        app_preferences().set(self.PRESETS_KEY, json.dumps(data, sort_keys=True))

    def refresh_overlay(self, thickness_mm: float | None = None,
                        offset_mm: tuple[float, float] | None = None) -> bool:
        """Capture → undistort → warp onto the bed → overlay_ready signal.

        `thickness_mm`: thickness of the material, measured from the bed, remembered for next time; None takes
        the last value. The top of the part is rectified at its height (no parallax); no effect if it equals the
        height of the tags.

        `offset_mm`: correction of the offset (X, Y in mm) remaining despite this, also remembered; None takes
        the last one. Return True if the image was emitted.

        Args:
            thickness_mm: thickness of the material in mm, None for the last one.
            offset_mm: correction (X, Y) in mm, None for the last one.

        Returns:
            True if the image was emitted.
        """
        if self._profile is None or not self._profile.is_ready:
            self._warn(tr("camera.err.not_ready"))
            return False
        frame = self.capture_frame()
        if frame is None:
            return False
        if thickness_mm is None:
            thickness_mm = self.overlay_thickness_mm
        else:
            self.set_overlay_thickness_mm(thickness_mm)
        if offset_mm is None:
            offset_mm = self.overlay_offset_mm
        else:
            self.set_overlay_offset_mm(*offset_mm)
        und = undistort(frame, self._profile.lens)
        bed_w, bed_h = self._bed_size()
        K = self._profile.lens.new_camera_matrix((und.shape[1], und.shape[0]))
        status = tr("camera.status.overlay_ok")
        try:
            warped = warp_to_bed(
                und, self._profile.alignment, bed_w, bed_h, px_per_mm=self._px_per_mm,
                thickness_mm=thickness_mm, camera_matrix=K, offset_mm=offset_mm,
            )
            if abs(thickness_mm - self._profile.alignment.tag_height_mm) > 1e-9:
                status = tr("camera.status.overlay_thickness").format(
                    t=f"{thickness_mm:g}",
                    h=f"{camera_height_mm(self._profile.alignment, K):.0f}",
                )
        except ValueError as e:
            # Camera pose not computable: the image is placed without correction, saying so.
            self._warn(tr("camera.err.thickness").format(error=e))
            warped = warp_to_bed(und, self._profile.alignment, bed_w, bed_h, px_per_mm=self._px_per_mm,
                                 offset_mm=offset_mm)
        if any(abs(v) > 1e-9 for v in offset_mm):
            status += " " + tr("camera.status.overlay_offset").format(x=f"{offset_mm[0]:g}", y=f"{offset_mm[1]:g}")
        self.last_overlay_status = status
        self.overlay_ready.emit(warped, bed_w, bed_h)
        self.status_changed.emit(status)
        return True

    def clear_overlay(self) -> None:
        """Remove the camera image from the vector editor."""
        self.overlay_cleared.emit()

    def set_overlay_opacity(self, value: float) -> None:
        """Emit the new opacity of the overlay.

        Args:
            value: new opacity.
        """
        self.overlay_opacity_changed.emit(float(value))

    def update_lens(self, lens: LensCalibration) -> None:
        """Set the lens calibration of the active profile and save it.

        Args:
            lens: lens calibration.
        """
        if self._profile is None:
            return
        self._profile.lens = lens
        self.save_current_profile()
        self.status_changed.emit(
            tr("camera.status.lens_ok").format(error=f"{lens.reprojection_error:.2f}")
        )

    def update_alignment(self, alignment: WorkspaceAlignment) -> None:
        """Set the workspace alignment of the active profile and save it.

        Args:
            alignment: workspace alignment.
        """
        if self._profile is None:
            return
        self._profile.alignment = alignment
        self.save_current_profile()
        self.status_changed.emit(
            tr("camera.status.align_ok").format(
                tags=len(alignment.used_tags),
                error=f"{alignment.reprojection_error_mm:.2f}",
            )
        )

    # ------------------------------------------------------------------
    # UI helpers
    # ------------------------------------------------------------------

    def _warn(self, message: str) -> None:
        self.status_changed.emit(message)
        self._dialogs.warning(tr("camera.dialog_title"), message)

    def status_summary(self) -> str:
        """One line summary of the camera: name, lens and alignment.

        Returns:
            The line of text.
        """
        if self._profile is None:
            return tr("camera.status.none")
        lens = tr("camera.status.yes") if self._profile.lens else tr("camera.status.no")
        align = tr("camera.status.yes") if self._profile.alignment else tr("camera.status.no")
        return tr("camera.status.summary").format(
            name=self._profile.display_name,
            lens=lens,
            align=align,
        )
