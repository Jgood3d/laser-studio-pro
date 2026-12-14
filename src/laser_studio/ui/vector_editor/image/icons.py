"""Icônes de la barre d'une image du canevas, dessinées dans la couleur du texte du thème."""
from PyQt6.QtCore import QPointF
from PyQt6.QtGui import QPen, QPolygonF

from laser_studio.ui.utils import painted_icon


def crop_icon(palette):
    """Recadrer : deux équerres croisées, dans la couleur du texte du thème (aussi pour l'éditeur vectoriel)."""
    def draw(painter, color):
        painter.setPen(QPen(color, 2.5))
        painter.drawPolyline(QPolygonF([QPointF(9, 3), QPointF(9, 23), QPointF(29, 23)]))
        painter.drawPolyline(QPolygonF([QPointF(3, 9), QPointF(23, 9), QPointF(23, 29)]))
    return painted_icon(palette, draw)


def original_icon(palette):
    """Afficher l'originale : deux cadres côte à côte, dans la couleur du texte du thème."""
    def draw(painter, color):
        painter.setPen(QPen(color, 2.5))
        painter.drawRect(3, 7, 11, 18)
        painter.drawRect(18, 7, 11, 18)
    return painted_icon(palette, draw)
