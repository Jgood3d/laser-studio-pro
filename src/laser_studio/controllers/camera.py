"""Contrôleur caméra : profil actif, capture, calibration et overlay.

La logique pure vit dans `laser_studio.camera.*` ; ici on orchestre les
appels, les messages utilisateur et les signaux vers l'interface.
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
    """État caméra de la session + actions exposées à l'UI.

    Signaux :
        overlay_ready(image_bgr, bed_w, bed_h)  image déjà projetée sur le lit
        status_changed(message)
        profile_changed()
    """

    overlay_ready = pyqtSignal(object, float, float)  # np.ndarray, bed_w, bed_h
    overlay_cleared = pyqtSignal()                    # retirer l'image de la caméra de l'éditeur vectoriel
    overlay_opacity_changed = pyqtSignal(float)       # 0,05 … 1
    status_changed = pyqtSignal(str)
    profile_changed = pyqtSignal()

    SETTINGS_KEY = "camera/active_device_id"
    THICKNESS_KEY = "camera/overlay_thickness_mm"
    OFFSET_KEYS = ("camera/overlay_offset_x_mm", "camera/overlay_offset_y_mm")
    PRESETS_KEY = "camera/overlay_offset_presets"     # JSON : {"5": [x, y], …}, une correction par épaisseur entière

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
        """
        parent     : widget parent (et des boîtes de dialogue par défaut)
        bed_size   : callable → (bed_w_mm, bed_h_mm)
        px_per_mm  : résolution de l'image d'overlay générée
        dialogs    : UserDialogs (par défaut, celles de `parent`)
        remote_cameras : callable → caméras des Compagnons (CameraDevice), ajoutées aux webcams locales
        remote_capture : callable(device_id) → capture d'une caméra d'un Compagnon (même interface)
        editor     : VectorEditorController où ajouter les tags et leur gabarit (None : pas d'éditeur)
        """
        super().__init__(parent)
        self._parent = parent
        # Boîtes de dialogue (UserDialogs) : celles de la fenêtre, ou un objet
        # qui répond à la place de l'utilisateur dans les tests.
        if dialogs is None:
            from laser_studio.ui.user_dialogs import UserDialogs
            dialogs = UserDialogs(parent)
        self._dialogs = dialogs
        self._bed_size = bed_size
        self._remote_cameras = remote_cameras
        self._remote_capture = remote_capture
        self._px_per_mm = px_per_mm
        self._editor = editor
        self.last_overlay_status = ""             # message du dernier fond posé (épaisseur, décalage corrigé…)
        self._profile: CameraProfile | None = None
        self._load_active_profile()

    def add_targets_to_editor(self, targets, template: bool = False, negative: bool = False) -> bool:
        """Ajoute à l'éditeur vectoriel, sur le calque de gravure et sélectionnés, les AprilTags à graver ou
        (`template`) leur gabarit de pose : un cadre de la taille du tag et son numéro, à marquer au laser sur
        le plateau. `negative` : graver le contour du tag (cases blanches et anneau) et non ses cases noires.
        Renvoie True si c'est fait."""
        # Importé ici : le module des importeurs vectoriels n'est utile qu'à ce moment.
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
    # Profil actif
    # ------------------------------------------------------------------

    @property
    def profile(self) -> CameraProfile | None:
        return self._profile

    def _load_active_profile(self) -> None:
        device_id = str(app_preferences().get(self.SETTINGS_KEY, "") or "")
        if device_id:
            self._profile = load_profile(device_id)
        else:
            self._profile = None

    def set_active_device(self, device_id: str, display_name: str = "") -> CameraProfile:
        """Choisit la caméra active (crée un profil vide si besoin)."""
        profile = load_profile(device_id)
        if profile is None:
            profile = CameraProfile(device_id=device_id, display_name=display_name or device_id)
            save_profile(profile)
        self._profile = profile
        app_preferences().set(self.SETTINGS_KEY, device_id)
        self.profile_changed.emit()
        self.status_changed.emit(tr("camera.status.active").format(name=profile.display_name))
        return profile

    def save_current_profile(self) -> None:
        if self._profile is not None:
            save_profile(self._profile)
            self.profile_changed.emit()

    def list_devices(self) -> list[CameraDevice]:
        return list_cameras() + list(self._remote_cameras())

    def open_capture(self):
        """Capture (pas encore ouverte) de la caméra du profil actif : webcam locale, ou caméra d'un Compagnon.
        Seul endroit qui choisit : le contrôleur et les assistants (objectif, alignement) passent par ici."""
        device_id = str(self._profile.device_id)
        if split_remote_camera_id(device_id) and self._remote_capture is not None:
            return self._remote_capture(device_id)
        index = int(device_id) if device_id.isdigit() else 0
        return CameraCapture(index, self._profile.preferred_width, self._profile.preferred_height)

    # ------------------------------------------------------------------
    # Capture ponctuelle
    # ------------------------------------------------------------------

    def capture_frame(self) -> np.ndarray | None:
        """Ouvre la caméra active, lit une frame (moyenne de 3), ferme."""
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
        """Dernière épaisseur de matière (depuis le plateau) utilisée pour le fond caméra ; à défaut, la hauteur
        des tags de l'alignement (matière sur laquelle ils sont gravés)."""
        prefs = app_preferences()
        if prefs.get(self.THICKNESS_KEY) is not None:
            return max(0.0, prefs.get_float(self.THICKNESS_KEY, 0.0))
        alignment = self._profile.alignment if self._profile is not None else None
        return float(alignment.tag_height_mm) if alignment is not None else 0.0

    def set_overlay_thickness_mm(self, value: float) -> None:
        app_preferences().set(self.THICKNESS_KEY, max(0.0, float(value)))

    @property
    def overlay_offset_mm(self) -> tuple[float, float]:
        """Correction du décalage (X, Y en mm) appliquée au fond caméra : le décalage qui reste après l'alignement
        et la correction d'épaisseur ; (0, 0) tant qu'on n'en a pas réglé."""
        prefs = app_preferences()
        return tuple(float(prefs.get_float(key, 0.0)) for key in self.OFFSET_KEYS)

    def set_overlay_offset_mm(self, x_mm: float, y_mm: float) -> None:
        prefs = app_preferences()
        for key, value in zip(self.OFFSET_KEYS, (x_mm, y_mm)):
            prefs.set(key, float(value))

    def overlay_summary(self) -> str:
        """Réglages du fond caméra en une ligne, pour les voir sans ouvrir la fenêtre : « 5 mm · X +2.25 · Y +1.7 »."""
        thickness, (x, y) = self.overlay_thickness_mm, self.overlay_offset_mm
        if abs(x) < 1e-9 and abs(y) < 1e-9:
            return tr("camera.summary_none").format(t=f"{thickness:g}")
        return tr("camera.summary").format(t=f"{thickness:g}", x=f"{x:+g}", y=f"{y:+g}")

    def overlay_offset_presets(self) -> dict[int, tuple[float, float]]:
        """Corrections du décalage mémorisées par épaisseur de pièce entière (mm) : {5: (2.25, 1.7), …}."""
        raw = app_preferences().get(self.PRESETS_KEY)
        try:
            data = json.loads(raw) if raw else {}
            return {int(mm): (float(xy[0]), float(xy[1])) for mm, xy in data.items()}
        except (TypeError, ValueError, IndexError, AttributeError):
            return {}

    def set_overlay_offset_presets(self, presets: dict[int, tuple[float, float]]) -> None:
        data = {str(int(mm)): [float(x), float(y)] for mm, (x, y) in presets.items()}
        app_preferences().set(self.PRESETS_KEY, json.dumps(data, sort_keys=True))

    def refresh_overlay(self, thickness_mm: float | None = None,
                        offset_mm: tuple[float, float] | None = None) -> bool:
        """Capture → undistort → warp sur le lit → signal overlay_ready.

        `thickness_mm` : épaisseur de la matière, mesurée depuis le plateau, mémorisée pour la fois suivante ;
        None reprend la dernière valeur. Le dessus de la pièce est redressé à sa hauteur (pas de parallaxe) ;
        sans effet si elle égale la hauteur des tags.

        `offset_mm` : correction du décalage (X, Y en mm) qui reste malgré cela, mémorisée aussi ; None reprend la
        dernière. Renvoie True si l'image a été émise.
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
            # Pose de la caméra non calculable : on pose l'image sans correction, en le disant.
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
        """Retire l'image de la caméra de l'éditeur vectoriel."""
        self.overlay_cleared.emit()

    def set_overlay_opacity(self, value: float) -> None:
        self.overlay_opacity_changed.emit(float(value))

    def update_lens(self, lens: LensCalibration) -> None:
        if self._profile is None:
            return
        self._profile.lens = lens
        self.save_current_profile()
        self.status_changed.emit(
            tr("camera.status.lens_ok").format(error=f"{lens.reprojection_error:.2f}")
        )

    def update_alignment(self, alignment: WorkspaceAlignment) -> None:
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
    # Helpers UI
    # ------------------------------------------------------------------

    def _warn(self, message: str) -> None:
        self.status_changed.emit(message)
        self._dialogs.warning(tr("camera.dialog_title"), message)

    def status_summary(self) -> str:
        if self._profile is None:
            return tr("camera.status.none")
        lens = tr("camera.status.yes") if self._profile.lens else tr("camera.status.no")
        align = tr("camera.status.yes") if self._profile.alignment else tr("camera.status.no")
        return tr("camera.status.summary").format(
            name=self._profile.display_name,
            lens=lens,
            align=align,
        )
