"""Canvas of the vector editor (VectorCanvasView): the view of the VectorDocument. It assembles its parts and routes
mouse and keyboard events to them:

- work_area (vector/work_area.py): bed, scale and mm <-> scene coordinates, without Qt;
- grid, camera (scene_layers.py): the graduated bed and the camera image, under the objects;
- items (document_items.py): one graphics item per object of the document, and the selection;
- navigation (navigation.py): zoom and framing;
- the mouse tools (tools/): drawing, measure, nodes, moving, snapping, handle of the texts;
- the keyboard shortcuts (shortcuts.py), translated into requests.

It is a view: the operations on objects (group, duplicate, delete, copy, paste, move from the keyboard, layer,
size, text on outline…) are done by VectorEditorController. The keyboard and the right click ask for them through
signals (command_requested, nudge_requested, layer_requested…), which ui/vector_editor/builder.py connects to the
controller.

"Machine" coordinates: origin at the bottom left, Y upwards. The switch to Qt coordinates (Y downwards) is
computed for the grid and for each object (VectorGraphicsItem.refresh), never by flipping the view: fitInView()
can silently cancel a flip set on a QGraphicsView.
"""
import math
import time

from PyQt6.QtCore import QEvent, QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QBrush, QColor, QCursor, QKeySequence, QPainter, QPainterPath, QPen, QTransform
from PyQt6.QtWidgets import QGraphicsScene, QGraphicsView

from laser_studio.i18n import tr
from laser_studio.models.layers import LayersModel
from laser_studio.models.vector_document import VectorDocument
from laser_studio.models.vector_objects import GroupObject, VectorObject
from laser_studio.ui.app.theme import theme_color
from laser_studio.ui.vector_editor import shortcuts
from laser_studio.ui.vector_editor.context_menu import build_context_menu, build_merge_menu, build_sketch_menu
from laser_studio.ui.vector_editor.document_items import DocumentItems
from laser_studio.ui.vector_editor.guides import GuideLines
from laser_studio.ui.vector_editor.item import VectorGraphicsItem
from laser_studio.ui.vector_editor.navigation import ViewNavigator
from laser_studio.ui.vector_editor.scene_layers import CameraLayer, WorkAreaLayer
from laser_studio.ui.vector_editor.laser_view import LaserView
from laser_studio.ui.vector_editor.tools.drawing import SHAPE_TOOLS, TOOL_VARIANTS, DrawingTool
from laser_studio.ui.vector_editor.tools.follow_handle import FollowHandle
from laser_studio.ui.vector_editor.tools.measure import MeasureTool
from laser_studio.ui.vector_editor.tools.modify import MODIFY_TOOLS, ModifyTool
from laser_studio.ui.vector_editor.tools.moving import MoveTool
from laser_studio.ui.vector_editor.tools.selecting import SelectionGestures
from laser_studio.ui.vector_editor.tools.node_edit import NodeEditor
from laser_studio.ui.vector_editor.tools.path_draw import PATH_TOOLS, PathDrawTool
from laser_studio.ui.vector_editor.tools.sketch_edit import SketchEditor
from laser_studio.ui.vector_editor.tools.snapping import EndpointSnap
from laser_studio.ui.vector_editor.tools.text_typing import TextTypingTool
from laser_studio.ui.vector_editor.tools.transform_frame import TransformFrame
from laser_studio.vector import path_ops, snap_targets
from laser_studio.vector.work_area import WorkArea

# After a right click that cancels a drawing tool, the context menu that follows is ignored (s).
CONTEXT_MENU_BLOCK_S = 0.6
ENCLOSING_MAX_SHARE = 0.5     # share of the bed beyond which an outline is not grabbed from the inside

# Isometric or polar magnetic grid: nodes drawn over the drawing, very discreet; not drawn
# when its nodes would be closer than MIN_GRID_PX on screen.
MAGNETIC_GRID_COLOR = "#30ffffff"
MIN_GRID_PX = 6.0
# Preview of a result before clicking (show_overlay): blue, inside barely tinted.
OVERLAY_COLOR = "#3d8bfd"
OVERLAY_FILL = "#403d8bfd"

class VectorCanvasView(QGraphicsView):
    """Editing view: bed in mm, objects movable with the mouse, coloured according to their layer."""

    selection_changed = pyqtSignal(object)  # VectorObject or None
    object_moved = pyqtSignal(object)       # VectorObject moved with the mouse
    edit_requested = pyqtSignal(object)     # double-click on an object
    group_nodes_requested = pyqtSignal(object, float, float)   # Nodes tool: click (mm) on an object of a group
    guide_requested = pyqtSignal(int, float, float)   # guide to type: n° (-1: new) and clicked point (mm)
    nodes_mode_changed = pyqtSignal(bool)   # node editing started (True) or finished (False)
    nodes_changed = pyqtSignal()            # nodes chosen, or moved (X / Y of the properties panel)
    sketch_mode_changed = pyqtSignal(bool)  # editing of a sketch started or finished (tools/sketch_edit.py)
    sketch_state_changed = pyqtSignal(int)  # remaining degrees of freedom of the edited sketch
    sketch_dimension_requested = pyqtSignal(int)     # double-click on a dimension: n° of the constraint
    draw_tool_changed = pyqtSignal(object)  # mouse tool activated (None: selection), Esc and Enter included
    insert_text_requested = pyqtSignal(float, float)  # right click > Text (x_mm, y_mm)
    serial_duplicate_requested = pyqtSignal()        # right click > Duplicate in series...
    jig_requested = pyqtSignal()                     # right click > Placement jig...
    medal_text_requested = pyqtSignal()              # right click > Medal text...
    # Editor command requested from the keyboard or right click: "undo", "redo", "copy", "paste", "group",
    # "ungroup", "duplicate", "delete", "rotate", "resize", "explode", "text_follow" (VectorEditorController).
    command_requested = pyqtSignal(str)
    nudge_requested = pyqtSignal(int, int, bool, bool)   # arrows: x, y direction; Shift, Alt
    layer_requested = pyqtSignal(str)                # right click > Assign to layer
    combine_requested = pyqtSignal(str)              # right click > Combine (boolean operation)
    shape_requested = pyqtSignal(str, float, float)  # right click > Add a shape (kind, x_mm, y_mm)
    text_resync_requested = pyqtSignal(object)       # right click > Realign the text on its outline
    objects_moved = pyqtSignal(list)                 # objects moved with the mouse (linked texts to realign)
    tool_requested = pyqtSignal(object)              # letter of a tool: "select", "rect"… (controller)
    hint_changed = pyqtSignal(str)                   # hint of the tool, under the canvas
    view_changed = pyqtSignal()                      # zoom or scrolling: the rulers redraw
    cursor_moved = pyqtSignal(float, float)          # cursor position (mm), marked on the rulers
    text_typed = pyqtSignal(str, float, float)       # Text tool: text typed on the canvas, bottom left corner (mm)

    def __init__(self, layer_manager: LayersModel, parent=None, document=None):
        super().__init__(parent)
        self.layer_manager = layer_manager
        # Document (objects, undo / redo, clipboard): the canvas is its view.
        self.document = document if document is not None else VectorDocument(self)
        self.work_area = WorkArea()
        self.scene_obj = QGraphicsScene(self)
        self._overlay = None                  # preview of a result (show_overlay)
        self.setScene(self.scene_obj)
        self.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        self.setBackgroundBrush(theme_color("canvas", "#1c1c1c"))
        self.setDragMode(QGraphicsView.DragMode.RubberBandDrag)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        # Hover without a button received: preview of the drawing tools following the cursor, snap marker.
        self.viewport().setMouseTracking(True)

        self.grid = WorkAreaLayer(self.scene_obj)
        self.camera = CameraLayer(self.scene_obj)
        self.items = DocumentItems(self.document, self.scene_obj, self._make_item)
        self.navigation = ViewNavigator(self, plate=self.grid.bounds,
                                        items=lambda: self.items.selected() or self.items.all())
        # Snap to grid during a mouse move (tools/moving.py): set from the editor
        # toolbar (checkbox and step in mm).
        self.snap_enabled = False
        self.grid_kind = "square"
        self.snap_step_mm = 5.0
        # Mouse tool: None = selection, otherwise "rect" / "circle" / "ellipse" / "bezier" / "polyline" /
        # "measure".
        self._draw_tool = None
        self._selection_order = []          # selected items, in the order in which they were
        self.snap = EndpointSnap(self)
        self.drawing = DrawingTool(self, self.snap)
        self.path_draw = PathDrawTool(self, self.snap, self.drawing)
        self.measure = MeasureTool(self, self.snap, self.drawing.preview_pen)
        self.modify = ModifyTool(self)
        self.text_typing = TextTypingTool(self)
        self.nodes = NodeEditor(self)
        self.sketch = SketchEditor(self)
        self.moving = MoveTool(self)
        self.selecting = SelectionGestures(self)
        self.follow_handle = FollowHandle(self)
        self.frame = TransformFrame(self)
        self.guides = GuideLines(self)
        self.laser_view = LaserView(self)      # laser view: order, direction, kerf, issues (controllers/laser_view.py)
        self._view_key = None
        self.document.objects_changed.connect(lambda _objects: self.frame.sync())
        for signal in (self.document.object_added, self.document.object_removed, self.document.objects_changed,
                       self.document.objects_reset):
            signal.connect(self.snap.invalidate)
            signal.connect(self.modify.invalidate)
        self.document.objects_reset.connect(self.frame.sync)
        self.document.object_removed.connect(lambda _obj: self.frame.sync())
        self._context_menu_blocked_until = 0.0
        self._shown = False
        self._hint = None
        self.nodes_mode_changed.connect(lambda _active: self.refresh_hint())

        self.set_work_area(100.0, 100.0)
        self.scene_obj.selectionChanged.connect(self._on_selection_changed)

    # -- bed and frame of reference

    @property
    def px_per_mm(self):
        """Scale of the work area, in pixels per mm."""
        return self.work_area.px_per_mm

    @property
    def work_w_mm(self):
        """Width of the bed, in mm."""
        return self.work_area.width_mm

    @property
    def work_h_mm(self):
        """Height of the bed, in mm."""
        return self.work_area.height_mm

    # "Afficher l'originale" (show original) button of the image bar: images without settings or dithering.
    original_images = False

    def show_original_images(self, on):
        """Show the images as originals (True) or as they will be engraved.

        Args:
            on: True shows the images as originals, False as they will be engraved.
        """
        self.original_images = bool(on)
        self.items.refresh()

    def set_work_area(self, w_mm, h_mm, fit=True):
        """Bed or sheet of `w_mm` × `h_mm`: grid drawn again, objects placed again in the new coordinates,
        view framed on the bed if `fit`.

        Args:
            w_mm: bed width in mm.
            h_mm: bed height in mm.
            fit: True frames the view on the new bed.
        """
        resized = (w_mm, h_mm) != (self.work_area.width_mm, self.work_area.height_mm)
        self.work_area = WorkArea(w_mm, h_mm, self.work_area.px_per_mm)
        self.grid.show(self.work_area)
        if resized:
            self.camera.follow(self.work_area)
            self.items.refresh()                       # their screen Y depends on the bed height
            self.snap.invalidate()
        plate = self.grid.bounds()
        self.scene_obj.setSceneRect(plate.adjusted(-50, -50, 50, 50))
        if fit:
            self.fitInView(plate, Qt.AspectRatioMode.KeepAspectRatio)
        self.guides.redraw()                           # the guides cross the whole bed

    def scene_to_mm(self, scene_pos):
        """Point of the Qt scene (Y downwards) -> (x, y) in machine mm (origin bottom left, Y upwards).

        Args:
            scene_pos: QPointF of the Qt scene, Y downwards.

        Returns:
            The point (x, y) in machine mm, origin bottom left, Y upwards.
        """
        return self.work_area.to_mm(scene_pos.x(), scene_pos.y())

    def mm_to_scene(self, x_mm, y_mm):
        """Machine millimetres (Y upwards) -> point of the Qt scene (Y downwards).

        Args:
            x_mm: X in machine mm.
            y_mm: Y in machine mm, upwards.

        Returns:
            The QPointF of the Qt scene, Y downwards.
        """
        return QPointF(*self.work_area.to_scene(x_mm, y_mm))

    def show_overlay(self, world_path=None):
        """Preview of a result (hovered boolean button): blue outline over the drawing; None erases it.

        Args:
            world_path: QPainterPath in machine mm, Y upwards ; None or empty hides the preview.
        """
        if world_path is None or world_path.isEmpty():
            if self._overlay is not None:
                self._overlay.hide()
            return
        origin, unit = self.mm_to_scene(0, 0), self.mm_to_scene(1, 1)
        to_scene = QTransform(unit.x() - origin.x(), 0, 0, unit.y() - origin.y(), origin.x(), origin.y())
        if self._overlay is None:
            pen = QPen(QColor(OVERLAY_COLOR), 2.5)
            pen.setCosmetic(True)
            self._overlay = self.scene_obj.addPath(QPainterPath(), pen, QBrush(QColor(OVERLAY_FILL)))
            self._overlay.setZValue(1500)
            self._overlay.setAcceptedMouseButtons(Qt.MouseButton.NoButton)
        self._overlay.setPath(to_scene.map(world_path))
        self._overlay.show()

    def set_camera_background(self, image_bgr, bed_w_mm, bed_h_mm):
        """Camera image rectified on the bed of `bed_w_mm` × `bed_h_mm` (CameraLayer.show).

        Args:
            image_bgr: BGR image of the camera, rectified on the bed.
            bed_w_mm: bed width in mm.
            bed_h_mm: bed height in mm.
        """
        self.camera.show(image_bgr, bed_w_mm, bed_h_mm, self.work_area)

    def set_snap_enabled(self, enabled):
        """Magnetic grid (box of the editor bar): moves fitted on the grid.

        Args:
            enabled: True fits moves on the magnetic grid.
        """
        self.snap_enabled = bool(enabled)
        self.viewport().update()

    def set_snap_step(self, step_mm):
        """Step of the magnetic grid, in mm.

        Args:
            step_mm: grid step in mm.
        """
        self.snap_step_mm = float(step_mm)
        self.viewport().update()

    def set_grid_kind(self, kind):
        """Square, isometric or polar magnetic grid (snap_targets.GRID_KINDS).

        Args:
            kind: one of `snap_targets.GRID_KINDS` ; any other value means "square".
        """
        self.grid_kind = kind if kind in snap_targets.GRID_KINDS else "square"
        self.viewport().update()

    def grid_point(self, x_mm, y_mm):
        """Closest node of the magnetic grid (the polar grid turns around the centre of the bed).

        Args:
            x_mm: X in machine mm.
            y_mm: Y in machine mm.

        Returns:
            The closest node (x, y) of the magnetic grid, in mm.
        """
        return snap_targets.grid_point((x_mm, y_mm), self.snap_step_mm, self.grid_kind,
                                       (self.work_w_mm / 2, self.work_h_mm / 2))

    def _draw_magnetic_grid(self, painter, rect):
        """Nodes of the isometric or polar grid, barely visible (the square one follows the graduations)."""
        step = self.snap_step_mm
        zoom = abs(self.transform().m11()) * self.px_per_mm
        if not self.snap_enabled or self.grid_kind == "square" or step <= 0 or step * zoom < MIN_GRID_PX:
            return
        painter.save()
        pen = QPen(QColor(MAGNETIC_GRID_COLOR), 0)
        painter.setPen(pen)
        left, top = self.scene_to_mm(rect.topLeft())
        right, bottom = self.scene_to_mm(rect.bottomRight())
        left, right = max(left, 0.0), min(right, self.work_w_mm)
        bottom, top = max(bottom, 0.0), min(top, self.work_h_mm)
        if self.grid_kind == "iso":
            row = step * math.sqrt(3) / 2
            j = int(bottom / row)
            while j * row <= top:
                shift = (j % 2) * step / 2
                i = int((left - shift) / step)
                while i * step + shift <= right:
                    painter.drawPoint(self.mm_to_scene(i * step + shift, j * row))
                    i += 1
                j += 1
        else:
            cx, cy = self.work_w_mm / 2, self.work_h_mm / 2
            center = self.mm_to_scene(cx, cy)
            reach = math.hypot(self.work_w_mm, self.work_h_mm) / 2
            scale = self.px_per_mm
            k = 1
            while k * step <= reach:
                painter.drawEllipse(center, k * step * scale, k * step * scale)
                k += 1
            for n in range(int(360 / snap_targets.POLAR_STEP_DEG)):
                angle = math.radians(n * snap_targets.POLAR_STEP_DEG)
                painter.drawLine(center, self.mm_to_scene(cx + reach * math.cos(angle),
                                                          cy + reach * math.sin(angle)))
        painter.restore()

    def drawForeground(self, painter, rect):
        """Draw the foreground, with the magnetic grid; the rulers follow zoom and scrolling.

        Args:
            painter: Qt painter of the view.
            rect: exposed rectangle in scene coordinates.
        """
        super().drawForeground(painter, rect)
        self._draw_magnetic_grid(painter, rect)
        # Zoom or scrolling changed since the last drawing: the rulers follow (both go through here).
        t = self.transform()
        key = (t.m11(), t.m22(), self.horizontalScrollBar().value(), self.verticalScrollBar().value())
        if key != self._view_key:
            self._view_key = key
            self.view_changed.emit()

    def changeEvent(self, event):
        """Take up the colours of the theme again when the palette changes.

        Args:
            event: Qt change event.
        """
        # Theme changed on the fly: background and grid take its colours again.
        if event.type() == QEvent.Type.PaletteChange:
            self.setBackgroundBrush(theme_color("canvas", "#1c1c1c"))
            self.grid.show(self.work_area)
        super().changeEvent(event)

    def showEvent(self, event):
        """Frame the bed once the view is shown for the first time.

        Args:
            event: Qt show event.
        """
        super().showEvent(event)
        if not self._shown:
            # The bed is framed on its creation, when the view does not have its size yet: framed again once shown.
            self._shown = True
            self.navigation.request_recenter()

    def resizeEvent(self, event):
        """Tell the navigation the view was resized.

        Args:
            event: Qt resize event.
        """
        super().resizeEvent(event)
        self.navigation.view_resized()

    def wheelEvent(self, event):
        """Wheel: number of nodes of a node gesture if one is running, otherwise zoom or scrolling.

        Args:
            event: Qt wheel event.
        """
        if self.nodes.wheel(event.angleDelta().y()):   # Chamfer, Divide segment: number of nodes
            self.refresh_hint()
            return
        if event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
            # Shift + wheel: horizontal scrolling (Qt sometimes gives the movement in x when Shift is held).
            delta = event.angleDelta()
            bar = self.horizontalScrollBar()
            bar.setValue(bar.value() - (delta.y() or delta.x()))
            return
        self.navigation.wheel(event.angleDelta().y(), event.position())
        self.frame.sync()                              # the rotation handle keeps its distance on screen

    # -- objects and selection

    @property
    def objects(self):
        """Objects of the document (read; to modify, go through self.document)."""
        return self.document.objects

    def add_object(self, obj: VectorObject):
        """Add `obj` to the document; return its graphics item.

        Args:
            obj: VectorObject to add, without undo snapshot.

        Returns:
            The graphics item of `obj`.
        """
        self.document.add(obj)
        return self.items.item_for(obj)

    def add_drawn(self, obj):
        """Shape finished by a drawing tool: added (one undo step) and selected; while editing a sketch, its lines
        join the sketch instead (tools/sketch_edit.py).

        Args:
            obj: VectorObject built by a drawing tool.
        """
        if self.sketch.active:
            self.sketch.absorb(obj)
            return
        self.push_undo_snapshot()
        item = self.add_object(obj)
        self.scene_obj.clearSelection()
        item.setSelected(True)

    def item_for(self, obj):
        """Graphics item of `obj`, or None.

        Args:
            obj: object of the document.

        Returns:
            Its graphics item, or None.
        """
        return self.items.item_for(obj)

    def selected_items_vector(self):
        """Selected graphics items.

        Returns:
            The list of selected graphics items.
        """
        return self.items.selected()

    def object_at(self, view_pos):
        """Object item under `view_pos` (view coordinates), the topmost, or None: the transform frame and the marks
        of the tools are gone through.

        Args:
            view_pos: QPoint in view coordinates.

        Returns:
            The topmost object item there, or None.
        """
        return next((it for it in QGraphicsView.items(self, view_pos) if isinstance(it, VectorGraphicsItem)), None)

    def object_enclosing(self, view_pos):
        """Object of which a closed outline surrounds `view_pos` (the smallest if several), or None: to grab from
        inside an object none of whose strokes is under the mouse. Objects covering more than half of the bed are
        ignored, so that a large outline (the sheet) does not hide rubber band selection.

        Args:
            view_pos: QPoint in view coordinates.

        Returns:
            The smallest object item surrounding the point, or None.
        """
        scene_pos = self.mapToScene(view_pos)
        probe = QRectF(scene_pos.x() - 1, scene_pos.y() - 1, 2, 2)
        plate = self.work_w_mm * self.work_h_mm * self.px_per_mm ** 2
        best, best_area = None, None
        for item in self.scene_obj.items(probe, Qt.ItemSelectionMode.IntersectsItemBoundingRect):
            if not isinstance(item, VectorGraphicsItem):
                continue
            rect = item.sceneBoundingRect()
            area = rect.width() * rect.height()
            if area > ENCLOSING_MAX_SHARE * plate or (best_area is not None and area >= best_area):
                continue
            if item.encloses(scene_pos):
                best, best_area = item, area
        return best

    def objects_at(self, view_pos):
        """Object items under `view_pos`, from top to bottom (Alt + click: the one below).

        Args:
            view_pos: QPoint in view coordinates.

        Returns:
            The list of object items there, topmost first.
        """
        return [it for it in QGraphicsView.items(self, view_pos) if isinstance(it, VectorGraphicsItem)]

    def first_selected(self):
        """Object chosen first in the current selection (alignment reference), or None.

        Returns:
            The object selected first, or None without selection.
        """
        return self._selection_order[0].obj if self._selection_order else None

    def select_objects(self, objects):
        """Select exactly `objects` (chosen in the object list); return those selected.

        Args:
            objects: objects of the document to select, all others are deselected.

        Returns:
            The selected objects, in document order.
        """
        selected = self.items.select(objects)
        self._on_selection_changed()
        return selected

    def push_undo_snapshot(self):
        """To call BEFORE any action which modifies the objects (adding, deleting, moving, resizing…), to be able to
        go back (VectorDocument.push_snapshot). A node gesture not validated yet is abandoned: the step keeps the
        real path.
        """
        self.nodes.cancel_gesture()
        self.document.push_snapshot()

    def _make_item(self, obj):
        return VectorGraphicsItem(obj, self.layer_manager, self, on_double_click=lambda: self.edit_requested.emit(obj))

    def _on_selection_changed(self):
        current = self.items.selected()
        target = self.nodes.target_item
        if self.nodes.active and target is not None and current and target not in current:
            # Another object chosen (object list, Tab): we leave the nodes as with Esc, and it stays chosen
            # (leaving may close an open group and choose the group).
            chosen = [item.obj for item in current]
            self.nodes.exit()
            kept = [obj for obj in chosen if obj in self.document.objects]
            if kept:
                self.items.select(kept)
            current = self.items.selected()
        kept = set(current)
        self._selection_order = [it for it in self._selection_order if it in kept]
        known = set(self._selection_order)
        self._selection_order += [it for it in current if it not in known]
        _item, obj = self.items.selected_object()
        self.selection_changed.emit(obj)
        self.follow_handle.sync()
        self.frame.sync()

    # -- mouse tool

    def set_draw_tool(self, tool, layer_id=None):
        """Activate a tool: None/'select', 'rect', 'circle', 'ellipse', 'bezier', 'polyline', 'measure'.

        rect: 3 points (base in 2 clicks, then depth); circle: from the centre to the radius; ellipse: from one
        corner of the frame to the other. Circle and ellipse are drawn in one gesture (click and drag) or in 2
        clicks.

        Args:
            tool: name of the tool to activate ; None, "" or "select" go back to selection.
            layer_id: layer of the shapes drawn with the tool.
        """
        self.text_typing.commit()                      # changing tool ends the current text
        self.drawing.cancel_preview()
        self.path_draw.cancel()
        self.measure.clear_temp()
        self.modify.set_mode(tool)
        if tool in (None, "", "select"):
            self._draw_tool = None
            self.setDragMode(QGraphicsView.DragMode.RubberBandDrag)
            self.setCursor(Qt.CursorShape.ArrowCursor)
        else:
            self._draw_tool = tool
            self.drawing.layer_id = layer_id
            self.setDragMode(QGraphicsView.DragMode.NoDrag)
            self.setCursor(self.modify.tool_cursor() or Qt.CursorShape.CrossCursor)
            self.scene_obj.clearSelection()
            self.setFocus(Qt.FocusReason.OtherFocusReason)
        self.draw_tool_changed.emit(self._draw_tool)
        self.refresh_hint()

    def active_tool(self):
        """The active mouse tool (tools/base.py, CanvasTool), or None in selection.

        Returns:
            The CanvasTool in use, or None in selection.
        """
        if self._draw_tool in SHAPE_TOOLS:
            return self.drawing
        if self._draw_tool in PATH_TOOLS:
            return self.path_draw
        if self._draw_tool == "measure":
            return self.measure
        if self._draw_tool in MODIFY_TOOLS:
            return self.modify
        if self._draw_tool == "text":
            return self.text_typing
        return None

    def gesture_in_progress(self):
        """True if the active tool has a gesture in progress.

        Returns:
            True if the active tool has a gesture in progress.
        """
        tool = self.active_tool()
        return tool is not None and tool.in_progress()

    def current_hint(self):
        """Hint shown under the canvas: that of the active tool, of the nodes, or of the selection.

        Returns:
            The translated hint to show under the canvas.
        """
        if self.nodes.active:
            return self.nodes.hint()
        if self.sketch.active and not self._draw_tool:
            return tr("hint.sketch")
        tool = self.active_tool()
        return tool.hint() if tool is not None else tr("hint.select")

    def refresh_hint(self):
        """Recompute the hint and emit hint_changed if it differs."""
        hint = self.current_hint()
        if hint != self._hint:
            self._hint = hint
            self.hint_changed.emit(hint)

    @property
    def draw_tool(self):
        """Active mouse tool: None (selection), 'rect', 'circle', 'ellipse', 'bezier', 'polyline', 'measure'."""
        return self._draw_tool

    # -- mouse: each tool handles its events, in this priority order

    def mousePressEvent(self, event):
        """Route a mouse press to the tools (Ctrl: no snapping).

        Args:
            event: Qt mouse event.
        """
        self.snap.suspended = bool(event.modifiers() & Qt.KeyboardModifier.ControlModifier)   # Ctrl: without snap
        self._press(event)
        self.refresh_hint()

    def _press(self, event):
        left = event.button() == Qt.MouseButton.LeftButton
        if self.moving.press_pan(event):
            return
        if event.button() == Qt.MouseButton.RightButton and self.nodes.cancel_gesture():
            self._context_menu_blocked_until = time.monotonic() + CONTEXT_MENU_BLOCK_S
            event.accept()
            return
        if event.button() == Qt.MouseButton.RightButton and self._draw_tool:
            # Right click with a tool, without context menu: ends the current stroke or curve, cancels
            # another shape in progress; nothing in progress, back to selection.
            self._context_menu_blocked_until = time.monotonic() + CONTEXT_MENU_BLOCK_S
            tool = self.active_tool()
            if tool is not None and tool.in_progress():
                if not (tool.FINISH_ON_RIGHT_CLICK and tool.commit()):
                    tool.cancel()
            else:
                self.set_draw_tool(None)
            event.accept()
            return
        if left and self.nodes.active:
            if self.nodes.leaves_on_click(event):
                self.nodes.exit()
                self.mousePressEvent(event)            # the same click chooses the other object
                return
            self.nodes.press(event)
            return
        if left and self.sketch.active and not self._draw_tool:
            self.sketch.press(event)
            return
        if left and self.nodes.waiting and not self._draw_tool:
            item = self.object_at(event.position().toPoint())
            if item is not None and isinstance(item.obj, GroupObject):
                x_mm, y_mm = self.scene_to_mm(self.mapToScene(event.position().toPoint()))
                self.group_nodes_requested.emit(item.obj, x_mm, y_mm)
                event.accept()
                return
        if left and not self._draw_tool and self.follow_handle.press(event):
            return
        if left and self.frame.press(event):
            return
        if left and not self._draw_tool and not self.nodes.active and self.object_at(event.position().toPoint()) \
                is None and self.guides.press(event):
            return
        if left and self._draw_tool == "measure":
            self.measure.press(event)
            return
        if left and self._draw_tool in SHAPE_TOOLS:
            self.drawing.press(event)
            return
        if left and self._draw_tool in PATH_TOOLS:
            self.path_draw.press(event)
            return
        if left and self._draw_tool in MODIFY_TOOLS:
            self.modify.press(event)
            return
        if left and self._draw_tool == "text":
            if not self.text_typing.press(event):
                super().mousePressEvent(event)         # in the input area: the text cursor goes there
            return
        if left and not self._draw_tool and not self.nodes.active and self.selecting.press(event):
            return                                     # Alt + drag in the void: lasso
        if left and self.moving.press_select(event):
            return
        super().mousePressEvent(event)                 # rectangular selection by click and drag

    def mouseMoveEvent(self, event):
        """Report the cursor position and route the move to the tools.

        Args:
            event: Qt mouse event.
        """
        self.snap.suspended = bool(event.modifiers() & Qt.KeyboardModifier.ControlModifier)
        self.cursor_moved.emit(*self.scene_to_mm(self.mapToScene(event.position().toPoint())))
        if self.moving.move_pan(event) or self.follow_handle.move(event) or self.frame.move(event) \
                or self.guides.move(event) or self.selecting.move(event):
            return
        if self.sketch.move(event) or self.nodes.move(event) or self.drawing.move(event) or self.path_draw.move(event) \
                or self.measure.move(event) or self.modify.move(event):
            return
        if self._draw_tool and not (event.buttons() & Qt.MouseButton.LeftButton):
            self.snap.follow(self.mapToScene(event.position().toPoint()))   # snap preview
        if self.moving.move_drag(event):
            self.frame.sync()
            return
        if not self._draw_tool and not event.buttons() and not self.frame.hover(event) \
                and not (self.object_at(event.position().toPoint()) is None and self.guides.hover(event)):
            self.viewport().unsetCursor()
            if not self.nodes.active and not self.sketch.active and self.object_at(event.position().toPoint()) \
                    is None and self.object_enclosing(event.position().toPoint()) is not None:
                self.viewport().setCursor(Qt.CursorShape.SizeAllCursor)     # grabbed from the inside
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        """Route the mouse release to the tools.

        Args:
            event: Qt mouse event.
        """
        self.snap.suspended = bool(event.modifiers() & Qt.KeyboardModifier.ControlModifier)
        if self.follow_handle.release(event) or self.measure.release(event) or self.frame.release(event) \
                or self.guides.release(event) or self.selecting.release(event):
            self.refresh_hint()
            return
        self._release(event)
        self.refresh_hint()
        # Moved objects: texts following their outline follow too, the text handle is repositioned.
        if event.button() == Qt.MouseButton.LeftButton:
            moved = [item.obj for item in self.items.selected()]
            if moved:
                self.objects_moved.emit(moved)
            self.follow_handle.sync()

    def _release(self, event):
        left = event.button() == Qt.MouseButton.LeftButton
        if self.moving.release_pan(event):
            return
        if left and self.nodes.active:
            self.nodes.release(event)
            return
        if left and self.sketch.active and not self._draw_tool:
            self.sketch.release(event)
            return
        if self.drawing.release(event):
            return
        if self.modify.release(event):                 # holding tab dragged or removed
            return
        if left and self._draw_tool in SHAPE_TOOLS + PATH_TOOLS + MODIFY_TOOLS + ("measure",):
            event.accept()                             # click tools: nothing to finish on release
            return
        if self.moving.release_drag(event):
            return
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        """Double click: finish a path being drawn, or edit the clicked object.

        Args:
            event: Qt mouse event.
        """
        if event.button() == Qt.MouseButton.LeftButton and self._draw_tool in PATH_TOOLS:
            self.path_draw.press(event)                # double-click: the point, then the path is finished
            if len(self.path_draw.points) >= 2:
                self.path_draw.commit()
            self.refresh_hint()
            return
        if self.nodes.double_click(event) or self.sketch.double_click(event):
            return
        view_pos = event.position().toPoint()
        guide = self.guides.at(view_pos) if self.object_at(view_pos) is None else None
        if event.button() == Qt.MouseButton.LeftButton and guide is not None:
            self.guide_requested.emit(guide, *self.scene_to_mm(self.mapToScene(view_pos)))
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    # -- keyboard

    def keyPressEvent(self, event):
        """Handle the key if it concerns the canvas, otherwise let the view do it.

        Args:
            event: Qt key event.
        """
        if self._handle_key(event):
            event.accept()
        else:
            super().keyPressEvent(event)               # without selection, the arrows scroll the view
        self.refresh_hint()

    def focusNextPrevChild(self, next_child):
        """Keep Tab on the canvas while drawing or with a selection.

        Args:
            next_child: True for Tab, False for Shift+Tab.

        Returns:
            False to keep the focus on the canvas, otherwise the result of Qt.
        """
        # During a path, Tab goes from one dimension to another instead of leaving the canvas; with a selection, it
        # goes to the next object (Esc empties the selection: Tab then leaves the canvas).
        if self.gesture_in_progress() or (self.items.selected() and not self.nodes.active):
            return False
        return super().focusNextPrevChild(next_child)

    def keyReleaseEvent(self, event):
        """Releasing Space ends the keyboard panning.

        Args:
            event: Qt key event.
        """
        if event.key() == Qt.Key.Key_Space and not event.isAutoRepeat() and self.moving.space_held:
            self.moving.space_pan(False)
            event.accept()
            return
        super().keyReleaseEvent(event)

    def _handle_key(self, event):
        """Handle the key if it concerns the canvas; True if so. Same keys for all tools (tools/base.py): Esc
        cancels the gesture then leaves the tool, Enter validates, Backspace and Ctrl+Z remove the last point.

        Args:
            event: Qt key event.

        Returns:
            True if the key was handled by the canvas.
        """
        if self.text_typing.in_progress():
            return self.text_typing.handle_key(event)  # the rest goes to the input area (QGraphicsView)
        key = event.key()
        enter = key in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
        tool = self.active_tool()
        busy = tool is not None and tool.in_progress()
        if key == Qt.Key.Key_Space:
            if not event.isAutoRepeat():
                self.moving.space_pan(True)
            return True
        if key == Qt.Key.Key_Escape:
            if self.frame.cancel():
                pass
            elif self.nodes.active:
                self.nodes.escape()
            elif busy:
                tool.cancel()
            elif self._draw_tool:
                self.set_draw_tool(None)
            elif self.sketch.active:
                self.sketch.escape()
            elif self.items.selected():
                self.scene_obj.clearSelection()
            else:
                self.command_requested.emit("close_group")   # a group opened by double-click closes again
            return True
        if self.frame.key(event):                      # value typed during a frame gesture
            return True
        if enter and (self.nodes.commit_gesture() or self.nodes.commit_split()):
            return True
        if enter and self.nodes.active:
            self.nodes.exit()
            return True
        if self.nodes.key(event):                      # Blender keys, before the tool letters
            return True
        if self.sketch.active and not busy:
            if enter and not self._draw_tool:
                self.sketch.exit()
                return True
            if self.sketch.key(event):
                return True
        if busy:
            if enter:
                tool.commit()                          # without typed dimensions, a shape waits for its click
                return True
            if key == Qt.Key.Key_Backspace or event.matches(QKeySequence.StandardKey.Undo):
                tool.undo_step()
                return True
        if not busy and key in (Qt.Key.Key_Tab, Qt.Key.Key_Backtab) and self.items.selected():
            self.command_requested.emit("select_previous" if key == Qt.Key.Key_Backtab else "select_next")
            return True
        # Typed dimensions: digits, units, Tab (fillet: before the click). With Ctrl, it is a shortcut (Ctrl+0, Ctrl++).
        if tool is not None and not shortcuts.is_control(event) and tool.key(event):
            return True
        if enter and self._draw_tool:
            self.set_draw_tool(None)                   # Enter, nothing in progress: selection (object stays chosen)
            return True
        selected = self.items.selected()
        if enter and len(selected) == 1 and path_ops.opens_directly(selected[0].obj):
            self.nodes.enter(selected[0])               # Enter on a path: its nodes (Enter again: leave)
            return True
        if enter and len(selected) == 1 and isinstance(selected[0].obj, GroupObject):
            self.tool_requested.emit("nodes")           # a group: the object to edit remains to be clicked
            return True
        letter = None if busy else shortcuts.tool_key(event)
        if letter in TOOL_VARIANTS and self._draw_tool in TOOL_VARIANTS[letter]:
            modes = TOOL_VARIANTS[letter]                # the letter typed again: the button's next mode
            letter = modes[(modes.index(self._draw_tool) + 1) % len(modes)]
        if letter == "text":
            self.command_requested.emit("text")
            return True
        if letter is not None:
            self.tool_requested.emit(letter)
            return True
        if self.nodes.active and key in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
            self.nodes.delete_key()
            return True
        if event.matches(QKeySequence.StandardKey.SelectAll):
            if self.nodes.active:
                self.nodes.select_all()
                return True
            self.items.select_all_active()
            return True
        zoom = shortcuts.zoom_direction(event)
        if zoom:
            (self.navigation.zoom_in if zoom > 0 else self.navigation.zoom_out)()
            return True
        command = shortcuts.key_command(event)
        if command in ("cut", "ungroup") and (busy or self.nodes.active or self.sketch.active):
            return True                                # whole objects, never a path being edited
        if command is not None:
            self.command_requested.emit(command)
            return True
        nudge = shortcuts.arrow_nudge(event)
        if nudge is not None and self.nodes.active and self.nodes.nudge(*nudge):
            return True
        if nudge is not None and self.items.selected():
            self.nudge_requested.emit(*nudge)
            return True
        return False

    # -- right click menu

    def open_merge_menu(self):
        """M in node editing: where to merge the two chosen nodes."""
        menu = build_merge_menu(self)
        menu.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        menu.popup(QCursor.pos())

    def contextMenuEvent(self, event):
        """Right click: on the selection (or an object), its actions; in empty space, "Add a shape" at the clicked
        place; in node editing, those of the clicked node or segment.

        Args:
            event: Qt context menu event.
        """
        if time.monotonic() < self._context_menu_blocked_until:
            return                                     # the right click has just cancelled a drawing tool
        if self.sketch.active:
            build_sketch_menu(self).exec(event.globalPos())
            return
        scene_pos = self.mapToScene(event.pos())
        self.nodes.pick_at(scene_pos)                  # the menu acts on the clicked node or segment
        selected = self.items.selected()
        item_at = self.object_at(event.pos())
        if not self.nodes.active and not any(it is item_at or it.sceneBoundingRect().contains(scene_pos)
                                             for it in selected):
            # Outside the selection: the clicked object becomes the selection; in the void, the canvas menu.
            self.scene_obj.clearSelection()
            selected = []
            if isinstance(item_at, VectorGraphicsItem):
                item_at.setSelected(True)
                selected = [item_at]
        click_mm = self.scene_to_mm(self.mapToScene(event.pos()))
        build_context_menu(self, selected, click_mm).exec(event.globalPos())
