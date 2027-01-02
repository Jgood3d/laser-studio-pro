"""Opening of an image to engrave and its original size (without Qt), from the resolution (DPI) recorded in the file."""
import numpy as np
from PIL import Image

DEFAULT_DPI = 96.0       # no indication in the file: common screen resolution (that of Inkscape, Paint...)
MIN_VALID_DPI = 10.0     # below this (e.g. 1 dpi written by some tools), the value is not a real resolution
MAX_VALID_DPI = 20000.0
MM_PER_INCH = 25.4
BLANK_LEVEL = 250        # from this gray level on, a pixel is blank (JPEG: the white of a page is not exactly 255)
MIN_BLANK_SHARE = 0.05   # blank margins below this share of the width and of the height are not worth a question


def read_dpi(info):
    """Horizontal DPI read from the Pillow `info` dictionary; None if absent or invalid.

    Args:
        info: `Image.info` of Pillow.

    Returns:
        The DPI, or None.
    """
    value = None
    dpi = info.get("dpi")
    if dpi:
        value = dpi[0] if isinstance(dpi, (tuple, list)) else dpi
    else:
        unit, density = info.get("jfif_unit"), info.get("jfif_density")
        if density and unit in (1, 2):
            value = density[0] * (2.54 if unit == 2 else 1.0)     # unit 2: dots per centimeter
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    return value if MIN_VALID_DPI <= value <= MAX_VALID_DPI else None


def natural_size_mm(width_px, height_px, dpi=None, max_w=None, max_h=None, default_dpi=DEFAULT_DPI):
    """(width mm, height mm, dpi used, reduced?). The proportions of the image are always kept; if max_w / max_h (work
    area of the machine) are given and the image is larger, it is reduced to fit.

    Args:
        width_px: image width in pixels.
        height_px: image height in pixels.
        dpi: recorded DPI, None for `default_dpi`.
        max_w: work area width in mm, None for no limit.
        max_h: work area height in mm, None for no limit.
        default_dpi: DPI used without a recorded one.

    Returns:
        (width mm, height mm, dpi used, reduced).
    """
    used = dpi or default_dpi
    w_mm = width_px / used * MM_PER_INCH
    h_mm = height_px / used * MM_PER_INCH
    shrunk = False
    factor = 1.0
    if max_w and max_w > 0:
        factor = min(factor, max_w / w_mm)
    if max_h and max_h > 0:
        factor = min(factor, max_h / h_mm)
    if factor < 1.0:
        w_mm, h_mm, shrunk = w_mm * factor, h_mm * factor, True
    return max(w_mm, 0.1), max(h_mm, 0.1), used, shrunk


def open_grayscale_image(path):
    """(grayscale image, recorded DPI or None) of `path`. PNGs with transparency (RGBA, LA, or palette with alpha
    channel) are flattened on a white background before conversion: otherwise PIL keeps the raw RGB values of the
    transparent pixels (often black), which would end up engraved as if they were opaque. Raise an exception if the
    file is unreadable.

    Args:
        path: image file.

    Returns:
        (grayscale image, DPI or None).
    """
    img = Image.open(path)
    file_dpi = read_dpi(img.info)          # read before the conversions, which lose the metadata
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        img = img.convert("RGBA")
        background = Image.new("RGBA", img.size, (255, 255, 255, 255))
        img = Image.alpha_composite(background, img)
    return img.convert("L"), file_dpi


def content_box(gray):
    """Part of the image that holds something to engrave, without the blank (white) margins around it.

    Args:
        gray: PIL image in grayscale.

    Returns:
        (left, top, right, bottom) in pixels, or None for a blank image or one without noticeable margins.
    """
    marked = np.asarray(gray.convert("L")) < BLANK_LEVEL
    columns, rows = np.flatnonzero(marked.any(axis=0)), np.flatnonzero(marked.any(axis=1))
    if not len(columns):
        return None
    left, right, top, bottom = int(columns[0]), int(columns[-1]) + 1, int(rows[0]), int(rows[-1]) + 1
    kept = 1.0 - MIN_BLANK_SHARE
    if right - left > gray.width * kept and bottom - top > gray.height * kept:
        return None
    return left, top, right, bottom
