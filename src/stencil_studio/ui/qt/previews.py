"""Aperçus de la page Qt de Stencil Studio : une image calculée (pochoir, rendu) dans un ZoomablePreview de
plugin_ui (zoom, molette, glisser, double-clic), et la conversion d'un tableau RGB en QImage.

ResultView ajoute ce qui se trace sur le pochoir, comme la page web (MB, GV, segDist) : ponts manuels (trait court en
travers d'une découpe à garder ; ici on peut aussi les déplacer) et guides du low poly (sommets et arêtes), en
fractions de l'image (0..1), comme le calcul les reçoit (« mbr », « lpg »)."""
import math

import numpy as np
from PyQt6.QtCore import QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QImage, QPainter, QPalette, QPen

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


GUIDE_COLOR, BRIDGE_COLOR = QColor("#35d0ff"), QColor("#d83a3a")
CLICK_PX = 6                      # en dessous, un glisser est un clic
NEAR_PX = 10                      # distance (px d'écran) pour attraper un pont ou un guide


def segment_distance(p, s, w, h):
    """Distance en pixels d'écran du point `p` (x, y) au segment `s` (x1, y1, x2, y2), en fractions (segDist)."""
    ax, ay, bx, by, px, py = s[0] * w, s[1] * h, s[2] * w, s[3] * h, p[0] * w, p[1] * h
    dx, dy = bx - ax, by - ay
    length = dx * dx + dy * dy or 1
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / length))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


class ResultView(ImagePreview):
    """Pochoir calculé, sur lequel on trace (mode « bridge » ou « guide », None : zoom et glisser seulement).

    Pont : glisser dans le vide en pose un ; glisser un pont le déplace ; un clic dessus le retire. Guide : un clic
    pose un sommet (ou retire le sommet / l'arête sous la souris), glisser pose une arête. `edited` : ponts ou
    guides changés."""

    edited = pyqtSignal()

    def __init__(self, placeholder="", parent=None):
        super().__init__(placeholder, parent)
        self.mode = None
        self.show_guides = False
        self.bridges = []                # [[x1, y1, x2, y2]]
        self.guides = {"pts": [], "edges": []}
        self._trace = None               # [départ, point courant, pont déplacé ou None, ponts avant]
        self.setMouseTracking(True)

    def _fraction(self, pos):
        r = self.image_rect()
        return (min(1.0, max(0.0, (pos.x() - r.x()) / r.width())), min(1.0, max(0.0, (pos.y() - r.y()) / r.height())))

    def _nearest_bridge(self, p):
        r = self.image_rect()
        near = [(segment_distance(p, s, r.width(), r.height()), i) for i, s in enumerate(self.bridges)]
        near = [n for n in near if n[0] < NEAR_PX]
        return min(near)[1] if near else None

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.image is None:
            return
        r = self.image_rect()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        def point(x, y):
            return QPointF(r.x() + x * r.width(), r.y() + y * r.height())
        if self.mode == "bridge":        # ponts posés : visibles tout de suite, avant le calcul suivant
            painter.setPen(QPen(BRIDGE_COLOR, 3, cap=Qt.PenCapStyle.RoundCap))
            for s in self.bridges:
                painter.drawLine(point(s[0], s[1]), point(s[2], s[3]))
        if self.show_guides:
            painter.setPen(QPen(GUIDE_COLOR, 2.5, cap=Qt.PenCapStyle.RoundCap))
            for s in self.guides["edges"]:
                painter.drawLine(point(s[0], s[1]), point(s[2], s[3]))
            painter.setBrush(GUIDE_COLOR)
            painter.setPen(QPen(Qt.GlobalColor.white, 1.5))
            for q in self.guides["pts"]:
                painter.drawEllipse(point(q[0], q[1]), 5, 5)
        if self._trace and self._trace[2] is None:
            guide = self.mode == "guide"
            painter.setPen(QPen(GUIDE_COLOR if guide else BRIDGE_COLOR, 2.5 if guide else 4,
                                Qt.PenStyle.DashLine if guide else Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            (ax, ay), (bx, by) = self._trace[0], self._trace[1]
            painter.drawLine(point(ax, ay), point(bx, by))

    def mousePressEvent(self, event):
        if self.mode is None or self.image is None or event.button() != Qt.MouseButton.LeftButton:
            super().mousePressEvent(event)
            return
        p = self._fraction(event.position())
        moved = self._nearest_bridge(p) if self.mode == "bridge" else None
        self._trace = [p, p, moved, [list(s) for s in self.bridges]]

    def mouseMoveEvent(self, event):
        if self._trace is None:
            super().mouseMoveEvent(event)
            self.setCursor(Qt.CursorShape.CrossCursor if self.mode else Qt.CursorShape.ArrowCursor)
            return
        p = self._fraction(event.position())
        self._trace[1] = p
        start, _p, moved, before = self._trace
        if moved is not None:            # pont déplacé : il suit la souris
            dx, dy = p[0] - start[0], p[1] - start[1]
            s = before[moved]
            self.bridges[moved] = [round(min(1.0, max(0.0, v + (dx if i % 2 == 0 else dy))), 4)
                                   for i, v in enumerate(s)]
        self.update()

    def mouseReleaseEvent(self, event):
        if self._trace is None:
            super().mouseReleaseEvent(event)
            return
        (ax, ay), (bx, by), moved, before = self._trace
        self._trace = None
        r = self.image_rect()
        w, h = r.width(), r.height()
        click = math.hypot((bx - ax) * w, (by - ay) * h) < CLICK_PX
        f = lambda v: round(v, 4)                       # noqa: E731
        if self.mode == "bridge":
            if moved is not None and click:             # clic sur un pont : retiré
                self.bridges = [s for i, s in enumerate(before) if i != moved]
            elif moved is None and click:               # clic dans le vide : rien
                self.update()
                return
            elif moved is None:
                self.bridges.append([f(ax), f(ay), f(bx), f(by)])
        else:
            if click:                                   # clic : retire un sommet ou une arête, sinon pose un sommet
                pts, edges = self.guides["pts"], self.guides["edges"]
                pi = next((i for i, q in enumerate(pts) if math.hypot((q[0] - ax) * w, (q[1] - ay) * h) < NEAR_PX),
                          None)
                ei = next((i for i, s in enumerate(edges) if segment_distance((ax, ay), s, w, h) < 8), None)
                if pi is not None:
                    del pts[pi]
                elif ei is not None:
                    del edges[ei]
                else:
                    pts.append([f(ax), f(ay)])
            else:
                self.guides["edges"].append([f(ax), f(ay), f(bx), f(by)])
        self.update()
        self.edited.emit()
