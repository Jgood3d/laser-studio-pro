"""Image raster d'une planche de pièces (porte-clés, dessous de verre) : une seule image du canevas pour toute la
planche. L'image de chaque pièce est recadrée, blanchie hors de sa découpe, tournée comme sa pièce posée par
l'imbrication puis collée dans une image de la taille de la planche (le blanc ne brûle pas) : découpes et image
sortent du même calcul, elles ne peuvent pas se décaler.

Sans Qt (numpy, PIL). Une pièce est un objet qui porte `base_contours`, `image_path`, `image_box` (x, y, largeur,
hauteur en mm, Y vers le haut), `crop_px` et éventuellement `brightness` / `contrast`. Repère : mm, Y vers le haut,
coin bas-gauche de la planche en (0, 0).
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
    """Image d'une pièce illisible ou vide : `path` et `detail`."""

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
    """Retient un fichier ou un dossier temporaire (image composée) pour le supprimer à la fermeture."""
    if not _TEMP_PATHS:
        atexit.register(_cleanup_temp)
    _TEMP_PATHS.append(path)
    return path


def flatten_gray(path):
    """Image en niveaux de gris, le transparent devenu blanc. Lève UnreadableImage."""
    try:
        img = Image.open(path)
        if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
            img = img.convert("RGBA")
            img = Image.alpha_composite(Image.new("RGBA", img.size, (255, 255, 255, 255)), img)
        return img.convert("L")
    except Exception as e:                                   # fichier absent, illisible
        raise UnreadableImage(path, str(e)) from e


def is_raster(res):
    """La pièce est gravée en raster (image à composer)."""
    return (getattr(res, "engrave", "") == "raster" and bool(getattr(res, "image_box", None))
            and bool(getattr(res, "image_path", "")))


def piece_image(res, ppm_target):
    """Image raster d'UNE pièce, prête à poser : recadrée, blanchie hors de la découpe, tons appliqués, ramenée à
    `ppm_target` pixels / mm au plus. Renvoie (image, kx, ky) = pixels / mm de cette image."""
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
    """Matrice 3x3 pièce (mm) -> planche (mm) d'un placement de l'imbrication (`angle`, `pivot`, `tx`, `ty`), décalé
    de -`shift` (recalage du coin de la planche)."""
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
    """Coefficients PIL (a, b, c, d, e, f) : pixel de la sous-image de sortie -> pixel de l'image de la pièce."""
    bx, by, bw, bh = box
    out_to_mm = np.array([[1.0 / ppm, 0.0, u0 / ppm], [0.0, -1.0 / ppm, sheet_h_mm - v0 / ppm], [0.0, 0.0, 1.0]])
    piece_to_src = np.array([[kx, 0.0, -bx * kx], [0.0, -ky, (by + bh) * ky], [0.0, 0.0, 1.0]])
    m = piece_to_src @ np.linalg.inv(mat) @ out_to_mm
    return (m[0, 0], m[0, 1], m[0, 2], m[1, 0], m[1, 1], m[1, 2])


def compose(jobs, width_mm, height_mm):
    """Image composite (L) de la planche et sa résolution (pixels / mm). `jobs` : [(pièce d'origine, matrice)], la
    matrice étant celle de `placement_matrix`. Lève UnreadableImage."""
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
    """Enregistre l'image dans un dossier temporaire (supprimé à la fermeture) ; renvoie son chemin."""
    folder = register_temp(tempfile.mkdtemp(prefix=prefix))
    path = os.path.join(folder, name)
    image.save(path)
    return path
