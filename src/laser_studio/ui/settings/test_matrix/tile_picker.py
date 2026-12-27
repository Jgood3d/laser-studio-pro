"""Image preview with a frame to move: area engraved in each cell."""

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QImage, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import QSizePolicy, QWidget

from laser_studio.i18n import tr

_PREVIEW_MAX_PX = 800


class TilePicker(QWidget):
    """Show an image and a red frame (the area to engrave).

    A click or a mouse drag places the centre of the frame; the frame always stays in the image. The page reads
    this centre through center().
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(180)
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        self.setCursor(Qt.CursorShape.CrossCursor)
        self._pixmap = None
        self._aspect = 1.0  # width / height of the image
        self._frame = (0.2, 0.2)  # frame size, as a fraction of the image
        self._center = (0.5, 0.5)  # centre of the frame, as a fraction of the image

    # --- data ------------------------------------------------------------------------------
    def set_image(self, pil_gray):
        """PIL image in grayscale (or None to clear the preview).

        Args:
            pil_gray: grayscale PIL image, or None to clear.
        """
        if pil_gray is None:
            self._pixmap = None
            self.update()
            return
        img = pil_gray.convert("L")
        img.thumbnail((_PREVIEW_MAX_PX, _PREVIEW_MAX_PX))
        w, h = img.size
        qimg = QImage(
            img.tobytes(), w, h, w, QImage.Format.Format_Grayscale8
        ).copy()
        self._pixmap = QPixmap.fromImage(qimg)
        self._aspect = w / h
        self._center = self._clamped(*self._center)
        self.update()

    def set_frame_fraction(self, fw, fh):
        """Set the size of the frame, as a fraction of the image.

        Args:
            fw: frame width as a fraction of the image.
            fh: frame height as a fraction of the image.
        """
        self._frame = (min(max(fw, 0.001), 1.0), min(max(fh, 0.001), 1.0))
        self._center = self._clamped(*self._center)
        self.update()

    def center(self):
        """Centre of the frame, as a fraction of the image (origin: top left corner).

        Returns:
            The pair (x, y) from 0 to 1, from the top left corner.
        """
        return self._center

    # --- geometry --------------------------------------------------------------------------
    def _clamped(self, cx, cy):
        fw, fh = self._frame
        cx = 0.5 if fw >= 1.0 else min(max(cx, fw / 2.0), 1.0 - fw / 2.0)
        cy = 0.5 if fh >= 1.0 else min(max(cy, fh / 2.0), 1.0 - fh / 2.0)
        return cx, cy

    def _image_rect(self):
        """Area of the widget occupied by the image (ratio kept, centred)."""
        avail = QRectF(self.rect()).adjusted(2, 2, -2, -2)
        if avail.width() <= 0 or avail.height() <= 0:
            return QRectF()
        w = avail.width()
        h = w / self._aspect
        if h > avail.height():
            h = avail.height()
            w = h * self._aspect
        return QRectF(
            avail.center().x() - w / 2.0, avail.center().y() - h / 2.0, w, h
        )

    def _set_center_from_pos(self, pos: QPointF):
        rect = self._image_rect()
        if self._pixmap is None or rect.isEmpty():
            return
        cx = (pos.x() - rect.left()) / rect.width()
        cy = (pos.y() - rect.top()) / rect.height()
        new_center = self._clamped(cx, cy)
        if new_center != self._center:
            self._center = new_center
            self.update()

    # --- events ----------------------------------------------------------------------------
    def mousePressEvent(self, event):
        """Place the frame centre with a left click.

        Args:
            event: Qt mouse event.
        """
        if event.button() == Qt.MouseButton.LeftButton:
            self._set_center_from_pos(event.position())

    def mouseMoveEvent(self, event):
        """Move the frame centre while dragging.

        Args:
            event: Qt mouse event.
        """
        if event.buttons() & Qt.MouseButton.LeftButton:
            self._set_center_from_pos(event.position())

    def paintEvent(self, _event):
        """Draw the image and the frame.

        Args:
            _event: Qt paint event.
        """
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        rect = self._image_rect()
        if self._pixmap is None or rect.isEmpty():
            painter.setPen(QColor("#888888"))
            painter.drawText(
                self.rect(),
                Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap,
                tr("ui.mat_image_none"),
            )
            return
        painter.drawPixmap(rect, self._pixmap, QRectF(self._pixmap.rect()))
        fw, fh = self._frame
        cx, cy = self._center
        frame = QRectF(
            rect.left() + (cx - fw / 2.0) * rect.width(),
            rect.top() + (cy - fh / 2.0) * rect.height(),
            fw * rect.width(),
            fh * rect.height(),
        )
        # Outside the frame: darkened, so that the engraved area stands out.
        shade = QColor(0, 0, 0, 120)
        for part in (
            QRectF(
                rect.left(), rect.top(), rect.width(), frame.top() - rect.top()
            ),
            QRectF(
                rect.left(),
                frame.bottom(),
                rect.width(),
                rect.bottom() - frame.bottom(),
            ),
            QRectF(
                rect.left(),
                frame.top(),
                frame.left() - rect.left(),
                frame.height(),
            ),
            QRectF(
                frame.right(),
                frame.top(),
                rect.right() - frame.right(),
                frame.height(),
            ),
        ):
            if part.width() > 0 and part.height() > 0:
                painter.fillRect(part, shade)
        pen = QPen(QColor("#ff3030"))
        pen.setWidth(2)
        painter.setPen(pen)
        painter.drawRect(frame)
