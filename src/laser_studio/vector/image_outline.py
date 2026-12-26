"""Contour of the subject of an engraved image (RasterObject), to cut around it.

The subject is the part of the image when it is cut out (transparent areas), otherwise what stands out from the
background (image.relief.subject_mask, like the silhouette cut of the relief). The contour is returned in mm in
the local coordinates of the image; the caller places it with `world_transform()` (rotation, mirrors, position).

    path = silhouette_local(raster_object)      # closed QPainterPath, or None if the image is uniform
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
    """uint8 mask (1 = subject): the part if the image is cut out, otherwise the subject found in the gray levels."""
    if alpha.min() < ALPHA_KEPT <= alpha.max():
        return (alpha >= ALPHA_KEPT).astype(np.uint8)
    return subject_mask(gray).astype(np.uint8)


def silhouette_local(obj):
    """Outer contour of the subject of `obj` (holes filled): closed QPainterPath, in mm in the local coordinates of
    the image (origin bottom left, Y upwards on the bed side, like `obj.local_path()`); None if there is nothing
    to surround (uniform image).

    Args:
        obj: image object.

    Returns:
        The closed `QPainterPath`, or None.
    """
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
