"""Raster image of a sheet of parts (keychain, coaster): a single canvas image for the whole sheet. The image of
each part is cropped, whitened outside its cut, rotated like its part placed by nesting then pasted into an image
of the size of the sheet (white does not burn): cuts and image come out of the same computation, they cannot
drift apart.

Without Qt (numpy, PIL). A part is an object carrying `base_contours`, `image_path`, `image_box` (x, y, width,
height in mm, Y upwards), `crop_px` and possibly `brightness` / `contrast`. Coordinates: mm, Y upwards, bottom
left corner of the sheet at (0, 0).
"""
import atexit
import math
import os
import shutil
import tempfile

import numpy as np
from PIL import Image, ImageChops

MAX_PPM = 20.0                    # résolution maximale de l'image composite (pixels / mm)
MIN_PPM = 4.0
MAX_PIXELS = 36_000_000           # garde-fou mémoire pour l'image composite

_TEMP_PATHS = []


class UnreadableImage(ValueError):
    """Image of a part unreadable or empty: `path` and `detail`."""

    def __init__(self, path, detail=""):
        super().__init__(f"{path}: {detail}")
        self.path = path
        self.detail = detail


def _cleanup_temp():
    for path in _TEMP_PATHS:
        try:
            if os.path.isdir(path):
                shutil.rmtree(path, ignore_errors=True)
            elif os.path.exists(path):
                os.remove(path)
        except OSError:
            pass


def register_temp(path):
    """Remember a temporary file or folder (composed image) to delete it on closing.

    Args:
        path: temporary file or folder.

    Returns:
        `path`.
    """
    if not _TEMP_PATHS:
        atexit.register(_cleanup_temp)
    _TEMP_PATHS.append(path)
    return path


def flatten_gray(path):
    """Grayscale image, transparency turned into white. Raise UnreadableImage.

    Args:
        path: image file.

    Returns:
        The "L" image.

    Raises:
        UnreadableImage: missing or unreadable file.
    """
    try:
        img = Image.open(path)
        if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
            img = img.convert("RGBA")
            img = Image.alpha_composite(Image.new("RGBA", img.size, (255, 255, 255, 255)), img)
        return img.convert("L")
    except Exception as e:                                   # fichier absent, illisible
        raise UnreadableImage(path, str(e)) from e


def is_raster(res):
    """The part is engraved in raster (image to compose).

    Args:
        res: generated part.

    Returns:
        True for a raster part.
    """
    return (getattr(res, "engrave", "") == "raster" and bool(getattr(res, "image_box", None))
            and bool(getattr(res, "image_path", "")))


def piece_image(res, ppm_target):
    """Raster image of ONE part, ready to place: cropped, whitened outside the cut, tones applied, brought back to
    `ppm_target` pixels / mm at most. Return (image, kx, ky) = pixels / mm of this image.

    Args:
        res: generated part.
        ppm_target: highest resolution in pixels per mm.

    Returns:
        (image, kx, ky).

    Raises:
        UnreadableImage: unreadable image or empty area.
    """
    from laser_studio.vector.image_masks import piece_mask

    img = flatten_gray(res.image_path)
    bright = int(getattr(res, "brightness", 0) or 0)
    contrast = int(getattr(res, "contrast", 0) or 0)
    if bright or contrast:
        from laser_studio.image.dithering import apply_tone
        img = apply_tone(img, bright, contrast)
    left, top, right, bottom = res.crop_px
    if right - left < 1 or bottom - top < 1:
        raise UnreadableImage(res.image_path, "zone vide")
    sheet = Image.new("L", (right - left, bottom - top), 255)
    sheet.paste(img, (-left, -top))
    arr = np.array(sheet)
    arr[piece_mask(res.base_contours, res.image_box, sheet.size) == 0] = 255
    sheet = Image.fromarray(arr, "L")
    bw, bh = res.image_box[2], res.image_box[3]
    k = sheet.width / max(bw, 1e-9)
    if ppm_target < k * 0.999:                               # on ne réduit qu'une fois, proprement (moyenne de zone)
        size = (max(1, int(round(bw * ppm_target))), max(1, int(round(bh * ppm_target))))
        sheet = sheet.resize(size, Image.Resampling.BOX)
    return sheet, sheet.width / max(bw, 1e-9), sheet.height / max(bh, 1e-9)


def placement_matrix(placement, shift):
    """3x3 matrix part (mm) -> sheet (mm) of a nesting placement (`angle`, `pivot`, `tx`, `ty`), shifted by -`shift`
    (readjustment of the sheet corner).

    Args:
        placement: nesting placement.
        shift: (x, y) of the sheet corner.

    Returns:
        The 3x3 matrix.
    """
    a = math.radians(placement.angle)
    c, s = math.cos(a), math.sin(a)
    cx, cy = placement.pivot
    rot = np.array([[c, -s], [s, c]])
    b = np.array([cx, cy]) - rot @ np.array([cx, cy]) + np.array([placement.tx, placement.ty]) - np.array(shift)
    mat = np.eye(3)
    mat[:2, :2] = rot
    mat[:2, 2] = b
    return mat


def _affine_out_to_src(mat, box, kx, ky, ppm, sheet_h_mm, u0, v0):
    """PIL coefficients (a, b, c, d, e, f): pixel of the output sub image -> pixel of the part image."""
    bx, by, bw, bh = box
    out_to_mm = np.array([[1.0 / ppm, 0.0, u0 / ppm], [0.0, -1.0 / ppm, sheet_h_mm - v0 / ppm], [0.0, 0.0, 1.0]])
    piece_to_src = np.array([[kx, 0.0, -bx * kx], [0.0, -ky, (by + bh) * ky], [0.0, 0.0, 1.0]])
    m = piece_to_src @ np.linalg.inv(mat) @ out_to_mm
    return (m[0, 0], m[0, 1], m[0, 2], m[1, 0], m[1, 1], m[1, 2])


def compose(jobs, width_mm, height_mm):
    """Composite image (L) of the sheet and its resolution (pixels / mm). `jobs`: [(original part, matrix)], the
    matrix being that of `placement_matrix`. Raise UnreadableImage.

    Args:
        jobs: [(part, matrix), …].
        width_mm: sheet width.
        height_mm: sheet height.

    Returns:
        (image, pixels per mm).

    Raises:
        UnreadableImage: unreadable part image.
    """
    ppm = 0.0
    for res, _ in jobs:
        ppm = max(ppm, (res.crop_px[2] - res.crop_px[0]) / max(res.image_box[2], 1e-9))
    ppm = max(MIN_PPM, min(MAX_PPM, ppm))
    ppm = max(MIN_PPM, min(ppm, math.sqrt(MAX_PIXELS / max(width_mm * height_mm, 1e-6))))
    sheet_w_px = max(1, int(math.ceil(width_mm * ppm)))
    sheet_h_px = max(1, int(math.ceil(height_mm * ppm)))
    sheet = Image.new("L", (sheet_w_px, sheet_h_px), 255)
    height_img_mm = sheet_h_px / ppm                         # hauteur réelle de l'image (arrondie au pixel)
    for res, mat in jobs:
        img, kx, ky = piece_image(res, ppm)
        bx, by, bw, bh = res.image_box
        corners = np.array([[bx, by, 1.0], [bx + bw, by, 1.0], [bx, by + bh, 1.0], [bx + bw, by + bh, 1.0]]).T
        placed = mat @ corners
        u_vals = placed[0] * ppm
        v_vals = (height_img_mm - placed[1]) * ppm
        u0, u1 = max(0, int(math.floor(u_vals.min())) - 1), min(sheet_w_px, int(math.ceil(u_vals.max())) + 1)
        v0, v1 = max(0, int(math.floor(v_vals.min())) - 1), min(sheet_h_px, int(math.ceil(v_vals.max())) + 1)
        if u1 <= u0 or v1 <= v0:
            continue
        coeffs = _affine_out_to_src(mat, res.image_box, kx, ky, ppm, height_img_mm, u0, v0)
        sub = img.transform((u1 - u0, v1 - v0), Image.Transform.AFFINE, coeffs,
                            resample=Image.Resampling.BILINEAR, fillcolor=255)
        region = sheet.crop((u0, v0, u1, v1))
        sheet.paste(ImageChops.darker(region, sub), (u0, v0))
    return sheet, ppm


def save_temp(image, name, prefix="lsp_planche_"):
    """Save the image in a temporary folder (deleted on closing); return its path.

    Args:
        image: PIL image.
        name: file name.
        prefix: prefix of the temporary folder.

    Returns:
        The file path.
    """
    folder = register_temp(tempfile.mkdtemp(prefix=prefix))
    path = os.path.join(folder, name)
    image.save(path)
    return path
