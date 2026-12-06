"""Guirlande / prénom : image gravée en RASTER (niveaux de gris, tramée ensuite au moment du job).

Module pur (numpy, PIL, OpenCV, pas de Qt). `compose_raster` assemble UNE image au format de l'ensemble de la
guirlande (coin bas-gauche = (0, 0), comme les objets vectoriels) : l'image de l'utilisateur recouvre chaque lettre
(ou chaque ligne), agrandie par `decor_zoom_pct`, et tout ce qui est hors des lettres (et de leurs trous) est blanc,
donc ne brûle pas. Le tramage est celui du RasterObject (`algo`) ou, s'il est vide, celui de l'onglet
« Graver une image » (matière, algorithme)."""
import math
from collections.abc import Sequence

import cv2
import numpy as np
from PIL import Image, ImageOps

from . import layout as gl

MIN_PPM = 4.0                 # pixels par mm
MAX_PPM = 20.0
MAX_PIXELS = 36_000_000
ART_KINDS = ("letter", "word")        # pièces qui reçoivent l'image (ni les pieds ni les socles plats)


def flatten_gray(path: str, invert: bool = False, brightness: int = 0, contrast: int = 0) -> Image.Image:
    """L'image en niveaux de gris ; transparent = blanc. Lève GarlandError('image_unreadable').
    `brightness` / `contrast` (−100…+100) : mêmes tons que ImageSettings, appliqués après l'inversion."""
    try:
        img = Image.open(path)
        if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
            img = img.convert("RGBA")
            img = Image.alpha_composite(Image.new("RGBA", img.size, (255, 255, 255, 255)), img)
        img = img.convert("L")
    except Exception as e:
        raise gl.GarlandError("image_unreadable", file=path, reason=str(e)) from e
    if invert:
        img = ImageOps.invert(img)
    if brightness or contrast:
        from laser_studio.plugin_api import dithering
        apply_tone = dithering.apply_tone
        img = apply_tone(img, brightness, contrast)
    return img


def _box(polys: Sequence[gl.Polygon]) -> tuple[float, float, float, float]:
    return gl.bounds_of(list(polys))


def _line_groups(boxes: list[tuple[float, float, float, float]]) -> list[list[int]]:
    """Regroupe les pièces par ligne : deux pièces dont les hauteurs se recouvrent (au moins un tiers de la plus
    basse) sont sur la même ligne."""
    order = sorted(range(len(boxes)), key=lambda i: -(boxes[i][1] + boxes[i][3]))
    groups: list[list[int]] = []
    spans: list[list[float]] = []
    for i in order:
        y0, y1 = boxes[i][1], boxes[i][3]
        for group, span in zip(groups, spans):
            overlap = min(y1, span[1]) - max(y0, span[0])
            if overlap > min(y1 - y0, span[1] - span[0]) / 3.0:
                group.append(i)
                span[0], span[1] = min(span[0], y0), max(span[1], y1)
                break
        else:
            groups.append([i])
            spans.append([y0, y1])
    return groups


def piece_mask(contours: Sequence[gl.Polygon], box: tuple[float, float, float, float], ppm: float,
               size: tuple[int, int]) -> np.ndarray:
    """Masque 255 = dans la matière (règle pair-impair : les trous restent vides), pour la zone `box` (mm, Y vers le
    haut) échantillonnée à `ppm`, en `size` = (largeur, hauteur) pixels."""
    w, h = size
    mask = np.zeros((h, w), np.uint8)
    for contour in contours:
        pts = np.array([[(x - box[0]) * ppm, (box[3] - y) * ppm] for x, y in contour], np.float64)
        one = np.zeros((h, w), np.uint8)
        # 4 bits de sous-pixel pour un bord net
        cv2.fillPoly(one, [np.round(pts * 16).astype(np.int32)], 255, lineType=cv2.LINE_8, shift=4)
        mask ^= one
    return mask


def choose_ppm(density_px_per_mm: float, width_mm: float, height_mm: float) -> float:
    """Résolution de l'image composée : celle de l'image de l'utilisateur, bornée."""
    ppm = max(MIN_PPM, min(MAX_PPM, density_px_per_mm or MAX_PPM))
    return min(ppm, math.sqrt(MAX_PIXELS / max(width_mm * height_mm, 1e-6)))


def compose_raster(result: gl.GarlandResult, path: str, zoom_pct: float = 100.0, scope: str = "letter",
                   dx_pct: float = 0.0, dy_pct: float = 0.0, margin_mm: float = 0.0, invert: bool = False,
                   ppm: float = 0.0, brightness: int = 0, contrast: int = 0) -> tuple[Image.Image, float, float] | None:
    """(image « L », largeur mm, hauteur mm) ou None s'il n'y a aucune pièce à décorer.

    scope « letter » : l'image recouvre chaque lettre ; « line » : elle recouvre toute la ligne (les lettres en
    montrent chacune leur morceau). `margin_mm` : l'image reste à cette distance du bord de la pièce.
    `brightness` / `contrast` (−100…+100) : tons de la gravure, appliqués à la source avant composition."""
    src = flatten_gray(path, invert, brightness=brightness, contrast=contrast)
    iw, ih = src.size
    if iw < 1 or ih < 1:
        raise gl.GarlandError("image_empty", file=path)
    pieces = [p for p in result.pieces if p.kind in ART_KINDS and p.cut]
    if not pieces:
        return None
    boxes = [_box(p.cut) for p in pieces]
    refs = list(boxes)
    if scope == "line":
        for group in _line_groups(boxes):
            union = (min(boxes[i][0] for i in group), min(boxes[i][1] for i in group),
                     max(boxes[i][2] for i in group), max(boxes[i][3] for i in group))
            for i in group:
                refs[i] = union

    zoom = zoom_pct / 100.0
    scales = []                                           # mm par pixel de l'image, par pièce
    for ref in refs:
        scales.append(zoom * max((ref[2] - ref[0]) / iw, (ref[3] - ref[1]) / ih))
    density = 1.0 / min(scales) if min(scales) > 0 else 0.0
    width, height = float(result.width), float(result.height)
    ppm = ppm if ppm > 0 else choose_ppm(density, width, height)
    full_w, full_h = max(1, int(round(width * ppm))), max(1, int(round(height * ppm)))
    canvas = np.full((full_h, full_w), 255, np.uint8)

    for piece, box, ref, scale in zip(pieces, boxes, refs, scales):
        # zone de la pièce, alignée sur la grille de pixels de l'ensemble
        px0, px1 = int(math.floor(box[0] * ppm)), int(math.ceil(box[2] * ppm))
        py0, py1 = int(math.floor((height - box[3]) * ppm)), int(math.ceil((height - box[1]) * ppm))
        px0, py0, px1, py1 = max(px0, 0), max(py0, 0), min(px1, full_w), min(py1, full_h)
        pw, ph = px1 - px0, py1 - py0
        if pw < 1 or ph < 1:
            continue
        zone = (px0 / ppm, height - py1 / ppm, px1 / ppm, height - py0 / ppm)       # mm, Y vers le haut
        cx = (ref[0] + ref[2]) / 2.0 + dx_pct / 100.0 * (ref[2] - ref[0])
        cy = (ref[1] + ref[3]) / 2.0 + dy_pct / 100.0 * (ref[3] - ref[1])
        # cadre de l'image, en mm, puis son intersection avec la zone de la pièce
        fx0, fx1 = cx - iw * scale / 2.0, cx + iw * scale / 2.0
        fy0, fy1 = cy - ih * scale / 2.0, cy + ih * scale / 2.0
        ix0, ix1 = max(zone[0], fx0), min(zone[2], fx1)
        iy0, iy1 = max(zone[1], fy0), min(zone[3], fy1)
        if ix1 - ix0 <= 0 or iy1 - iy0 <= 0:
            continue
        patch = np.full((ph, pw), 255, np.uint8)
        dest = (int(round((ix0 - zone[0]) * ppm)), int(round((zone[3] - iy1) * ppm)),
                int(round((ix1 - zone[0]) * ppm)), int(round((zone[3] - iy0) * ppm)))
        dw, dh = dest[2] - dest[0], dest[3] - dest[1]
        if dw >= 1 and dh >= 1:
            source = ((ix0 - fx0) / scale, (fy1 - iy1) / scale, (ix1 - fx0) / scale, (fy1 - iy0) / scale)
            part = src.resize((dw, dh), Image.Resampling.LANCZOS, box=source)
            patch[dest[1]:dest[3], dest[0]:dest[2]] = np.asarray(part)[:ph - dest[1], :pw - dest[0]]
        mask = piece_mask(piece.cut, zone, ppm, (pw, ph))
        if margin_mm > 0:
            k = max(1, int(round(margin_mm * ppm)))
            padded = cv2.copyMakeBorder(mask, k, k, k, k, cv2.BORDER_CONSTANT, value=0)    # le bord de la zone compte
            padded = cv2.erode(padded, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * k + 1, 2 * k + 1)))
            mask = padded[k:-k, k:-k]
        patch[mask == 0] = 255
        # deux pièces voisines partagent parfois une colonne de pixels : on ne garde que le plus sombre (gravé)
        region = canvas[py0:py1, px0:px1]
        np.minimum(region, patch, out=region)
    return Image.fromarray(canvas, "L"), width, height


def piece_rasters(result: gl.GarlandResult, image: Image.Image, width_mm: float, height_mm: float) -> dict:
    """Image de chaque pièce décorée, découpée dans l'image composée (compose_raster) : {indice de la pièce dans
    result.pieces: (gris, masque, x mm, y mm, largeur mm, hauteur mm)}, (x, y) = coin bas-gauche de la zone dans le
    repère de l'ensemble. Le masque (255 = dans la pièce, trous exclus) évite que le tramage déborde de la pièce.
    Chaque image suit ensuite sa pièce (models.vector_objects.RasterObject)."""
    full = np.asarray(image, dtype=np.uint8)
    full_h, full_w = full.shape
    ppm = full_w / max(width_mm, 1e-6)
    out = {}
    for index, piece in enumerate(result.pieces):
        if piece.kind not in ART_KINDS or not piece.cut:
            continue
        box = _box(piece.cut)
        px0, px1 = int(math.floor(box[0] * ppm)), int(math.ceil(box[2] * ppm))
        py0, py1 = int(math.floor((height_mm - box[3]) * ppm)), int(math.ceil((height_mm - box[1]) * ppm))
        px0, py0, px1, py1 = max(px0, 0), max(py0, 0), min(px1, full_w), min(py1, full_h)
        pw, ph = px1 - px0, py1 - py0
        if pw < 1 or ph < 1:
            continue
        zone = (px0 / ppm, height_mm - py1 / ppm, px1 / ppm, height_mm - py0 / ppm)
        gray = full[py0:py1, px0:px1].copy()
        mask = piece_mask(piece.cut, zone, ppm, (pw, ph))
        gray[mask == 0] = 255
        if not (gray < 255).any():
            continue                    # rien à graver dans cette pièce (image hors de la lettre)
        out[index] = (gray, mask, zone[0], zone[1], pw / ppm, ph / ppm)
    return out
