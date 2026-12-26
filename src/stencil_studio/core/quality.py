"""Manufacturing quality of a stencil: what the cleaning removes and which links are too thin.

The details removed (too small, or too far for a bridge) and the links of material thinner than the
"smallest detail" are shown in the preview and can be corrected:

    thin = thin_mask(res.mat, ppm, p.min_feature_mm)     # 1 = material too narrow (breaks in wood)
    mat = thicken(mat, ppm, p.min_feature_mm)            # thin links widened to the smallest detail
    report(res, p)                                       # {"removed", "removed_mm2", "thin_mm", "falling"}
    paint(image, res, p)                                 # orange: removed; blue: fragile ("result" preview)

Part of the Stencil Studio computation (see `core/__init__.py`); no interface.
"""
import cv2
import numpy as np

REMOVED_RGB = (255, 140, 0)      # orange : détails retirés par le nettoyage
THIN_RGB = (40, 120, 255)        # bleu : attaches plus fines que le plus petit détail


def _disk(d):
    d = max(3, int(d) | 1)
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (d, d))


def thin_mask(mat, ppm, min_mm):
    """Material narrower than `min_mm`: what a morphological opening of that diameter removes.

    Crumbs (sharp corners, smaller than a disc of that diameter) do not count.

    Args:
        mat: Material mask (non zero = material).
        ppm: Scale in px per mm.
        min_mm: Smallest width in mm.

    Returns:
        A 0/1 uint8 mask of the thin material.
    """
    d = min_mm * ppm
    mat = (mat > 0).astype(np.uint8)
    thin = mat & (1 - cv2.morphologyEx(mat, cv2.MORPH_OPEN, _disk(d)))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(thin, connectivity=8)
    keep = np.zeros(n, np.uint8)
    keep[1:] = stats[1:, cv2.CC_STAT_AREA] >= max(4.0, 0.8 * d * d)
    return keep[lab]


def thicken(mat, ppm, min_mm):
    """Widen the links thinner than `min_mm` up to that diameter (material gains on the neighbouring holes).

    Args:
        mat: Material mask (1 = material).
        ppm: Scale in px per mm.
        min_mm: Smallest width in mm.

    Returns:
        The new mask, or `mat` itself if nothing is thin.
    """
    thin = thin_mask(mat, ppm, min_mm)
    if not thin.any():
        return mat
    grown = cv2.dilate(thin, _disk(min_mm * ppm / 2 + 1))
    return (mat | grown).astype(mat.dtype)


def report(res, p):
    """Summary of the manufacturing quality of a result.

    Args:
        res: `Result` of the computation.
        p: Settings (`Params`) it was computed with.

    Returns:
        A dictionary: `removed` (number of details), `removed_mm2`, `thin_mm` (estimated length of the fragile
        links) and `falling` (pieces that will drop out). Only `removed` is measured for multilayer and
        engraving results.
    """
    ppm = res.mat.shape[1] / res.w_mm if res.w_mm else 1.0
    out = {"removed": int(res.stats.get("dropped") or 0), "removed_mm2": 0.0, "thin_mm": 0.0, "falling": 0}
    if res.layers is not None or res.engrave is not None:
        return out
    if res.removed is not None:
        out["removed_mm2"] = round(float(res.removed.sum()) / ppm ** 2, 1)
    thin = thin_mask(res.mat, ppm, p.min_feature_mm)
    # longueur ≈ surface / largeur moyenne (moitié du plus petit détail, à peu près)
    out["thin_mm"] = round(float(thin.sum()) / max(1.0, 0.5 * p.min_feature_mm * ppm) / ppm, 1)
    if not p.loose and not p.keep_islands:
        out["falling"] = max(0, cv2.connectedComponents((res.mat > 0).astype(np.uint8), connectivity=8)[0] - 2)
    return out


def paint(image, res, p):
    """Draw the removed details in orange and the fragile links in blue on a "result" preview.

    Args:
        image: RGB preview at the size of the material mask.
        res: `Result` of the computation.
        p: Settings (`Params`) it was computed with.

    Returns:
        A painted copy, or `image` itself for multilayer or engraving results or if the sizes differ.
    """
    if res.layers is not None or res.engrave is not None or image.shape[:2] != res.mat.shape:
        return image
    out = image.copy()
    ppm = res.mat.shape[1] / res.w_mm if res.w_mm else 1.0
    if res.removed is not None:
        out[res.removed > 0] = REMOVED_RGB
    thin = thin_mask(res.mat, ppm, p.min_feature_mm)
    thin[res.bridges > 0] = 0
    thin = cv2.dilate(thin, _disk(max(3, ppm * 0.6)))     # élargi à l'écran : une attache fine se voit de loin
    out[thin > 0] = THIN_RGB
    return out
