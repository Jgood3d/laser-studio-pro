"""Graphics item of a vector object on the canvas (VectorGraphicsItem)."""
from typing import TYPE_CHECKING

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QImage, QPainter, QPainterPath, QPainterPathStroker, QPen, QBrush, QTransform
from PyQt6.QtWidgets import QGraphicsPathItem, QGraphicsItem, QStyle
from laser_studio.gcode.preview import PREVIEW_MATERIALS
from laser_studio.gcode.raster_objects import preview_bgra
from laser_studio.core.debug_log import get_logger
from laser_studio.models.layers import ENGRAVE_MODE, LayersModel
from laser_studio.models.vector_objects import VectorObject
from laser_studio.ui.app.theme import theme_color

OUTSIDE_OPACITY = 0.25                      # objet extérieur au groupe ouvert
HEAVY_PATH_ELEMENTS = 300                   # au-delà, redessiner un tracé coûte plus que reposer son image
# Au-delà, le trait d'un tracé est dessiné en lignes brisées à l'échelle de l'écran : Qt dessine un tracé de 100 000
# nœuds en 1 s avec drawPath, en 0,07 s ainsi, pour la même image à l'anticrénelage près.
POLYLINE_PATH_ELEMENTS = 2000
HOVER_COLOR = QColor(61, 139, 253, 170)     # objet sous la souris, outil de sélection actif

if TYPE_CHECKING:  # annotation seulement : canvas importe ce module
    from laser_studio.ui.vector_editor.canvas import VectorCanvasView  # noqa: F401

log = get_logger()

# Intérieur d'une gravure remplie : gris moyen translucide, lisible sur les thèmes clair et sombre, qui laisse voir
# ce qu'il recouvre.
ENGRAVE_FILL = QColor(128, 128, 128, 80)
# Un contour (découpe, marquage…) répond au clic à cette distance de son trait, en pixels d'écran.
HIT_TOLERANCE_PX = 6.0



def _preview_material(settings):
    """Key of the preset of gcode.preview.PREVIEW_MATERIALS used as background of the preview of an image: that of
    the chosen material (same key as in "Matière" (material): light wood, slate…), otherwise a light or black
    background according to the set background (user material, no material chosen).

    Args:
        settings: dictionary of the settings of the image.

    Returns:
        The key of the preset in `PREVIEW_MATERIALS`.
    """
    key = settings.get("material", "")
    if key in PREVIEW_MATERIALS:
        return key
    return "acrylic_black" if settings.get("material_bg") == "dark" or settings.get("invert") else "light"


def _preview_colors(key):
    """Colours of the preview of an image on the material `key`: background and burn, always "dark where the image
    is dark" (like the photo) as long as the negative is off, and inverted as soon as it is on. A dark material,
    where the laser lightens (`lightens`), therefore has its two colours swapped: without this the inversion of
    its tones (negative of dark materials) would cancel out with the light burn and the preview would look like
    the photo, showing nothing of the negative.

    Args:
        key: key of `PREVIEW_MATERIALS`.

    Returns:
        The preset, material and burn colours swapped when the laser lightens the material.
    """
    preset = PREVIEW_MATERIALS[key]
    if preset["lightens"]:
        return {**preset, "material_rgb": preset["burn_rgb"], "burn_rgb": preset["material_rgb"]}
    return preset


class VectorGraphicsItem(QGraphicsPathItem):
    """QGraphicsItem representing a VectorObject on the canvas (px/mm scale).

    The "world" coordinates (VectorObject.world_transform) are bottom-left / Y-up, used as is for the G-Code. The
    Qt scene natively stays Y-down (no flip at the QGraphicsView level: fitInView() can silently cancel a flip
    set on the view, which broke the display). The "world -> screen" conversion is therefore computed here,
    object by object, directly in the matrix of each item.
    """

    def __init__(self, obj: VectorObject, layer_manager: LayersModel, canvas: "VectorCanvasView",
                 on_double_click=None):
        """`canvas`: what gives the scale and the height of the bed (px_per_mm, work_h_mm), read at each refresh();
        `on_double_click()`: called on double click (modify the object).

        Args:
            obj: object to draw.
            layer_manager: LayersModel giving the layer of the object.
            canvas: gives `px_per_mm` and `work_h_mm`, read at each refresh.
            on_double_click: called without argument on double click, or None.
        """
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
        self._shape_cache = None   # (zoom de la vue, zone cliquable)
        self._closed = None        # contours fermés du tracé (QPolygonF), pour encloses() ; None : à refaire
        self.inactive = False
        self.locked = False
        self.outside = False
        self.hovered = False
        self.setAcceptHoverEvents(True)
        self.refresh()

    # Survol : l'objet qu'un clic choisirait s'éclaire, avec l'outil de sélection seulement.
    def hoverEnterEvent(self, event):
        """Highlight the item under the mouse.

        Args:
            event: Qt hover event.
        """
        self.hovered = True
        self.update()
        super().hoverEnterEvent(event)

    def hoverLeaveEvent(self, event):
        """Remove the highlight when the mouse leaves.

        Args:
            event: Qt hover event.
        """
        self.hovered = False
        self.update()
        super().hoverLeaveEvent(event)

    def mouseDoubleClickEvent(self, event):
        """Call the double click callback (modify the object).

        Args:
            event: Qt mouse event.
        """
        if self._on_double_click is not None:
            self._on_double_click()
        super().mouseDoubleClickEvent(event)

    def set_outside(self, outside):
        """Outside the open group: dimmed, and the mouse goes through it.

        Args:
            outside: True if the object is outside the open group.
        """
        if outside != self.outside:
            self.outside = outside
            self.setOpacity(OUTSIDE_OPACITY if outside else 1.0)
            self.refresh()

    def refresh(self):
        """Recompute the displayed shape (mm -> px, screen coordinates) from the VectorObject."""
        s = self.canvas.px_per_mm

        # Tracé affiché : un groupe n'y met pas ses objets masqués d'un œil.
        shown = getattr(self.obj, "display_local_path", self.obj.local_path)()
        local_path_px = QTransform().scale(s, s).map(shown)
        self.prepareGeometryChange()
        self.setPath(local_path_px)

        self.place()
        # Masqué (œil) ou sur le calque « Ignoré » : plus dessiné, et la souris le traverse (shape vide) ; il
        # reste sélectionnable depuis la liste des objets, pour changer son calque (contour gris en pointillés).
        self.inactive = self.obj.is_hidden() or self.obj.is_ignored()
        self.locked = self.obj.is_locked() or self.outside
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, not (self.inactive or self.locked))
        self._ghost = None
        if self.inactive:
            full = getattr(self.obj, "full_local_path", self.obj.local_path)()
            self._ghost = QTransform().scale(s, s).map(full)

        pen = self._layer_pen(self.obj.layer_id)
        brush = self._layer_brush(self.obj.layer_id)
        if self.obj.is_construction():
            # Ligne de construction : pointillés, sans remplissage ; elle n'est pas gravée.
            pen = QPen(pen)
            pen.setStyle(Qt.PenStyle.DashDotLine)
            brush = QBrush(Qt.BrushStyle.NoBrush)
        self.setPen(pen)
        self.setBrush(brush)
        # Simple groupe : chaque objet dans la couleur de son calque (paint).
        parts = getattr(self.obj, "local_parts", list)()
        scale = QTransform().scale(s, s)
        self._parts = [(scale.map(path), self._layer_pen(layer), self._layer_brush(layer)) for layer, path in parts]
        self._shape_cache = None
        self._closed = None
        self._load_images(s)

    def place(self):
        """Only change the place of the object (position, rotation, mirror), without rebuilding its path: during a
        drag, a path of thousands of nodes would otherwise be recomputed at each image.
        """
        s = self.canvas.px_per_mm
        work_h_px = self.canvas.work_h_mm * s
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

    def keep_drawing(self, keep):
        """During a drag, Qt keeps the image of heavy drawings and lays it again instead of redrawing at each frame.
        Gesture finished, normal drawing: no memory used nor outdated image (colour, theme, selection). shortcut:
        a rotated object is redrawn (Qt only keeps rotations of 90°), to revisit if heavy rotated drawings stay
        slow to drag.

        Args:
            keep: True during a drag, False once the gesture is over.
        """
        heavy = self._images or self.path().elementCount() > HEAVY_PATH_ELEMENTS
        keep = keep and heavy and self.obj.rotation_deg % 90 == 0
        mode = QGraphicsItem.CacheMode.DeviceCoordinateCache if keep else QGraphicsItem.CacheMode.NoCache
        if mode != self.cacheMode():
            self.setCacheMode(mode)
            self.update()                  # l'image est posée au pixel près : à la fin, la place exacte

    def _load_images(self, s):
        """Preview of the linked images (RasterObject) of the object: what burns, in the engraving colour."""
        self._images = []
        self._image_rect = QRectF()
        for raster, local in getattr(self.obj, "raster_parts", list)():
            try:
                original = getattr(self.canvas, "original_images", False)    # « Afficher l'originale »
                # L'originale garde les réglages de la photo (tons, netteté, filtre) pour qu'on les voie agir ; elle
                # perd le négatif, le tramage et la matière : ce qui sépare la photo de ce qui sera gravé.
                shown = {k: v for k, v in raster.settings.items() if k not in ("invert", "as_is")}
                material = _preview_material({} if original else raster.settings)
                key = (raster.image_b64, raster.algo, repr(sorted(raster.settings.items())), original, material)
                cached = raster.__dict__.get("_preview")
                if cached is None or cached[0] != key:
                    gray, alpha = raster.cropped_arrays()
                    settings, algo = (shown, "") if original else (raster.settings, raster.algo)
                    bgra = preview_bgra(gray, alpha, settings=settings, algo=algo,
                                        px_per_mm=gray.shape[1] / max(raster.width_mm, 1e-6),
                                        material=_preview_colors(material))
                    data = bgra.tobytes()          # gardé vivant jusqu'à la copie de l'image
                    image = QImage(data, bgra.shape[1], bgra.shape[0], bgra.shape[1] * 4,
                                   QImage.Format.Format_ARGB32).copy()
                    cached = (key, image)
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

    def _layer_brush(self, layer_id):
        """Filled engraving: the inside, in grey (it burns); the other modes only follow the line."""
        layer = self.layer_manager.get(layer_id)
        if layer is not None and layer.mode == ENGRAVE_MODE:
            return QBrush(ENGRAVE_FILL)
        return QBrush(Qt.BrushStyle.NoBrush)

    def _hit_parts(self):
        """[(neighbourhood of the line, filled inside or None)] of each path, for the zoom of the view (cached)."""
        zoom = abs(self.canvas.transform().m11()) or 1.0
        if self._shape_cache is not None and self._shape_cache[0] == zoom:
            return self._shape_cache[1]
        stroker = QPainterPathStroker()
        stroker.setWidth(2 * HIT_TOLERANCE_PX / zoom)
        parts = [(path, brush) for path, _pen, brush in self._parts] or [(self.path(), self.brush())]
        hits = [(stroker.createStroke(path), None if brush.style() == Qt.BrushStyle.NoBrush else path)
                for path, brush in parts]
        self._shape_cache = (zoom, hits)
        return hits

    def contains(self, point):
        """Click: near a line (within HIT_TOLERANCE_PX on screen, whatever the zoom) or inside a filled engraving,
        each path with its rule (a letter hole stays empty). A cutting outline therefore does not hide what it
        surrounds: a text inside is selected with a click on its letters.

        Args:
            point: point in the coordinates of the item.

        Returns:
            True if the point clicks the object ; always False when inactive or locked.
        """
        if self.inactive or self.locked:
            return False
        return any(stroke.contains(point) or (fill is not None and fill.contains(point))
                   for stroke, fill in self._hit_parts())

    def encloses(self, scene_point):
        """True if `scene_point` is inside a closed outline of the object (holes included), even without fill: used
        to grab the object from inside to move it, when nothing else is clicked (contains only keeps the
        neighbourhood of the lines).

        Args:
            scene_point: point of the Qt scene.

        Returns:
            True if the point is inside a closed outline ; always False when inactive or locked.
        """
        if self.inactive or self.locked:
            return False
        if self._closed is None:
            self._closed = [(poly.boundingRect(), poly) for poly in self.path().toSubpathPolygons()
                            if len(poly) > 3 and poly.isClosed()]
        point = self.mapFromScene(scene_point)
        return any(box.contains(point) and poly.containsPoint(point, Qt.FillRule.WindingFill)
                   for box, poly in self._closed)

    def shape(self):
        """Same area as contains, for the rubber band and collisions: lines and insides side by side ("non zero"
        rule, without union: the Qt union can run for minutes on a path of tens of thousands of nodes and freeze
        the application).

        Returns:
            The clickable QPainterPath, empty when inactive or locked.
        """
        area = QPainterPath()
        if self.inactive or self.locked:
            return area
        area.setFillRule(Qt.FillRule.WindingFill)
        for stroke, fill in self._hit_parts():
            area.addPath(stroke)
            if fill is not None:
                area.addPath(fill)
        return area

    def boundingRect(self):
        """Bounding rectangle of the path with its pen, the images and the ghost, without the click margin.

        Returns:
            The QRectF in the coordinates of the item.
        """
        # Le tracé et son trait, comme avant : QGraphicsPathItem le tirerait de shape(), élargie de la marge de
        # clic, et l'objet paraîtrait plus grand (cadre de sélection, place sur le plateau).
        half_pen = self.pen().widthF() / 2
        rect = self.path().controlPointRect().adjusted(-half_pen, -half_pen, half_pen, half_pen)
        rect = rect.united(self._image_rect)
        return rect.united(self._ghost.boundingRect()) if self._ghost is not None else rect

    def paint(self, painter, option, widget=None):
        """Draw the object; dimmed and without selection highlight outside the open group.

        Args:
            painter: Qt painter.
            option: Qt style option.
            widget: widget being painted, or None.
        """
        if self.inactive:
            if self.isSelected() and self._ghost is not None:
                ghost = QPen(QColor("#9a9a9a"), 1.2, Qt.PenStyle.DashLine)
                ghost.setCosmetic(True)
                painter.setPen(ghost)
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawPath(self._ghost)
            return
        if self.hovered and not self.isSelected() and not self.locked and self.canvas.draw_tool is None:
            hover = QPen(HOVER_COLOR, 3)
            hover.setCosmetic(True)
            _draw_path(painter, self.path(), hover, QBrush(Qt.BrushStyle.NoBrush))
        if self._images:
            self._paint_images(painter)
        if not self._parts:
            if self.path().elementCount() <= POLYLINE_PATH_ELEMENTS:
                super().paint(painter, option, widget)
                return
            # Comme QGraphicsPathItem.paint, le trait plus vite.
            _draw_path(painter, self.path(), self.pen(), self.brush())
            if option.state & QStyle.StateFlag.State_Selected:
                _highlight_selected(painter, self.boundingRect(), self.pen().widthF(), option.palette.windowText())
            return
        for path, pen, brush in self._parts:
            _draw_path(painter, path, pen, brush)
        if self.isSelected():
            # Cadre de sélection, comme QGraphicsPathItem.
            selection = QPen(theme_color("canvas_selection", "#ffffff"), 1, Qt.PenStyle.DashLine)
            selection.setCosmetic(True)
            painter.setPen(selection)
            painter.drawRect(self.boundingRect())


def _draw_path(painter, path, pen, brush):
    """drawPath; for a very large path, faster: the filled inside as is, then the line as polylines, flattened at
    the screen scale (a curve stays smooth whatever the zoom).

    Args:
        painter: Qt painter.
        path: QPainterPath to draw.
        pen: pen of the line.
        brush: brush of the inside.
    """
    if path.elementCount() <= POLYLINE_PATH_ELEMENTS or not pen.isCosmetic() or pen.style() != Qt.PenStyle.SolidLine:
        painter.setPen(pen)
        painter.setBrush(brush)
        painter.drawPath(path)
        return
    if brush.style() != Qt.BrushStyle.NoBrush:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(brush)
        painter.drawPath(path)
    polygons = path.toSubpathPolygons(painter.worldTransform())
    painter.save()
    painter.setWorldTransform(QTransform())
    painter.setPen(pen)
    for polygon in polygons:
        painter.drawPolyline(polygon)
    painter.restore()


def _highlight_selected(painter, rect, pen_width, text_brush):
    """Selection frame of QGraphicsPathItem (qt_graphicsItem_highlightSelected): a contrasting solid line, then a
    dotted line of the text colour.

    Args:
        painter: Qt painter.
        rect: bounding rectangle of the item.
        pen_width: width of the pen of the item.
        text_brush: brush of the text colour of the theme.
    """
    unit = painter.transform().mapRect(QRectF(0, 0, 1, 1))
    if max(unit.width(), unit.height()) < 1e-12:
        return
    mapped = painter.transform().mapRect(rect)
    if min(mapped.width(), mapped.height()) < 1.0:
        return
    pad = pen_width / 2
    rect = rect.adjusted(pad, pad, -pad, -pad)
    fg = text_brush.color()
    bg = QColor(0 if fg.red() > 127 else 255, 0 if fg.green() > 127 else 255, 0 if fg.blue() > 127 else 255)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(bg, 0, Qt.PenStyle.SolidLine))
    painter.drawRect(rect)
    painter.setPen(QPen(text_brush, 0, Qt.PenStyle.DashLine))
    painter.drawRect(rect)
