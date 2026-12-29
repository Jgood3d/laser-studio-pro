"""Raster images bound to their parts: engraving of each image in its place (position, rotation, mirror), without Qt.

A raster object (models/vector_objects.RasterObject) holds a grayscale image (255 = white, intact) and a mask (the
part: outside the mask, nothing is engraved). At job time, `RasterItem` gives its place on the bed as an affine
transformation; `render_item` resamples the image on the grid of the bed (at the engraving resolution), dithers it,
and `raster_objects_gcode` writes its G-Code with the image engraving engine (gcode.raster.raster_image_gcode:
scanning, overscan, back and forth).

    item = RasterItem(gray, alpha, w_mm, h_mm, affine=(m11, m12, m21, m22, dx, dy))
    arr, x_mm, y_mm, w_mm, h_mm = render_item(item, lines_mm=10.0, algo="Floyd-Steinberg")

Coordinates: mm, origin at the bottom left, Y upwards. `affine` takes a point from the LOCAL coordinates of the
object (x to the right, y DOWNWARDS, the image spanning x from 0 to w and y from -h to 0, like a shape of the
drawing) to the coordinates of the bed: x' = m11 x + m21 y + dx; y' = m12 x + m22 y + dy (QTransform).
"""
import base64
import dataclasses
import io
import math
from dataclasses import dataclass
from collections.abc import Sequence

import cv2
import numpy as np
from PIL import Image

from laser_studio.core.constants import ORIGIN_BOTTOM_LEFT
from laser_studio.gcode.raster import GRAYSCALE_ALGO, image_overscan_margin, image_scan_angle, raster_image_gcode
from laser_studio.gcode.scan_frame import rotate_to_scan
from laser_studio.image.dithering import THRESHOLD, apply_error_diffusion, apply_settings

MASK_LEVEL = 128            # alpha at least equal: inside the part
MAX_OUTPUT_PIXELS = 40_000_000
EPSILON = 1e-6


class RasterObjectError(ValueError):
    """Raster object image unreadable or too large."""


# -- image <-> text (project saving)

def encode_image(gray: np.ndarray, alpha: np.ndarray | None = None) -> str:
    """Base64 PNG ("LA" mode) of the image `gray` (uint8) and its mask `alpha` (255 = inside the part).

    Args:
        gray: 2D uint8 image.
        alpha: mask of the same size, None for fully opaque.

    Returns:
        The Base64 text.

    Raises:
        RasterObjectError: empty or non 2D image, or sizes differ.
    """
    gray = np.asarray(gray, dtype=np.uint8)
    if gray.ndim != 2 or gray.size == 0:
        raise RasterObjectError("image vide ou non plane")
    if alpha is None:
        alpha = np.full(gray.shape, 255, np.uint8)
    alpha = np.asarray(alpha, dtype=np.uint8)
    if alpha.shape != gray.shape:
        raise RasterObjectError("masque et image de tailles différentes")
    image = Image.fromarray(np.dstack([gray, alpha]), "LA")
    buffer = io.BytesIO()
    # Lightly compressed: 5 times faster, for a project hardly bigger (12 Mpx photo: 9.8 MB instead of 8.8).
    image.save(buffer, format="PNG", compress_level=2)
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def decode_image(text: str) -> tuple[np.ndarray, np.ndarray]:
    """uint8 (gray, mask) of an image saved by encode_image.

    Args:
        text: Base64 PNG.

    Returns:
        (gray, mask) arrays.

    Raises:
        RasterObjectError: the image is unreadable.
    """
    try:
        image = Image.open(io.BytesIO(base64.b64decode(text))).convert("LA")
    except Exception as e:
        raise RasterObjectError(f"image illisible : {e}") from e
    both = np.asarray(image, dtype=np.uint8)
    return both[:, :, 0].copy(), both[:, :, 1].copy()


# -- a raster object, in its place

@dataclass
class RasterItem:
    """Image to engrave: pixels, size (mm) before placement and transformation to the bed."""
    gray: np.ndarray
    alpha: np.ndarray
    w_mm: float
    h_mm: float
    affine: tuple[float, float, float, float, float, float] = (1.0, 0.0, 0.0, -1.0, 0.0, 0.0)
    algo: str = ""                  # dithering specific to the object; "": the last one chosen
    name: str = ""
    lines_mm: float = 0.0           # resolution specific to the object (lines/mm); 0: that of the job
    as_is: bool = False             # image already dithered: resampled without smoothing, to keep each dot
    object_number: int = 0          # its object, from the bottom of the list (job in the order of the objects)


def _corners(item: RasterItem):
    m11, m12, m21, m22, dx, dy = item.affine
    pts = []
    for lx, ly in ((0.0, -item.h_mm), (item.w_mm, -item.h_mm), (item.w_mm, 0.0), (0.0, 0.0)):
        pts.append((m11 * lx + m21 * ly + dx, m12 * lx + m22 * ly + dy))
    return pts


def item_bounds(item: RasterItem) -> tuple[float, float, float, float]:
    """(x0, y0, x1, y1) in mm on the bed, bounding box of the image (once rotated).

    Args:
        item: the image object.

    Returns:
        (x0, y0, x1, y1) in mm.
    """
    pts = _corners(item)
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def resample(item: RasterItem, pitch_mm: float, smooth: bool = True):
    """Image and mask resampled on a grid aligned with the axes of the bed, at pitch `pitch_mm`.

    Return (gray, mask, x0, y0, width mm, height mm): (x0, y0) is the bottom left corner of the grid. Outside the
    image: white (255) and mask 0.

    Args:
        item: the image object.
        pitch_mm: grid pitch in mm.
        smooth: interpolate, otherwise keep the pixels as they are.

    Returns:
        (gray, mask, x0, y0, width mm, height mm).

    Raises:
        RasterObjectError: null pitch or image too large.
    """
    if pitch_mm <= 0:
        raise RasterObjectError("pas de gravure nul")
    h_px, w_px = item.gray.shape
    x_min, y_min, x_max, y_max = item_bounds(item)
    out_w = max(1, int(math.ceil((x_max - x_min) / pitch_mm - EPSILON)))
    out_h = max(1, int(math.ceil((y_max - y_min) / pitch_mm - EPSILON)))
    if out_w * out_h > MAX_OUTPUT_PIXELS:
        raise RasterObjectError(f"image trop grande : {out_w} x {out_h} points")
    m11, m12, m21, m22, dx, dy = item.affine
    sx, sy = item.w_mm / w_px, item.h_mm / h_px
    # pixel (c, r) of the image (r downwards) -> bed: x = a00 c + a01 r + bx, y = a10 c + a11 r + by
    a00, a01 = m11 * sx, m21 * sy
    a10, a11 = m12 * sx, m22 * sy
    bx, by = m21 * -item.h_mm + dx, m22 * -item.h_mm + dy
    # output grid: top-left corner (x_min, y_top), lines downwards; the BOTTOM of the grid is aligned on
    # y_min so that it contains the whole object.
    y_top = y_min + out_h * pitch_mm
    lin = np.array([[a00, a01], [-a10, -a11]], dtype=np.float64) / pitch_mm
    shift = np.array([(bx - x_min) / pitch_mm, (y_top - by) / pitch_mm], dtype=np.float64)
    # pixel indices = corner coordinates minus 0.5
    t = lin @ np.array([0.5, 0.5]) + shift - 0.5
    matrix = np.hstack([lin, t.reshape(2, 1)])
    interp = cv2.INTER_LINEAR if smooth else cv2.INTER_NEAREST
    src = item.gray
    # Strong reduction: smooth first to avoid aliasing (no output step larger than the pixel).
    scale_down = min(pitch_mm / max(sx, 1e-9), pitch_mm / max(sy, 1e-9))
    if smooth and scale_down > 1.5:
        factor = 1.0 / scale_down
        small_w, small_h = max(1, int(round(w_px * factor))), max(1, int(round(h_px * factor)))
        src = cv2.resize(src, (small_w, small_h), interpolation=cv2.INTER_AREA)
        alpha_src = cv2.resize(item.alpha, (small_w, small_h), interpolation=cv2.INTER_AREA)
        # the matrix is expressed in pixels of the original image: we recompose it with the scaling
        full = np.vstack([matrix, [0.0, 0.0, 1.0]])
        # pixel_centres small -> large: x_big = (x_small + 0.5) / s - 0.5
        to_big = np.array([[w_px / small_w, 0.0, 0.5 * w_px / small_w - 0.5],
                           [0.0, h_px / small_h, 0.5 * h_px / small_h - 0.5], [0.0, 0.0, 1.0]])
        matrix = (full @ to_big)[:2]
    else:
        alpha_src = item.alpha
    gray = cv2.warpAffine(src, matrix, (out_w, out_h), flags=interp, borderMode=cv2.BORDER_CONSTANT,
                          borderValue=255)
    alpha = cv2.warpAffine(alpha_src, matrix, (out_w, out_h), flags=cv2.INTER_LINEAR,
                           borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    return gray, alpha, x_min, y_min, out_w * pitch_mm, out_h * pitch_mm


def render_item(item: RasterItem, lines_mm: float, algo: str, scan_angle: float = 0.0):
    """Image ready to engrave (0 = burnt), at a resolution of `lines_mm` lines/mm and with the `algo` dithering.

    Return (uint8 array, x_mm, y_mm, width mm, height mm): (x_mm, y_mm) is the bottom left corner.

    `scan_angle` (degrees, inclined scan): the image and its mask are first put on the canvas of the scan
    coordinates (gcode.scan_frame.rotate_to_scan), THEN dithered: dithering before rotating would cause moiré. The
    array is then that of the canvas, and (x_mm, y_mm, width, height) its rectangle in these coordinates;
    render_item_canvas also gives the frame that brings it back to the machine.

    Args:
        item: the image object.
        lines_mm: lines per mm, unless the object has its own.
        algo: dithering, unless the object has its own.
        scan_angle: scan angle in degrees.

    Returns:
        (array, x_mm, y_mm, width mm, height mm).
    """
    return render_item_canvas(item, lines_mm, algo, scan_angle)[0]


def render_item_canvas(item: RasterItem, lines_mm: float, algo: str, scan_angle: float = 0.0):
    """Like render_item, but returns (the same 5-tuple, frame); frame is the ScanFrame of the canvas (None without
    inclined scan), in the coordinates of the objects.

    Args:
        item: the image object.
        lines_mm: lines per mm, unless the object has its own.
        algo: dithering, unless the object has its own.
        scan_angle: scan angle in degrees.

    Returns:
        ((array, x_mm, y_mm, width mm, height mm), `ScanFrame` or None).
    """
    pitch = 1.0 / max(item.lines_mm or lines_mm, 0.1)
    use = item.algo or algo
    gray, alpha, x0, y0, w_mm, h_mm = resample(item, pitch, smooth=not item.as_is)
    frame = None
    if scan_angle:
        ox, oy, ow, oh = x0, y0, w_mm, h_mm
        gray, frame, x0, y0, w_mm, h_mm = rotate_to_scan(gray, scan_angle, ox, oy, ow, oh, nearest=False, fill=255)
        alpha = rotate_to_scan(alpha, scan_angle, ox, oy, ow, oh, nearest=False, fill=0)[0]
    inside = alpha >= MASK_LEVEL
    gray = np.where(inside, gray, 255).astype(np.float32)
    if use == GRAYSCALE_ALGO:
        out = gray.astype(np.uint8)
    elif use == THRESHOLD:
        out = np.where(gray > 128, 255, 0).astype(np.uint8)
    else:
        out = apply_error_diffusion(gray, use or "Floyd-Steinberg")
    out[~inside] = 255                      # the dithered one does not spill out of the part
    return (out, x0, y0, w_mm, h_mm), frame


def swept_row_lengths(arr: np.ndarray, w_mm: float) -> np.ndarray:
    """Length (mm) swept by each line of `arr` (0 = burnt) of width `w_mm`, as during generation: from the first to
    the last engraved pixel; empty lines are skipped (absent from the result).

    Args:
        arr: dithered image, 0 = burnt.
        w_mm: its width in mm.

    Returns:
        One length per non empty line.
    """
    burned = np.asarray(arr) < 255
    swept = burned.any(axis=1)
    first = burned.argmax(axis=1)
    last = burned.shape[1] - 1 - burned[:, ::-1].argmax(axis=1)
    return ((last + 1 - first) * (w_mm / max(burned.shape[1], 1)))[swept]


# -- G-Code

def raster_objects_gcode(items: Sequence[RasterItem], params, progress=None):
    """G-Code of the engraving of each image. `params`: JobParams of the job (image engraving settings, origin); the
    coordinates of the objects are relative to the origin of the vector layers (params.vector_origin()).

    Return (lines, duration in seconds, powers % of the engraved paths).

    Args:
        items: image objects, in engraving order.
        params: `JobParams` of the job.
        progress: progress callback, or None.

    Returns:
        (lines, duration in seconds, powers %).
    """
    lines: list[str] = []
    seconds = 0.0
    samples: list[float] = []
    base_x, base_y = params.vector_origin()
    lines_mm = float(getattr(params, "lines_mm", 10.0) or 10.0)
    total = max(len(items), 1)
    angle = image_scan_angle(params)
    for index, item in enumerate(items):
        (arr, x0, y0, w_mm, h_mm), frame = render_item_canvas(item, lines_mm, params.algo, angle)
        if not (arr < 255).any():
            continue
        gray_mode = (item.algo or params.algo) == GRAYSCALE_ALGO
        own = dataclasses.replace(
            params, width_mm=w_mm, height_mm=h_mm, origin_pos=ORIGIN_BOTTOM_LEFT, offset_x=0.0, offset_y=0.0,
            algo=GRAYSCALE_ALGO if gray_mode else "")
        # image_origin adds the overscan distance to offset_x: we remove it so that the first dot
        # falls right on x0.
        margin_x, margin_y = image_overscan_margin(own)
        own = dataclasses.replace(own, offset_x=base_x + x0 - margin_x, offset_y=base_y + y0 - margin_y)
        # Tilted scan: the canvas (already dithered in the scan frame) and its frame, in bed
        # coordinates; raster_image_gcode does not rotate the image a second time.
        canvas = None
        if frame is not None:
            canvas = (dataclasses.replace(frame, cx=base_x + frame.cx, cy=base_y + frame.cy),
                      base_x + x0, base_y + y0, w_mm, h_mm)
        lines.append(f"; image liée à sa pièce{(' : ' + item.name) if item.name else ''}")
        if getattr(params, "image_air", False):
            lines.append("M8 ; air assist")
        part, part_seconds, part_samples = raster_image_gcode(
            arr, own, canvas=canvas,
            progress=progress and (lambda pct, _i=index: progress(int((_i + pct / 70) / total * 100))))
        lines.extend(part)
        if getattr(params, "image_air", False):
            lines.append("M9")
        seconds += part_seconds
        samples.extend(part_samples)
    return lines, seconds, samples


def raster_extent(items: Sequence[RasterItem], params):
    """(x_min, y_min, x_max, y_max) on the bed of all the images, or None if there are none: used by the overflow
    checks.

    Args:
        items: image objects.
        params: `JobParams` of the job.

    Returns:
        (x_min, y_min, x_max, y_max) in mm, or None.
    """
    if not items:
        return None
    base_x, base_y = params.vector_origin()
    boxes = [item_bounds(i) for i in items]
    return (base_x + min(b[0] for b in boxes), base_y + min(b[1] for b in boxes),
            base_x + max(b[2] for b in boxes), base_y + max(b[3] for b in boxes))


def preview_bgra(gray: np.ndarray, alpha: np.ndarray, color_rgb=(217, 140, 63), max_side: int = 700,
                 settings=None, px_per_mm: float = 10.0, algo: str = "", material=None) -> np.ndarray:
    """Preview of the image on the canvas: uint8 array (height, width, 4) in B, G, R, A (QImage ARGB32), where what
    burns (dark, inside the part) has the color `color_rgb` and the rest is transparent, whatever the background.
    Reduced to `max_side` points at most, then with its `settings` photo adjustments
    (image.dithering.apply_settings; `px_per_mm`: resolution of `gray`) and dithered at that size by `algo` ("":
    tones only). `material` (preset of gcode.preview.PREVIEW_MATERIALS: `material_rgb`, `burn_rgb`): the image is
    then drawn like the engraved material (material background, burn stroke on top), opaque where the image is;
    without it, only what burns is drawn, in `color_rgb`.

    Args:
        gray: 2D uint8 image.
        alpha: its mask.
        color_rgb: color of the burn without `material`.
        max_side: largest side of the preview.
        settings: photo adjustments, or None.
        px_per_mm: resolution of `gray`.
        algo: dithering, "" for tones only.
        material: material preset, or None.

    Returns:
        The B, G, R, A array.
    """
    h, w = gray.shape
    scale = min(1.0, max_side / float(max(h, w)))
    if scale < 1.0:
        size = (max(1, int(round(w * scale))), max(1, int(round(h * scale))))
        gray = cv2.resize(gray, size, interpolation=cv2.INTER_AREA)
        alpha = cv2.resize(alpha, size, interpolation=cv2.INTER_AREA)
    gray = apply_settings(gray, settings, px_per_mm * scale)
    if (settings or {}).get("as_is"):
        algo = THRESHOLD
    if algo == THRESHOLD:
        gray = np.where(gray > 128, 255, 0).astype(np.uint8)
    elif algo and algo != GRAYSCALE_ALGO:
        gray = apply_error_diffusion(gray.astype(np.float32), algo)
    burn = (255.0 - gray.astype(np.float32)) / 255.0 * (alpha.astype(np.float32) / 255.0)
    out = np.empty(gray.shape + (4,), np.uint8)
    if material is not None:
        base = np.array(material["material_rgb"], np.float32)
        burnt = np.array(material["burn_rgb"], np.float32)
        tone = (255.0 - gray.astype(np.float32)) / 255.0                          # 1: fully burnt
        rgb = base + (burnt - base) * np.clip(tone, 0.0, 1.0)[..., None]          # R, G, B
        out[..., :3] = np.clip(rgb[..., ::-1], 0, 255).astype(np.uint8)       # B, G, R
        out[..., 3] = alpha
        return out
    out[..., 0], out[..., 1], out[..., 2] = color_rgb[2], color_rgb[1], color_rgb[0]
    out[..., 3] = np.clip(burn * 230.0, 0, 255).astype(np.uint8)
    return out
