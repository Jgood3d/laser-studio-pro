"""Framing of the photo: conversion to RGB, frame, rotation, cropping, mask of the valid area.

Part of the Stencil Studio computation (see `core/__init__.py`).
"""

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as ndi


def to_rgb(img):
    """Convert a PIL image to RGB (transparency on a white background, EXIF orientation applied).

    Args:
        img: PIL image in any mode.

    Returns:
        A PIL image in RGB mode.
    """
    from PIL import ImageOps
    img = ImageOps.exif_transpose(img)
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGBA")
        bg = Image.new("RGB", img.size, (255, 255, 255))
        bg.paste(img, mask=img.getchannel("A"))
        return bg
    return img.convert("RGB")


def frame_box(W, H, fr):
    """Turn a frame given in fractions into a box in pixels of the image.

    Args:
        W: Width of the image in px.
        H: Height of the image in px.
        fr: Frame dictionary: `cx`, `cy` (centre) and `w` (width) as fractions of the image, `aspect`
            (width / height, clamped between 0.1 and 10), `full` for the whole image, `free` for a free
            placement, `rot` in degrees.

    Returns:
        The integer box (left, top, right, bottom). With `free` or a rotation it may extend beyond the photo
        (empty margins); otherwise it is kept inside.
    """
    if fr.get("full"):  # image complète : ratio exact de l'original, cadre = toute l'image
        return 0, 0, W, H
    if fr.get("free") or float(fr.get("rot", 0) or 0) % 360 != 0:  # placement libre (ou cadre tourné) : le cadre peut déborder de la photo (marges vides)
        aspect = max(0.1, min(10.0, float(fr.get("aspect", 1.0))))
        fw = max(8.0, min(10.0, float(fr.get("w", 1.0))) * W)
        fh = fw / aspect
        cx = min(max(float(fr.get("cx", 0.5)), 0.0), 1.0) * W
        cy = min(max(float(fr.get("cy", 0.5)), 0.0), 1.0) * H
        l, t = int(round(cx - fw / 2)), int(round(cy - fh / 2))
        return l, t, l + max(8, int(round(fw))), t + max(8, int(round(fh)))
    aspect = max(0.1, min(10.0, float(fr.get("aspect", 1.0))))
    fw = float(fr.get("w", 1.0)) * W
    fh = fw / aspect
    if fh > H:
        fh = H
        fw = fh * aspect
    if fw > W:
        fw = W
        fh = fw / aspect
    cx = min(max(float(fr.get("cx", 0.5)) * W, fw / 2), W - fw / 2)
    cy = min(max(float(fr.get("cy", 0.5)) * H, fh / 2), H - fh / 2)
    l, t = int(round(cx - fw / 2)), int(round(cy - fh / 2))
    r, b = int(round(cx + fw / 2)), int(round(cy + fh / 2))
    return max(0, l), max(0, t), min(W, max(r, l + 8)), min(H, max(b, t + 8))


def rot_maps(box, shape_hw, rot):
    """Maps of photo coordinates for every pixel of a frame rotated by `rot` degrees (clockwise).

    Args:
        box: Frame (left, top, right, bottom) in px of the photo, before rotation.
        shape_hw: (height, width) of the output in px.
        rot: Rotation of the frame in degrees.

    Returns:
        The pair (x map, y map) as float32 arrays, usable with `cv2.remap`.
    """
    l, t, r, b = box
    h, w = shape_hw
    a = np.radians(rot)
    ca, sa = np.cos(a), np.sin(a)
    cx, cy = (l + r) / 2.0, (t + b) / 2.0
    s = w / float(r - l)
    u = (np.arange(w, dtype=np.float32) + 0.5 - w / 2.0) / s
    v = (np.arange(h, dtype=np.float32) + 0.5 - h / 2.0) / (h / float(b - t))
    U, V = np.meshgrid(u, v)
    return (cx + ca * U - sa * V).astype(np.float32), (cy + sa * U + ca * V).astype(np.float32)


def crop_resize_rot(img, box, work, rot):
    """Like `crop_resize` for a rotated frame: its content is straightened, white outside the photo.

    Args:
        img: PIL image.
        box: Frame (left, top, right, bottom) in px, before rotation.
        work: Length in px of the long side of the result.
        rot: Rotation of the frame in degrees, clockwise.

    Returns:
        The RGB uint8 array.
    """
    l, t, r, b = box
    W, H = img.size
    s = work / float(max(r - l, b - t))
    ow, oh = max(8, round((r - l) * s)), max(8, round((b - t) * s))
    mx, my = rot_maps(box, (oh, ow), rot)
    x0, x1 = int(max(0, np.floor(mx.min()) - 2)), int(min(W, np.ceil(mx.max()) + 3))
    y0, y1 = int(max(0, np.floor(my.min()) - 2)), int(min(H, np.ceil(my.max()) + 3))
    if x1 <= x0 or y1 <= y0:
        return np.full((oh, ow, 3), 255, np.uint8)
    part = img.convert("RGB").crop((x0, y0, x1, y1))
    k = min(1.0, s)                                   # réduction préalable (évite le crénelage) puis échantillonnage
    if k < 1.0:
        part = part.resize((max(1, round(part.width * k)), max(1, round(part.height * k))), Image.LANCZOS)
    src = np.array(part)
    out = cv2.remap(src, (mx - x0) * k, (my - y0) * k, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT,
                    borderValue=(255, 255, 255))
    ok = (mx >= 0) & (mx <= W) & (my >= 0) & (my <= H)
    out[~ok] = 255
    return out


def crop_resize(img, box, work, rot=0.0):
    """Cut `box` out of the PIL image and resize it so that its long side is `work` px.

    Args:
        img: PIL image.
        box: Frame (left, top, right, bottom) in px; the parts outside the photo are white.
        work: Length in px of the long side of the result.
        rot: Rotation of the frame in degrees, clockwise.

    Returns:
        The image as a uint8 array.
    """
    if rot and float(rot) % 360 != 0:
        return crop_resize_rot(img, box, work, float(rot))
    l, t, r, b = box
    W, H = img.size
    il, it, ir, ib = max(l, 0), max(t, 0), min(r, W), min(b, H)
    if (il, it, ir, ib) != (l, t, r, b):  # le cadre déborde : marges blanches (calculées à la taille finale)
        s = work / max(r - l, b - t)
        out = Image.new("RGB", (max(8, round((r - l) * s)), max(8, round((b - t) * s))), (255, 255, 255))
        if ir > il and ib > it:
            part = img.convert("RGB").crop((il, it, ir, ib))
            part = part.resize((max(1, round((ir - il) * s)), max(1, round((ib - it) * s))), Image.LANCZOS)
            out.paste(part, (round((il - l) * s), round((it - t) * s)))
        return np.array(out)
    c = img.crop(box)
    s = work / max(c.size)
    c = c.resize((max(8, round(c.width * s)), max(8, round(c.height * s))), Image.LANCZOS)
    return np.array(c)


def fill_outside(rgb, valid):
    """Extend the edges of the photo into the margins (avoids false outlines at the border of the photo).

    Args:
        rgb: Framed image.
        valid: Mask of the pixels that come from the photo, or None for all of them.

    Returns:
        The filled image, or `rgb` itself when there is nothing to fill.
    """
    if valid is None or not valid.any():
        return rgb
    _, (iy, ix) = ndi.distance_transform_edt(valid == 0, return_indices=True)
    return rgb[iy, ix]


def valid_mask(box, W, H, shape_hw, rot=0.0):
    """Mask of the pixels of the frame that come from the photo.

    Args:
        box: Frame (left, top, right, bottom) in px of the photo.
        W: Width of the photo in px.
        H: Height of the photo in px.
        shape_hw: (height, width) of the framed image in px.
        rot: Rotation of the frame in degrees, clockwise.

    Returns:
        A uint8 mask (1 = from the photo), or None if the frame is entirely inside the photo.
    """
    l, t, r, b = box
    if rot and float(rot) % 360 != 0:
        mx, my = rot_maps(box, shape_hw, float(rot))
        ok = ((mx >= 0) & (mx <= W) & (my >= 0) & (my <= H)).astype(np.uint8)
        return None if ok.all() else ok
    if l >= 0 and t >= 0 and r <= W and b <= H:
        return None
    h, w = shape_hw
    sx, sy = w / float(r - l), h / float(b - t)
    out = np.zeros((h, w), np.uint8)
    x0, x1 = int(round((max(l, 0) - l) * sx)), int(round((min(r, W) - l) * sx))
    y0, y1 = int(round((max(t, 0) - t) * sy)), int(round((min(b, H) - t) * sy))
    out[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = 1
    return out


def codes_from_rgb(arr, alpha=None):
    """Read the painted marks: green = subject (1), red = background (2), otherwise 0.

    Args:
        arr: RGB or RGBA image of the marks.
        alpha: Alpha channel of the marks; pixels at 100 or less are ignored. None to ignore nothing.

    Returns:
        A uint8 array of codes 0, 1 or 2.
    """
    r, g, b = (arr[..., i].astype(int) for i in range(3))
    ok = np.ones(r.shape, bool) if alpha is None else alpha > 100
    codes = np.zeros(r.shape, np.uint8)
    codes[ok & (g > 150) & (r < 110) & (b < 110)] = 1
    codes[ok & (r > 150) & (g < 110) & (b < 110)] = 2
    return codes
