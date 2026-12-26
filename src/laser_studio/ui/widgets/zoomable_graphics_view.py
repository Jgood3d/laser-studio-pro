"""Zoomable/movable graphics view used for the image preview and the raster."""
from PyQt6.QtWidgets import QGraphicsView, QGraphicsScene, QGraphicsPixmapItem, QMenu
from PyQt6.QtCore import Qt, QEvent, QRectF
from PyQt6.QtGui import QPainter, QPixmap, QWheelEvent, QAction

from laser_studio.i18n import tr
from laser_studio.ui.app.theme import theme_color


class ZoomableGraphicsView(QGraphicsView):
    """Custom graphics view allowing smooth wheel zoom, smooth panning and a context menu."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self._autofit = True                   # image cadrée dans la vue tant qu'on n'a pas zoomé (voir set_image)
        self.scene_obj = QGraphicsScene(self)
        self.setScene(self.scene_obj)
        self.pixmap_item = QGraphicsPixmapItem()
        # Activation du lissage pour un rendu visuel net et sans artéfacts de moiré sur le tramage
        self.pixmap_item.setTransformationMode(Qt.TransformationMode.SmoothTransformation)
        self.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        self.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        self.scene_obj.addItem(self.pixmap_item)

        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setBackgroundBrush(theme_color("canvas", "#808080"))
        self.zoom_factor = 1.15

        self._dragging = False
        self._last_mouse_pos = None
        self._is_move_mode = False  # État du mode Déplacer activé via le clic droit

        # Activation du menu contextuel personnalisé
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self.show_context_menu)

    def set_image(self, qimg):
        """Show an image.

        Args:
            qimg: QImage to show.
        """
        pixmap = QPixmap.fromImage(qimg)
        self.pixmap_item.setPixmap(pixmap)
        # Image entière dans la vue, à chaque nouvelle image (le tramage arrive en deux temps : aperçu réduit,
        # puis pleine résolution) et à chaque redimensionnement, tant que l'utilisateur n'a pas zoomé lui-même.
        # L'échelle de l'image (aperçu réduit remis à la taille de l'originale) est posée avant l'appel.
        if self._autofit:
            self.setSceneRect(self.pixmap_item.sceneBoundingRect())
            self.fitInView(self.pixmap_item, Qt.AspectRatioMode.KeepAspectRatio)

    def clear_image(self):
        """Empty the view; the next image will be framed (new image)."""
        self.pixmap_item.setPixmap(QPixmap())
        self.setSceneRect(QRectF())
        self._autofit = True

    def resizeEvent(self, event):
        """Keep the image framed while the user has not zoomed.

        Args:
            event: Qt resize event.
        """
        super().resizeEvent(event)
        if self._autofit and not self.pixmap_item.pixmap().isNull():
            self.fitInView(self.pixmap_item, Qt.AspectRatioMode.KeepAspectRatio)
        self.viewport().update()

    def show_context_menu(self, pos):
        """Show the context menu on right click with the Move option.

        Args:
            pos: click position in widget coordinates.
        """
        menu = QMenu(self)

        move_action = QAction(tr("view.move"), self)
        move_action.setCheckable(True)
        move_action.setChecked(self._is_move_mode)
        move_action.triggered.connect(self.toggle_move_mode)
        menu.addAction(move_action)

        menu.addSeparator()

        reset_action = QAction(tr("view.reset"), self)
        reset_action.triggered.connect(lambda: self.fitInView(self.pixmap_item, Qt.AspectRatioMode.KeepAspectRatio))
        menu.addAction(reset_action)

        menu.exec(self.mapToGlobal(pos))

    def toggle_move_mode(self, enabled):
        """Enable or disable the Move (pan) mode of the view.

        Args:
            enabled: True to pan with the left button.
        """
        self._is_move_mode = enabled
        if enabled:
            self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
            self.setCursor(Qt.CursorShape.OpenHandCursor)
        else:
            self.setDragMode(QGraphicsView.DragMode.NoDrag)
            self.unsetCursor()

    # Facteur d'un clic sur les loupes (ou Ctrl++ / Ctrl+-), comme dans l'éditeur vectoriel.
    BUTTON_ZOOM_STEP = 1.25

    def zoom_in(self):
        """Zoom in."""
        self._zoom_centered(self.BUTTON_ZOOM_STEP)

    def zoom_out(self):
        """Zoom out."""
        self._zoom_centered(1.0 / self.BUTTON_ZOOM_STEP)

    def _zoom_centered(self, factor):
        """Zoom around the middle of the view (the wheel zooms under the mouse)."""
        self._autofit = False
        anchor = self.transformationAnchor()
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorViewCenter)
        self.scale(factor, factor)
        self.setTransformationAnchor(anchor)

    def changeEvent(self, event):
        """Follow a theme change.

        Args:
            event: Qt change event.
        """
        if event.type() == QEvent.Type.PaletteChange:      # thème changé à la volée
            self.setBackgroundBrush(theme_color("canvas", "#808080"))
        super().changeEvent(event)

    def wheelEvent(self, event: QWheelEvent):
        """Zoom with the mouse wheel.

        Args:
            event: Qt wheel event.
        """
        self._autofit = False
        if event.angleDelta().y() > 0:
            self.scale(self.zoom_factor, self.zoom_factor)
        else:
            self.scale(1.0 / self.zoom_factor, 1.0 / self.zoom_factor)

    def mousePressEvent(self, event):
        """Start panning in Move mode or with the middle button.

        Args:
            event: Qt mouse event.
        """
        if self._is_move_mode or event.button() == Qt.MouseButton.MiddleButton:
            self._dragging = True
            self._last_mouse_pos = event.position().toPoint()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        """Pan while dragging.

        Args:
            event: Qt mouse event.
        """
        if self._dragging and self._last_mouse_pos is not None:
            delta = event.position().toPoint() - self._last_mouse_pos
            self._last_mouse_pos = event.position().toPoint()

            h_bar = self.horizontalScrollBar()
            v_bar = self.verticalScrollBar()
            h_bar.setValue(h_bar.value() - delta.x())
            v_bar.setValue(v_bar.value() - delta.y())
            event.accept()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        """Stop panning.

        Args:
            event: Qt mouse event.
        """
        if self._dragging and event.button() in (Qt.MouseButton.LeftButton, Qt.MouseButton.MiddleButton):
            self._dragging = False
            self._last_mouse_pos = None
            if self._is_move_mode:
                self.setCursor(Qt.CursorShape.OpenHandCursor)
            else:
                self.unsetCursor()
            event.accept()
        else:
            super().mouseReleaseEvent(event)

    def keyPressEvent(self, event):
        """Allow moving the view (pan) with the keyboard arrows (faster with Shift).

        Args:
            event: Qt key event.
        """
        step = 20 if (event.modifiers() & Qt.KeyboardModifier.ShiftModifier) else 5

        h_bar = self.horizontalScrollBar()
        v_bar = self.verticalScrollBar()

        dx, dy = 0, 0
        if event.key() == Qt.Key.Key_Left:
            dx = step
        elif event.key() == Qt.Key.Key_Right:
            dx = -step
        elif event.key() == Qt.Key.Key_Up:
            dy = step
        elif event.key() == Qt.Key.Key_Down:
            dy = -step
        else:
            super().keyPressEvent(event)
            return

        if dx != 0 or dy != 0:
            h_bar.setValue(h_bar.value() - dx)
            v_bar.setValue(v_bar.value() - dy)
            event.accept()
