"""Vector editor, logic side: insert and modify objects, place an imported drawing, transform the selection (rotate,
align, distribute, move, resize, layer), duplicate, copy, paste, delete.

It composes specialised actions, which receive it as context (document, canvas, layers, dialog boxes, signals):
- importer (vector_import.py): SVG, DXF, Stencil Studio export;
- exporter (vector_export.py): the drawing as SVG or DXF;
- grouping (grouping_actions.py): group, combine, ungroup, explode;
- text_follow (text_follow_actions.py): text on outline, medal text;
- object_list (object_list_actions.py): object list (order, name, eye, ignore, delete in a group);
- images (image_object_actions.py): settings and buttons of a canvas image.
The generators are in controllers/generators.py, nesting and series in controllers/layout.py.

It modifies the document (VectorDocument) and relies on the canvas for selection and framing. It builds no
window: input boxes go through EditorForms (ui/vector_editor/forms.py), questions through UserDialogs; it
notifies the window through signals.

    editor = VectorEditorController(document, canvas, layers, machine, UserDialogs(window), EditorForms(window))
    editor.show_editor.connect(lambda: tabs.setCurrentWidget(vector_tab))
    with editor.changing(objects):          # one undo step, views and panel notified
        ...
"""
import time
from contextlib import contextmanager

from PyQt6.QtCore import QBuffer, QByteArray, QIODevice, QMimeData, QObject, pyqtSignal
from PyQt6.QtGui import QGuiApplication, QImage

from laser_studio.core.debug_log import get_logger
from laser_studio.i18n import tr
from laser_studio.controllers.grouping_actions import GroupingActions
from laser_studio.controllers.selection_actions import SIMILAR, SelectionActions
from laser_studio.controllers.image_object_actions import ImageObjectActions
from laser_studio.controllers.object_list_actions import ObjectListActions
from laser_studio.controllers.path_actions import OUTLINE_STEP_MM, PathActions
from laser_studio.controllers.shape_actions import ShapeActions
from laser_studio.controllers.sketch_actions import SketchActions
from laser_studio.controllers.transform_actions import TransformActions
from laser_studio.controllers.text_follow_actions import TextFollowActions
from laser_studio.controllers.vector_export import VectorExporter
from laser_studio.controllers.vector_import import VectorImporter
from laser_studio.models.vector_document import PASTE_OFFSET_MM

from laser_studio.models.sheet import SheetConfig
from laser_studio.models.vector_objects import (
    IGNORED_LAYER_ID, GroupObject, RasterObject, ShapeObject, SketchObject, SvgPathObject, TextObject)
from laser_studio.vector import arrange, bezier_nodes, bezier_path, boolean_ops, group_transform, path_ops, placement
from laser_studio.vector.nudge import NUDGE_UNDO_WINDOW_S, nudge_step
from laser_studio.vector.serial_apply import object_bounds
from laser_studio.vector.serial_duplicate import union_bounds

log = get_logger()
# Rotation step of [ and ] (degrees).
ROTATE_STEP_DEG = 15.0
# Mark put in the system clipboard by Ctrl+C in the editor.
CLIPBOARD_MARK = "application/x-laser-studio-objects"


class VectorEditorController(QObject):
    """Logic of the vector editor.

    `document`: VectorDocument. `canvas`: VectorCanvasView (selection, framing, preview of the input boxes).
    `layers`: LayersModel. `machine`: MachineConfig (bed size). `dialogs`: UserDialogs. `forms`: EditorForms
    (input boxes of text, shapes, medal).

    State of the interface, read at each use:
    - overscan_margin(): margin on the left (mm) left for overscan in front of an imported drawing (0 if it is
      disabled).

    Signals:
    - show_editor(): show the editor tab (after an import, a generator);
    - properties_changed(object or None): the selection changed shape, place or layer (properties panel to
      update);
    - status(text): message for the status bar;
    - draw_tool_changed(tool or None): active mouse tool (buttons of the tab to tick).
    """

    show_editor = pyqtSignal()
    properties_changed = pyqtSignal(object)
    status = pyqtSignal(str)
    draw_tool_changed = pyqtSignal(object)

    def __init__(self, document, canvas, layers, machine, dialogs, parent=None, *, forms=None,
                 overscan_margin=lambda: 0.0, sheet=None):
        super().__init__(parent)
        self.document = document
        self.canvas = canvas
        self.layers = layers
        self.machine = machine
        self.sheet = sheet if sheet is not None else SheetConfig(self)      # size of the canvas
        self.dialogs = dialogs
        self.forms = forms
        self._overscan_margin = overscan_margin
        self.plates = None                    # PlatesController, set by build_vector_editor
        self.order_guard = None               # OrderGuard (a cut before an engraving), set by build_vector_editor
        self._last_nudge_time = -1e9          # arrows: close presses = a single undo step
        self._last_text_edit = (None, None, -1e9)   # (text, settings, time) of the last input (set_text_…)
        self.importer = VectorImporter(self)
        self.exporter = VectorExporter(self)
        self.grouping = GroupingActions(self)
        self.selection = SelectionActions(self)
        self.paths = PathActions(self)
        self.transforms = TransformActions(self)
        self.shapes = ShapeActions(self)
        self.sketches = SketchActions(self)
        self.align_reference = "selection"
        self._distribute_gap = 5.0
        self.text_follow = TextFollowActions(self)
        self.object_list = ObjectListActions(self)
        self.images = ImageObjectActions(self)

    def keeps_order(self, before):
        """After a change of order: ask if it puts a cut before an engraving, and go back if the user refuses.

        Args:
            before: order of the objects before the change.

        Returns:
            True if the new order is kept.
        """
        if self.order_guard is None or self.order_guard.accepts(before):
            return True
        self.document.restore_order(before)
        return False

    @contextmanager
    def changing(self, objects, show=True):
        """Modification of `objects` in the block: one undo step taken before; after, the views are notified
        (notify_changed) and, with `show`, the properties panel shows the first object.

        Args:
            objects: objects about to be modified.
            show: False to leave the properties panel.

        Yields:
            The same objects.
        """
        self.canvas.push_undo_snapshot()
        yield objects
        self.document.notify_changed(objects)
        if show and objects:
            self.properties_changed.emit(objects[0])

    # -- tools

    def commands(self):
        """Action of the commands of the tab (VectorEditorTab.command) specific to the editor; generators, layout
        and library have theirs.

        Returns:
            Functions by command name.
        """
        canvas = self.canvas
        commands = {
            "import": self.importer.add_dialog, "edit": self.edit_selected, "rotate": self.rotate_selected,
            "duplicate": self.duplicate_selected, "delete": self.delete_selected, "delete_all": self.delete_all,
            "explode": self.grouping.explode_selection, "offset": self.paths.offset_selection,
            "cut_around": self.paths.cut_around_selection,
            "nodes": canvas.nodes.enter,
            "copy": self.copy_selected, "cut": self.cut_selected, "paste": self.paste_clipboard,
            "group": self.grouping.group_selection,
            "ungroup": self.grouping.ungroup_selection, "resize": self.resize_group,
            "close_path": self.close_selected_path,
            "text_follow": self.text_follow.follow_selection, "medal": self.text_follow.medal,
            "text_resync": self.text_follow.resync_selected,
            "undo": canvas.document.undo, "redo": canvas.document.redo, "zoom_in": canvas.navigation.zoom_in,
            "zoom_out": canvas.navigation.zoom_out,
            # The selection frame keeps its size on screen: it follows the new zoom.
            "zoom_plate": lambda: (canvas.navigation.show_plate(), canvas.frame.sync()),
            "zoom_fit": lambda: (canvas.navigation.show_all(canvas.items.all()), canvas.frame.sync()),
            "to_path": self.paths.to_path_selection,
            "outline_grow": lambda: self.paths.outline_step(OUTLINE_STEP_MM),
            "outline_shrink": lambda: self.paths.outline_step(-OUTLINE_STEP_MM),
            "text": lambda: self.choose_draw_tool("text"),             # T: tap on the canvas
            "distribute_h": lambda: self.distribute("h"), "distribute_v": lambda: self.distribute("v"),
            "distribute_gap_h": lambda: self.distribute_with_gap("h"),
            "distribute_gap_v": lambda: self.distribute_with_gap("v"),
            "align_ref_selection": lambda: self.set_align_reference("selection"),
            "align_ref_first": lambda: self.set_align_reference("first"),
            "align_ref_bed": lambda: self.set_align_reference("bed"),
            "mirror_h": lambda: self.mirror_selected("h"), "mirror_v": lambda: self.mirror_selected("v"),
            "rotate_step_ccw": lambda: self.rotate_selection(ROTATE_STEP_DEG),
            "rotate_step_cw": lambda: self.rotate_selection(-ROTATE_STEP_DEG),
            "lock": lambda: self.set_selection_locked(True), "unlock_all": self.unlock_all,
            "construction": self.toggle_construction,
            "divide": self.grouping.divide_selection, "flatten": self.grouping.flatten_selection,
            "weld": self.grouping.weld_selection, "punch": self.grouping.punch_selection,
            "cut_with_line": self.grouping.cut_with_line_selection, "close_group": self.grouping.close_group,
            "simplify": self.paths.simplify_selection, "smooth": self.paths.smooth_selection,
            "reverse": self.paths.reverse_selection, "close_gaps": self.paths.close_gaps_selection,
            "stroke_outline": self.paths.stroke_outline_selection,
            "stencil_bridges": self.paths.stencil_bridges_selection,
            "concentric": self.shapes.concentric_selection, "notches": self.shapes.notch_selection,
            "transform": self.transforms.transform_dialog, "scale_by_measure": self.transforms.scale_by_measure,
            "node_start": lambda: self.on_node(canvas.nodes.set_start, None),
            "segment_delete": canvas.nodes.delete_selected_segments,
            "segment_dissolve": canvas.nodes.dissolve_selected_segments, "segment_split": canvas.nodes.start_split,
            "node_cut": canvas.nodes.delete_chosen, "node_dissolve": canvas.nodes.dissolve_chosen,
            "node_link": canvas.nodes.link_ends, "node_separate": canvas.nodes.separate,
            "nodes_exit": canvas.nodes.exit,
        }
        for where in ("center", "first", "last"):
            commands[f"node_merge_{where}"] = lambda where=where: canvas.nodes.merge(where)
        selection = self.selection
        commands.update({
            "paste_in_place": lambda: self.paste_clipboard(in_place=True),
            "select_invert": selection.select_invert, "select_open": selection.select_open,
            "select_next": lambda: selection.cycle(1), "select_previous": lambda: selection.cycle(-1),
            "raise": lambda: selection.restack(1), "lower": lambda: selection.restack(-1),
            "raise_top": lambda: selection.restack(1, to_end=True),
            "lower_bottom": lambda: selection.restack(-1, to_end=True),
            "align_center": lambda: (self.align("center_h"), self.align("middle_v")),
        })
        for criterion in SIMILAR:
            commands[f"select_same_{criterion}"] = lambda criterion=criterion: selection.select_similar(criterion)
        for operation in boolean_ops.BOOLEAN_OPERATIONS:               # buttons and Alt++, Alt+-…: a single path
            commands[operation] = lambda operation=operation: self.grouping.fuse_selection(operation)
            # Shift + button: combined group, editable (original objects kept)
            commands[f"{operation}_group"] = lambda operation=operation: self.grouping.group_selection(operation)
        for edge in ("left", "center_h", "right", "top", "middle_v", "bottom"):
            commands[f"align_{edge}"] = lambda edge=edge: self.align(edge)
        for kind in ("cusp", "smooth", "symmetric", "auto"):
            commands[f"node_{kind}"] = lambda kind=kind: self.on_node(canvas.nodes.set_node_kind, kind)
        commands["segment_line"] = lambda: self.on_node(canvas.nodes.set_segments, False)
        commands["segment_curve"] = lambda: self.on_node(canvas.nodes.set_segments, True)
        commands.update(self.images.commands())
        commands.update(self.sketches.commands())
        return commands

    def on_node(self, action, value):
        """Button of the node bar: act on the chosen node, or say to choose one.

        Args:
            action: node action, returns False without chosen node.
            value: argument of the action.
        """
        if not action(value):
            self.status.emit(tr("vector.nodes_pick_node"))

    def choose_sheet(self, width, height):
        """Sheet chosen by the user: the canvas takes its size, the objects keep their place and size.

        Args:
            width: width in mm, 0 for the whole bed.
            height: height in mm, 0 for the whole bed.
        """
        # Text, nodes and sketch in progress are laid out on the old canvas: ended first.
        self.canvas.text_typing.commit()
        self.choose_draw_tool(None)
        self.sheet.choose(width, height)

    def choose_draw_tool(self, tool):
        """Mouse drawing tool on the canvas.

        tool: None/'select', 'rect', 'circle', 'ellipse', 'polyline', 'bezier', 'measure'. Rectangle: 3 points.
        Circle (from the centre to the radius) and ellipse (from one corner of the frame to the other): a single
        click and drag. Esc or right click cancels the tool. Without layer, the tool is not activated (message).

        Args:
            tool: name of the tool, None or "select" for none.
        """
        if tool == "nodes":
            self.canvas.sketch.exit()
            self.choose_nodes_tool()
            return
        self.canvas.nodes.waiting = False
        if self.canvas.nodes.active:
            self.canvas.nodes.exit()
        if self.canvas.sketch.active and not self.canvas.sketch.accepts(tool):
            self.canvas.sketch.exit()                   # tool that does not draw in a sketch: we leave it
        resolved = None if tool in (None, "select") else tool
        if resolved and not self.require_layers():
            resolved = None
        layer = self.layers.default_svg_layer() if self.layers.layers else None
        self.canvas.set_draw_tool(resolved, layer_id=layer.id if layer else None)
        self.draw_tool_changed.emit(resolved)

    def close_selected_path(self):
        """Right click > "Fermer la forme" (close the shape): the last point of each open path of the selected
        object is linked to the first (one undo step).
        """
        selected = self.selected_objects()
        if len(selected) != 1 or not isinstance(selected[0], SvgPathObject):
            return
        obj = selected[0]
        subpaths = bezier_path.path_to_subpaths(obj._local_path_data)
        if not any(bezier_nodes.can_close(sub) for sub in subpaths):
            return
        self.canvas.push_undo_snapshot()
        bezier_nodes.close_subpaths(subpaths)
        obj._local_path_data = bezier_path.subpaths_to_path(subpaths)
        self.canvas.document.notify_changed([obj])

    def choose_nodes_tool(self):
        """"Nœuds" (nodes) button (as in Inkscape): the selected path or shape goes into editing of its nodes;
        otherwise the tool waits for a path to be chosen, or for a click on an object of a group, edited in
        place. A clicked shape or a text is not converted (the "Éditer les nœuds" (edit nodes) menu does it, on
        demand).
        """
        self.canvas.set_draw_tool(None)
        selected = self.canvas.selected_items_vector()
        self.canvas.nodes.waiting = False            # the conversion changes the selection: no waiting at that moment
        if len(selected) == 1 and path_ops.opens_directly(selected[0].obj) and self.canvas.nodes.enter(selected[0]):
            self.status.emit(tr("vector.nodes_hint"))
            return
        self.canvas.nodes.waiting = True
        self.draw_tool_changed.emit("nodes")
        self.status.emit(tr("vector.nodes_pick"))

    def on_selection_for_nodes(self, obj):
        """Selection changed: the waiting "Nodes" tool takes the chosen path.

        Args:
            obj: selected object, or None.
        """
        if self.canvas.nodes.waiting and not self.canvas.nodes.active and isinstance(obj, SvgPathObject):
            self.edit_object(obj)

    def on_nodes_mode_changed(self, active):
        """The "Nodes" button follows node editing, whatever the way of entering or leaving it.

        Args:
            active: True while editing nodes.
        """
        self.canvas.nodes.waiting = active
        self.draw_tool_changed.emit("nodes" if active else None)
        if not active:
            self.grouping.finish_direct_edit()

    def require_layers(self):
        """True if there is at least one layer; otherwise, say so.

        Returns:
            True if there is a layer.
        """
        if self.layers.layers:
            return True
        self.dialogs.warning(tr("vector.no_layer_title"), tr("vector.no_layer_body"))
        return False

    def selected_objects(self):
        """Vector objects selected on the canvas.

        Returns:
            The objects.
        """
        return [item.obj for item in self.canvas.selected_items_vector()]

    def add_objects(self, objects, show=True, snapshot=True, select=False):
        """Add `objects` (one undo step, unless `snapshot` is False: already taken), select them alone if `select`,
        show the editor if `show` and frame the view on them. Return their graphics items.

        Args:
            objects: objects to add.
            show: True to show the editor.
            snapshot: False if the undo step is already taken.
            select: True to select them.

        Returns:
            The graphics items.
        """
        if snapshot:
            self.canvas.push_undo_snapshot()
        items = [self.canvas.add_object(obj) for obj in objects]
        if select:
            self.canvas.scene_obj.clearSelection()
            for item in items:
                item.setSelected(True)
        if show:
            self.show_editor.emit()
        self.canvas.navigation.request_recenter(items)
        return items

    def overscan_margin(self):
        """Margin on the left (mm) left for overscan in front of a drawing.

        Returns:
            The margin in mm.
        """
        return self._overscan_margin()

    def import_objects(self, objects, show=True, keep_position=False, plates=False, modes=placement.MODES):
        """Add an imported drawing (file, library, generator, Stencil Studio, vectorization), placing it
        (vector/placement.py): bottom-left corner at the overscan margin; if the editor already contains objects,
        the user chooses to add without touching them, to replace them, or to place the drawing to their right or
        above. `keep_position`: the drawing already has its place (puzzle fitted on the image); "add" and
        "replace" do not move it. A single undo step. Return the added items (empty list if the user cancels).
        `plates`: a drawing that overflows the bed can be spread over several plates (controllers/plates.py).

        Args:
            objects: imported objects.
            show: True to show the editor.
            keep_position: True if the drawing already has its place.
            plates: True to offer several plates if the drawing overflows the bed.
            modes: answers offered when the editor is not empty; a single one is applied without asking.

        Returns:
            The added items, empty if cancelled.
        """
        new_bounds = union_bounds([object_bounds(o) for o in objects])
        if new_bounds is None:
            return self.add_objects(objects, show)
        existing = self.canvas.objects
        mode = placement.ADD
        if existing and len(modes) == 1:
            mode = modes[0]
        elif existing:
            mode = self.dialogs.choose(tr("vector.place_title"), tr("vector.place_question").format(
                count=len(existing)), [(key, tr(f"vector.place_{key}")) for key in modes])
            if mode is None:
                return []
        existing_bounds = union_bounds([object_bounds(o) for o in existing]) if existing else None
        if keep_position and (existing_bounds is None or mode in (placement.ADD, placement.REPLACE)):
            dx = dy = 0.0
        else:
            margin_x = self._overscan_margin()
            dx, dy = placement.placement_offset(new_bounds, existing_bounds, mode, margin_x=margin_x)
        for obj in objects:
            obj.x_mm += dx
            obj.y_mm += dy
        spread = None
        if plates and self.plates is not None:
            placed = (new_bounds[0] + dx, new_bounds[1] + dy, new_bounds[2] + dx, new_bounds[3] + dy)
            spread = self.plates.propose(objects, placed, [] if mode == placement.REPLACE else list(existing))
            if spread is False:
                return []
        self.canvas.push_undo_snapshot()
        if mode == placement.REPLACE:
            self.canvas.nodes.exit()
            self.canvas.document.clear_plate()             # the question counts the displayed plate only
            self.properties_changed.emit(None)
        if spread:
            return self.plates.lay(spread, show)
        return self.add_objects(objects, show, snapshot=False)

    # -- insert, modify

    def insert_text(self, x_mm=None, y_mm=None):
        """Insert a text. If x_mm/y_mm are given (right click on the canvas), the dialog box is prefilled with this
        position.

        Args:
            x_mm: X of the text in mm, or None.
            y_mm: Y of the text in mm, or None.
        """
        if not self.require_layers():
            return
        # Live preview: the text is placed on the canvas before opening the dialog, and removed if cancelled.
        engrave = self.layers.engrave_layer()
        layer = engrave if engrave is not None else self.layers.layers[0]
        obj = TextObject(text=tr("vector.dlg.text_default"), layer_id=layer.id,
                         x_mm=10.0 if x_mm is None else x_mm, y_mm=10.0 if y_mm is None else y_mm)
        canvas = self.canvas
        canvas.push_undo_snapshot()
        item = canvas.add_object(obj)
        if self.forms.text(self.layers, obj, on_preview=lambda: (item.refresh(), canvas.follow_handle.sync()),
                           is_new=True):
            item.refresh()
            canvas.select_objects([obj])
        else:
            # Cancelled: the preview object and the undo step taken just before disappear.
            self.document.remove(obj)
            self.document.drop_last_snapshot()
            canvas.follow_handle.sync()

    def add_typed_text(self, text, x_mm, y_mm):
        """Text tool: the text typed on the canvas becomes a text object, on the engraving layer, bottom-left corner
        at the clicked point; one undo step. Its settings: double click (Text window).

        Args:
            text: typed text.
            x_mm: X in mm.
            y_mm: Y in mm.

        Returns:
            The text object.
        """
        engrave = self.layers.engrave_layer()
        layer = engrave if engrave is not None else self.layers.layers[0]
        obj = TextObject(text=text, layer_id=layer.id, x_mm=x_mm, y_mm=y_mm)
        self.canvas.push_undo_snapshot()
        self.canvas.add_object(obj)
        self.canvas.select_objects([obj])
        self.status.emit(tr("vector.text_typed_hint"))
        return obj

    def edit_selected(self):
        """Open the modification box of the selected object, or say that none is selected."""
        item, obj = self.canvas.items.selected_object()
        if obj is None:
            self.dialogs.info(tr("vector.selection_title"), tr("vector.no_selection"))
            return
        self.edit_dialog(item, obj)

    def edit_object(self, obj):
        """Double click on a canvas object: a path goes into node editing (Enter or Esc to leave; its properties
        remain in "Modifier" (modify)); a text opens its box.

        Args:
            obj: double-clicked object.
        """
        item = self.canvas.item_for(obj)
        if isinstance(obj, SketchObject):
            self.canvas.sketch.enter(obj)               # sketch: constraints and dimensions (Esc or Enter to leave)
            return
        if isinstance(obj, SvgPathObject):
            nodes = self.canvas.nodes
            # Already editing this path: double-clicking a vertex does not restart it.
            if not (nodes.active and nodes.target_item is item) and nodes.enter(item):
                self.status.emit(tr("vector.nodes_hint"))
            return
        self.edit_dialog(item, obj)

    def edit_dialog(self, item, obj):
        """Modification box of the object: text or imported path; a shape is adjusted in the properties.

        Args:
            item: graphics item of the object.
            obj: object to modify.
        """
        canvas = self.canvas
        if isinstance(obj, TextObject):
            # The dialog puts the text back in its original state before applying: the undo is taken between the two.
            if self.forms.text(self.layers, obj, on_preview=lambda: (item.refresh(), canvas.follow_handle.sync()),
                               before_apply=canvas.push_undo_snapshot):
                item.refresh()
                self.properties_changed.emit(obj)
            canvas.follow_handle.sync()
        elif isinstance(obj, GroupObject):
            # A group has no dialog: it opens, its objects are edited one by one (Esc closes it).
            self.grouping.enter_group(obj)
        elif isinstance(obj, RasterObject):
            # A linked image has no dialog: it is placed with its part.
            self.status.emit(tr("objects.raster_edit_hint"))
        elif isinstance(obj, SvgPathObject):
            if self.forms.svg_properties(self.layers, obj, tr("vector.svg_properties"),
                                         before_apply=canvas.push_undo_snapshot):
                item.refresh()
                self.properties_changed.emit(obj)
        else:
            self.status.emit(tr("objects.shape_edit_hint"))

    # -- selection

    def rotate_selected(self):
        """Rotate each selected object by 90° on itself (button, right click). Undoable."""
        objects = self.selected_objects()
        if not objects:
            self.dialogs.info(tr("vector.selection_title"), tr("vector.no_selection"))
            return
        with self.changing(objects):
            group_transform.rotate_quarter(objects)

    def transformable(self):
        """Selected objects which the keyboard and the menu transform: not the locked ones.

        Returns:
            The objects.
        """
        return [obj for obj in self.selected_objects() if not obj.is_locked()]

    def rotate_selection(self, angle_deg):
        """[ and ]: the selection turns by one step, as one block, around its centre. Undoable.

        Args:
            angle_deg: rotation in degrees.
        """
        objects = self.transformable()
        if objects:
            with self.changing(objects):
                group_transform.rotate_group(objects, angle_deg, group_transform.group_center(objects))

    def mirror_selected(self, axis):
        """Mirror the selection as one block around its centre (Shift+H: left-right, Shift+V: top-bottom). Undoable.

        Args:
            axis: mirror axis, passed to `group_transform.mirror_group`.
        """
        objects = self.transformable()
        if objects:
            with self.changing(objects):
                group_transform.mirror_group(objects, axis, group_transform.group_center(objects))

    def toggle_construction(self):
        """X: the selection becomes construction lines (dotted, never engraved), or becomes normal again if it all
        was. Undoable.
        """
        objects = self.selected_objects()
        if objects:
            on = not all(obj.is_construction() for obj in objects)
            with self.changing(objects):
                for obj in objects:
                    obj.construction = on

    def set_selection_locked(self, locked):
        """Right click > Lock: the chosen objects can no longer be clicked nor transformed on the canvas (they are
        chosen in the list). Undoable.

        Args:
            locked: True to lock.
        """
        objects = self.selected_objects()
        if objects:
            self.object_list.set_locked_objects(objects, locked)

    def unlock_all(self):
        """Right click > Unlock all."""
        locked = [obj for obj in self.document.objects if obj.is_locked()]
        if locked:
            self.object_list.set_locked_objects(locked, False)

    def duplicate_selected(self):
        """Offset copy of each selected object (Ctrl+D). Undoable. Return the copies.

        Returns:
            The copies.
        """
        objects = self.selected_objects()
        if not objects:
            return []
        self.canvas.push_undo_snapshot()
        return self.document.duplicate(objects)

    def delete_selected(self):
        """Delete the selected objects (Delete key). Undoable."""
        objects = self.selected_objects()
        if objects:
            self.canvas.push_undo_snapshot()
        self.document.remove_all(objects)
        self.canvas.nodes.exit()                # after: leaving closes the group of the edited object
        if not objects:
            return
        self.properties_changed.emit(None)

    def copy_selected(self):
        """Ctrl+C: copy the selected objects into the clipboard of the editor, and put a mark in that of the system:
        a Ctrl+V which finds it pastes these objects rather than an image copied earlier.
        """
        objects = self.selected_objects()
        self.document.copy(objects)
        if objects:
            mime = QMimeData()
            mime.setData(CLIPBOARD_MARK, b"1")
            QGuiApplication.clipboard().setMimeData(mime)

    def cut_selected(self):
        """Ctrl+X: copy the selected objects, then delete them. Undoable."""
        self.copy_selected()
        self.delete_selected()

    def paste_clipboard(self, in_place=False):
        """Ctrl+V: paste the copied objects, offset to remain distinct from the original, and select them;
        Ctrl+Shift+V (`in_place`): at the same place. An image copied elsewhere since (screenshot, browser…) is
        pasted instead, at the centre of the view.

        Args:
            in_place: True to paste at the same place.

        Returns:
            The pasted objects.
        """
        mime = QGuiApplication.clipboard().mimeData()
        if mime is not None and mime.hasImage() and not mime.hasFormat(CLIPBOARD_MARK):
            data = QByteArray()
            buffer = QBuffer(data)
            buffer.open(QIODevice.OpenModeFlag.WriteOnly)
            QImage(mime.imageData()).save(buffer, "PNG")
            center = self.canvas.scene_to_mm(self.canvas.mapToScene(self.canvas.viewport().rect().center()))
            obj = self.importer.paste_image(bytes(data), center)
            return [obj] if obj else []
        if not self.document.has_clipboard():
            return []
        self.canvas.push_undo_snapshot()
        pasted = self.document.paste(offset_mm=0 if in_place else PASTE_OFFSET_MM)
        self.canvas.select_objects(pasted)
        return pasted

    def nudge_selection(self, dir_x, dir_y, shift=False, alt=False):
        """Keyboard arrows: move the selection by 1 mm (Shift: 10 mm; Alt: 0.1 mm). Presses close together (key held
        down) only count as ONE "Undo".

        Args:
            dir_x: direction along X.
            dir_y: direction along Y.
            shift: True for a large step.
            alt: True for a fine step.

        Returns:
            True if something moved.
        """
        objects = self.selected_objects()
        if not objects:
            return False
        step = nudge_step(shift=shift, alt=alt)
        now = time.monotonic()
        if now - self._last_nudge_time > NUDGE_UNDO_WINDOW_S:
            self.canvas.push_undo_snapshot()
        self._last_nudge_time = now
        for obj in objects:
            obj.x_mm += dir_x * step
            obj.y_mm += dir_y * step
        self.document.notify_changed(objects)
        return True

    def assign_layer(self, layer_id):
        """Right click › Assign to layer: the selection (and all the objects of its groups). Undoable.

        Args:
            layer_id: identifier of the layer.
        """
        objects = self.selected_objects()
        if not objects:
            return
        with self.changing(objects):
            group_transform.assign_layer(objects, layer_id)

    def resize_group(self):
        """Resize the whole selection as a group, in mm: proportions and relative positions kept, bottom-left corner
        fixed. Size asked through a window (EditorForms.group_resize).
        """
        objects = self.selected_objects()
        if not objects:
            return
        _x, _y, width, height = group_transform.group_bounds(objects)
        size = self.forms.group_resize(max(width, 1e-6), max(height, 1e-6))
        if size is None:
            return
        with self.changing(objects):
            group_transform.resize_group(objects, *size)

    def add_basic_shape(self, kind, cx_mm, cy_mm, size_mm=20.0):
        """Right click › Add: a square or a circle centred on (cx_mm, cy_mm), on the default SVG layer, selected; a
        point or a screw hole (ShapeActions). Return the object, or None without layer.

        Args:
            kind: "Cercle", "Point", "Vis", anything else for a square.
            cx_mm: centre X in mm.
            cy_mm: centre Y in mm.
            size_mm: size in mm.

        Returns:
            The object, or None.
        """
        if kind in ("Point", "Vis"):
            return (self.shapes.add_point if kind == "Point" else self.shapes.add_screw_hole)(cx_mm, cy_mm)
        if not self.require_layers():
            return None
        layer_id = self.layers.default_svg_layer().id
        shape_type = "Ellipse" if kind == "Cercle" else "Rectangle"
        obj = ShapeObject(shape_type=shape_type, width_mm=size_mm, height_mm=size_mm,
                          layer_id=layer_id, x_mm=cx_mm - size_mm / 2.0, y_mm=cy_mm - size_mm / 2.0)
        self.canvas.push_undo_snapshot()
        self.document.add(obj)
        self.canvas.select_objects([obj])
        return obj

    def delete_all(self):
        """"Tout supprimer" (delete all): empty the editor, after confirmation. Undoable at once."""
        canvas = self.canvas
        if not canvas.objects:
            return
        if not self.dialogs.confirm_default_no(
                tr("vector.delete_all_title"), tr("vector.delete_all_question").format(count=len(canvas.objects))):
            return
        canvas.nodes.exit()
        canvas.push_undo_snapshot()
        canvas.document.clear_plate()
        self.properties_changed.emit(None)

    def set_selected_layer(self, layer_id):
        """Layer chosen in the properties panel, for the selected object.

        Args:
            layer_id: identifier of the layer.
        """
        item, obj = self.canvas.items.selected_object()
        if obj is None:
            return
        if not layer_id or layer_id == obj.layer_id:
            return
        with self.changing([obj], show=False):
            if layer_id == IGNORED_LAYER_ID:
                obj.set_ignored(True)
            else:
                obj.set_layer(layer_id)        # a group moves all its objects to this layer

    def move_selection_to(self, left_mm, bottom_mm, rotation_deg):
        """Move the selected object or group: bottom-left corner of the whole at (left_mm, bottom_mm); a lone object
        also takes `rotation_deg` (the rotation of a group is not modified).

        Args:
            left_mm: left edge in mm.
            bottom_mm: bottom edge in mm.
            rotation_deg: rotation in degrees.
        """
        objects = self.selected_objects()
        if not objects:
            return
        current_left, current_bottom, _right, _top = arrange.group_bounds(objects)
        delta_x = left_mm - current_left
        delta_y = bottom_mm - current_bottom
        with self.changing(objects, show=False):
            for obj in objects:
                obj.x_mm += delta_x
                obj.y_mm += delta_y
            if len(objects) == 1:
                objects[0].rotation_deg = rotation_deg

    def resize_selected_shape(self, width_mm, height_mm, anchor_id=None):
        """Change the size of the selected shape (alone); with `anchor_id`, this corner (or the origin = 1st point)
        stays fixed. Return the modified shape, or None if nothing changed.

        Args:
            width_mm: new width in mm.
            height_mm: new height in mm.
            anchor_id: corner that stays fixed, or None.

        Returns:
            The shape, or None.
        """
        objects = self.selected_objects()
        if len(objects) != 1:
            return None
        obj = objects[0]
        if getattr(obj, "kind", None) != "shape":
            return None
        if not hasattr(obj, "width_mm") or not hasattr(obj, "height_mm"):
            return None
        if abs(width_mm - obj.width_mm) < 1e-9 and abs(height_mm - obj.height_mm) < 1e-9:
            return None
        with self.changing([obj], show=False):
            arrange.resize_shape(obj, width_mm, height_mm, anchor_id)
        return obj

    def set_selected_sides(self, sides):
        """Number of sides of the regular polygon selected alone (properties panel). Clicks close together on the
        field make a single undo step.

        Args:
            sides: number of sides.
        """
        objects = self.selected_objects()
        if len(objects) != 1 or getattr(objects[0], "shape_type", None) not in ShapeObject.COUNTED:
            return
        self.set_selected_shape_value("sides", int(sides))

    def set_selected_shape_value(self, name, value):
        """Setting `name` ("sides", "inner_ratio", "corner_radius_mm") of the shape selected alone (properties
        panel). Clicks close together on the field make a single undo step.

        Args:
            name: name of the setting.
            value: new value.
        """
        objects = self.selected_objects()
        if len(objects) != 1 or getattr(objects[0], "shape_type", None) not in ShapeObject.ROUNDABLE + (
                ShapeObject.SPIRAL,):
            return
        obj = objects[0]
        if getattr(obj, name, None) == value:
            return
        self.undo_step(obj, {name})
        setattr(obj, name, value)
        self.document.notify_changed([obj])

    def resize_selection(self, width_mm, height_mm, anchor_id=None):
        """Width / height entered in the properties panel. A lone shape changes its own size (resize_selected_shape,
        with its anchoring); otherwise the whole selection is scaled as a group, bottom-left corner of its
        bounding box fixed (relative positions kept). Return the modified objects, or [] if nothing changed.

        Args:
            width_mm: new width in mm.
            height_mm: new height in mm.
            anchor_id: corner that stays fixed, for a lone shape.

        Returns:
            The modified objects.
        """
        objects = self.selected_objects()
        if not objects or any(obj.is_ignored() for obj in objects):
            return []
        if len(objects) == 1 and getattr(objects[0], "kind", None) == "shape":
            shape = self.resize_selected_shape(width_mm, height_mm, anchor_id)
            return [shape] if shape is not None else []
        left, bottom, right, top = arrange.group_bounds(objects)
        # A zero side (horizontal or vertical line) does not stretch: factor 1.
        factor_x = width_mm / (right - left) if right - left > 1e-6 else 1.0
        factor_y = height_mm / (top - bottom) if top - bottom > 1e-6 else 1.0
        if abs(factor_x - 1.0) < 1e-9 and abs(factor_y - 1.0) < 1e-9:
            return []
        with self.changing(objects, show=False):
            group_transform.scale_group(objects, factor_x, factor_y, (left, bottom))
        return objects

    TEXT_FIELDS = ("text", "font_family", "bold", "italic", "size_mm", "letter_spacing_mm", "stretch_x")

    def set_text_properties(self, keep_step=False, **values):
        """Settings of the selected text (alone), entered in the properties panel: text, font, bold, italic, size,
        letter spacing, stretch; applied at once, keystroke by keystroke. The keystrokes of a same setting make a
        single undo step: close together (like the arrows, NUDGE_UNDO_WINDOW_S), or a whole input with
        `keep_step` (the text, until Enter). An empty text is refused. Return the modified text, or None if
        nothing changed.

        Args:
            keep_step: True to continue the same undo step.
            values: settings to change, by name.

        Returns:
            The text, or None.
        """
        objects = self.selected_objects()
        if len(objects) != 1 or not isinstance(objects[0], TextObject):
            return None
        obj = objects[0]
        changes = {k: v for k, v in values.items() if k in self.TEXT_FIELDS and getattr(obj, k, None) != v}
        if not changes or changes.get("text", "x") == "":
            return None
        self.undo_step(obj, changes, keep_step)
        for key, value in changes.items():
            setattr(obj, key, value)
        self.document.notify_changed([obj])
        self.canvas.follow_handle.sync()
        return obj

    def undo_step(self, obj, changes, keep_step=False):
        """Undo step before changing `changes` (names of the settings) of `obj`, unless it continues the previous
        one (same object, same settings, close together or `keep_step`): a dragged slider is a single step.

        Args:
            obj: object about to change.
            changes: names of the settings.
            keep_step: True to continue the previous step.
        """
        now = time.monotonic()
        last_obj, last_keys, last_time = self._last_text_edit
        same = last_obj is obj and last_keys == set(changes)
        if not (same and (keep_step or now - last_time <= NUDGE_UNDO_WINDOW_S)):
            self.canvas.push_undo_snapshot()
        self._last_text_edit = (obj, set(changes), now)

    def align(self, mode):
        """Align the selected objects (at least 2) on their bounding box or on the first chosen one, according to
        `align_reference`; on the bed, one is enough.

        Args:
            mode: alignment mode.
        """
        objects = self.selected_objects()
        bounds = None
        if self.align_reference == "bed":
            bounds = (0.0, 0.0, self.canvas.work_w_mm, self.canvas.work_h_mm)
        elif len(objects) < 2:
            return
        elif self.align_reference == "first" and self.canvas.first_selected() in objects:
            bounds = arrange.group_bounds([self.canvas.first_selected()])
        if not objects:
            return
        offsets = arrange.align_offsets(objects, mode, bounds)
        with self.changing(objects):
            for obj, (dx, dy) in zip(objects, offsets):
                obj.x_mm += dx
                obj.y_mm += dy

    def distribute_with_gap(self, axis):
        """Distribute with a typed gap (mm) between two neighbouring objects.

        Args:
            axis: "h" or "v".
        """
        if len(self.selected_objects()) < 2:
            self.status.emit(tr("vector.distribute_gap_hint"))
            return
        values = self.dialogs.ask_values(tr("vector.distribute_gap"), [
            (tr("vector.distribute_gap_label"), self._distribute_gap, -1000.0, 1000.0, 2)])
        if values is None:
            return
        self._distribute_gap = values[0]
        self.distribute(axis, values[0])

    def set_align_reference(self, reference):
        """Alignment reference: "selection" (the whole), "first" (the first chosen object), "bed".

        Args:
            reference: "selection", "first" or "bed".
        """
        self.align_reference = reference

    def distribute(self, axis, gap=None):
        """Distribute the selected objects with equal spacing (at least 3), or with the gap `gap` in mm (at least 2,
        the leftmost or lowest staying in place).

        Args:
            axis: "h" or "v".
            gap: gap in mm, None for equal spacing.
        """
        objects = self.selected_objects()
        if len(objects) < (3 if gap is None else 2):
            return
        moves = arrange.distribute_offsets(objects, axis, gap)
        with self.changing(objects):
            for obj, delta in moves:
                if axis == "h":
                    obj.x_mm += delta
                else:
                    obj.y_mm += delta
