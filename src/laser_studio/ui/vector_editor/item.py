"""Élément graphique d'un objet vectoriel sur le canevas (VectorGraphicsItem)."""
from typing import TYPE_CHECKING

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen, QBrush, QTransform
from PyQt6.QtWidgets import QGraphicsPathItem, QGraphicsItem
from laser_studio.gcode.raster_objects import preview_bgra
from laser_studio.core.debug_log import get_logger
from laser_studio.models.layers import LayersModel
from laser_studio.models.vector_objects import VectorObject
from laser_studio.ui.app.theme import theme_color

if TYPE_CHECKING:  # annotation seulement : canvas importe ce module
    from laser_studio.ui.vector_editor.canvas import VectorCanvasView  # noqa: F401

log = get_logger()


class VectorGraphicsItem(QGraphicsPathItem):
    """QGraphicsItem qui représente un VectorObject sur le canevas (échelle px/mm).

    Le repère "monde" (VectorObject.world_transform) est bas-gauche / Y-haut,
    utilisé tel quel pour le G-Code. La scène Qt, elle, reste nativement
    Y-descendant (aucun flip au niveau de la QGraphicsView : fitInView() peut
    silencieusement annuler un flip posé sur la vue, ce qui cassait
    l'affichage). La conversion "monde -> écran" est donc calculée ici,
    objet par objet, directement dans la matrice de chaque item.
    """

    def __init__(self, obj: VectorObject, layer_manager: LayersModel, canvas: "VectorCanvasView",
                 on_double_click=None):
        """`canvas` : ce qui donne l'échelle et la hauteur du plateau (px_per_mm, work_h_mm), lues à chaque
        refresh() ; `on_double_click()` : appelée au double-clic (modifier l'objet)."""
        super().__init__()
        self.obj = obj
        self.layer_manager = layer_manager
        self.canvas = canvas
        self._on_double_click = on_double_click
        self.setFlags(
            QGraphicsItem.GraphicsItemFlag.ItemIsMovable |
            QGraphicsItem.GraphicsItemFlag.ItemIsSelectable |
            QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges
        )
        self._parts = []
        self._images = []          # [(QImage, QTransform image -> repère local en px)] : images liées à la pièce
        self._image_rect = QRectF()
        self._ghost = None
        self.inactive = False
        self.refresh()

    def mouseDoubleClickEvent(self, event):
        if self._on_double_click is not None:
            self._on_double_click()
        super().mouseDoubleClickEvent(event)

    def refresh(self):
        """Recalcule la forme affichée (mm -> px, repère écran) à partir du VectorObject."""
        s = self.canvas.px_per_mm
        work_h_px = self.canvas.work_h_mm * s

        # Tracé affiché : un groupe n'y met pas ses objets masqués d'un œil.
        shown = getattr(self.obj, "display_local_path", self.obj.local_path)()
        local_path_px = QTransform().scale(s, s).map(shown)
        self.prepareGeometryChange()
        self.setPath(local_path_px)

        sx = -1.0 if self.obj.mirror_h else 1.0
        sy = 1.0 if self.obj.mirror_v else -1.0

        # Construit, dans une seule matrice, la transformation monde (position,
        # rotation, miroir) PUIS le passage bas-gauche/Y-haut -> écran Qt
        # Y-descendant. Avec QTransform, des appels .translate()/.rotate()/
        # .scale() enchaînés s'appliquent à un point dans l'ordre INVERSE des
        # appels : ci-dessous, un point est donc d'abord mis à l'échelle
        # (miroir), puis pivoté, puis positionné (repère monde), puis
        # seulement là le flip écran + décalage de hauteur sont appliqués.
        t = QTransform()
        t.translate(0, work_h_px)         # 5) décale pour repère écran Qt
        t.scale(1, -1)                    # 4) inverse Y : monde Y-haut -> écran Y-bas
        t.translate(self.obj.x_mm * s, self.obj.y_mm * s)  # 3) position (repère monde)
        t.rotate(self.obj.rotation_deg)   # 2) rotation
        t.scale(sx, sy)                   # 1) miroir éventuel
        self.setTransform(t)
        self.setPos(0, 0)
        # Masqué (œil) ou sur le calque « Ignoré » : plus dessiné, et la souris le traverse (shape vide) ; il
        # reste sélectionnable depuis la liste des objets, pour changer son calque (contour gris en pointillés).
        self.inactive = self.obj.is_hidden() or self.obj.is_ignored()
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, not self.inactive)
        self._ghost = None
        if self.inactive:
            full = getattr(self.obj, "full_local_path", self.obj.local_path)()
            self._ghost = QTransform().scale(s, s).map(full)

        pen = self._layer_pen(self.obj.layer_id)
        self.setPen(pen)
        self.setBrush(QBrush(Qt.BrushStyle.NoBrush))
        # Simple groupe : chaque objet dans la couleur de son calque (paint).
        parts = getattr(self.obj, "local_parts", lambda: [])()
        scale = QTransform().scale(s, s)
        self._parts = [(scale.map(path), self._layer_pen(layer)) for layer, path in parts]
        self._load_images(s)

    def _load_images(self, s):
        """Aperçu des images liées (RasterObject) de l'objet : ce qui brûle, dans la couleur de la gravure."""
        self._images = []
        self._image_rect = QRectF()
        for raster, local in getattr(self.obj, "raster_parts", lambda: [])():
            try:
                gray, alpha = raster.image_arrays()
                cached = raster.__dict__.get("_preview")
                if cached is None or cached[0] != raster.image_b64:
                    bgra = preview_bgra(gray, alpha)
                    data = bgra.tobytes()          # gardé vivant jusqu'à la copie de l'image
                    image = QImage(data, bgra.shape[1], bgra.shape[0], bgra.shape[1] * 4,
                                   QImage.Format.Format_ARGB32).copy()
                    cached = (raster.image_b64, image)
                    raster.__dict__["_preview"] = cached
            except Exception:
                log.warning("Image liée illisible, aperçu ignoré", exc_info=True)
                continue
            image = cached[1]
            to_local = QTransform(raster.width_mm / image.width(), 0, 0, raster.height_mm / image.height(),
                                  0, -raster.height_mm)
            full = to_local * local * QTransform().scale(s, s)
            self._images.append((image, full))
            self._image_rect = self._image_rect.united(full.mapRect(QRectF(0, 0, image.width(), image.height())))

    def _paint_images(self, painter):
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        base = painter.transform()
        for image, matrix in self._images:
            painter.setTransform(matrix * base)
            painter.drawImage(0, 0, image)
        painter.restore()

    def _layer_pen(self, layer_id):
        layer = self.layer_manager.get(layer_id)
        pen = QPen(QColor(layer.color) if layer else QColor("#dddddd"), 1.4)
        pen.setCosmetic(True)
        return pen

    def shape(self):
        if self.inactive:
            return QPainterPath()
        return super().shape()

    def boundingRect(self):
        rect = super().boundingRect().united(self._image_rect)
        return rect.united(self._ghost.boundingRect()) if self._ghost is not None else rect

    def paint(self, painter, option, widget=None):
        if self.inactive:
            if self.isSelected() and self._ghost is not None:
                ghost = QPen(QColor("#9a9a9a"), 1.2, Qt.PenStyle.DashLine)
                ghost.setCosmetic(True)
                painter.setPen(ghost)
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawPath(self._ghost)
            return
        if self._images:
            self._paint_images(painter)
        if not self._parts:
            super().paint(painter, option, widget)
            return
        for path, pen in self._parts:
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(path)
        if self.isSelected():
            # Cadre de sélection, comme QGraphicsPathItem.
            selection = QPen(theme_color("canvas_selection", "#ffffff"), 1, Qt.PenStyle.DashLine)
            selection.setCosmetic(True)
            painter.setPen(selection)
            painter.drawRect(self.boundingRect())

