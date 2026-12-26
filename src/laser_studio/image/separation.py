"""Color / glass separation computations (numpy + Pillow, without Qt).

The BLACK layer (brightness, contrast, gamma, dithering, spot) is no longer computed here: the pipeline of the
"Image & Filtres" (image & filters) tab takes care of it. This module only provides what is specific to separation:
tonality (V channel) sent to Image & Filtres, color layer, simulation, print PDF. The functions touch no shared
object: they run in a separate thread.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageOps

# Feuille A4 en portrait puis en paysage (mm) : le PDF d'impression tient sur l'une ou l'autre.
FEUILLES_A4 = ((210, 297), (297, 210))


def boite_recadrage(sw, sh, aspect, zoom=1.0, ox=0.5, oy=0.5):
    """Area (left, top, right, bottom) of the source image that will be engraved. aspect = width/height of the plate;
    zoom >= 1 tightens the framing; ox, oy (0..1) move the area within the image (0.5 = centred).

    Args:
        sw: source width in pixels.
        sh: source height in pixels.
        aspect: width / height of the plate.
        zoom: tightening factor, at least 1.
        ox: horizontal position, 0 to 1.
        oy: vertical position, 0 to 1.

    Returns:
        (left, top, right, bottom) in pixels.
    """
    if sw / sh > aspect:
        bh = float(sh)
        bw = bh * aspect
    else:
        bw = float(sw)
        bh = bw / aspect
    zoom = max(1.0, float(zoom))
    bw /= zoom
    bh /= zoom
    left = min(max(ox, 0.0), 1.0) * (sw - bw)
    top = min(max(oy, 0.0), 1.0) * (sh - bh)
    return (left, top, min(left + bw, float(sw)), min(top + bh, float(sh)))


def cadrer(img, px_w, px_h, cadrage=0, zoom=1.0, ox=0.5, oy=0.5):
    """Bring the image to the exact size px_w x px_h. cadrage: 0 = crop (with zoom / offset ox, oy), 1 = stretch.

    Args:
        img: PIL image.
        px_w: target width in pixels.
        px_h: target height in pixels.
        cadrage: 0 to crop, 1 to stretch.
        zoom: tightening factor.
        ox: horizontal position, 0 to 1.
        oy: vertical position, 0 to 1.

    Returns:
        The resized image.
    """
    size = (max(1, int(px_w)), max(1, int(px_h)))
    if cadrage == 0:
        box = boite_recadrage(img.width, img.height, size[0] / size[1], zoom, ox, oy)
        return img.resize(size, Image.LANCZOS, box=box)
    return img.resize(size, Image.LANCZOS)


def tonalite_v(img_array):
    """Tonality = max channel (V of HSV), 0..1. It is what drives the black layer.

    Args:
        img_array: RGB array (H, W, 3).

    Returns:
        Array (H, W) from 0 to 1.
    """
    return img_array.astype(np.float32).max(axis=2) / 255.0


def compenser_gain_point(tone, gain=0.0):
    """Compensate the widening of burnt dots (dot gain), gain 0..1.

    Args:
        tone: array of tones, 0 to 1.
        gain: dot gain, 0 to 1.

    Returns:
        The compensated tones.
    """
    if gain <= 0:
        return tone
    x = np.linspace(0.0, 1.0, 1025, dtype=np.float32)
    eff = np.clip(x + gain * 4.0 * x * (1.0 - x), 0.0, 1.0)
    return np.interp(tone, eff, x).astype(np.float32)


def calculer_calque_couleur(img_array, saturation=1.4, clarte=1.0):
    """Color layer: hue + saturation at maximum brightness (V = 1).

    Args:
        img_array: RGB array (H, W, 3), 0 to 255.
        saturation: saturation factor.
        clarte: brightness factor.

    Returns:
        RGB array from 0 to 1.
    """
    a = img_array.astype(np.float32) / 255.0
    mx = np.maximum(a.max(axis=2, keepdims=True), 0.05)
    mn_n = np.minimum(a.min(axis=2, keepdims=True) / mx, 1.0)
    cn = np.clip(a / mx, 0.0, 1.0)
    s = 1.0 - mn_n
    s2 = np.clip(s * saturation, 0.0, 1.0)
    c = np.clip((cn - mn_n) / np.maximum(s, 1e-4), 0.0, 1.0)
    rgb = (1.0 - s2) + c * s2
    return np.clip(rgb * clarte, 0.0, 1.0)


def simuler_retroeclairage(lumiere, couleur, intensite=1.0):
    """Backlighting in linear light (lumiere: fraction of cleared glass, shape (H, W, 1); couleur: (H, W, 3) in 0..1).
    Return sRGB 0..1.

    Args:
        lumiere: share of cleared glass.
        couleur: color layer.
        intensite: light intensity factor.

    Returns:
        RGB array from 0 to 1.
    """
    lin = np.where(couleur <= 0.04045, couleur / 12.92, ((couleur + 0.055) / 1.055) ** 2.4)
    e = np.clip(lumiere * lin * intensite, 0.0, 1.0)
    return np.where(e <= 0.0031308, e * 12.92, 1.055 * np.power(e, 1 / 2.4) - 0.055)


def vers_lineaire(couleur):
    """sRGB 0..1 -> linear light (to compute only once per color layer).

    Args:
        couleur: sRGB array, 0 to 1.

    Returns:
        The float32 linear array.
    """
    return np.where(couleur <= 0.04045, couleur / 12.92, ((couleur + 0.055) / 1.055) ** 2.4).astype(np.float32)


def _construire_lut_srgb():
    x = np.arange(4096, dtype=np.float32) / 4095.0
    y = np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4) - 0.055)
    return (np.clip(y, 0.0, 1.0) * 255 + 0.5).astype(np.uint8)


_LUT_SRGB = _construire_lut_srgb()


def simuler_vers_image(lumiere, lin, intensite=1.0):
    """Fast version of simuler_retroeclairage: `lin` = vers_lineaire(couleur) already computed, sRGB encoding through
    a lookup table. Return a PIL image.

    Args:
        lumiere: share of cleared glass, (H, W, 1).
        lin: color layer in linear light.
        intensite: light intensity factor.

    Returns:
        The RGB image.
    """
    e = np.clip(lumiere * lin * intensite, 0.0, 1.0)
    return Image.fromarray(_LUT_SRGB[(e * 4095.0 + 0.5).astype(np.uint16)])


def array_vers_image(a):
    """Grayscale PIL image of an array of values from 0 to 1.

    Args:
        a: array of values from 0 to 1.

    Returns:
        The image.
    """
    return Image.fromarray((np.clip(a, 0.0, 1.0) * 255 + 0.5).astype(np.uint8))


def tonalite_plaque(source, w_mm, h_mm, px_mm, cadrage=(0, 1.0, 0.5, 0.5), gain=0.0):
    """Tonality of the `source` image (PIL RGB) framed on a plate of `w_mm` × `h_mm`, dot gain `gain` (0..1)
    compensated: grayscale PIL image. Density: at least `px_mm` (engraving resolution), at least 2000 px and at
    most 6000 px on the long side.

    Args:
        source: PIL RGB image.
        w_mm: plate width in mm.
        h_mm: plate height in mm.
        px_mm: minimum pixels per mm.
        cadrage: (mode, zoom, ox, oy), see `cadrer`.
        gain: dot gain, 0 to 1.

    Returns:
        The "L" image.
    """
    longest = max(w_mm, h_mm)
    scale = min(max(px_mm, 2000.0 / longest), 6000.0 / longest)
    framed = cadrer(source, round(w_mm * scale), round(h_mm * scale), *cadrage)
    tone = compenser_gain_point(tonalite_v(np.asarray(framed)), gain)
    return Image.fromarray((tone * 255 + 0.5).astype(np.uint8))


def calque_impression(source, w_mm, h_mm, dpi, cadrage=(0, 1.0, 0.5, 0.5), saturation=1.4, clarte=1.0,
                      miroir=False):
    """Color layer to print: same physical size as the plate, at `dpi`, flipped if `miroir`.

    Args:
        source: PIL RGB image.
        w_mm: plate width in mm.
        h_mm: plate height in mm.
        dpi: print resolution.
        cadrage: (mode, zoom, ox, oy), see `cadrer`.
        saturation: saturation factor.
        clarte: brightness factor.
        miroir: flip horizontally.

    Returns:
        The image to print.
    """
    img = cadrer(source, round(w_mm / 25.4 * dpi), round(h_mm / 25.4 * dpi), *cadrage)
    color = array_vers_image(calculer_calque_couleur(np.asarray(img), saturation, clarte))
    return ImageOps.mirror(color) if miroir else color


def tient_sur_a4(w_mm, h_mm):
    """True if a `w_mm` × `h_mm` plate fits on an A4 sheet, in portrait or landscape.

    Args:
        w_mm: plate width in mm.
        h_mm: plate height in mm.

    Returns:
        True if it fits.
    """
    return any(w_mm <= pw and h_mm <= ph for pw, ph in FEUILLES_A4)


def ramener_a4(w_mm, h_mm):
    """The largest size of the same proportions that fits on an A4 sheet (to 1/100 mm, by default).

    Args:
        w_mm: plate width in mm.
        h_mm: plate height in mm.

    Returns:
        (width, height) in mm.
    """
    scale = min(1.0, max(min(pw / w_mm, ph / h_mm) for pw, ph in FEUILLES_A4))
    return math.floor(w_mm * scale * 100) / 100, math.floor(h_mm * scale * 100) / 100


def generer_pdf_impression(img_couleur, dpi, chemin_pdf, w_mm, h_mm):
    """A4 PDF with the color layer at 1:1 scale, centred, with corner marks. Return False if the plate does not fit on
    an A4 sheet.

    Args:
        img_couleur: color layer, already at `dpi`.
        dpi: print resolution.
        chemin_pdf: PDF file to write.
        w_mm: plate width in mm.
        h_mm: plate height in mm.

    Returns:
        True if the PDF was written.
    """
    for pw_mm, ph_mm in FEUILLES_A4:
        if w_mm <= pw_mm and h_mm <= ph_mm:
            pw, ph = round(pw_mm / 25.4 * dpi), round(ph_mm / 25.4 * dpi)
            page = Image.new("RGB", (pw, ph), "white")
            x, y = (pw - img_couleur.width) // 2, (ph - img_couleur.height) // 2
            page.paste(img_couleur, (x, y))
            marge = min(pw_mm - w_mm, ph_mm - h_mm) / 2
            if marge >= 4:
                d = ImageDraw.Draw(page)
                gap = round(1 / 25.4 * dpi)
                long = round(min(marge - 1, 5) / 25.4 * dpi)
                for cx, sx in ((x, -1), (x + img_couleur.width, 1)):
                    for cy, sy in ((y, -1), (y + img_couleur.height, 1)):
                        d.line([(cx + sx * gap, cy), (cx + sx * (gap + long), cy)], fill=(0, 0, 0))
                        d.line([(cx, cy + sy * gap), (cx, cy + sy * (gap + long))], fill=(0, 0, 0))
            page.save(chemin_pdf, "PDF", resolution=float(dpi))
            return True
    return False
