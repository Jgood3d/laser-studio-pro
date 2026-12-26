"""Optical calibration (lens distortion) with a chessboard or AprilTags.

Produces a LensCalibration (intrinsic matrix + distortion coefficients) reusable as long as the lens does not
change.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from collections.abc import Sequence

import cv2
import numpy as np


@dataclass
class LensCalibration:
    """Result of an optical calibration."""
    camera_matrix: np.ndarray          # 3×3
    dist_coeffs: np.ndarray            # 1×N ou N×1
    image_size: tuple[int, int]        # (width, height) des images de calib
    reprojection_error: float = 0.0    # erreur RMS moyenne (px)
    # Cartes de remap précalculées (remplies au premier undistort)
    _map1: np.ndarray | None = field(default=None, repr=False)
    _map2: np.ndarray | None = field(default=None, repr=False)

    def to_dict(self) -> dict:
        """The calibration as a JSON serializable dictionary.

        Returns:
            The camera matrix, distortion coefficients, image size and reprojection error.
        """
        return {
            "camera_matrix": self.camera_matrix.tolist(),
            "dist_coeffs": self.dist_coeffs.reshape(-1).tolist(),
            "image_size": list(self.image_size),
            "reprojection_error": float(self.reprojection_error),
        }

    @classmethod
    def from_dict(cls, data: dict) -> LensCalibration:
        """Calibration read back from a to_dict() dictionary.

        Args:
            data: dictionary written by to_dict().

        Returns:
            The calibration.
        """
        return cls(
            camera_matrix=np.array(data["camera_matrix"], dtype=np.float64),
            dist_coeffs=np.array(data["dist_coeffs"], dtype=np.float64).reshape(-1, 1),
            image_size=tuple(data["image_size"]),
            reprojection_error=float(data.get("reprojection_error", 0.0)),
        )

    def _matrix_for(self, w: int, h: int) -> np.ndarray:
        """Camera matrix at size (w, h): calibrated at one resolution, used at another, it follows the scale (same
        field of view).

        Args:
            w: target width in pixels.
            h: target height in pixels.

        Returns:
            The 3×3 camera matrix at that size.
        """
        mtx = self.camera_matrix.copy()
        iw, ih = self.image_size
        if (w, h) != (iw, ih) and iw > 0 and ih > 0:
            mtx[0, :] *= w / iw
            mtx[1, :] *= h / ih
        return mtx

    def new_camera_matrix(self, size: tuple[int, int] | None = None) -> np.ndarray:
        """Matrix of the RECTIFIED camera (that of the images returned by `undistort`) at the requested size.

        Args:
            size: (width, height) in pixels, None for the calibration size.

        Returns:
            The 3×3 matrix of the rectified camera.
        """
        w, h = size or self.image_size
        new_mtx, _ = cv2.getOptimalNewCameraMatrix(self._matrix_for(w, h), self.dist_coeffs, (w, h), 1, (w, h))
        return new_mtx

    def ensure_maps(self, size: tuple[int, int] | None = None) -> None:
        """Prepare the remap tables for the requested size (or image_size).

        Args:
            size: (width, height) in pixels, None for the calibration size.
        """
        w, h = size or self.image_size
        if self._map1 is not None and self._map1.shape[:2] == (h, w):
            return
        mtx = self._matrix_for(w, h)
        new_mtx = self.new_camera_matrix((w, h))
        self._map1, self._map2 = cv2.initUndistortRectifyMap(
            mtx, self.dist_coeffs, None, new_mtx, (w, h), cv2.CV_16SC2
        )


def undistort(image: np.ndarray, calib: LensCalibration) -> np.ndarray:
    """Correct the distortion of a BGR or grayscale image.

    Args:
        image: BGR or grayscale image.
        calib: lens calibration of the camera.

    Returns:
        The rectified image, same size.
    """
    h, w = image.shape[:2]
    calib.ensure_maps((w, h))
    return cv2.remap(image, calib._map1, calib._map2, interpolation=cv2.INTER_LINEAR)


def _find_chessboard(
    gray: np.ndarray, pattern_size: tuple[int, int]
) -> np.ndarray | None:
    """Corners of a chessboard (pattern_size = inner columns × rows)."""
    flags = cv2.CALIB_CB_ADAPTIVE_THRESH | cv2.CALIB_CB_NORMALIZE_IMAGE
    found, corners = cv2.findChessboardCorners(gray, pattern_size, flags)
    if not found:
        return None
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)
    return cv2.cornerSubPix(gray, corners, (11, 11), (-1, -1), criteria)


def calibrate_lens_from_images(
    images: Sequence[np.ndarray],
    pattern_size: tuple[int, int] = (9, 6),
    square_size_mm: float = 25.0,
) -> LensCalibration:
    """Calibrate the lens from images of a printed chessboard.

    `pattern_size`: number of inner corners (columns, rows). `square_size_mm`: side of a square (mm) — only affects
    the relative scale of the extrinsics, not the intrinsic matrix.

    Raise ValueError if there are not enough usable views (< 4).

    Args:
        images: views of the chessboard, BGR or grayscale.
        pattern_size: inner corners (columns, rows).
        square_size_mm: side of a square in mm.

    Returns:
        The lens calibration.

    Raises:
        ValueError: no image, or fewer than 4 usable views.
    """
    if not images:
        raise ValueError("Aucune image fournie pour la calibration optique")

    objp = np.zeros((pattern_size[0] * pattern_size[1], 3), np.float32)
    objp[:, :2] = np.mgrid[0:pattern_size[0], 0:pattern_size[1]].T.reshape(-1, 2)
    objp *= square_size_mm

    obj_points: list[np.ndarray] = []
    img_points: list[np.ndarray] = []
    image_size: tuple[int, int] | None = None

    for img in images:
        if img.ndim == 3:
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        else:
            gray = img
        if image_size is None:
            image_size = (gray.shape[1], gray.shape[0])
        corners = _find_chessboard(gray, pattern_size)
        if corners is not None:
            obj_points.append(objp)
            img_points.append(corners)

    if len(obj_points) < 4:
        raise ValueError(
            f"Pas assez de vues de damier détectées ({len(obj_points)} < 4). "
            "Améliorez l'éclairage ou le contraste, et capturez sous des angles variés."
        )

    rms, camera_matrix, dist_coeffs, _, _ = cv2.calibrateCamera(
        obj_points, img_points, image_size, None, None
    )
    return LensCalibration(
        camera_matrix=camera_matrix,
        dist_coeffs=dist_coeffs,
        image_size=image_size,
        reprojection_error=float(rms),
    )


def generate_chessboard_image(
    pattern_size: tuple[int, int] = (9, 6),
    square_px: int = 80,
    margin_px: int = 40,
) -> np.ndarray:
    """Printable image of a chessboard (black/white) for the optical calibration.

    `pattern_size` = inner corners → the board has (cols+1) × (rows+1) squares.

    Args:
        pattern_size: inner corners (columns, rows).
        square_px: side of a square in pixels.
        margin_px: white margin around the board in pixels.

    Returns:
        The grayscale image of the board.
    """
    cols, rows = pattern_size[0] + 1, pattern_size[1] + 1
    w = cols * square_px + 2 * margin_px
    h = rows * square_px + 2 * margin_px
    img = np.full((h, w), 255, dtype=np.uint8)
    for r in range(rows):
        for c in range(cols):
            if (r + c) % 2 == 0:
                x0 = margin_px + c * square_px
                y0 = margin_px + r * square_px
                img[y0:y0 + square_px, x0:x0 + square_px] = 0
    return img
