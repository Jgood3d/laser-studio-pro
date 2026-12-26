"""2D preview of the box: the panels as they will be cut (same layout as on the bed), with the divider slots, the
engraving (motif, numbers) and the decorations placed on their face.

It zooms like the other previews (ZoomablePreview: wheel, drag, double click). A click on a face chooses it for
the decoration (`face_clicked`); a decoration is dragged with the mouse (`decor_moved`, offset in mm).

The computation of the scale (`fit_transform`) and of the faces (`face_rects`) are simple functions, testable
without a window.
"""
from PyQt6.QtCore import QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen

from laser_studio.plugin_api import format_numbers, tr
from laser_studio.plugin_ui import ZoomablePreview, theme_color

from .geometry import FACE_NAMES
from .labels import panel_label

_MARGIN = 14.0
_MIN_LABEL_PX = 46.0
_DEFAULT_SVG_MM = 20.0
ENGRAVE_COLOR = "#d97706"           # gravure (motif, numéros, décors), comme la légende de l'aperçu


def fit_transform(width, height, view_w, view_h, margin=_MARGIN):
    """(scale px/mm, x offset, y offset of the TOP edge) to centre width x height mm in the view.

    Args:
        width: drawing width in mm.
        height: drawing height in mm.
        view_w: view width in px.
        view_h: view height in px.
        margin: free border in px.

    Returns:
        The tuple (scale in px/mm, x of the left edge in px, y of the top edge in px).
    """
    if width <= 0 or height <= 0:
        return 1.0, margin, margin
    scale = min(max(view_w - 2 * margin, 1.0) / width, max(view_h - 2 * margin, 1.0) / height)
    return scale, (view_w - width * scale) / 2.0, (view_h - height * scale) / 2.0


def face_rects(result):
    """{face: (x0, y0, x1, y1)} in mm (bed reference) of the faces of the box, including those carried by another
    panel (lid of a living hinge, carried by the back).

    Args:
        result: computed `BoxResult`.

    Returns:
        A dictionary {face: (x0, y0, x1, y1)} in mm.
    """
    rects = {}
    for panel in result.panels:
        if panel.name in FACE_NAMES:
            rects.setdefault(panel.name, panel.bounds())
        for face, (u0, v0, u1, v1) in panel.faces.items():
            rects[face] = (u0 + panel.x, v0 + panel.y, u1 + panel.x, v1 + panel.y)
    return rects


class BoxPreview(ZoomablePreview):
    """Drawing of the panels; `set_result()` or `set_error()` refreshes the display."""

    face_clicked = pyqtSignal(str)
    decor_clicked = pyqtSignal(int)
    decor_moved = pyqtSignal(int, float, float)          # n° du décor, nouveau décalage (dx, dy) en mm

    def __init__(self, parent=None):
        super().__init__(parent)
        self._result = None
        self._decors = []
        self._current = -1                    # décor choisi dans la liste (encadré)
        self._too_big = False
        self._error = ""
        self._decor_rects = []                # [(n°, QRectF écran)] au dernier dessin, pour la souris
        self._moving = None                   # (n°, position de départ, dx, dy de départ)
        self.setMinimumSize(320, 260)
        self.setAccessibleName(tr("box.preview_accessible"))

    def set_result(self, result, decors=(), too_big=False, current=-1):
        """Show a computed box and its decorations.

        Args:
            result: `BoxResult` to draw.
            decors: list of `BoxDecor`.
            too_big: True if the layout does not fit the bed.
            current: index of the decoration being edited, -1 for none.
        """
        self._result, self._decors, self._too_big, self._error = result, list(decors), bool(too_big), ""
        self._current = current
        self.update()

    def set_decors(self, decors, current=-1):
        """Replace the displayed decorations.

        Args:
            decors: list of `BoxDecor`.
            current: index of the decoration being edited, -1 for none.
        """
        self._decors, self._current = list(decors), current
        self.update()

    def set_error(self, message):
        """Show an error message instead of the box.

        Args:
            message: text shown instead of the box.
        """
        self._result, self._error = None, message
        self.update()

    # ------------------------------------------------------------------
    def _view(self):
        """(scale px/mm, screen x of the left edge, screen y of the top edge), zoom and panning included."""
        result = self._result
        scale, ox, oy = fit_transform(result.width, result.height, self.width(), self.height())
        cx, cy = self.width() / 2.0, self.height() / 2.0
        return (scale * self.zoom, cx + (ox - cx) * self.zoom + self.pan.x(),
                cy + (oy - cy) * self.zoom + self.pan.y())

    def face_at(self, pos):
        """Face of the box under the screen point `pos`, or None.

        Args:
            pos: point in widget coordinates (px).

        Returns:
            The face name, or None.
        """
        if self._result is None:
            return None
        scale, ox, oy = self._view()
        x, y = (pos.x() - ox) / scale, self._result.height - (pos.y() - oy) / scale
        rects = face_rects(self._result)
        carried = [face for panel in self._result.panels for face in panel.faces]
        for face in carried + [f for f in rects if f not in carried]:     # couvercle porté avant sa paroi
            x0, y0, x1, y1 = rects[face]
            if x0 <= x <= x1 and y0 <= y <= y1:
                return face
        return None

    def mousePressEvent(self, event):
        """Grab a decoration, choose a face or start panning.

        Args:
            event: mouse event.
        """
        for index, rect in reversed(self._decor_rects):
            if rect.contains(event.position()):
                decor = self._decors[index]
                self._moving = (index, event.position(), decor.dx, decor.dy)
                self.decor_clicked.emit(index)
                return
        face = self.face_at(event.position())
        if face is not None:
            self.face_clicked.emit(face)
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        """Drag the grabbed decoration, or pan.

        Args:
            event: mouse event.
        """
        if self._moving is None:
            super().mouseMoveEvent(event)
            return
        index, start, dx, dy = self._moving
        scale = self._view()[0]
        delta = event.position() - start
        self.decor_moved.emit(index, round(dx + delta.x() / scale, 1), round(dy - delta.y() / scale, 1))

    def mouseReleaseEvent(self, event):
        """Release the decoration or stop panning.

        Args:
            event: mouse event.
        """
        self._moving = None
        super().mouseReleaseEvent(event)

    # ------------------------------------------------------------------
    def paintEvent(self, _event):
        """Draw the panels and decorations.

        Args:
            _event: paint event, unused.
        """
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), theme_color("canvas", "#1a1d24"))
        cut = self.palette().windowText().color()
        ink = theme_color("canvas_label", "#8a93a6")
        self._decor_rects = []
        if self._result is None:
            painter.setPen(cut)
            painter.drawText(QRectF(self.rect()).adjusted(_MARGIN, _MARGIN, -_MARGIN, -_MARGIN),
                             int(Qt.AlignmentFlag.AlignCenter.value) | int(Qt.TextFlag.TextWordWrap.value), self._error)
            return
        result = self._result
        scale, ox, oy = self._view()

        def screen(x, y):
            return QPointF(ox + x * scale, oy + (result.height - y) * scale)

        def polygon(points):
            path = QPainterPath()
            path.moveTo(screen(*points[0]))
            for point in points[1:]:
                path.lineTo(screen(*point))
            path.closeSubpath()
            return path

        fill = QColor(cut)
        fill.setAlpha(34)
        label_font = QFont(self.font())
        label_font.setPointSizeF(max(self.font().pointSizeF() - 1.0, 7.0))
        painter.setFont(label_font)
        for panel in result.panels:
            path = polygon(panel.placed())
            for hole in panel.placed_holes():
                path.addPath(polygon(hole))              # remplissage pair-impair : le trou reste vide
            path.setFillRule(Qt.FillRule.OddEvenFill)
            painter.setPen(QPen(cut, 1.2))
            painter.setBrush(fill)
            painter.drawPath(path)
            painter.setPen(QPen(cut, 0.8))
            for slit in panel.placed_slits():            # fentes de la charnière vivante
                painter.drawLine(screen(*slit[0]), screen(*slit[1]))
            x0, y0, x1, y1 = panel.bounds()
            painter.setPen(ink)
            if (x1 - x0) * scale >= _MIN_LABEL_PX:          # pas d'étiquette sur les petites plaques de charnière
                painter.drawText(QRectF(screen(x0, y1), screen(x1, y0)).adjusted(5, 3, -3, -3),
                                 Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop, panel_label(panel.name))
            for face, (u0, v0, u1, v1) in panel.faces.items():     # face portée (couvercle à charnière)
                painter.drawText(QRectF(screen(u0 + panel.x, v1 + panel.y), screen(u1 + panel.x, v0 + panel.y))
                                 .adjusted(5, 3, -3, -3),
                                 Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop, panel_label(face))
        accent = QColor(ENGRAVE_COLOR)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(accent, 1.0))
        for loop in result.motif:                                # motif gravé
            painter.drawPath(polygon(loop))
        for text, x, y, size in result.index:                    # numéros de pièce gravés
            centre = screen(x, y)
            half = size * scale
            painter.drawText(QRectF(centre.x() - half * 2, centre.y() - half, half * 4, half * 2),
                             Qt.AlignmentFlag.AlignCenter, text)
        self._paint_decors(painter, result, scale, screen, accent)
        if self._too_big:
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(accent, 1.5, Qt.PenStyle.DashLine))
            painter.drawRect(QRectF(screen(0, result.height), screen(result.width, 0)).adjusted(-3, -3, 3, 3))
        painter.setFont(label_font)
        painter.setPen(ink)
        painter.drawText(QRectF(self.rect()).adjusted(4, 0, -4, -2),
                         Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom,
                         format_numbers(tr("box.preview_footprint"), fw=float(result.width), fh=float(result.height)))

    def _paint_decors(self, painter, result, scale, screen, accent):
        by_name = result.face_panels()
        for index, decor in enumerate(self._decors):
            panel = by_name.get(decor.face)
            if panel is None:
                continue                                  # face absente (ex. dessus d'une boîte ouverte)
            fx, fy = panel.face_center()
            centre = screen(fx + decor.dx, fy + decor.dy)
            painter.setPen(accent)
            if decor.kind == "text":
                if not decor.text.strip():
                    continue
                font = QFont(decor.font_family)
                font.setPixelSize(max(int(decor.size_mm * scale), 5))
                font.setBold(decor.bold)
                font.setItalic(decor.italic)
                painter.setFont(font)
                box = painter.boundingRect(QRectF(centre.x() - 2000, centre.y() - 1000, 4000, 2000),
                                           Qt.AlignmentFlag.AlignCenter, decor.text)
                painter.drawText(box, Qt.AlignmentFlag.AlignCenter, decor.text)
            else:
                side = (decor.width_mm if decor.width_mm > 0 else _DEFAULT_SVG_MM) * scale
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.setPen(QPen(accent, 1.2, Qt.PenStyle.DashLine))
                box = QRectF(centre.x() - side / 2, centre.y() - side / 2, side, side)
                painter.drawRect(box)
                painter.drawText(box, Qt.AlignmentFlag.AlignCenter, "SVG")
            self._decor_rects.append((index, box))
            if index == self._current:
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.setPen(QPen(accent, 1.0, Qt.PenStyle.DotLine))
                painter.drawRect(box.adjusted(-3, -2, 3, 2))
