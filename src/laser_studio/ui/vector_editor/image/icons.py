"""Icons of the bar of a canvas image, drawn in the text colour of the theme."""
from PyQt6.QtCore import QPointF
from PyQt6.QtGui import QPen, QPolygonF

from laser_studio.ui.utils import painted_icon


def crop_icon(palette):
    """Crop: two crossed set squares, in the text colour of the theme (also for the vector editor).

    Args:
        palette: QPalette giving the colour of the theme.

    Returns:
        The crop icon.
    """
    def draw(painter, color):
        painter.setPen(QPen(color, 2.5))
        painter.drawPolyline(QPolygonF([QPointF(9, 3), QPointF(9, 23), QPointF(29, 23)]))
        painter.drawPolyline(QPolygonF([QPointF(3, 9), QPointF(23, 9), QPointF(23, 29)]))
    return painted_icon(palette, draw)


def original_icon(palette):
    """Show the original: two frames side by side, in the text colour of the theme.

    Args:
        palette: QPalette giving the colour of the theme.

    Returns:
        The "show the original" icon.
    """
    def draw(painter, color):
        painter.setPen(QPen(color, 2.5))
        painter.drawRect(3, 7, 11, 18)
        painter.drawRect(18, 7, 11, 18)
    return painted_icon(palette, draw)
