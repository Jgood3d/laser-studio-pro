"""Pure image filters (Pillow, numpy, scipy; without Qt) used by photo processing."""
import numpy as np
from PIL import ImageFilter

SHARPNESS_MAX = 100


def sharpen_radius(lines_per_mm=None):
    """Radius of the filter in pixels: proportional to the engraving resolution (~0.2 mm of detail), bounded. Without
    known resolution (comparison thumbnails): 1 pixel.

    Args:
        lines_per_mm: engraving resolution, None if unknown.

    Returns:
        The radius in pixels.
    """
    if not lines_per_mm or lines_per_mm <= 0:
        return 1.0
    return min(max(0.2 * float(lines_per_mm), 0.8), 4.0)


def sharpen_image(img, amount, lines_per_mm=None):
    """Sharpening (unsharp mask) of a grayscale image.

    amount: 0 (no effect, the image is returned as is) to 100 (very strong). Set BEFORE dithering: a sharp contour
    gives better distributed dots, hence a more readable engraving, especially on small details (faces, text).

    Args:
        img: PIL grayscale image.
        amount: 0 to 100.
        lines_per_mm: engraving resolution, None if unknown.

    Returns:
        The sharpened image, or `img` itself.
    """
    amount = max(0.0, min(float(amount), float(SHARPNESS_MAX)))
    if amount <= 0:
        return img
    return img.filter(ImageFilter.UnsharpMask(radius=sharpen_radius(lines_per_mm),
                                              percent=int(round(amount * 3)), threshold=0))


# -- Effet bande dessinée (à la manière du filtre « Bande dessinée » de GIMP / gegl:cartoon) ---------------

CARTOON_RADIUS_MAX_MM = 5.0      # rayon du masque, en mm sur la pièce gravée
CARTOON_BLACK_DEFAULT = 20       # pourcentage de noir par défaut
# Rayon du flou « détail » (mm) : la valeur du pixel, débarrassée du grain.
_CARTOON_DETAIL_MM = 0.1


def cartoon_filter(arr, radius_px, black_percent, detail_px=1.0):
    """Comic effect on a grayscale image (float array 0–255): the pixels clearly darker than their neighbourhood (the
    edge of the strokes) are blackened, the rest is kept.

    Each pixel (slightly softened, `detail_px`) is compared with the average of its neighbourhood (blur of radius
    `radius_px`, the "mask radius"): relative difference = 1 − pixel / neighbourhood. The threshold is chosen so
    that `black_percent` % of the image is beyond it: these pixels become black, smaller differences darken in
    proportion. Return a new float array; the input image is not modified.

    Args:
        arr: grayscale image, 0 to 255.
        radius_px: mask radius in pixels.
        black_percent: share of the image turned black, 0 to 100.
        detail_px: softening radius in pixels.

    Returns:
        The new float32 array.
    """
    from scipy.ndimage import gaussian_filter     # importé ici : scipy n'est chargé qu'à la première utilisation

    arr = np.asarray(arr, dtype=np.float32)
    black = max(0.0, min(float(black_percent), 100.0)) / 100.0
    if radius_px <= 0 or black <= 0 or arr.size == 0:
        return arr.copy()
    detail = gaussian_filter(arr, sigma=max(float(detail_px), 0.5) / 2.0)
    local = gaussian_filter(arr, sigma=max(float(radius_px), float(detail_px)) / 2.0)
    darker = np.zeros_like(arr)
    np.divide(local - detail, local, out=darker, where=local > 1e-6)       # 1 − pixel / voisinage
    darker = np.clip(darker, 0.0, 1.0)
    ramp = float(np.quantile(darker, 1.0 - black))
    if ramp <= 0.0:
        # Moins de `black_percent` % de pixels plus sombres que leur voisinage : seuls ceux-là noircissent.
        return np.where(darker > 0, 0.0, arr).astype(np.float32)
    factor = 1.0 - np.minimum(darker, ramp) / ramp
    return (arr * factor).astype(np.float32)


def cartoon_radius_px(radius_mm, lines_per_mm):
    """Radius of the mask in pixels of the engraved image (`lines_per_mm` pixels per mm).

    Args:
        radius_mm: mask radius in mm.
        lines_per_mm: resolution of the image.

    Returns:
        The radius in pixels.
    """
    return max(0.0, float(radius_mm)) * float(lines_per_mm or 0)


def cartoon_detail_px(lines_per_mm):
    """Size in pixels of the details of the cartoon effect, according to the engraving resolution.

    Args:
        lines_per_mm: resolution of the image.

    Returns:
        The size in pixels.
    """
    return max(_CARTOON_DETAIL_MM * float(lines_per_mm or 0), 0.5)


# -- Effet fusain : traits gras et estompés, comme un dessin au fusain ----------------------------------------

CHARCOAL_RADIUS_MAX_MM = 5.0     # rayon du trait, en mm sur la pièce gravée
CHARCOAL_BLACK_DEFAULT = 60      # noirceur par défaut (%)
CHARCOAL_SMUDGE_DEFAULT = 30     # estompage par défaut (%)
# Plus la noirceur monte, plus l'exposant qui fonce les demi-teintes du trait est grand (1 à 5).
_CHARCOAL_POWER_PER_PERCENT = 0.04


def charcoal_filter(arr, radius_px, black_percent, smudge_percent, tone_px=1.0):
    """Charcoal effect on a grayscale image (float array 0–255, 255 = white): the line drawing of a "pencil sketch"
    (the image divided by the blurred negative of radius `radius_px`: contours come out dark on a white
    background), darkened by the blackness `black_percent` (0: thin pale stroke, 100: thick black stroke), then
    smudged: `smudge_percent` % of the tones of the photo (softened, `tone_px`) fill the shadows, like charcoal
    smudged with a finger. 0 % smudging: strokes alone on a white background. Return a new float array; the input
    image is not modified.

    Args:
        arr: grayscale image, 0 to 255.
        radius_px: stroke radius in pixels.
        black_percent: blackness of the strokes, 0 to 100.
        smudge_percent: share of the photo tones kept, 0 to 100.
        tone_px: softening radius of the tones in pixels.

    Returns:
        The new float32 array.
    """
    from scipy.ndimage import gaussian_filter     # importé ici : scipy n'est chargé qu'à la première utilisation

    arr = np.asarray(arr, dtype=np.float32)
    if radius_px <= 0 or arr.size == 0:
        return arr.copy()
    black = max(0.0, min(float(black_percent), 100.0))
    smudge = max(0.0, min(float(smudge_percent), 100.0)) / 100.0
    blurred_negative = gaussian_filter(255.0 - arr, sigma=max(float(radius_px), 1.0) / 2.0)
    sketch = np.clip(arr * 255.0 / np.maximum(255.0 - blurred_negative, 1.0), 0.0, 255.0)
    lines = 255.0 * (sketch / 255.0) ** (1.0 + black * _CHARCOAL_POWER_PER_PERCENT)
    if smudge > 0:
        tones = gaussian_filter(arr, sigma=max(float(tone_px), 0.5) / 2.0)
        lines = lines * ((1.0 - smudge) + smudge * np.clip(tones, 0.0, 255.0) / 255.0)
    return np.clip(lines, 0.0, 255.0).astype(np.float32)
