"""Processing and dithering of the image to engrave, without Qt.

    out_arr, dither_img = process_image(raw_image, params)

`params`: w_mm, h_mm, lmm (engraving size and resolution), mirror_h, mirror_v, bright, contrast, gamma (× 100),
sharp, cartoon_r (tenths of mm), cartoon_k (% of black), charcoal_r / charcoal_k / charcoal_s (charcoal), invert
and algo, in the format of ImageSettings.processing_params completed with the size. The computation runs in a
thread (controllers/workers.ImageProcessingWorker); the comparison of the algorithms (comparison_thumbnails) is
fast enough for the interface thread.
"""
import importlib.util

import numpy as np
from PIL import Image, ImageEnhance

from laser_common.cancel import checkpoint
from laser_studio.image.filters import (cartoon_detail_px, cartoon_filter, cartoon_radius_px, charcoal_filter,
                                        sharpen_image)

# numba n'est importé qu'au premier tramage par diffusion d'erreur (_numba_diffuse) : l'importer coûtait 0,1 s au
# démarrage de l'application.
HAS_NUMBA = importlib.util.find_spec("numba") is not None
_compiled_diffuse = None

GRAYSCALE = "Niveaux de Gris"
THRESHOLD = "Seuil Simple (Binaire)"
# Algorithmes de tramage, dans l'ordre de la liste des réglages d'image.
ALGORITHMS = (
    "Floyd-Steinberg",
    "Jarvis, Judice & Ninke",
    "Stucki",
    "Atkinson",
    "Sierra",
    "Sierra Lite (rapide)",
    "Burkes",
    "Bayer 2x2 (ordonné)",
    "Bayer 4x4 (ordonné)",
    "Bayer 8x8 (ordonné)",
    THRESHOLD,
    GRAYSCALE,
)
# Clé du nom affiché des noms descriptifs ; les noms propres (Floyd-Steinberg, Stucki…) s'affichent tels quels.
_LABEL_KEYS = {
    "Sierra Lite (rapide)": "img.algo.sierra_lite",
    "Bayer 2x2 (ordonné)": "img.algo.bayer2",
    "Bayer 4x4 (ordonné)": "img.algo.bayer4",
    "Bayer 8x8 (ordonné)": "img.algo.bayer8",
    THRESHOLD: "img.algo.threshold",
    GRAYSCALE: "img.algo.grayscale",
}


def algorithm_label(name):
    """Displayed name of the algorithm `name` in the interface language. `name` (from ALGORITHMS) remains the
    identifier saved in projects, preferences and materials: never save the displayed name.

    Args:
        name: identifier from `ALGORITHMS`.

    Returns:
        The translated name, or `name` if it has no label.
    """
    from laser_studio.i18n import tr
    key = _LABEL_KEYS.get(name)
    return tr(key) if key else name


# Comparés côte à côte (comparison_thumbnails) : les tramages, sans le seuil ni les niveaux de gris.
COMPARED_ALGORITHMS = ALGORITHMS[:10]
# Taille maxi (px) des vignettes de la comparaison.
THUMBNAIL_SIZE = 220

ERROR_DIFFUSION_KERNELS = {
    "Jarvis, Judice & Ninke": [
        (0, 1, 7/48), (0, 2, 5/48),
        (1, -2, 3/48), (1, -1, 5/48), (1, 0, 7/48), (1, 1, 5/48), (1, 2, 3/48),
        (2, -2, 1/48), (2, -1, 3/48), (2, 0, 5/48), (2, 1, 3/48), (2, 2, 1/48)
    ],
    "Stucki": [
        (0, 1, 8/42), (0, 2, 4/42),
        (1, -2, 2/42), (1, -1, 4/42), (1, 0, 8/42), (1, 1, 4/42), (1, 2, 2/42),
        (2, -2, 1/42), (2, -1, 2/42), (2, 0, 4/42), (2, 1, 2/42), (2, 2, 1/42)
    ],
    "Atkinson": [
        (0, 1, 1/8), (0, 2, 1/8),
        (1, -1, 1/8), (1, 0, 1/8), (1, 1, 1/8),
        (2, 0, 1/8)
    ],
    "Sierra": [
        (0, 1, 5/32), (0, 2, 3/32),
        (1, -2, 2/32), (1, -1, 4/32), (1, 0, 5/32), (1, 1, 4/32), (1, 2, 2/32),
        (2, -1, 2/32), (2, 0, 3/32), (2, 1, 2/32)
    ],
    "Sierra Lite (rapide)": [
        (0, 1, 2/4),
        (1, -1, 1/4), (1, 0, 1/4)
    ],
    "Burkes": [
        (0, 1, 8/32), (0, 2, 4/32),
        (1, -2, 2/32), (1, -1, 4/32), (1, 0, 8/32), (1, 1, 4/32), (1, 2, 2/32)
    ]
}


def _diffuse_loops(arr, out, kdy, kdx, kw):
    """Error diffusion, written for numba (see _numba_diffuse)."""
    h, w = arr.shape
    n_taps = len(kw)
    for y in range(h):
        for x in range(w):
            old_val = arr[y, x]
            new_val = 255.0 if old_val > 128.0 else 0.0
            out[y, x] = new_val
            err = old_val - new_val
            for i in range(n_taps):
                ny = y + kdy[i]
                nx = x + kdx[i]
                if 0 <= ny < h and 0 <= nx < w:
                    arr[ny, nx] += err * kw[i]
    return out


def _numba_diffuse():
    """_diffuse_loops compiled by numba (kept in cache on disk, as before), or None if numba does not load (installed,
    but incompatible with NumPy for instance).

    Returns:
        The compiled function, or None.
    """
    global _compiled_diffuse
    if _compiled_diffuse is None:
        try:
            from numba import njit      # import local : 0,1 s, seulement si l'on trame par diffusion d'erreur
        except ImportError:
            _compiled_diffuse = False
        else:
            _compiled_diffuse = njit(cache=True)(_diffuse_loops)
    return _compiled_diffuse or None


def _diffuse_pure_python(arr_in, kernel):
    """Fallback without numba: error diffusion remains intrinsically sequential (each pixel depends on the previous
    one), hence impossible to vectorize with numpy. Native Python lists are used here, much faster than scalar
    access to a numpy array in a Python loop (2 to 4x faster in this precise case).

    Args:
        arr_in: 2D array, 0 to 255.
        kernel: error diffusion kernel.

    Returns:
        The uint8 array of 0 and 255.
    """
    h, w = arr_in.shape
    rows = arr_in.tolist()
    out_rows = [[0] * w for _ in range(h)]
    for y in range(h):
        checkpoint()
        row = rows[y]
        for x in range(w):
            old_val = row[x]
            new_val = 255 if old_val > 128 else 0
            out_rows[y][x] = new_val
            err = old_val - new_val
            if err != 0:
                for dy, dx, weight in kernel:
                    ny, nx = y + dy, x + dx
                    if 0 <= ny < h and 0 <= nx < w:
                        rows[ny][nx] += err * weight
    return np.array(out_rows, dtype=np.uint8)


def apply_error_diffusion(arr_in, algo):
    """Dithering of `arr_in` (float32, 0 to 255) by the `algo` algorithm: error diffusion, or ordered dithering for
    the "Bayer" ones. Return a uint8 array of 0 and 255; an unknown algorithm is treated as Jarvis, Judice & Ninke.

    Args:
        arr_in: 2D float32 array, 0 to 255.
        algo: algorithm identifier.

    Returns:
        The uint8 array of 0 and 255.
    """
    if algo == "Floyd-Steinberg":
        pil_img = Image.fromarray(np.clip(arr_in, 0, 255).astype(np.uint8))
        dithered = pil_img.convert('1', dither=Image.Dither.FLOYDSTEINBERG)
        return np.where(np.array(dithered), 255, 0).astype(np.uint8)

    if algo.startswith("Bayer"):
        return apply_bayer_dither(arr_in, algo)

    h, w = arr_in.shape
    arr = arr_in.copy()
    out = np.zeros((h, w), dtype=np.uint8)
    kernel = ERROR_DIFFUSION_KERNELS.get(algo, ERROR_DIFFUSION_KERNELS.get("Jarvis, Judice & Ninke"))

    compiled = _numba_diffuse() if HAS_NUMBA else None
    if compiled is not None:
        kdy = np.array([k[0] for k in kernel], dtype=np.int64)
        kdx = np.array([k[1] for k in kernel], dtype=np.int64)
        kw = np.array([k[2] for k in kernel], dtype=np.float64)
        return compiled(arr, out, kdy, kdx, kw)
    return _diffuse_pure_python(arr, kernel)


def apply_bayer_dither(arr_in, algo):
    """Ordered dithering (Bayer matrix): unlike error diffusion, each pixel is compared with a fixed threshold that
    repeats in a regular pattern. More regular/repetitive result (dot screen), often appreciated on wood for its
    even texture without "trails" unlike Floyd-Steinberg. Also much faster (no sequential dependency between
    pixels).

    Args:
        arr_in: 2D array, 0 to 255.
        algo: "Bayer" identifier, which gives the matrix size.

    Returns:
        The uint8 array of 0 and 255.
    """
    bayer_2x2 = np.array([[0, 2], [3, 1]], dtype=np.float64)
    bayer_4x4 = np.array([
        [0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]
    ], dtype=np.float64)
    bayer_8x8 = np.array([
        [0, 32, 8, 40, 2, 34, 10, 42], [48, 16, 56, 24, 50, 18, 58, 26],
        [12, 44, 4, 36, 14, 46, 6, 38], [60, 28, 52, 20, 62, 30, 54, 22],
        [3, 35, 11, 43, 1, 33, 9, 41], [51, 19, 59, 27, 49, 17, 57, 25],
        [15, 47, 7, 39, 13, 45, 5, 37], [63, 31, 55, 23, 61, 29, 53, 21]
    ], dtype=np.float64)
    matrix = bayer_8x8 if "8x8" in algo else (bayer_2x2 if "2x2" in algo else bayer_4x4)
    n = matrix.shape[0]
    threshold_map = (matrix + 0.5) / (n * n) * 255.0

    h, w = arr_in.shape
    tiled = np.tile(threshold_map, (h // n + 1, w // n + 1))[:h, :w]
    return np.where(arr_in > tiled, 255, 0).astype(np.uint8)


def apply_tone(img, brightness=0, contrast=0):
    """Brightness and contrast on a PIL image (any mode). Same scale as ImageSettings: −100…+100 (0 = unchanged).
    Return a new image (or `img` if both are zero).

    Args:
        img: PIL image.
        brightness: −100…+100, None counts as 0.
        contrast: −100…+100, None counts as 0.

    Returns:
        The adjusted image.
    """
    brightness = int(brightness or 0)
    contrast = int(contrast or 0)
    if brightness == 0 and contrast == 0:
        return img
    out = img
    if brightness != 0:
        out = ImageEnhance.Brightness(out).enhance(1.0 + brightness / 100.0)
    if contrast != 0:
        out = ImageEnhance.Contrast(out).enhance(1.0 + contrast / 100.0)
    return out


def apply_tone_array(arr, brightness=0, contrast=0):
    """Like `apply_tone`, on a uint8 array (grayscale or RGB).

    Args:
        arr: uint8 image array.
        brightness: −100…+100.
        contrast: −100…+100.

    Returns:
        The adjusted uint8 array, or `arr` itself.
    """
    brightness = int(brightness or 0)
    contrast = int(contrast or 0)
    if brightness == 0 and contrast == 0:
        return arr
    from PIL import Image
    img = Image.fromarray(arr)
    return np.asarray(apply_tone(img, brightness, contrast), dtype=np.uint8)


# Réglages photo d'une image du canevas (RasterObject.settings) qui changent ses tons : nom -> valeur neutre.
# Mêmes noms et unités que models/image_settings.ImageSettings.
IMAGE_SETTINGS = {"brightness": 0, "contrast": 0, "gamma": 100, "sharpness": 0, "cartoon_radius": 0,
                  "cartoon_black": 20, "charcoal_radius": 0, "charcoal_black": 60, "charcoal_smudge": 30,
                  "invert": False, "as_is": False}


def apply_settings(gray, settings, px_per_mm):
    """`gray` (uint8, 255 = white) with the photo adjustments `settings` (names of IMAGE_SETTINGS, an absent name is
    worth its neutral value, the others are ignored): tones, comic effect, sharpness then negative, in the order of
    process_image, before dithering; an image engraved as is (`as_is`) only keeps the negative. `px_per_mm`:
    resolution of `gray`. Without adjustment, returns `gray` itself.

    Args:
        gray: 2D uint8 image.
        settings: photo adjustments, or None.
        px_per_mm: resolution of `gray`.

    Returns:
        The adjusted uint8 array.
    """
    values = {**IMAGE_SETTINGS, **{k: v for k, v in (settings or {}).items() if k in IMAGE_SETTINGS}}
    if values == IMAGE_SETTINGS:
        return gray
    if values["as_is"]:
        return (255 - gray) if values["invert"] else gray
    arr = _adjust_tones(Image.fromarray(gray), values["brightness"], values["contrast"], values["gamma"] / 100.0)
    arr = _cartoon(arr, {"cartoon_r": values["cartoon_radius"], "cartoon_k": values["cartoon_black"]}, px_per_mm)
    arr = _charcoal(arr, {"charcoal_r": values["charcoal_radius"], "charcoal_k": values["charcoal_black"],
                          "charcoal_s": values["charcoal_smudge"]}, px_per_mm)
    if values["sharpness"] > 0:
        sharpened = sharpen_image(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), values["sharpness"],
                                  px_per_mm)
        arr = np.array(sharpened, dtype=np.float32)
    if values["invert"]:
        arr = 255.0 - arr
    return np.clip(arr, 0, 255).astype(np.uint8)


def _adjust_tones(img, bright, contrast, gamma):
    """Brightness and contrast (PIL), then gamma: float32 array."""
    img = apply_tone(img, bright, contrast)
    arr = np.array(img, dtype=np.float32)
    if gamma != 1.0:
        arr = 255.0 * ((arr / 255.0) ** (1.0 / gamma))
        arr = np.clip(arr, 0, 255)
    return arr


# Image « déjà tramée » (Image-R, GIMP…) : part minimale de pixels proches du noir ou du blanc pour la
# considérer comme binaire, et écart toléré (sur 255) autour de 0 et de 255.
BINARY_MIN_SHARE = 0.95
BINARY_TOLERANCE = 40


def is_binary(img, min_share=BINARY_MIN_SHARE, tolerance=BINARY_TOLERANCE):
    """True if at least `min_share` of the pixels of `img` (PIL, grayscale) are almost black or almost white (within
    `tolerance`): an already dithered image, which can be engraved as is.

    Args:
        img: PIL image.
        min_share: share of extreme pixels required, 0 to 1.
        tolerance: distance from 0 or 255 accepted.

    Returns:
        True for an already dithered or empty image.
    """
    arr = np.asarray(img.convert("L"))
    if arr.size == 0:
        return True
    extreme = (arr <= tolerance) | (arr >= 255 - tolerance)
    return float(extreme.mean()) >= min_share


def process_image(raw_image, params):
    """Image ready to engrave: `raw_image` (PIL, grayscale) scaled to the engraving size (w_mm × h_mm at lmm
    lines/mm), mirrors, tones, comic effect, sharpness, negative then dithering. Return (uint8 array: 0 = burnt,
    PIL image of the array), or None if there is no image or if the size is less than one pixel.

    Args:
        raw_image: PIL grayscale image, or None.
        params: image settings dictionary (`w_mm`, `h_mm`, `lmm`, tones, dithering…).

    Returns:
        (array, PIL image), or None.
    """
    if not raw_image:
        return None
    lmm = params['lmm']
    px_w = int(params['w_mm'] * lmm)
    px_h = int(params['h_mm'] * lmm)
    if px_w < 1 or px_h < 1:
        return None

    if params.get('as_is'):
        return _process_as_is(raw_image, params)

    img = raw_image.resize((px_w, px_h), Image.Resampling.LANCZOS)
    if params['mirror_h']:
        img = img.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    if params['mirror_v']:
        img = img.transpose(Image.Transpose.FLIP_TOP_BOTTOM)

    arr = _adjust_tones(img, params['bright'], params['contrast'], params['gamma'] / 100.0)

    # Effet bande dessinée : sur les tons réglés, avant la netteté (qui accentue ses traits).
    arr = _cartoon(arr, params, lmm)
    arr = _charcoal(arr, params, lmm)                    # l'un ou l'autre : la liste des filtres n'en garde qu'un

    # Netteté : après les réglages de tons, juste avant l'inversion et le tramage.
    sharp = float(params.get('sharp', 0) or 0)
    if sharp > 0:
        sharpened = sharpen_image(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), sharp, lmm)
        arr = np.array(sharpened, dtype=np.float32)

    if params['invert']:
        arr = 255.0 - arr

    algo = params['algo']
    if algo == GRAYSCALE:
        out_arr = arr.astype(np.uint8)
    elif algo == THRESHOLD:
        out_arr = np.where(arr > 128, 255, 0).astype(np.uint8)
    else:
        out_arr = apply_error_diffusion(arr, algo)
    return out_arr, Image.fromarray(out_arr)


def _process_as_is(raw_image, params):
    """Already dithered image engraved as is: no tones, effect, sharpness or new dithering. Scaled to the engraving
    size by nearest neighbour (without smoothing, to keep each dot), mirrors, negative, then threshold at 128.
    Returns like process_image; the size is rounded (and not truncated) so that an image where 1 pixel = 1
    engraving line does not lose a pixel.

    Args:
        raw_image: PIL image.
        params: as for `process_image`.

    Returns:
        (array, PIL image).
    """
    lmm = params['lmm']
    px_w = max(1, round(params['w_mm'] * lmm))
    px_h = max(1, round(params['h_mm'] * lmm))
    img = raw_image.convert("L")
    if img.size != (px_w, px_h):
        img = img.resize((px_w, px_h), Image.Resampling.NEAREST)
    if params['mirror_h']:
        img = img.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    if params['mirror_v']:
        img = img.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    arr = np.asarray(img, dtype=np.uint8)
    if params['invert']:
        arr = 255 - arr
    out_arr = np.where(arr > 128, 255, 0).astype(np.uint8)
    return out_arr, Image.fromarray(out_arr)


def _cartoon(arr, params, px_per_mm):
    """Comic effect of `params` (cartoon_r in tenths of mm, cartoon_k in %), at `px_per_mm`."""
    radius_mm = float(params.get('cartoon_r', 0) or 0) / 10.0
    if radius_mm <= 0 or not px_per_mm:
        return arr
    return cartoon_filter(arr, cartoon_radius_px(radius_mm, px_per_mm), params.get('cartoon_k', 20),
                          cartoon_detail_px(px_per_mm))


def _charcoal(arr, params, px_per_mm):
    """Charcoal effect of `params` (charcoal_r in tenths of mm, charcoal_k and charcoal_s in %), at `px_per_mm`."""
    radius_mm = float(params.get('charcoal_r', 0) or 0) / 10.0
    if radius_mm <= 0 or not px_per_mm:
        return arr
    return charcoal_filter(arr, radius_mm * float(px_per_mm), params.get('charcoal_k', 60),
                           params.get('charcoal_s', 30), cartoon_detail_px(px_per_mm))


def comparison_thumbnails(raw_image, brightness, contrast, gamma, sharpness, invert, cartoon=None, charcoal=None):
    """[(algorithm, dithered array)]: one thumbnail of `raw_image` per algorithm of COMPARED_ALGORITHMS, with the
    current tone settings (gamma × 100). `cartoon`: (cartoon_r, cartoon_k, engraving width in mm) to apply the
    comic effect at the scale of the thumbnail; `charcoal`: (charcoal_r, charcoal_k, charcoal_s, engraving width in
    mm) for the charcoal effect. Computed on a low resolution miniature: almost instantaneous.

    Args:
        raw_image: PIL grayscale image.
        brightness: −100…+100.
        contrast: −100…+100.
        gamma: gamma × 100.
        sharpness: 0 to 100.
        invert: negative.
        cartoon: comic effect settings, or None.
        charcoal: charcoal effect settings, or None.

    Returns:
        [(algorithm, array), …].
    """
    img = raw_image.copy()
    img.thumbnail((THUMBNAIL_SIZE, THUMBNAIL_SIZE), Image.Resampling.LANCZOS)
    arr = _adjust_tones(img, brightness, contrast, gamma / 100.0)
    if cartoon is not None and cartoon[2] > 0:
        arr = _cartoon(arr, {'cartoon_r': cartoon[0], 'cartoon_k': cartoon[1]}, img.width / cartoon[2])
    if charcoal is not None and charcoal[3] > 0:
        arr = _charcoal(arr, {'charcoal_r': charcoal[0], 'charcoal_k': charcoal[1], 'charcoal_s': charcoal[2]},
                        img.width / charcoal[3])
    if sharpness > 0:
        arr = np.array(sharpen_image(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), sharpness),
                       dtype=np.float32)
    if invert:
        arr = 255.0 - arr
    thumbnails = []
    for algo in COMPARED_ALGORITHMS:
        try:
            thumbnails.append((algo, apply_error_diffusion(arr.copy(), algo)))
        except Exception:  # un algorithme en échec ne prive pas des autres vignettes
            continue
    return thumbnails
