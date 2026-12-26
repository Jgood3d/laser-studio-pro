"""Common preview area of the tools (generators window), lent to plugins by plugin_ui.

    class MyPreview(ZoomablePreview):          # zoom, panning and framing already there
        def paintEvent(self, event): ...       # draw with self.zoom (1: the framed part) and self.pan (px)

    self.preview = MyPreview()
    self.pane = PreviewPane(self.preview, fit_tip=tr("outil.zoom_fit"))
    self.pane.set_legend([(color, tr("outil.legend.cut")), ...])
    self.pane.follow(worker)                   # BackgroundPreview: pane.busy, signal busy_shown
    self.pane.size_label.setText("80,0 × 40,0 mm")

At the top: legend as swatches, widgets of the tool (`add_tool`), zoom −, +, fit (and Ctrl++ / Ctrl+-); in the
middle: the preview; at the bottom: a discreet line (dimensions), which keeps its room when empty.
"""
from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QPainter
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QToolButton, QVBoxLayout, QWidget

from laser_studio.i18n import tr
from laser_studio.ui.app.theme import theme_color
from laser_studio.ui.utils import palette_icon, zoom_shortcuts

ZOOM_STEP = 1.25             # un cran de zoom (boutons, molette, Ctrl++ / Ctrl+-)
ZOOM_MAX = 16.0
BUSY_DELAY_MS = 150          # « Calcul de l'aperçu… » n'apparaît qu'au-delà de ce délai
MUTED = "color: palette(placeholder-text);"     # texte discret, couleur du thème


class ZoomablePreview(QWidget):
    """Preview which zooms: `zoom_in` / `zoom_out` / `fit` (buttons), wheel (the point under the mouse stays in
    place), drag to move (zoom > 1), double click to fit. Each change of view (and of size) repaints and emits
    `view_changed`.
    """

    view_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.zoom = 1.0                     # 1 : la pièce entière, cadrée
        self.pan = QPointF()                # déplacement de la vue (px), zoom > 1 seulement
        self._drag = None

    def zoom_in(self):
        """Zoom in."""
        self.set_zoom(self.zoom * ZOOM_STEP)

    def zoom_out(self):
        """Zoom out."""
        self.set_zoom(self.zoom / ZOOM_STEP)

    def fit(self):
        """Frame the whole part."""
        self.set_zoom(1.0)

    def set_zoom(self, zoom, anchor=None):
        """Bounded zoom; `anchor` (px) stays under the mouse, otherwise the centre of the preview.

        Args:
            zoom: zoom factor, brought between 1 and ZOOM_MAX.
            anchor: point in pixels that stays in place, None for the centre.
        """
        zoom = min(max(zoom, 1.0), ZOOM_MAX)     # jamais plus petit que la pièce cadrée
        if zoom == 1.0:
            self.pan = QPointF()
        else:
            center = QPointF(self.width() / 2, self.height() / 2)
            rel = (anchor if anchor is not None else center) - center
            self.pan = rel - (rel - self.pan) * (zoom / self.zoom)
        self.zoom = zoom
        self._view_changed()

    def _view_changed(self):
        self.update()
        self.view_changed.emit()

    def wheelEvent(self, event):
        """Zoom with the mouse wheel.

        Args:
            event: Qt wheel event.
        """
        step = event.angleDelta().y()
        if step:
            self.set_zoom(self.zoom * (ZOOM_STEP if step > 0 else 1 / ZOOM_STEP), event.position())
        event.accept()

    def mousePressEvent(self, event):
        """Start panning.

        Args:
            event: Qt mouse event.
        """
        self._drag = event.position()

    def mouseMoveEvent(self, event):
        """Pan while dragging a zoomed preview.

        Args:
            event: Qt mouse event.
        """
        if self._drag is not None and self.zoom > 1.0:
            self.pan += event.position() - self._drag
            self._drag = event.position()
            self._view_changed()

    def mouseReleaseEvent(self, _event):
        """Stop panning.

        Args:
            _event: Qt mouse event.
        """
        self._drag = None

    def mouseDoubleClickEvent(self, _event):
        """Fit the view.

        Args:
            _event: Qt mouse event.
        """
        self.fit()

    def resizeEvent(self, event):
        """Signal the change of size.

        Args:
            event: Qt resize event.
        """
        super().resizeEvent(event)
        self.view_changed.emit()


class ImagePreview(ZoomablePreview):
    """Preview of an image (QImage) framed on the canvas background; without image, `placeholder` in the centre. An
    image of the same size as the previous one keeps the zoom (setting being changed), another size frames again.
    """

    def __init__(self, placeholder="", parent=None):
        super().__init__(parent)
        self.image = None
        self.placeholder = placeholder
        self.setMinimumSize(200, 160)

    def set_image(self, image):
        """Show this image, or none.

        Args:
            image: QImage, None or null to show the placeholder.
        """
        image = image if image is not None and not image.isNull() else None
        if image is None or self.image is None or image.size() != self.image.size():
            self.zoom, self.pan = 1.0, QPointF()
        self.image = image
        self._view_changed()

    def paintEvent(self, _event):
        """Draw the image or the placeholder.

        Args:
            _event: Qt paint event.
        """
        painter = QPainter(self)
        painter.fillRect(self.rect(), theme_color("canvas", "#1a1d24"))
        if self.image is None:
            painter.setPen(self.palette().placeholderText().color())
            painter.drawText(self.rect().adjusted(12, 12, -12, -12),
                             Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, self.placeholder)
            return
        pad = 12
        w, h = self.image.width(), self.image.height()
        scale = min((self.width() - 2 * pad) / w, (self.height() - 2 * pad) / h) * self.zoom
        center = QPointF(self.width() / 2, self.height() / 2) + self.pan
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        painter.drawImage(QRectF(center.x() - w * scale / 2, center.y() - h * scale / 2, w * scale, h * scale),
                          self.image)


class PreviewPane(QWidget):
    """`preview`: a ZoomablePreview; `fit_tip`: tooltip of "Fit"; `shortcuts`: widget where Ctrl++ / Ctrl+- work
    (the whole page, for instance), the area itself by default.
    """

    busy_shown = pyqtSignal(bool)

    def __init__(self, preview, legend=(), fit_tip="", shortcuts=None, parent=None):
        super().__init__(parent)
        self.preview = preview
        self.busy = False                   # calcul en cours, et qui dure (au-delà de BUSY_DELAY_MS)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self._head = QHBoxLayout()
        self.legend = QLabel()
        self.legend.setWordWrap(True)
        self._head.addWidget(self.legend, 1)
        self.set_legend(legend)
        for icon, tip, slot in (("zoom-out", tr("ui.zoom_out_tip"), preview.zoom_out),
                                ("zoom-in", tr("ui.zoom_in_tip"), preview.zoom_in),
                                ("zoom-fit-best", fit_tip, preview.fit)):
            button = QToolButton()
            button.setIcon(palette_icon(icon, self.palette()))
            button.setToolTip(tip)
            button.setAutoRaise(True)
            button.clicked.connect(slot)
            self._head.addWidget(button)
        zoom_shortcuts(shortcuts or self, preview.zoom_in, preview.zoom_out)
        layout.addLayout(self._head)
        layout.addWidget(preview, 1)
        self.size_label = QLabel()
        self.size_label.setStyleSheet(MUTED)
        self.size_label.setMinimumHeight(self.size_label.fontMetrics().height())    # vide (erreur), garde sa place
        layout.addWidget(self.size_label)
        self._busy_timer = QTimer(self)
        self._busy_timer.setSingleShot(True)
        self._busy_timer.setInterval(BUSY_DELAY_MS)
        # « Calcul… » seulement si le calcul dure : quelques ms ne doivent pas faire clignoter l'état
        self._busy_timer.timeout.connect(lambda: self._set_busy(True))

    def add_tool(self, widget):
        """A widget of the tool in the header, between the legend and the zoom ("Image below" box…).

        Args:
            widget: widget of the tool.
        """
        self._head.insertWidget(self._head.count() - 3, widget)

    def set_legend(self, items):
        """Swatches of the legend: [(colour, text)].

        Args:
            items: list of (CSS colour, text).
        """
        self.legend.setText("&nbsp;&nbsp;&nbsp;".join(
            f'<span style="color:{color}">\u25cf</span>&nbsp;{text}' for color, text in items))

    def follow(self, worker):
        """Follow a BackgroundPreview: `busy_shown(True)` if its computation lasts, `busy_shown(False)` as soon as
        it ends.

        Args:
            worker: BackgroundPreview whose computations are signalled.
        """
        worker.busy_changed.connect(self._worker_busy)

    def _worker_busy(self, busy):
        if busy:
            self._busy_timer.start()
        else:
            self._busy_timer.stop()
            self._set_busy(False)

    def _set_busy(self, busy):
        self.busy = busy
        self.busy_shown.emit(busy)
