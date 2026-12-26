"""Engraving resolution of an image: lines/mm, DPI, laser focal, and quality of the line spacing relative to the spot
size. Without Qt.

    lmm = dpi_to_lmm(254)                  # 10 lines/mm
    quality = resolution_quality(0.1, 15)  # spacing of 0.067 mm for a 0.1 mm spot: too fine
"""

MM_PER_INCH = 25.4
DEFAULT_FOCAL_MM = 0.1


def dpi_to_lmm(dpi):
    """1 inch = 25.4 mm: lines/mm = DPI / 25.4.

    Args:
        dpi: dots per inch.

    Returns:
        Lines per mm.
    """
    return dpi / MM_PER_INCH


def lmm_to_dpi(lmm):
    """Lines per millimetre converted to dots per inch.

    Args:
        lmm: lines per mm.

    Returns:
        Dots per inch.
    """
    return lmm * MM_PER_INCH


def focal_to_lmm(focal_mm):
    """Lines/mm matched to the spot size (one line per spot width); a zero or negative spot counts as
    DEFAULT_FOCAL_MM.

    Args:
        focal_mm: spot size in mm.

    Returns:
        Lines per mm.
    """
    if focal_mm <= 0:
        focal_mm = DEFAULT_FOCAL_MM
    return 1.0 / focal_mm


def clamp(value, minimum, maximum):
    """`value` brought back between `minimum` and `maximum`.

    Args:
        value: number to bound.
        minimum: lower bound.
        maximum: upper bound.

    Returns:
        The bounded value.
    """
    return max(minimum, min(maximum, value))


# En dessous de ce rapport écart / focale, on prévient (réglage trop fin).
WARN_BELOW_RATIO = 0.9


def resolution_quality(focal_mm, lmm):
    """Rating of the line spacing, in multiples of the focal (thresholds matched to a 5 zone reference table):
    (spacing in mm, spacing / focal ratio, text key, color), or None if the focal or the lines/mm are not positive.

    Args:
        focal_mm: spot size in mm.
        lmm: lines per mm.

    Returns:
        (spacing, ratio, text key, color), or None.
    """
    if focal_mm <= 0 or lmm <= 0:
        return None
    spacing = 1.0 / lmm
    ratio = spacing / focal_mm
    if ratio < 0.6:
        key, color = "image.quality_too_fine", "#e05656"      # forte surgravure, risque de brûlure
    elif ratio < 0.9:
        key, color = "image.quality_fine", "#e0a656"          # surgravure probable
    elif ratio < 1.25:
        key, color = "image.quality_fine_ok", "#999999"       # fin mais correct
    elif ratio <= 2.25:
        key, color = "image.quality_recommended", "#56c271"   # zone recommandée
    else:
        key, color = "image.quality_coarse", "#999999"        # grossier mais correct
    return spacing, ratio, key, color
