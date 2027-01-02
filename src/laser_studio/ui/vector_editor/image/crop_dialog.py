""""Recadrer" (crop) window of a canvas image: the whole image (as loaded or rotated) and the frame to keep, drawn
with the mouse.

- drag outside the frame: draw a new frame;
- drag inside the frame: move it;
- drag a corner or an edge: resize it;
- "Format" list: free frame, proportions of the image, 1:1, 5:4, 4:3, 3:2, 16:9 or custom format. A format at
  once places the largest possible frame, centred, and stays locked when drawing, moving or resizing: the frame
  does not leave the image and the corner (or edge) opposite to the dragged one does not move; "Rotate the
  format" switches between landscape and portrait.

    dialog = CropDialog(image_pil, crop_box, mm_per_px, window)
    dialog.accepted.connect(lambda: image_controller.crop(dialog.box()))     # box() None: whole image
    dialog.show()        # not modal: moves alone, without dragging the main window
"""
from PyQt6.QtCore import QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QBrush, QColor, QImage, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QGraphicsPixmapItem, QGraphicsScene, QGraphicsView, QHBoxLayout,
    QLabel, QPushButton, QSpinBox, QVBoxLayout,
)

from laser_studio.i18n import tr
from laser_studio.image.size import content_box
from laser_studio.ui.app.theme import theme_color
from laser_studio.ui.widgets.screen_fit import fit_to_screen

# Distance (screen pixels) at which a click catches a corner or an edge of the frame.
GRAB_PX = 10
# Smallest accepted frame (image pixels).
MIN_SIZE_PX = 4
# Formats of the list: (key, (width, height) in landscape); "free", "image" and "custom": no fixed ratio.
FORMATS = (("free", None), ("image", None), ("1:1", (1, 1)), ("5:4", (5, 4)), ("4:3", (4, 3)), ("3:2", (3, 2)),
           ("16:9", (16, 9)), ("custom", None))
FORMAT_TEXTS = {"free": "img.crop_format_free", "image": "img.crop_format_image", "1:1": "img.crop_format_square",
                "3:2": "img.crop_format_photo", "custom": "img.crop_format_custom"}
CUSTOM_MAX = 99


def pil_to_qimage(image):
    """PIL image -> QImage (grayscale), copied: independent of the PIL buffer.

    Args:
        image: PIL image.

    Returns:
        A grayscale QImage with its own copy of the pixels.
    """
    gray = image if image.mode == "L" else image.convert("L")
    data = gray.tobytes()
    return QImage(data, gray.width, gray.height, gray.width, QImage.Format.Format_Grayscale8).copy()


class CropView(QGraphicsView):
    """Image and crop frame (`rect`, in image pixels). Emits rect_changed(QRectF)."""

    rect_changed = pyqtSignal(QRectF)

    def __init__(self, qimage, parent=None):
        super().__init__(parent)
        self.setScene(QGraphicsScene(self))
        self.pixmap_item = QGraphicsPixmapItem(QPixmap.fromImage(qimage))
        self.scene().addItem(self.pixmap_item)
        self.bounds = QRectF(0, 0, qimage.width(), qimage.height())
        self.setSceneRect(self.bounds)
        self.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        self.setBackgroundBrush(theme_color("canvas", "#303030"))
        self.setMouseTracking(True)
        self.rect = QRectF(self.bounds)
        self.ratio = None              # locked width / height of the frame, or None: free frame
        self._drag = None              # ("new" | "move" | "resize", starting point, starting frame, edges)

    def showEvent(self, event):
        """Fit the image in the view when shown.

        Args:
            event: Qt show event.
        """
        super().showEvent(event)
        self.fitInView(self.bounds, Qt.AspectRatioMode.KeepAspectRatio)

    def resizeEvent(self, event):
        """Fit the image in the view when resized.

        Args:
            event: Qt resize event.
        """
        super().resizeEvent(event)
        self.fitInView(self.bounds, Qt.AspectRatioMode.KeepAspectRatio)

    def set_rect(self, rect):
        """Set the crop frame, brought back inside the image; ignored if too small.

        Args:
            rect: crop frame in image pixels ; clipped to the image, ignored below `MIN_SIZE_PX`.
        """
        rect = self._inside(QRectF(rect).normalized())
        if rect.width() < MIN_SIZE_PX or rect.height() < MIN_SIZE_PX:
            return
        self.rect = rect
        self.viewport().update()
        self.rect_changed.emit(QRectF(rect))

    def _inside(self, rect):
        """`rect` brought back into the image: clipped with a free frame; reduced, to its format and around its
        centre, then put back into the image when a format is locked (a clipped frame would no longer have its
        format).

        Args:
            rect: frame in image pixels.

        Returns:
            The frame brought back inside the image, keeping the locked ratio.
        """
        b = self.bounds
        if self.ratio is None:
            return rect.intersected(b)
        if rect.width() <= 0 or rect.height() <= 0:
            return rect
        scale = min(1.0, b.width() / rect.width(), b.height() / rect.height())
        w, h = rect.width() * scale, rect.height() * scale
        left = min(max(rect.center().x() - w / 2, b.left()), b.right() - w)
        top = min(max(rect.center().y() - h / 2, b.top()), b.bottom() - h)
        return QRectF(left, top, w, h)

    def largest_frame(self):
        """The largest frame of the locked format which fits in the image, centred on it.

        Returns:
            The QRectF in image pixels ; only valid with a locked ratio.
        """
        b = self.bounds
        w = min(b.width(), b.height() * self.ratio)
        h = w / self.ratio
        return QRectF(b.center().x() - w / 2, b.center().y() - h / 2, w, h)

    def pixel_box(self):
        """Frame in whole pixels (left, top, right, bottom). With a locked format, the largest dimension is rounded
        and the other derived from it: the ratio is right to less than one pixel.

        Returns:
            The frame (left, top, right, bottom) in whole image pixels.
        """
        r, b = self.rect, self.bounds
        left, top = int(round(r.left())), int(round(r.top()))
        w, h = int(round(r.width())), int(round(r.height()))
        if self.ratio is not None:
            if self.ratio >= 1:
                h = int(round(w / self.ratio))
            else:
                w = int(round(h * self.ratio))
            w, h = min(w, int(b.width())), min(h, int(b.height()))
            left, top = min(left, int(b.width()) - w), min(top, int(b.height()) - h)
        return left, top, left + w, top + h

    # -- drawing: darkened outside, frame and handles

    def drawForeground(self, painter, _exposed):
        """Darken the image around the frame and draw the frame.

        Args:
            painter: Qt painter of the view.
            _exposed: exposed rectangle, not used.
        """
        # Four bands around the frame, darkened: you see right away what will be removed.
        shade = QBrush(QColor(0, 0, 0, 150))
        b, r = self.bounds, self.rect
        for band in (QRectF(b.left(), b.top(), b.width(), r.top() - b.top()),
                     QRectF(b.left(), r.bottom(), b.width(), b.bottom() - r.bottom()),
                     QRectF(b.left(), r.top(), r.left() - b.left(), r.height()),
                     QRectF(r.right(), r.top(), b.right() - r.right(), r.height())):
            if band.width() > 0 and band.height() > 0:
                painter.fillRect(band, shade)
        pen = QPen(QColor("#00d4ff"), 0)
        pen.setCosmetic(True)
        pen.setWidth(2)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(self.rect)
        size = GRAB_PX / max(self.transform().m11(), 1e-6) * 0.8
        painter.setBrush(QColor("#00d4ff"))
        for corner in (self.rect.topLeft(), self.rect.topRight(), self.rect.bottomLeft(), self.rect.bottomRight()):
            painter.drawRect(QRectF(corner.x() - size / 2, corner.y() - size / 2, size, size))

    # -- mouse

    def _edges_at(self, scene_pos):
        """Edges of the frame under the mouse: set among "l", "r", "t", "b"."""
        tol = GRAB_PX / max(self.transform().m11(), 1e-6)
        r = self.rect
        edges = set()
        if r.top() - tol <= scene_pos.y() <= r.bottom() + tol:
            if abs(scene_pos.x() - r.left()) <= tol:
                edges.add("l")
            elif abs(scene_pos.x() - r.right()) <= tol:
                edges.add("r")
        if r.left() - tol <= scene_pos.x() <= r.right() + tol:
            if abs(scene_pos.y() - r.top()) <= tol:
                edges.add("t")
            elif abs(scene_pos.y() - r.bottom()) <= tol:
                edges.add("b")
        return edges

    def mousePressEvent(self, event):
        """Start drawing, moving or resizing the frame.

        Args:
            event: Qt mouse event.
        """
        if event.button() != Qt.MouseButton.LeftButton:
            super().mousePressEvent(event)
            return
        pos = self._clamped(self.mapToScene(event.position().toPoint()))
        edges = self._edges_at(pos)
        if edges:
            self._drag = ("resize", pos, QRectF(self.rect), edges)
        elif self.rect.contains(pos):
            self._drag = ("move", pos, QRectF(self.rect), set())
        else:
            self._drag = ("new", pos, QRectF(self.rect), set())
        event.accept()

    def mouseMoveEvent(self, event):
        """Update the cursor, or the frame during a drag.

        Args:
            event: Qt mouse event.
        """
        pos = self.mapToScene(event.position().toPoint())
        if self._drag is None:
            edges = self._edges_at(pos)
            cursors = {frozenset("lt"): Qt.CursorShape.SizeFDiagCursor, frozenset("rb"): Qt.CursorShape.SizeFDiagCursor,
                       frozenset("rt"): Qt.CursorShape.SizeBDiagCursor, frozenset("lb"): Qt.CursorShape.SizeBDiagCursor}
            if frozenset(edges) in cursors:
                self.viewport().setCursor(cursors[frozenset(edges)])
            elif edges & {"l", "r"}:
                self.viewport().setCursor(Qt.CursorShape.SizeHorCursor)
            elif edges & {"t", "b"}:
                self.viewport().setCursor(Qt.CursorShape.SizeVerCursor)
            elif self.rect.contains(pos):
                self.viewport().setCursor(Qt.CursorShape.SizeAllCursor)
            else:
                self.viewport().setCursor(Qt.CursorShape.CrossCursor)
            return
        kind, start, rect0, edges = self._drag
        pos = self._clamped(pos)
        if kind == "move":
            moved = rect0.translated(pos - start)
            dx = min(0.0, self.bounds.right() - moved.right()) + max(0.0, self.bounds.left() - moved.left())
            dy = min(0.0, self.bounds.bottom() - moved.bottom()) + max(0.0, self.bounds.top() - moved.top())
            self.set_rect(moved.translated(dx, dy))
        elif kind == "new":
            self.set_rect(QRectF(start, pos) if self.ratio is None else self._locked(rect0, edges, pos, start))
        elif self.ratio is not None:
            self.set_rect(self._locked(rect0, edges, pos))
        else:
            r = QRectF(rect0)
            if "l" in edges:
                r.setLeft(pos.x())
            if "r" in edges:
                r.setRight(pos.x())
            if "t" in edges:
                r.setTop(pos.y())
            if "b" in edges:
                r.setBottom(pos.y())
            self.set_rect(r)
        event.accept()

    def mouseReleaseEvent(self, event):
        """End the drag.

        Args:
            event: Qt mouse event.
        """
        self._drag = None
        event.accept()

    def _clamped(self, pos):
        b = self.bounds
        return QPointF(min(max(pos.x(), b.left()), b.right()), min(max(pos.y(), b.top()), b.bottom()))

    def _locked(self, rect0, edges, pos, anchor=None):
        """Frame of the locked format when the mouse is at `pos` (in the image).

        - `anchor` given: new frame drawn from this point, which does not move;
        - corner ("l"/"r" with "t"/"b"): the opposite corner of `rect0` does not move;
        - edge alone: the opposite edge does not move, the other dimension follows and stays centred on `rect0`
          (put back into the image if needed).

        The frame grows within the image and stops at its edge keeping its format: it is never clipped.

        Args:
            rect0: frame before the drag.
            edges: dragged edges, a set of "l", "r", "t", "b".
            pos: mouse position in image pixels.
            anchor: fixed starting point of a new frame, None when resizing.

        Returns:
            The new frame as a QRectF in image pixels.
        """
        ratio, b = self.ratio, self.bounds
        horizontal = bool(edges & {"l", "r"}) or anchor is not None
        vertical = bool(edges & {"t", "b"}) or anchor is not None
        if anchor is None:
            ax = rect0.right() if "l" in edges else rect0.left()
            ay = rect0.bottom() if "t" in edges else rect0.top()
            sx0, sy0 = (-1 if "l" in edges else 1), (-1 if "t" in edges else 1)
        else:
            ax, ay, sx0, sy0 = anchor.x(), anchor.y(), 1, 1
        sx = sx0 if pos.x() == ax else (1 if pos.x() > ax else -1)
        sy = sy0 if pos.y() == ay else (1 if pos.y() > ay else -1)
        room_x = (b.right() - ax) if sx > 0 else (ax - b.left())          # room up to the edge, in the pulled direction
        room_y = (b.bottom() - ay) if sy > 0 else (ay - b.top())
        if horizontal and vertical:
            w = max(abs(pos.x() - ax), abs(pos.y() - ay) * ratio)
            w = min(w, room_x, room_y * ratio)
            h = w / ratio
            x0, y0 = ax, ay
        elif horizontal:
            w = min(abs(pos.x() - ax), room_x, b.height() * ratio)
            h = w / ratio
            x0 = ax
            y0 = min(max(rect0.center().y() - h / 2, b.top()), b.bottom() - h)
        else:
            h = min(abs(pos.y() - ay), room_y, b.width() / ratio)
            w = h * ratio
            y0 = ay
            x0 = min(max(rect0.center().x() - w / 2, b.left()), b.right() - w)
        x1 = x0 + sx * w if horizontal else x0 + w
        y1 = y0 + sy * h if vertical else y0 + h
        return QRectF(QPointF(x0, y0), QPointF(x1, y1)).normalized()


class CropDialog(QDialog):
    """`image`: whole PIL image; `box`: current frame (left, top, right, bottom) or None; `mm_per_px`: engraving
    scale, to show the size of the frame in mm.
    """

    def __init__(self, image, box=None, mm_per_px=0.0, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("img.crop_title"))
        self.setModal(False)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self._mm_per_px = mm_per_px
        self._portrait = False         # "Pivoter le format" (rotate format): the list formats are landscape at first
        self.view = CropView(pil_to_qimage(image))
        if box is not None:
            self.view.set_rect(QRectF(QPointF(box[0], box[1]), QPointF(box[2], box[3])))
        hint = QLabel(tr("img.crop_hint"))
        hint.setWordWrap(True)
        self.size_label = QLabel()
        self.format_combo = QComboBox()
        for key, _pair in FORMATS:
            self.format_combo.addItem(tr(FORMAT_TEXTS[key]) if key in FORMAT_TEXTS else key, key)
        self.custom_w = QSpinBox()
        self.custom_h = QSpinBox()
        for spin, value in ((self.custom_w, 7), (self.custom_h, 5)):
            spin.setRange(1, CUSTOM_MAX)
            spin.setValue(value)
            spin.valueChanged.connect(self._apply_format)
        self.custom_label = QLabel(":")
        self.rotate_button = QPushButton(tr("img.crop_rotate"))
        self.rotate_button.setToolTip(tr("img.crop_rotate_tip"))
        self.rotate_button.clicked.connect(self._rotate)
        self.format_combo.currentIndexChanged.connect(self._apply_format)
        whole = QPushButton(tr("img.crop_whole"))
        whole.clicked.connect(self._whole_image)
        self._content = content_box(image)
        self.trim_button = QPushButton(tr("img.crop_trim"))
        self.trim_button.setToolTip(tr("img.crop_trim_tip"))
        self.trim_button.setEnabled(self._content is not None)
        self.trim_button.clicked.connect(self._trim_margins)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(tr("common.cancel"))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        format_row = QHBoxLayout()
        format_row.addWidget(QLabel(tr("img.crop_format")))
        format_row.addWidget(self.format_combo)
        format_row.addWidget(self.custom_w)
        format_row.addWidget(self.custom_label)
        format_row.addWidget(self.custom_h)
        format_row.addWidget(self.rotate_button)
        format_row.addStretch()
        row = QHBoxLayout()
        row.addWidget(whole)
        row.addWidget(self.trim_button)
        row.addStretch()
        row.addWidget(self.size_label)
        layout = QVBoxLayout(self)
        layout.addWidget(hint)
        layout.addWidget(self.view, 1)
        layout.addLayout(format_row)
        layout.addLayout(row)
        layout.addWidget(buttons)
        self.view.rect_changed.connect(self._show_size)
        self._show_size(self.view.rect)
        self._update_controls()
        fit_to_screen(self, 900, 680)          # buttons on screen on a laptop at 150 %

    # -- format

    def format_key(self):
        """Data of the chosen format.

        Returns:
            The data of the format chosen in the list.
        """
        return self.format_combo.currentData()

    def _pair(self):
        """(width, height) of the chosen format, or None with a free frame."""
        key = self.format_key()
        if key == "free":
            return None
        if key == "custom":
            return float(self.custom_w.value()), float(self.custom_h.value())     # typed as is: no rotation here
        pair = (self.view.bounds.width(), self.view.bounds.height()) if key == "image" else dict(FORMATS)[key]
        return (pair[1], pair[0]) if self._portrait else (float(pair[0]), float(pair[1]))

    def _update_controls(self):
        custom = self.format_key() == "custom"
        for widget in (self.custom_w, self.custom_label, self.custom_h):
            widget.setVisible(custom)
        self.rotate_button.setEnabled(self.format_key() != "free")

    def _apply_format(self, *_):
        """A format chosen: the largest frame of this format, centred on the image; "Free" does not touch the frame."""
        pair = self._pair()
        self.view.ratio = None if pair is None else pair[0] / pair[1]
        self._update_controls()
        if pair is not None:
            self.view.set_rect(self.view.largest_frame())

    def _rotate(self):
        """Landscape <-> portrait: 4:3 becomes 3:4, 16:9 becomes 9:16 (the custom format swaps its numbers)."""
        if self.format_key() == "free":
            return
        if self.format_key() == "custom":
            width, height = self.custom_w.value(), self.custom_h.value()
            self.custom_w.blockSignals(True)
            self.custom_h.blockSignals(True)
            self.custom_w.setValue(height)
            self.custom_h.setValue(width)
            self.custom_w.blockSignals(False)
            self.custom_h.blockSignals(False)
        else:
            self._portrait = not self._portrait
        self._apply_format()

    def _trim_margins(self):
        """Free frame around what the image holds, without its blank margins."""
        left, top, right, bottom = self._content
        self.format_combo.setCurrentIndex(self.format_combo.findData("free"))
        self.view.set_rect(QRectF(QPointF(left, top), QPointF(right, bottom)))

    def _whole_image(self):
        """"Toute l'image" (whole image): back to the free frame, on the whole image."""
        self.format_combo.setCurrentIndex(0)           # Free (applies the format: nothing to place)
        self.view.set_rect(self.view.bounds)

    def _show_size(self, _rect=None):
        left, top, right, bottom = self.view.pixel_box()
        w, h = right - left, bottom - top
        text = tr("img.crop_size").format(w=w, h=h)
        if self._mm_per_px > 0:
            text += f"  ({w * self._mm_per_px:.1f} × {h * self._mm_per_px:.1f} mm)"
        self.size_label.setText(text)

    def box(self):
        """Chosen frame (left, top, right, bottom) in whole pixels, or None for the whole image.

        Returns:
            The frame (left, top, right, bottom) in image pixels, or None for the whole image.
        """
        box = self.view.pixel_box()
        bounds = self.view.bounds
        return None if box == (0, 0, int(bounds.width()), int(bounds.height())) else box
