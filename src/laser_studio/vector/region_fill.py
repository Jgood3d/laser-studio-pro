"""Remplissage par région (outil Modifier, mode « Région ») : la zone fermée par des traits qui se croisent, autour
d'un point cliqué, devient une forme, même si aucun objet ne la dessine seul (comme le seau de peinture
d'Inkscape). Les traits sont dessinés sur une image, la zone est remplie depuis le point (OpenCV), puis son contour
est relu en polygones. Sans Qt ; coordonnées en mm.

    regions = RegionMap(polylignes)          # une fois par état du dessin
    contours = regions.region_at(x, y)       # [extérieur, trous…] en mm, ou None (zone ouverte)
"""
import cv2
import numpy as np

MAX_PX = 2000            # plus grand côté de l'image des traits
MAX_PX_PER_MM = 20.0     # précision au mieux : 0,05 mm
MARGIN_MM = 1.0
SIMPLIFY_PX = 0.7        # écart toléré en relisant le contour (pixels)


class RegionMap:
    """Image des `polylines` [[(x, y)…]…] (mm), gardée pour remplir plusieurs points sans la redessiner."""

    def __init__(self, polylines):
        points = [p for line in polylines for p in line]
        self.image = None
        if not points:
            return
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        self.left, self.top = min(xs) - MARGIN_MM, max(ys) + MARGIN_MM
        width, height = max(xs) + MARGIN_MM - self.left, self.top - (min(ys) - MARGIN_MM)
        self.scale = min(MAX_PX_PER_MM, MAX_PX / max(width, height, 1e-6))
        self.image = np.zeros((int(height * self.scale) + 2, int(width * self.scale) + 2), np.uint8)
        for line in polylines:
            if len(line) >= 2:
                pixels = np.array([self._to_px(x, y) for x, y in line], np.int32)
                cv2.polylines(self.image, [pixels], False, 255, 1)

    def _to_px(self, x, y):
        return round((x - self.left) * self.scale), round((self.top - y) * self.scale)

    def _to_mm(self, px, py):
        return self.left + px / self.scale, self.top - py / self.scale

    def region_at(self, x, y):
        """[contour extérieur, trous…] (listes de (x, y) mm) de la zone fermée autour de (x, y) ; None hors des
        traits, sur un trait, ou si la zone n'est pas fermée (elle atteint le bord de l'image)."""
        if self.image is None:
            return None
        px, py = self._to_px(x, y)
        h, w = self.image.shape
        if not (0 < px < w - 1 and 0 < py < h - 1) or self.image[py, px]:
            return None
        mask = np.zeros((h + 2, w + 2), np.uint8)
        cv2.floodFill(self.image, mask, (px, py), 0, flags=4 | (255 << 8) | cv2.FLOODFILL_MASK_ONLY)
        region = mask[1:-1, 1:-1]
        if region[0, :].any() or region[-1, :].any() or region[:, 0].any() or region[:, -1].any():
            return None
        # Un pixel de plus : le bord de la zone revient au milieu des traits qui la ferment.
        region = cv2.dilate(region, np.ones((3, 3), np.uint8))
        contours, hierarchy = cv2.findContours(region, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            return None
        outer = max(range(len(contours)), key=lambda i: cv2.contourArea(contours[i]))
        keep = [outer] + [i for i in range(len(contours)) if hierarchy[0][i][3] == outer]
        result = []
        for i in keep:
            poly = cv2.approxPolyDP(contours[i], SIMPLIFY_PX, True).reshape(-1, 2)
            if len(poly) >= 3:
                result.append([self._to_mm(float(px), float(py)) for px, py in poly])
        return result or None
