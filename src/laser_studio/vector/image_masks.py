"""Masques d'image communs aux outils de plaques (porte-clés, dessous de verre, guirlande) et à la pose d'une image
raster liée à ses pièces : sans Qt (OpenCV, numpy). Mm, Y vers le haut, comme les contours des pièces."""
from __future__ import annotations

import re

import cv2
import numpy as np

Point = tuple[float, float]
Polygon = list[Point]


def object_mask(rgba: np.ndarray, invert: bool = False, binary_fn=None, threshold: int = 0) -> np.ndarray:
    """Masque de l'objet (255 = objet) : canal alpha s'il y a de la transparence, sinon contraste avec le fond.

    Sans alpha, `binary_fn(gris)` (le seuillage de l'onglet PNG -> SVG) donne le masque si elle est fournie ;
    sinon Otsu (ou `threshold`, 1-254, s'il est donné), et le fond est le côté majoritaire sur le bord de l'image
    (un logo clair sur fond sombre marche donc aussi). `invert` retourne le résultat."""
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
    """Polygones fermés (M x y L x y … Z) d'un SVG produit par `image.vectorize` (coordonnées en mm, Y vers le bas).
    Les tracés ouverts (ligne centrale) sont ignorés : une gravure en remplissage ne les remplirait pas."""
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
    """Masque de la matière (255 = dans la pièce, 0 = dehors ou dans le trou d'anneau), aux dimensions `size`
    (largeur, hauteur en pixels) de l'image à graver. `contours` : la découpe, en mm, Y vers le haut (remplissage
    pair-impair : un contour dans un autre est un trou) ; `box` : x, y, largeur, hauteur (mm) de l'image dans la
    même pièce. Sert à ne pas graver l'image en dehors de la découpe."""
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
