"""Zoomable SVG preview of the "Image vectorization" tab."""

from __future__ import annotations

from PyQt6.QtCore import QByteArray, QEvent, QRectF, Qt
from PyQt6.QtGui import QPainter, QPen
from PyQt6.QtWidgets import QGraphicsScene, QGraphicsView

from laser_studio.ui.app.theme import theme_color

try:
    from PyQt6.QtSvgWidgets import QGraphicsSvgItem
    from PyQt6.QtSvg import QSvgRenderer

    HAS_SVG_WIDGET = True
except ImportError:  # without QtSvgWidgets, the widget shows a simple QLabel
    HAS_SVG_WIDGET = False


class ZoomableSvgView(QGraphicsView):
    """SVG preview with zoom (wheel or buttons) and panning (drag). The background follows the theme; the drawing is
    placed on a white sheet, where its black strokes stay readable even in a dark theme.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self._scene = QGraphicsScene(self)
        self.setScene(self._scene)
        self._paper = self._scene.addRect(QRectF(), QPen(Qt.PenStyle.NoPen), Qt.GlobalColor.white)
        self._svg_item = QGraphicsSvgItem()
        self._renderer: QSvgRenderer | None = None
        self._scene.addItem(self._svg_item)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(
            QGraphicsView.ViewportAnchor.AnchorUnderMouse
        )
        self.setBackgroundBrush(theme_color("canvas", "#ffffff"))
        self._has_content = False

    def changeEvent(self, event):
        """Follow a theme change.

        Args:
            event: Qt change event.
        """
        if event.type() == QEvent.Type.PaletteChange:      # theme changed on the fly
            self.setBackgroundBrush(theme_color("canvas", "#ffffff"))
        super().changeEvent(event)

    def load_svg_bytes(self, svg_bytes: bytes):
        """Show the SVG given as bytes.

        Args:
            svg_bytes: content of an SVG file.
        """
        self._renderer = QSvgRenderer(QByteArray(svg_bytes))
        self._svg_item.setSharedRenderer(self._renderer)
        rect = self._svg_item.boundingRect()
        if rect.isEmpty():
            rect = QRectF(0, 0, 1, 1)
        self._scene.setSceneRect(rect)
        self._paper.setRect(rect)
        was_empty = not self._has_content
        self._has_content = True
        if was_empty:
            self.zoom_fit()

    def clear(self):
        """Empty the preview (same name as QLabel.clear, used when QtSvgWidgets is missing)."""
        self._renderer = QSvgRenderer()
        self._svg_item.setSharedRenderer(self._renderer)
        self._paper.setRect(QRectF())
        self._has_content = False

    def zoom_fit(self):
        """Fit the drawing in the view."""
        if self._scene.sceneRect().isEmpty():
            return
        self.resetTransform()
        self.fitInView(
            self._scene.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio
        )

    def zoom_in(self):
        """Zoom in."""
        self.scale(1.25, 1.25)

    def zoom_out(self):
        """Zoom out."""
        self.scale(0.8, 0.8)

    def wheelEvent(self, event):
        """Zoom with the mouse wheel.

        Args:
            event: Qt wheel event.
        """
        if not self._has_content:
            return
        factor = 1.15 if event.angleDelta().y() > 0 else (1 / 1.15)
        self.scale(factor, factor)
