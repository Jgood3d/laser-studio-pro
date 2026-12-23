"""Contour du sujet d'une image gravée (RasterObject), pour découper autour d'elle.

Le sujet est la pièce de l'image quand elle est découpée (zones transparentes), sinon ce qui se distingue du fond
(image.relief.subject_mask, comme la découpe en silhouette du relief). Le contour est rendu en mm dans le repère
local de l'image ; l'appelant le place avec `world_transform()` (rotation, miroirs, position).

    path = silhouette_local(raster_object)      # QPainterPath fermé, ou None si l'image est unie
"""
import cv2
import numpy as np
from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QPainterPath, QPolygonF

from laser_studio.image.relief import subject_mask

# Côté le plus long (px) sur lequel le contour est cherché : au-delà, l'image est réduite.
MAX_SIDE_PX = 1200
# Écart (mm) toléré entre le contour trouvé et sa version simplifiée.
SIMPLIFY_MM = 0.05
# Un pixel de masque à partir de cette valeur fait partie de la pièce.
ALPHA_KEPT = 128


def _mask(gray, alpha):
    """Masque uint8 (1 = sujet) : la pièce si l'image est découpée, sinon le sujet repéré dans les niveaux de gris."""
    if alpha.min() < ALPHA_KEPT <= alpha.max():
        return (alpha >= ALPHA_KEPT).astype(np.uint8)
    return subject_mask(gray).astype(np.uint8)


def silhouette_local(obj):
    """Contour extérieur du sujet de `obj` (trous bouchés) : QPainterPath fermé, en mm dans le repère local de
    l'image (origine en bas à gauche, Y vers le haut côté plateau, comme `obj.local_path()`) ; None si rien à
    entourer (image unie)."""
    gray, alpha = obj.cropped_arrays()
    mask = _mask(gray, alpha)
    height, width = mask.shape
    scale = min(1.0, MAX_SIDE_PX / max(height, width))
    if scale < 1.0:
        mask = cv2.resize(mask, (max(1, round(width * scale)), max(1, round(height * scale))),
                          interpolation=cv2.INTER_NEAREST)
    if not mask.any():
        return None
    mask = cv2.copyMakeBorder(mask, 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=0)      # un sujet au bord se ferme
    contours, _hierarchy = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not contours:
        return None
    rows, columns = mask.shape[0] - 2, mask.shape[1] - 2
    px_x, px_y = obj.width_mm / columns, obj.height_mm / rows
    biggest = max(contours, key=cv2.contourArea)
    points = cv2.approxPolyDP(biggest, SIMPLIFY_MM / ((px_x + px_y) / 2.0), True)[:, 0, :]
    if len(points) < 3:
        return None
    polygon = QPolygonF([QPointF((x - 1 + 0.5) * px_x, -obj.height_mm + (y - 1 + 0.5) * px_y)
                         for x, y in points.tolist()])
    path = QPainterPath()
    path.addPolygon(polygon)
    path.closeSubpath()
    path.setFillRule(Qt.FillRule.OddEvenFill)
    return path
