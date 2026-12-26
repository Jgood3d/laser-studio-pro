"""Garland / name: image engraved as RASTER (grayscale, dithered later at job time).

Pure module (numpy, PIL, OpenCV, no Qt). `compose_raster` assembles ONE image in the format of the whole garland
(bottom left corner = (0, 0), like the vector objects): the image of the user covers each letter (or each line),
enlarged by `decor_zoom_pct`, and everything outside the letters (and their holes) is white, so it does not burn.
The dithering is that of the RasterObject (`algo`) or, if empty, the last chosen one.
"""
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
    """The image in grayscale; transparent = white. Raises GarlandError('image_unreadable'). `brightness` /
    `contrast` (−100…+100): same tones as ImageSettings, applied after the inversion.

    Args:
        path: image file.
        invert: negative image.
        brightness: -100..100.
        contrast: -100..100.

    Returns:
        The grayscale `PIL.Image`.

    Raises:
        GarlandError: image_unreadable.
    """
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
    """Group the parts per line: two parts whose heights overlap (at least a third of the lower one) are on the same
    line.

    Args:
        boxes: (x0, y0, x1, y1) of each part in mm, Y up.

    Returns:
        For each line, top first, the list of part indices.
    """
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
    """Mask 255 = in the material (even-odd rule: the holes stay empty), for the zone `box` (mm, Y up) sampled at
    `ppm`, in `size` = (width, height) pixels.

    Args:
        contours: closed contours in mm.
        box: (x0, y0, x1, y1) of the zone in mm, Y up.
        ppm: pixels per mm.
        size: (width, height) in pixels.

    Returns:
        The uint8 mask, rows from the top.
    """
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
    """Resolution of the composed image: that of the user's image, bounded.

    Args:
        density_px_per_mm: density of the user's image, 0 if unknown.
        width_mm: width of the composed image.
        height_mm: height of the composed image.

    Returns:
        The resolution in pixels per mm.
    """
    ppm = max(MIN_PPM, min(MAX_PPM, density_px_per_mm or MAX_PPM))
    return min(ppm, math.sqrt(MAX_PIXELS / max(width_mm * height_mm, 1e-6)))


def compose_raster(result: gl.GarlandResult, path: str, zoom_pct: float = 100.0, scope: str = "letter",
                   dx_pct: float = 0.0, dy_pct: float = 0.0, margin_mm: float = 0.0, invert: bool = False,
                   ppm: float = 0.0, brightness: int = 0, contrast: int = 0) -> tuple[Image.Image, float, float] | None:
    """(image "L", width mm, height mm) or None if there is no part to decorate.

    scope "letter": the image covers each letter; "line": it covers the whole line (the letters each show their
    piece of it). `margin_mm`: the image stays at this distance from the edge of the part. `brightness` /
    `contrast` (−100…+100): tones of the engraving, applied to the source before composition.

    Args:
        result: `GarlandResult`.
        path: image file.
        zoom_pct: enlargement of the image, 100 just covers the zone.
        scope: "letter" or "line".
        dx_pct: horizontal shift, percent of the covered zone.
        dy_pct: vertical shift, percent of the covered zone.
        margin_mm: distance kept from the edge of the parts.
        invert: negative image.
        ppm: pixels per mm, 0 or less for that of the image.
        brightness: -100..100.
        contrast: -100..100.

    Returns:
        The tuple (`PIL.Image` mode L, width in mm, height in mm), or None.

    Raises:
        GarlandError: unreadable or empty image.
    """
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
    """Image of each decorated part, cut from the composed image (compose_raster): {index of the part in
    result.pieces: (gray, mask, x mm, y mm, width mm, height mm)}, (x, y) = bottom left corner of the zone in the
    reference of the whole. The mask (255 = in the part, holes excluded) prevents the dithering from spilling out
    of the part. Each image then follows its part (models.vector_objects.RasterObject).

    Args:
        result: `GarlandResult`.
        image: image composed by `compose_raster`.
        width_mm: its width in mm.
        height_mm: its height in mm.

    Returns:
        A dictionary {index of the part: (gray, mask, x, y, width, height)}, position and size in mm;
        parts with nothing to engrave are absent.
    """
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
