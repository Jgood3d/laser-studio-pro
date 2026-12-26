"""Relief engraving: from the image to the layer map — without Qt.

A GRBL diode laser has no motorized Z axis: it does not set the depth of a point, it removes at each pass about the
same thickness of material (which depends on speed, power and material). The relief is therefore made like 3D
printing in reverse, by layers: the grayscale image becomes a depth map cut into `levels` layers; pass number k
engraves all the points whose depth reaches at least k layers. A point of depth L is thus engraved L times.

This module holds the "pure" part (testable without interface):

* `resample`: image scaled to the engraving size (one value per engraving line and column);
* `to_levels`: grayscale image -> layer map (0 = intact surface);
* `parse_depths`, `to_levels_measured`: layer map from the depths measured on the matrix;
* `subject_mask`, `fit_mask`, `silhouette_outline`: the subject of an image on a smooth background (ignore the
  background; cut around the relief);
* `auto_points`, `stretch_levels`: black point and white point (stretch the contrast of the image);
* `pass_mask`: array of one pass, in the format of gcode.raster.raster_image_gcode (0 = engraved, 255 = intact);
* `staircase_levels`: test staircase (relief test matrix).
"""
import math
import re

import cv2
import numpy as np
from PIL import Image, ImageFilter

# Nombre de couches permis (profondeur maximale = nombre de couches x passes par couche).
LEVELS_RANGE = (2, 64)
# Bornes de la courbe de profondeur (gamma) : en dessous de 1 les creux s'adoucissent, au-dessus ils se creusent.
GAMMA_RANGE = (0.2, 5.0)
# Au-delà de ce nombre de pixels, l'image est refusée : un tel relief produirait un G-Code démesuré.
MAX_PIXELS = 16_000_000


def grid_size(w_mm, h_mm, lines_mm):
    """(columns, lines) of the engraving grid of a w_mm x h_mm image at `lines_mm` lines/mm: at least 1 x 1. Raise
    ValueError if a dimension or the resolution is zero or negative, or if the grid exceeds MAX_PIXELS.

    Args:
        w_mm: width in mm.
        h_mm: height in mm.
        lines_mm: lines per mm.

    Returns:
        (columns, lines).

    Raises:
        ValueError: non positive dimension or resolution, or grid too large.
    """
    if w_mm <= 0 or h_mm <= 0 or lines_mm <= 0:
        raise ValueError("dimensions ou résolution invalides")
    cols, rows = max(1, int(round(w_mm * lines_mm))), max(1, int(round(h_mm * lines_mm)))
    if cols * rows > MAX_PIXELS:
        raise ValueError("image trop grande pour cette résolution")
    return cols, rows


def resample(image, w_mm, h_mm, lines_mm):
    """`image` (PIL, grayscale) scaled to the engraving grid (grid_size): one value per engraved point. Reduction is
    done with a Lanczos filter, which keeps details without creating steps.

    Args:
        image: PIL image.
        w_mm: engraved width in mm.
        h_mm: engraved height in mm.
        lines_mm: lines per mm.

    Returns:
        The "L" image at grid size.
    """
    cols, rows = grid_size(w_mm, h_mm, lines_mm)
    gray = image.convert("L")
    if gray.size == (cols, rows):
        return gray
    return gray.resize((cols, rows), Image.Resampling.LANCZOS)


def to_levels(gray, levels, *, invert=False, gamma=1.0, smoothing_px=0.0):
    """Layer map of a grayscale image: uint8 array from 0 to `levels`.

    By default black is the deepest (as for an engraved image, where the laser burns black) and white stays at the
    surface; `invert` reverses (white is the deepest: height map of a hollow, of a mould). `gamma`: depth curve
    (depth ** gamma); `smoothing_px`: Gaussian blur (in pixels of the engraving grid) that softens the steps
    between layers.

    Args:
        gray: PIL image or uint8 array.
        levels: number of layers, brought back into `LEVELS_RANGE`.
        invert: white is the deepest.
        gamma: depth curve.
        smoothing_px: blur radius in pixels.

    Returns:
        The uint8 layer map.
    """
    levels = int(min(max(levels, LEVELS_RANGE[0]), LEVELS_RANGE[1]))
    image = gray if isinstance(gray, Image.Image) else Image.fromarray(np.asarray(gray, dtype=np.uint8), "L")
    image = image.convert("L")
    if smoothing_px > 0:
        image = image.filter(ImageFilter.GaussianBlur(smoothing_px))
    brightness = np.asarray(image, dtype=np.float64) / 255.0
    depth = brightness if invert else 1.0 - brightness
    depth = np.power(depth, min(max(float(gamma), GAMMA_RANGE[0]), GAMMA_RANGE[1]))
    return np.rint(depth * levels).astype(np.uint8)


def parse_depths(text):
    """Depths measured (mm) on the relief test matrix: the band of 1 pass, of 2 passes, etc. `text`: numbers separated
    by spaces, semicolons or newlines (the comma is a decimal comma: "0,05 0,11 0,16"). Return the increasing list,
    or None if the text is empty, unreadable, decreasing, has fewer than LEVELS_RANGE[0] values or more than
    LEVELS_RANGE[1].

    Args:
        text: depths typed by the user, None accepted.

    Returns:
        The list of depths in mm, or None.
    """
    parts = [part for part in re.split(r"[;\s]+", str(text or "").strip()) if part]
    try:
        depths = [float(part.replace(",", ".")) for part in parts]
    except ValueError:
        return None
    low, high = LEVELS_RANGE
    if not low <= len(depths) <= high or depths[0] <= 0 or any(b < a for a, b in zip(depths, depths[1:])):
        return None
    return depths


def to_levels_measured(gray, depths, *, invert=False, smoothing_px=0.0):
    """Like to_levels, but the wanted depth (from 0 to the last measure, black = the deepest) is converted into a
    number of passes from the depths really measured (parse_depths): a relief linear in millimetres, however the
    laser removes material. uint8 array from 0 to len(depths).

    Args:
        gray: PIL image or uint8 array.
        depths: increasing measured depths in mm.
        invert: white is the deepest.
        smoothing_px: blur radius in pixels.

    Returns:
        The uint8 pass map.
    """
    image = gray if isinstance(gray, Image.Image) else Image.fromarray(np.asarray(gray, dtype=np.uint8), "L")
    image = image.convert("L")
    if smoothing_px > 0:
        image = image.filter(ImageFilter.GaussianBlur(smoothing_px))
    brightness = np.asarray(image, dtype=np.float64) / 255.0
    wanted = (brightness if invert else 1.0 - brightness) * depths[-1]
    passes = np.interp(wanted, [0.0] + list(depths), np.arange(len(depths) + 1))
    return np.rint(passes).astype(np.uint8)


# Taille maximale (pixels du plus grand côté) à laquelle le sujet d'une image est cherché : assez fin pour un contour
# net, assez petit pour rester instantané.
SUBJECT_MAX_SIDE = 1000
# Écart type local (niveaux de gris, sur 255) au-delà duquel un point appartient au sujet.
SUBJECT_TEXTURE = 3.0


def subject_mask(gray, tolerance=12):
    """Mask (bool, True = the subject) of a grayscale image on a smooth background: the subject is what has detail
    (local standard deviation above SUBJECT_TEXTURE) or edges, which also works when the background is not uniform
    (black in the corners, gray gradient elsewhere, as on a depth map). The largest object is retained, its holes
    are filled. A subject without sharp edge, more than 98 % of the image, or an image without detail are decided
    by the difference (> `tolerance`) with the median value of the border. Same size as `gray`.

    Args:
        gray: PIL image or uint8 array.
        tolerance: gray difference with the border, for the fallback.

    Returns:
        The boolean mask.
    """
    arr = np.asarray(gray.convert("L") if isinstance(gray, Image.Image) else gray, dtype=np.uint8)
    height, width = arr.shape
    scale = min(1.0, SUBJECT_MAX_SIDE / max(height, width))
    small = cv2.resize(arr, (max(1, round(width * scale)), max(1, round(height * scale))),
                       interpolation=cv2.INTER_AREA) if scale < 1.0 else arr
    values = small.astype(np.float32)
    mean = cv2.blur(values, (9, 9))
    std = np.sqrt(np.maximum(cv2.blur(values * values, (9, 9)) - mean * mean, 0.0))
    detail = (std > SUBJECT_TEXTURE).astype(np.uint8)
    side = max(small.shape)
    close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * max(2, side // 80) + 1,) * 2)
    mask = _largest_filled(cv2.morphologyEx(detail, cv2.MORPH_CLOSE, close))
    # La fenêtre de 9 points déborde de 4 points autour du bord réel : on la rogne pour retrouver le contour.
    mask = cv2.erode(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    if mask.mean() < 0.02:                                     # pas de détail : écart au fond du pourtour
        border = np.concatenate([small[0, :], small[-1, :], small[:, 0], small[:, -1]])
        apart = (np.abs(small.astype(np.float64) - float(np.median(border))) > tolerance).astype(np.uint8)
        close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        mask = _largest_filled(cv2.morphologyEx(apart, cv2.MORPH_CLOSE, close))
    if mask.shape != arr.shape:
        mask = cv2.resize(mask, (width, height), interpolation=cv2.INTER_NEAREST)
    return mask.astype(bool)


def _largest_filled(mask):
    """Largest object of `mask` (uint8, 0 or 1), holes filled; array of zeros if there is nothing."""
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    filled = np.zeros_like(mask)
    if contours:
        cv2.drawContours(filled, [max(contours, key=cv2.contourArea)], -1, 1, thickness=cv2.FILLED)
    return filled


def fit_mask(mask, size, margin_px=0):
    """`mask` (bool) brought to the `size` (width, height) of the engraving map, then enlarged (or reduced if
    negative) by `margin_px` points: the subject and its margin, True where the relief must be engraved.

    Args:
        mask: boolean mask.
        size: (width, height) in points.
        margin_px: growth in points, negative to shrink.

    Returns:
        The boolean mask.
    """
    width, height = size
    fitted = cv2.resize(mask.astype(np.uint8), (width, height), interpolation=cv2.INTER_NEAREST)
    radius = int(round(abs(margin_px)))
    if radius:
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * radius + 1, 2 * radius + 1))
        fitted = cv2.dilate(fitted, kernel) if margin_px > 0 else cv2.erode(fitted, kernel)
    return fitted.astype(bool)


def auto_points(gray, mask=None, low=1.0, high=99.0):
    """Automatic (black point, white point): the values below which lie `low` % and `high` % of the points (of those
    of `mask` if given, otherwise of the whole image). A difference of at least 8 levels is guaranteed.

    Args:
        gray: PIL image or uint8 array.
        mask: points to measure, None for all.
        low: percentile of the black point.
        high: percentile of the white point.

    Returns:
        (black, white).
    """
    arr = np.asarray(gray.convert("L") if isinstance(gray, Image.Image) else gray, dtype=np.uint8)
    values = arr[mask] if mask is not None and mask.any() else arr.ravel()
    black = int(np.floor(np.percentile(values, low)))
    white = int(np.ceil(np.percentile(values, high)))
    if white - black < 8:
        black, white = max(0, min(black, 247)), max(black + 8, white)
    return black, min(white, 255)


def stretch_levels(gray, black, white):
    """Grayscale image whose values ≤ `black` become 0 (the deepest), those ≥ `white` 255 (the surface), the rest
    being spread between the two. PIL "L" image.

    Args:
        gray: PIL image.
        black: value mapped to 0.
        white: value mapped to 255.

    Returns:
        The "L" image.
    """
    image = gray.convert("L")
    if black <= 0 and white >= 255:
        return image
    arr = np.asarray(image, dtype=np.float64)
    stretched = np.clip((arr - black) / max(white - black, 1) * 255.0, 0.0, 255.0)
    return Image.fromarray(np.rint(stretched).astype(np.uint8), "L")


def silhouette_outline(gray, width_mm, height_mm, margin_mm=0.0, tolerance=12, max_side_px=1600):
    """Closed contour (points in mm, origin bottom left of the relief, Y upwards) of the subject of `gray` stretched
    over `width_mm` x `height_mm`, enlarged by `margin_mm`. The largest object is retained; the contour is
    simplified (deviation of 0.05 mm at most). None if the image is uniform (nothing to surround).

    Args:
        gray: PIL image of the relief.
        width_mm: width of the relief.
        height_mm: height of the relief.
        margin_mm: margin around the subject.
        tolerance: see `subject_mask`.
        max_side_px: working size limit.

    Returns:
        The closed list of points, or None.
    """
    image = gray.convert("L")
    scale = min(1.0, max_side_px / max(image.size))
    if scale < 1.0:
        image = image.resize((max(1, round(image.width * scale)), max(1, round(image.height * scale))),
                             Image.Resampling.LANCZOS)
    mask = subject_mask(image, tolerance).astype(np.uint8)
    if not mask.any():
        return None
    px_per_mm_x, px_per_mm_y = image.width / width_mm, image.height / height_mm
    pad = int(math.ceil(max(margin_mm, 0.0) * max(px_per_mm_x, px_per_mm_y))) + 2
    mask = cv2.copyMakeBorder(mask, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=0)
    if margin_mm > 0:
        radius = max(1, int(round(margin_mm * (px_per_mm_x + px_per_mm_y) / 2.0)))
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * radius + 1, 2 * radius + 1))
        mask = cv2.dilate(mask, kernel)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    biggest = max(contours, key=cv2.contourArea)
    epsilon = 0.05 * (px_per_mm_x + px_per_mm_y) / 2.0
    biggest = cv2.approxPolyDP(biggest, epsilon, True)[:, 0, :].astype(np.float64)
    xs = (biggest[:, 0] - pad + 0.5) / px_per_mm_x
    ys = height_mm - (biggest[:, 1] - pad + 0.5) / px_per_mm_y          # l'image a Y vers le bas
    points = list(zip(xs.tolist(), ys.tolist()))
    return points + [points[0]]


def max_level(level_map):
    """Deepest layer of `level_map` (0: nothing to engrave). This is the number of distinct passes: layers deeper than
    that have no point.

    Args:
        level_map: array of layer numbers.

    Returns:
        The highest layer number.
    """
    return int(level_map.max()) if level_map.size else 0


def pass_mask(level_map, number):
    """Array of pass `number` (1 = the widest) in the image engraving format: 0 for engraved points (depth >= number),
    255 for points left intact.

    Args:
        level_map: array of layer numbers.
        number: pass number, from 1.

    Returns:
        The uint8 array of 0 and 255.
    """
    return np.where(level_map >= number, 0, 255).astype(np.uint8)


def staircase_levels(cols, rows, steps):
    """Test staircase: `rows` x `cols` points, cut into `steps` vertical bands of the same width whose layer is 1, 2,
    ... steps from left to right. Engraved pass after pass (pass_mask), band k is engraved k times: the depth
    obtained after 1, 2, ... steps passes can be read on the material.

    Args:
        cols: number of columns.
        rows: number of rows.
        steps: number of bands.

    Returns:
        The uint8 array of layer numbers.
    """
    steps = max(1, int(steps))
    cols, rows = max(1, int(cols)), max(1, int(rows))
    band = np.minimum(steps, (np.arange(cols) * steps) // cols + 1).astype(np.uint8)
    return np.tile(band, (rows, 1))


def depth_preview(level_map, levels):
    """Grayscale image (PIL) of the layer map, for the preview: light = surface, dark = deep, with the whole gray
    range used so that each layer stands out.

    Args:
        level_map: array of layer numbers.
        levels: number of layers.

    Returns:
        The "L" image.
    """
    levels = max(1, int(levels))
    shade = 255 - np.rint(level_map.astype(np.float64) * 255.0 / levels)
    return Image.fromarray(shade.astype(np.uint8), "L")
