"""Qualité de fabrication d'un pochoir : ce que le nettoyage retire (détails trop petits ou trop loin pour un pont)
et les attaches de matière plus fines que le « plus petit détail », pour les montrer dans l'aperçu et les corriger.

    thin = thin_mask(res.mat, ppm, p.min_feature_mm)     # 1 = matière trop étroite (casse dans le bois)
    mat = thicken(mat, ppm, p.min_feature_mm)            # attaches fines élargies au plus petit détail
    report(res, p)                                       # {"removed", "removed_mm2", "thin_mm", "falling"}
    paint(image, res, p)                                 # orange : retiré ; bleu : fragile (aperçu « result »)

Partie du calcul de Stencil Studio (voir core/__init__.py) ; sans interface.
"""
import cv2
import numpy as np

REMOVED_RGB = (255, 140, 0)      # orange : détails retirés par le nettoyage
THIN_RGB = (40, 120, 255)        # bleu : attaches plus fines que le plus petit détail


def _disk(d):
    d = max(3, int(d) | 1)
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (d, d))


def thin_mask(mat, ppm, min_mm):
    """Matière plus étroite que `min_mm` (0/1) : ce qu'une ouverture morphologique de ce diamètre fait disparaître.
    Les miettes (coins vifs, moins d'un disque de ce diamètre) ne comptent pas."""
    d = min_mm * ppm
    mat = (mat > 0).astype(np.uint8)
    thin = mat & (1 - cv2.morphologyEx(mat, cv2.MORPH_OPEN, _disk(d)))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(thin, connectivity=8)
    keep = np.zeros(n, np.uint8)
    keep[1:] = stats[1:, cv2.CC_STAT_AREA] >= max(4.0, 0.8 * d * d)
    return keep[lab]


def thicken(mat, ppm, min_mm):
    """Élargit les attaches plus fines que `min_mm` jusqu'à ce diamètre (la matière gagne sur les trous voisins)."""
    thin = thin_mask(mat, ppm, min_mm)
    if not thin.any():
        return mat
    grown = cv2.dilate(thin, _disk(min_mm * ppm / 2 + 1))
    return (mat | grown).astype(mat.dtype)


def report(res, p):
    """Bilan : détails retirés (nombre, mm²), longueur des attaches fragiles (mm, estimée), morceaux qui tombent."""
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
    """Aperçu « result » (RGB, à la taille de la matière) avec les détails retirés en orange et les attaches
    fragiles en bleu ; les ponts restent rouges. Rend une copie, ou l'image telle quelle si les tailles diffèrent."""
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
