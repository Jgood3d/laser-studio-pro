"""Image masks common to the plate tools (keychain, coaster, garland) and to the placing of a raster image bound to
its parts: without Qt (OpenCV, numpy). Mm, Y upwards, like the contours of the parts.
"""
from __future__ import annotations

import re

import cv2
import numpy as np

Point = tuple[float, float]
Polygon = list[Point]


def object_mask(rgba: np.ndarray, invert: bool = False, binary_fn=None, threshold: int = 0) -> np.ndarray:
    """Mask of the object (255 = object): alpha channel if there is transparency, otherwise contrast with the
    background.

    Without alpha, `binary_fn(gray)` (the thresholding of the PNG -> SVG tab) gives the mask if provided;
    otherwise Otsu (or `threshold`, 1-254, if given), and the background is the majority side on the edge of the
    image (a light logo on a dark background therefore works too). `invert` flips the result.

    Args:
        rgba: RGBA image array.
        invert: flip the mask.
        binary_fn: thresholding function of a gray image, or None.
        threshold: 1 to 254, 0 for Otsu.

    Returns:
        The uint8 mask, 255 = object.
    """
    alpha = rgba[:, :, 3]
    if (alpha < 250).mean() > 0.01:
        mask = np.where(alpha >= 128, 255, 0).astype(np.uint8)
    else:
        gray = cv2.cvtColor(rgba[:, :, :3], cv2.COLOR_RGB2GRAY)
        if binary_fn is not None:
            mask = binary_fn(gray).astype(np.uint8)
        else:
            if threshold > 0:
                _, bw = cv2.threshold(gray, int(threshold), 255, cv2.THRESH_BINARY)
            else:
                _, bw = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            border = np.concatenate([bw[0, :], bw[-1, :], bw[:, 0], bw[:, -1]])
            background = 255 if (border == 255).mean() >= 0.5 else 0
            mask = np.where(bw != background, 255, 0).astype(np.uint8)
    return cv2.bitwise_not(mask) if invert else mask


_NUM = re.compile(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?")


def svg_closed_polygons(svg_text: str) -> list[Polygon]:
    """Closed polygons (M x y L x y … Z) of an SVG produced by `image.vectorize` (coordinates in mm, Y downwards).
    Open paths (centerline) are ignored: a filled engraving would not fill them.

    Args:
        svg_text: SVG document.

    Returns:
        The closed polygons.
    """
    polys: list[Polygon] = []
    for d in re.findall(r'\sd="([^"]+)"', svg_text):
        for sub in re.split(r"(?=M)", d):
            if "Z" not in sub and "z" not in sub:
                continue
            nums = [float(v) for v in _NUM.findall(sub)]
            pts = list(zip(nums[0::2], nums[1::2]))
            if len(pts) >= 3:
                polys.append(pts)
    return polys


def piece_mask(contours: list[Polygon], box: tuple[float, float, float, float], size: tuple[int, int]) -> np.ndarray:
    """Mask of the material (255 = inside the part, 0 = outside or in the ring hole), at the `size` dimensions
    (width, height in pixels) of the image to engrave. `contours`: the cut, in mm, Y upwards (even-odd fill: a
    contour inside another is a hole); `box`: x, y, width, height (mm) of the image in the same part. Used to not
    engrave the image outside the cut.

    Args:
        contours: cut contours in mm.
        box: (x, y, width, height) of the image in mm.
        size: (width, height) in pixels.

    Returns:
        The uint8 mask, 255 = material.
    """
    w_px, h_px = size
    bx, by, bw, bh = box
    kx, ky = w_px / max(bw, 1e-9), h_px / max(bh, 1e-9)
    mask = np.zeros((h_px, w_px), np.uint8)
    for poly in contours:
        pts = np.array([[(x - bx) * kx, (by + bh - y) * ky] for x, y in poly], np.float64)
        layer = np.zeros_like(mask)
        cv2.fillPoly(layer, [np.round(pts).astype(np.int32)], 1)
        mask ^= layer
    return np.where(mask > 0, 255, 0).astype(np.uint8)
