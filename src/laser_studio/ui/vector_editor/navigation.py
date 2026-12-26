"""Navigation in the canvas: zoom (wheel, magnifiers, Ctrl++ / Ctrl+-) and framing on objects, deferred as long as
the window changes size (full screen, tab change). The zoom computation is in vector.work_area.fit_scale.

    nav = ViewNavigator(view, plate=lambda: grid.bounds(), items=lambda: selection or everything)
    nav.zoom_in()
    nav.show_all(items)              # Frame: all the parts, or the bed
    nav.request_recenter([item])     # framed once the view has its final size
    nav.view_resized()               # from resizeEvent of the view
"""
from PyQt6.QtCore import QRectF, QTimer
from PyQt6.QtWidgets import QGraphicsView

from laser_studio.vector.work_area import fit_scale

# Facteur de zoom d'un cran de molette, et d'un clic sur les loupes (ou Ctrl++ / Ctrl+-).
WHEEL_ZOOM_STEP = 1.15
BUTTON_ZOOM_STEP = 1.25
# Attente après le dernier redimensionnement avant de cadrer (ms) : la taille du viewport est enfin juste.
RECENTER_DELAY_MS = 120
# Marge (px de scène) gardée autour du plateau et du contenu dans la zone de défilement.
SCENE_MARGIN = 50


class ViewNavigator:
    """Zoom and framing of `view` (QGraphicsView). `plate()`: rectangle of the bed in the scene; `items()`: items to
    frame by default (the selection, otherwise all objects).
    """

    def __init__(self, view, plate, items):
        self.view = view
        self._plate = plate
        self._default_items = items
        self._pending_items = None
        self._pending = False
        self._timer = QTimer(view)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._recenter_now)

    # -- zoom

    def wheel(self, delta_y, pos):
        """Wheel notch (angleDelta().y()): zoom around the cursor, at `pos` (viewport coordinates); the point of the
        scene under the mouse stays there, which reframes while zooming.

        Args:
            delta_y: vertical angle delta of the wheel, positive zooms in.
            pos: QPointF of the cursor in viewport coordinates.
        """
        factor = WHEEL_ZOOM_STEP if delta_y > 0 else 1 / WHEEL_ZOOM_STEP
        view = self.view
        point = pos.toPoint()
        before = view.mapToScene(point)
        anchor = view.transformationAnchor()
        view.setTransformationAnchor(QGraphicsView.ViewportAnchor.NoAnchor)
        view.scale(factor, factor)
        # Ramène sous la souris le point qui y était (sans ancre, translate fait défiler la vue).
        shift = view.mapToScene(point) - before
        view.translate(shift.x(), shift.y())
        view.setTransformationAnchor(anchor)

    def zoom_in(self):
        """Zoom in, centred on the middle of the view."""
        self._zoom_centered(BUTTON_ZOOM_STEP)

    def zoom_out(self):
        """Zoom out, centred on the middle of the view."""
        self._zoom_centered(1 / BUTTON_ZOOM_STEP)

    def _zoom_centered(self, factor):
        view = self.view
        center = view.mapToScene(view.viewport().rect().center())
        anchor = view.transformationAnchor()
        view.setTransformationAnchor(QGraphicsView.ViewportAnchor.NoAnchor)
        view.scale(factor, factor)
        view.centerOn(center)
        view.setTransformationAnchor(anchor)

    # -- cadrage

    def request_recenter(self, items=None):
        """Frame `items` (otherwise the selection, otherwise all objects) once resizing is over: each resize
        postpones the framing (view_resized).

        Args:
            items: items to frame, None for the selection or all objects.
        """
        self._pending_items = list(items) if items else None
        self._pending = True
        self._timer.start(RECENTER_DELAY_MS)

    def view_resized(self):
        """Postpone a pending framing."""
        if self._pending:
            self._timer.start(RECENTER_DELAY_MS)

    def _recenter_now(self):
        items, self._pending_items, self._pending = self._pending_items, None, False
        self.center_on(items)

    def center_on(self, items=None, margin_px=60, max_scale=6.0):
        """Frame the view on the bounding box of `items` (otherwise the default items, otherwise the bed): zoom
        which makes it fit in the window with a margin (capped at `max_scale`), centred.

        Args:
            items: items to frame, None for the default ones.
            margin_px: margin around them in screen pixels.
            max_scale: maximum zoom factor.
        """
        view = self.view
        scene = view.scene()
        rect = QRectF()
        for item in items or self._default_items():
            try:
                if item.scene() is scene:
                    rect = rect.united(item.sceneBoundingRect())
            except RuntimeError:                        # objet supprimé entre-temps
                pass
        plate = self._plate()
        self._frame(plate if rect.isNull() else rect, margin_px, max_scale)

    def show_all(self, items):
        """Frame: all the parts `items` in the view, even with a selection; the whole bed without parts.

        Args:
            items: items of all the parts ; empty shows the whole bed.
        """
        if items:
            self.center_on(items)
        else:
            self.show_plate()

    def show_plate(self):
        """Ctrl+0: the whole bed in the view, even with a selection; a pending framing is forgotten."""
        self._timer.stop()
        self._pending_items, self._pending = None, False
        self._frame(self._plate())

    def _frame(self, rect, margin_px=60, max_scale=6.0):
        view, plate = self.view, self._plate()
        scene = view.scene()
        if rect.isNull():
            return
        viewport = view.viewport().size()
        target = fit_scale(rect.width(), rect.height(), viewport.width(), viewport.height(), margin_px, max_scale)
        if target is None:
            return                                     # vue pas encore affichée à sa taille définitive
        # Une QGraphicsView ne défile pas au-delà de sa sceneRect : elle est agrandie pour que la cible soit
        # vraiment centrée (un objet près de l'origine resterait sinon décentré), recalculée depuis le plateau
        # pour ne pas grossir indéfiniment.
        half_w, half_h = viewport.width() / 2.0 / target, viewport.height() / 2.0 / target
        center = rect.center()
        needed = QRectF(center.x() - half_w, center.y() - half_h, 2 * half_w, 2 * half_h)
        base = plate.adjusted(-SCENE_MARGIN, -SCENE_MARGIN, SCENE_MARGIN, SCENE_MARGIN) if not plate.isNull() \
            else QRectF()
        scene.setSceneRect(base.united(rect.adjusted(-SCENE_MARGIN, -SCENE_MARGIN, SCENE_MARGIN, SCENE_MARGIN))
                           .united(needed))
        view.resetTransform()
        view.scale(target, target)
        view.centerOn(center)
