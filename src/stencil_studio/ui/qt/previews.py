"""Aperçus de la page Qt de Stencil Studio : une image calculée (pochoir, rendu) dans un ZoomablePreview de
plugin_ui (zoom, molette, glisser, double-clic), et la conversion d'un tableau RGB en QImage."""
import numpy as np
from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QImage, QPainter, QPalette

from laser_studio.plugin_ui import ZoomablePreview, theme_color


def to_qimage(rgb):
    """Tableau RGB (h, w, 3) -> QImage (copie : indépendante du tableau)."""
    rgb = np.ascontiguousarray(rgb[..., :3])
    h, w = rgb.shape[:2]
    return QImage(rgb.data, w, h, 3 * w, QImage.Format.Format_RGB888).copy()


class ImagePreview(ZoomablePreview):
    """Image calculée, cadrée dans la zone (zoom 1), sur le fond des aperçus ; texte d'attente sans image."""

    def __init__(self, placeholder="", parent=None):
        super().__init__(parent)
        self.image = None
        self.placeholder = placeholder
        self.setMinimumSize(240, 200)

    def set_image(self, qimage):
        self.image = qimage
        self.update()

    def clear(self):
        self.image = None
        self.update()

    def image_rect(self):
        """Place de l'image dans la zone (px), avec le zoom et le déplacement."""
        w, h = self.image.width(), self.image.height()
        s = min((self.width() - 16) / w, (self.height() - 16) / h) * self.zoom
        return QRectF((self.width() - w * s) / 2 + self.pan.x(), (self.height() - h * s) / 2 + self.pan.y(),
                      w * s, h * s)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), theme_color("canvas", "#1a1d24"))
        if self.image is None:
            painter.setPen(self.palette().color(QPalette.ColorRole.PlaceholderText))
            painter.drawText(self.rect().adjusted(20, 20, -20, -20),
                             Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, self.placeholder)
            return
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, self.zoom < 2)
        painter.drawImage(self.image_rect(), self.image)
