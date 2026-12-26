"""Test matrix from an image: cropping and engraving of an area — without Qt.

The test matrix usually engraves solid squares. Here each cell instead engraves a same area (width x height in mm)
cut out of an image, at real scale. This module holds the "pure" part (testable without interface):

* `to_gray`: PIL image -> grayscale (transparency on a white background);
* `crop_box_px` / `frame_fraction`: where the area is in the image and how large it is;
* `tile_raster_gcode`: G-Code of an already dithered area (same back and forth scanning, same overscan and same
  power computation as controllers/workers.AdvancedGCodeWorker).
"""

import numpy as np
from PIL import Image


def to_gray(img):
    """PIL image as grayscale ('L'). Transparent pixels become white (intact material), like an image without
    background.

    Args:
        img: PIL image.

    Returns:
        The "L" image.
    """
    if img.mode in ("RGBA", "LA") or "transparency" in getattr(img, "info", {}):
        rgba = img.convert("RGBA")
        background = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
        background.alpha_composite(rgba)
        return background.convert("L")
    return img.convert("L")


def _check(img_w_px, img_h_px, img_width_mm, tile_w_mm, tile_h_mm):
    if img_w_px < 1 or img_h_px < 1:
        raise ValueError("image vide")
    if img_width_mm <= 0 or tile_w_mm <= 0 or tile_h_mm <= 0:
        raise ValueError("dimensions en mm invalides")


def effective_tile_mm(img_w_px, img_h_px, img_width_mm, tile_w_mm, tile_h_mm):
    """Dimensions (mm) actually engraved: those requested, reduced to those of the image if the area goes beyond.
    `img_width_mm` is the real width of the whole image.

    Args:
        img_w_px: image width in pixels.
        img_h_px: image height in pixels.
        img_width_mm: real width of the whole image in mm.
        tile_w_mm: requested width in mm.
        tile_h_mm: requested height in mm.

    Returns:
        (width, height) in mm.
    """
    _check(img_w_px, img_h_px, img_width_mm, tile_w_mm, tile_h_mm)
    img_height_mm = img_width_mm * img_h_px / img_w_px
    return min(tile_w_mm, img_width_mm), min(tile_h_mm, img_height_mm)


def frame_fraction(img_w_px, img_h_px, img_width_mm, tile_w_mm, tile_h_mm):
    """Size of the area frame, as a fraction of the width and height of the image.

    Args:
        img_w_px: image width in pixels.
        img_h_px: image height in pixels.
        img_width_mm: real width of the whole image in mm.
        tile_w_mm: requested width in mm.
        tile_h_mm: requested height in mm.

    Returns:
        (width, height) as fractions of the image.
    """
    eff_w, eff_h = effective_tile_mm(img_w_px, img_h_px, img_width_mm, tile_w_mm, tile_h_mm)
    img_height_mm = img_width_mm * img_h_px / img_w_px
    return eff_w / img_width_mm, eff_h / img_height_mm


def crop_box_px(img_w_px, img_h_px, img_width_mm, tile_w_mm, tile_h_mm, center_fx, center_fy):
    """Rectangle (left, top, right, bottom) in pixels of the area to engrave.

    `center_fx` / `center_fy`: wanted centre of the area, as a fraction of the image (0 to 1, the origin is the top
    left corner). The area is shifted if needed to stay inside the image. Return (rectangle, width_mm, height_mm);
    the dimensions in mm are those requested, unless the area is larger than the image.

    Args:
        img_w_px: image width in pixels.
        img_h_px: image height in pixels.
        img_width_mm: real width of the whole image in mm.
        tile_w_mm: requested width in mm.
        tile_h_mm: requested height in mm.
        center_fx: wanted centre, fraction of the width.
        center_fy: wanted centre, fraction of the height.

    Returns:
        ((left, top, right, bottom), width_mm, height_mm).
    """
    eff_w, eff_h = effective_tile_mm(img_w_px, img_h_px, img_width_mm, tile_w_mm, tile_h_mm)
    px_per_mm = img_w_px / img_width_mm
    crop_w = min(img_w_px, max(1, int(round(eff_w * px_per_mm))))
    crop_h = min(img_h_px, max(1, int(round(eff_h * px_per_mm))))
    left = int(round(min(max(center_fx, 0.0), 1.0) * img_w_px - crop_w / 2.0))
    top = int(round(min(max(center_fy, 0.0), 1.0) * img_h_px - crop_h / 2.0))
    left = max(0, min(img_w_px - crop_w, left))
    top = max(0, min(img_h_px - crop_h, top))
    return (left, top, left + crop_w, top + crop_h), eff_w, eff_h


def tile_raster_gcode(arr, x0, y0, w_mm, h_mm, speed, power_pct, s_max, laser_cmd,
                      overscan_dist=0.0, grayscale=False, scan_offset=0.0):
    """Engraving G-Code of an already dithered image area.

    `arr`: 2D uint8 array (0 = burnt pixel, 255 = intact; in grayscale, power is proportional to black). The bottom
    left corner of the area is at (x0, y0) and it measures w_mm x h_mm. Same scanning as image engraving: empty
    lines skipped, alternate back and forth direction, overscan, return line shifted by `scan_offset`. Laser
    switched on once at the start of the area, off (M5) at the end; in between, the power travels on each move
    (gcode.common.LaserMoves).

    Return (G-Code lines, duration in seconds, powers in % of the engraved segments).

    Args:
        arr: dithered 2D image.
        x0: left in mm.
        y0: bottom in mm.
        w_mm: width in mm.
        h_mm: height in mm.
        speed: speed in mm/min, at least 1.
        power_pct: power in %.
        s_max: S value of 100 %.
        laser_cmd: "M3" or "M4".
        overscan_dist: overscan in mm.
        grayscale: power follows the gray level.
        scan_offset: shift of the return lines in mm.

    Returns:
        (lines, duration in seconds, powers %).
    """
    arr = np.asarray(arr)
    if arr.ndim != 2 or arr.size == 0:
        return [], 0.0, []
    h, w = arr.shape
    step_x, step_y = w_mm / w, h_mm / h
    speed = max(float(speed), 1.0)
    from laser_studio.gcode.common import LaserMoves   # import local : le paquet gcode importe ce module
    f = int(speed)
    lines = []
    moves = LaserMoves(lines)
    seconds = 0.0
    samples = []
    scanned = 0

    for y in range(h):
        row = arr[y, :].astype(np.float64)
        if grayscale:
            pct = power_pct * (255.0 - row) / 255.0
        else:
            pct = np.where(row == 0, power_pct, 0.0)
        s_vals = np.rint((pct / 100.0) * s_max).astype(np.int64)
        burned = np.flatnonzero(s_vals > 0)
        if burned.size == 0:
            continue
        first, last = int(burned[0]), int(burned[-1])

        ly = y0 + (h - 1 - y) * step_y
        ltr = (scanned % 2 == 0)
        scanned += 1
        row_x0 = x0 if ltr else x0 + scan_offset
        seg_left = row_x0 + first * step_x
        seg_right = row_x0 + (last + 1) * step_x
        edge_in = seg_left if ltr else seg_right
        edge_out = seg_right if ltr else seg_left
        margin_in = edge_in - overscan_dist if ltr else edge_in + overscan_dist
        margin_out = edge_out + overscan_dist if ltr else edge_out - overscan_dist

        moves.laser(laser_cmd)                 # à la première ligne gravée : rien pour une zone blanche
        if overscan_dist > 0:
            moves.travel(margin_in, ly, "OVERSCAN_START")
            moves.move(edge_in, power=0, feed=f)
            seconds += abs(edge_in - margin_in) / speed * 60.0
        else:
            moves.travel(edge_in, ly)

        # Plages de pixels de même puissance, dans le sens du balayage.
        seg = s_vals[first:last + 1]
        pcts = pct[first:last + 1]
        if not ltr:
            seg = seg[::-1]
            pcts = pcts[::-1]
        cuts = np.flatnonzero(np.diff(seg)) + 1
        starts = np.concatenate(([0], cuts))
        ends = np.concatenate((cuts, [seg.size]))
        cursor = edge_in
        for a, b in zip(starts, ends):
            nx = edge_in + b * step_x if ltr else edge_in - b * step_x
            s_run = int(seg[a])
            moves.move(nx, power=s_run, feed=f)
            seconds += abs(nx - cursor) / speed * 60.0
            if s_run > 0:
                samples.append(float(pcts[a]))
            cursor = nx

        if overscan_dist > 0:
            moves.move(margin_out, power=0, feed=f, comment="OVERSCAN_END")
            seconds += abs(margin_out - cursor) / speed * 60.0

    if lines:
        moves.off()
    return lines, seconds, samples
