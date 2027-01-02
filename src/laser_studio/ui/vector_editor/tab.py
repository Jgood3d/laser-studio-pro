""""Préparer" (prepare) tab (vector editor): at the top, Import (as long as the canvas is empty), the edit bar which
follows the chosen object (written names) and the magnetic grid; the canvas with, on its left, the fixed bar of
tools (selection, text, drawing and shape tools); on the right, the object list (ObjectsPanel), with the
properties of the selection below (alignment included, for several objects).

    tab = VectorEditorTab(canvas)
    tab.command.connect(lambda name: commands[name]())      # "rotate", "align_left"...
    tab.draw_tool_requested.connect(editor.choose_draw_tool)
    editor.draw_tool_changed.connect(tab.show_draw_tool)

It is a view: each button emits `command(name)` (names in COMMANDS), the mouse tools `draw_tool_requested(tool)`,
the "Camera background" switch `camera_background_toggled(active)`, its "Refresh" button
`camera_refresh_requested()` and its "Settings" `camera_settings_requested()`; the magnetic grid sets the canvas
directly. The properties panel (VectorPropertiesPanel) fills `properties_widgets`; the object list
(`objects_panel`) emits its own signals.
"""
from PyQt6.QtCore import QEvent, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QAction, QActionGroup, QIcon, QKeySequence
from PyQt6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDoubleSpinBox, QFrame, QGridLayout,
                             QGroupBox, QHBoxLayout, QLabel, QLineEdit, QMainWindow, QMenu, QSplitter, QStyle, QToolBar,
                             QToolButton, QScrollArea, QSizePolicy, QVBoxLayout, QWidget, QWidgetAction)

from laser_studio.i18n import tr
from laser_studio.plugin_loader import tool_plugins
from laser_studio.ui.vector_editor.image.settings_panel import ImageSettingsPanel
from laser_studio.ui.vector_editor.image.icons import crop_icon, original_icon
from laser_studio.models.vector_objects import GroupObject
from laser_studio.models.materials import material_label
from laser_studio.ui.app.theme import compact_density
from laser_studio.ui.utils import import_button, palette_icon
from laser_studio.ui.vector_editor.context_menu import add_select_entries, add_selection_entries
from laser_studio.ui.vector_editor.empty_hint import EmptyCanvasHint, _without_emoji
from laser_studio.ui.vector_editor.tools.snapping import RADIUS_PX
from laser_studio.ui.vector_editor.objects_panel import ObjectsPanel, modify_icon, operation_icon, scissors_icon
from laser_studio.ui.vector_editor.plates_bar import PlatesBar
from laser_studio.ui.vector_editor.properties_panel import PropertiesWidgets
from laser_studio.ui.vector_editor.rulers import Ruler
from laser_studio.ui.vector_editor.sheet_panel import SheetButton
from laser_studio.ui.vector_editor.shortcuts import PLAIN_COMMANDS, key_command, list_forwards, with_shortcut
from laser_studio.ui.vector_editor.tools.drawing import TOOL_VARIANTS
from laser_studio.ui.widgets import FloatingToolBar
from laser_studio.ui.widgets.font_combo import FontComboBox
from laser_studio.ui.widgets.side_drawer import SideDrawer
from laser_studio.ui.widgets.spin_boxes import double_spin, int_spin
from laser_studio.vector import boolean_ops, path_ops, snap_targets

# Width of the right column (object list and properties), in px.
SIDE_WIDTH = 420
SIDE_MIN_WIDTH = 330
# Screen less than NARROW_SCREEN_WIDTH px wide (available surface): right column at NARROW_SIDE_WIDTH, and
# icon columns of the object list tightened to give the room back to the names.
NARROW_SCREEN_WIDTH = 1600
NARROW_SIDE_WIDTH = 340
# Gap between the splitter handle and the right column, in px.
SIDE_LEFT_MARGIN = 6
# Edit bar, at the top of the canvas, names written: (command, label key, icon); None = separator. It follows
# the chosen object (update_edit_bar): without selection, the generators, Undo, Redo and Arrange only.
# "Tout supprimer" (delete all) and zooms are on the right click in the void, and in the search (F3).
EDIT_ACTIONS = (
    ("generators", "ui.vector_generators", "tools-wizard"),
    None,
    ("undo", "ui.vector_undo", "edit-undo"),
    ("redo", "ui.vector_redo", "edit-redo"),
    None,
    ("edit", "ui.vector_edit_selection", "document-edit"),
    ("rotate", "ui.vector_rotate_90", "object-rotate-right"),
    ("duplicate", "ui.vector_duplicate", "edit-duplicate"),
    ("serial", "ui.vector_serial_duplicate", "view-grid"),
    ("circular", "vector.circular_array", "vector-circular-array"),
    ("nesting", "ui.vector_nesting", "object-group"),
    ("plates_split", "plates.split", "view-split-left-right"),
    ("plate_add", "plates.add", "list-add"),
    ("jig", "ui.vector_jig", "draw-rectangle"),
    ("union", "objects.op.union", None),
    ("difference", "objects.op.difference", None),
    ("intersection", "objects.op.intersection", None),
    ("exclusion", "objects.op.exclusion", None),
    ("divide", "vector.divide", None),
    ("explode", "vector.explode_path", "object-ungroup"),
    ("offset", "vector.offset_path", "vector-offset"),
    ("cut_around", "vector.cut_around", "vector-offset"),
    ("nodes", "vector.edit_nodes", "format-node-curve"),
    ("text_follow", "vector.text_follow", "text-follow-path"),
    ("medal", "vector.medal", "games-highscores"),
    ("to_path", "vector.to_path", "object-to-path"),          # a convertible object chosen (update_edit_bar)
    ("delete", "ui.vector_delete", "edit-delete"),
)
# Buttons of the boolean operations and of "Diviser" (divide) (drawn icons): active from two chosen objects.
COMBINE_COMMANDS = (*boolean_ops.BOOLEAN_OPERATIONS, "divide")
# Tools stored in a named menu button: group -> (label key, icon, commands). The button takes the place
# of the first tool of the group.
EDIT_GROUPS = {
    "arrange": ("vector.group_arrange", "object-columns",
                ("serial", "circular", "nesting", "plates_split", "plate_add", "jig")),
    "combine": ("objects.boolean_menu", None, COMBINE_COMMANDS),
    "paths": ("vector.group_paths", "format-node-curve",
              ("explode", "offset", "cut_around", "nodes", "text_follow", "medal")),
}
# Edit bar buttons without a written name: their icon is enough (the name stays in a tooltip).
# "Convertir en tracé" (convert to path) too: written, it pushed Delete and More out of the bar at 1366 px.
ICON_ONLY = {"undo", "redo", "to_path", "image_rotate_left", "image_rotate_right", "image_mirror_h", "image_mirror_v",
             "image_reset"}
# Left bar: add a text (shapes are drawn with the mouse tools).
CREATE_ACTIONS = (
    ("text", "ui.vector_add_text", "insert-text"),
    ("sketch_toggle", "ui.vector_sketch_toggle", "draw-line"),
)
# Mouse tools (only one ticked at a time): (tool, label key, icon).
DRAW_TOOLS = (
    (None, "ui.vector_tool_select", "tool-pointer"),
    ("nodes", "ui.vector_tool_nodes", "format-node-curve"),
    ("polyline", "ui.vector_tool_polyline", "draw-polyline"),
    ("bezier", "ui.vector_tool_bezier", "draw-bezier-curves"),
    ("rect", "ui.vector_tool_rect", "draw-rectangle"),
    ("polygon", "ui.vector_tool_polygon", "draw-polygon"),
    ("circle", "ui.vector_tool_circle", "draw-circle"),
    ("ellipse", "ui.vector_tool_ellipse", "draw-ellipse"),
    ("measure", "ui.vector_tool_measure", "measure"),
    ("trim", "ui.vector_tool_modify", None),            # drawn icon: objects_panel.modify_icon
    ("scissors", "ui.vector_tool_scissors", None),      # drawn icon: objects_panel.scissors_icon
)
# Nodes bar, at the top of the canvas during node editing (as in Inkscape): type of the chosen node,
# then its segments. (command, label key, icon); None = separator.
NODE_ACTIONS = (
    ("node_cusp", "ui.vector_node_cusp", "node-type-cusp"),
    ("node_smooth", "ui.vector_node_smooth", "node-type-smooth"),
    ("node_symmetric", "ui.vector_node_symmetric", "node-type-symmetric"),
    ("node_auto", "ui.vector_node_auto", "node-type-auto-smooth"),
    None,
    ("segment_line", "ui.vector_segment_line", "node-segment-line"),
    ("segment_curve", "ui.vector_segment_curve", "node-segment-curve"),
    None,
    ("node_start", "ui.vector_node_start", "go-home"),
)
# Actions of the image chosen alone, in the edit bar in place of the others.
# (command, label key, icon); None = separator. "Afficher l'originale" (show original) is added at the end.
IMAGE_ACTIONS = (
    ("image_crop", "img.crop_tip", None),
    None,
    ("image_rotate_left", "img.rotate_left", "object-rotate-left"),
    ("image_rotate_right", "img.rotate_right", "object-rotate-right"),
    None,
    ("image_mirror_h", "img.mirror_h", "object-flip-horizontal"),
    ("image_mirror_v", "img.mirror_v", "object-flip-vertical"),
    None,
    ("image_reset", "img.reset", "document-revert"),
    ("delete", "img.delete", "edit-delete"),
    None,
    ("image_compare", "img.compare_algos", "view-split-left-right"),
)
# Alignment, in the properties when several objects are chosen: (command, label key); None = separator.
ALIGN_ACTIONS = (
    ("align_left", "ui.vector_align_left"),
    ("align_center_h", "ui.vector_align_center_h"),
    ("align_right", "ui.vector_align_right"),
    None,
    ("align_top", "ui.vector_align_top"),
    ("align_middle_v", "ui.vector_align_middle_v"),
    ("align_bottom", "ui.vector_align_bottom"),
    None,
    ("distribute_h", "ui.vector_distribute_h"),
    ("distribute_v", "ui.vector_distribute_v"),
)
# "⋯" menu of the alignment: reference (exclusive choice, the first by default), then distribute with a gap.
ALIGN_REFERENCES = (("align_ref_selection", "ui.vector_align_ref_selection"),
                    ("align_ref_first", "ui.vector_align_ref_first"),
                    ("align_ref_bed", "ui.vector_align_ref_bed"))
ALIGN_MENU = ALIGN_REFERENCES + (None, ("distribute_gap_h", "ui.vector_distribute_gap_h"),
                                 ("distribute_gap_v", "ui.vector_distribute_gap_v"))
# Zoom and framing on all parts, always visible on the right of the top row (also on right click in
# the void).
ZOOM_ACTIONS = (("zoom_out", "ui.vector_zoom_out", "zoom-out"), ("zoom_in", "ui.vector_zoom_in", "zoom-in"),
                ("zoom_fit", "ui.vector_zoom_fit", "zoom-fit-best"))
CAMERA_REFRESH_KEY = "F4"
# All the commands emitted by the tab.
COMMANDS = ("import", *(tool.key for tool in tool_plugins())) + tuple(
    entry[0] for entry in EDIT_ACTIONS + CREATE_ACTIONS + ALIGN_ACTIONS + ALIGN_MENU + NODE_ACTIONS + IMAGE_ACTIONS
    + ZOOM_ACTIONS if entry)


def _grouped(entries, actions, make_menu):
    """Actions of the edit bar, those of a group (EDIT_GROUPS) replaced by the menu button of the group, at the
    place of its first tool; make_menu(group) creates the action of the button. None = separator.

    Args:
        entries: entries of the edit bar, None for a separator.
        actions: QAction of each entry.
        make_menu: creates the menu button action of a group.

    Returns:
        The actions of the bar, those of a group replaced by its menu button.
    """
    group_of = {name: group for group, (_key, _icon, names) in EDIT_GROUPS.items() for name in names}
    result, menus = [], {}
    for entry, action in zip(entries, actions):
        group = group_of.get(entry[0]) if entry else None
        if group is None:
            result.append(action)
            continue
        if group not in menus:
            menus[group] = make_menu(group)
            result.append(menus[group])
        if group != "combine":                          # the tooltip of the operations is a sentence
            action.setText(action.toolTip())            # in a menu, the label without pictogram
        menus[group].menu().addAction(action)
    return result


def _toolbar(actions):
    """Fixed toolbar of `actions`; None = separator."""
    bar = QToolBar()
    for action in actions:
        if action is None:
            bar.addSeparator()
        else:
            bar.addAction(action)
    return bar


class VectorEditorTab(QWidget):
    """`canvas`: VectorCanvasView, placed in the tab under the row of tools."""

    command = pyqtSignal(str)
    operation_hovered = pyqtSignal(str)       # boolean button hovered (result preview); "": no longer hovered
    draw_tool_requested = pyqtSignal(object)
    camera_background_toggled = pyqtSignal(bool)
    camera_refresh_requested = pyqtSignal()
    camera_settings_requested = pyqtSignal()
    vectorize_requested = pyqtSignal()        # "Vectoriser une image": the window opens the Vectorisation tab
    material_chosen = pyqtSignal(str)         # material profile chosen by the user (name)
    # Hint of the active tool for the main window status bar, on a small screen, as long as the tab is
    # shown there; "": hidden tab, big screen or full screen (the hint is then under the canvas).
    hint_shown = pyqtSignal(str)
    _fitting = False                          # _fit_edit_bar in progress: its own changes do not restart it

    def __init__(self, canvas, parent=None):
        super().__init__(parent)
        self.canvas = canvas
        layout = QVBoxLayout(self)
        # A single row at the top: reduced margins for the canvas
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)
        self._toolbars()
        canvas.selection_changed.connect(self.enable_combine)
        canvas.selection_changed.connect(self.update_edit_bar)
        self.enable_combine()
        layout.addLayout(self._top_row())
        # Canvas on the left; on the right the object list, and under it the properties of the selection.
        self.objects_panel = ObjectsPanel()
        self.objects_panel.tree.installEventFilter(self)     # Del, Ctrl+Z…: to the canvas (eventFilter)
        self.properties_box = self._properties_box()
        side = QWidget()
        side.setProperty("role", "sidebar")           # side panel (modern themes: darker, flat)
        side_row = QHBoxLayout(side)
        side_row.setContentsMargins(SIDE_LEFT_MARGIN, 0, 0, 0)
        side_row.setSpacing(4)
        side_layout = QVBoxLayout()
        side_layout.setSpacing(4)
        side_row.addLayout(side_layout, 1)
        objects_box = QGroupBox(tr("objects.box"))
        objects_layout = QVBoxLayout(objects_box)
        objects_layout.setContentsMargins(4, 4, 4, 4)
        objects_layout.addWidget(self.objects_panel)
        side_layout.addWidget(objects_box, 1)
        side_layout.addWidget(self.properties_box)
        # Left toolbar, fixed against the canvas: a rail over the whole height. First the tools that
        # act on what is drawn (selection, nodes, sketch), then those that add (text, shapes…).
        select, nodes, *draw = self.draw_buttons.values()
        text = next(a for a, (name, _, _) in zip(self._create_actions, CREATE_ACTIONS) if name == "text")
        self.create_toolbar = _toolbar([select, nodes, self.sketch_button, None, text, *draw])
        self.create_toolbar.setObjectName("tool_rail")
        self.create_toolbar.setOrientation(Qt.Orientation.Vertical)
        self.create_toolbar.setIconSize(QSize(22, 22))
        canvas_area = QWidget()
        canvas_row = QHBoxLayout(canvas_area)
        canvas_row.setContentsMargins(0, 0, 0, 0)
        canvas_row.setSpacing(0)
        canvas_row.addWidget(self.create_toolbar)
        # Under the canvas, the hint of the active tool: what to do now, and with which keys. On a small
        # screen, it moves to the status bar, on one line (hint_shown): the canvas gains its height.
        self.hint_label = QLabel()
        self.hint_label.setObjectName("canvas_hint")
        self.hint_label.setWordWrap(True)
        canvas_column = QVBoxLayout()
        canvas_column.setContentsMargins(0, 0, 0, 0)
        canvas_column.setSpacing(0)
        # Rulers in mm at the top and left (we pull the guides from them), the canvas in the angle they form.
        self.rulers = (Ruler(canvas, horizontal=True), Ruler(canvas, horizontal=False))
        ruled = QGridLayout()
        ruled.setContentsMargins(0, 0, 0, 0)
        ruled.setSpacing(0)
        ruled.addWidget(self.rulers[0], 0, 1)
        ruled.addWidget(self.rulers[1], 1, 0)
        ruled.addWidget(canvas, 1, 1)
        self.plates_bar = PlatesBar()
        canvas_column.addWidget(self.plates_bar)
        canvas_column.addLayout(ruled, 1)
        canvas_column.addWidget(self.hint_label)
        canvas_row.addLayout(canvas_column, 1)
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.addWidget(canvas_area)
        # Right column with vertical scrolling: when the height is missing (enlarged font or screen scale), the
        # settings of an image keep their size instead of overlapping; the object list stays extensible.
        side_scroll = QScrollArea()
        side_scroll.setWidget(side)
        side_scroll.setWidgetResizable(True)
        side_scroll.setFrameShape(QFrame.Shape.NoFrame)
        side_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        # Collapsible as a drawer (Ctrl+B): the canvas then takes the whole width.
        self.side_drawer = SideDrawer(side_scroll, "prepare")
        self.splitter.addWidget(self.side_drawer)
        self.splitter.setStretchFactor(0, 1)
        self.splitter.setStretchFactor(1, 0)
        self.splitter.setChildrenCollapsible(False)
        side_scroll.setMinimumWidth(SIDE_MIN_WIDTH)
        screen = QApplication.primaryScreen()
        narrow = screen is not None and screen.availableGeometry().width() < NARROW_SCREEN_WIDTH
        self.splitter.setSizes([100000, NARROW_SIDE_WIDTH if narrow else SIDE_WIDTH])
        if narrow:
            self.objects_panel.tighten_icon_columns()
        layout.addWidget(self.splitter, 1)  # stretch: takes the remaining space
        # Floating node bar, child of the first parent of the canvas that is not a splitter.
        self.nodes_toolbar = FloatingToolBar(self._actions(NODE_ACTIONS, lambda name, key, icon: self._action(
            tr(key), tr(f"{key}_tip"), name, icon)), self.canvas, anchor="top")
        self.nodes_toolbar.setVisible(False)               # only during node editing
        self.empty_hint = EmptyCanvasHint(canvas)          # empty canvas: import, draw, template, recent projects
        self.empty_hint.command.connect(self.command)
        # The two big import buttons disappear as soon as an object exists: the empty canvas welcome replaces them.
        document = canvas.document
        for signal in (document.object_added, document.object_removed, document.objects_reset):
            signal.connect(self.update_edit_bar)
        self.update_edit_bar()

    # -- construction

    def _action(self, text, tooltip, command=None, icon_name=None):
        """Action of the toolbars: `text`, tooltip `tooltip`, Breeze icon in the theme colour; emits
        command(`command`) if it is given.

        Args:
            text: label.
            tooltip: tooltip, completed with the shortcut.
            command: name emitted by the `command` signal, or None.
            icon_name: name of the theme icon, or None.

        Returns:
            The new QAction.
        """
        action = QAction(text, self)
        action.setToolTip(with_shortcut(tooltip, command))           # the shortcut where we look for it
        if icon_name:
            action.setIcon(palette_icon(icon_name, self.palette()))
        if command in boolean_ops.BOOLEAN_OPERATIONS:              # Shift + click: editable group
            action.triggered.connect(lambda _checked=False, name=command: self.command.emit(
                name + "_group" if QApplication.keyboardModifiers() & Qt.KeyboardModifier.ShiftModifier else name))
        elif command is not None:
            action.triggered.connect(lambda _checked=False, name=command: self.command.emit(name))
        return action

    def _image_actions(self):
        """Buttons for the selected image: crop, rotate, mirrors, reset, delete, compare algorithms, show the
        original (without settings nor dithering).

        Returns:
            The actions of the image bar, None marking a separator.
        """
        self.image_actions = {}
        actions = []
        for entry in IMAGE_ACTIONS:
            if entry is None:
                actions.append(None)
                continue
            command, key, icon = entry
            action = self._action(tr(key), tr("img.compare_algos_tip" if command == "image_compare" else key),
                                  command, icon)
            if command == "image_crop":
                action.setIcon(crop_icon(self.palette()))
            if command in ("image_mirror_h", "image_mirror_v"):
                action.setCheckable(True)                # ticked: the image is flipped (as in the tab)
            self.image_actions[command] = action
            actions.append(action)
        self.show_original_action = QAction(original_icon(self.palette()), tr("img.show_original"), self)
        self.show_original_action.setToolTip(tr("img.show_original_tip"))
        self.show_original_action.setCheckable(True)
        self.show_original_action.toggled.connect(self.canvas.show_original_images)
        return [*actions, self.show_original_action]

    def eventFilter(self, watched, event):
        """Refit the edit bar on resize, and forward to the canvas the keys the object list leaves to it.

        Args:
            watched: watched object.
            event: Qt event.

        Returns:
            True if the event was consumed.
        """
        if event.type() == QEvent.Type.Resize and watched is self.edit_toolbar:
            self._fit_edit_bar()
        # hasFocus: while a name is being typed, the keys rising from the field do not touch the drawing.
        if event.type() == QEvent.Type.KeyPress and watched is self.objects_panel.tree and watched.hasFocus() \
                and list_forwards(event):
            entries = self.objects_panel.selected_entries()
            if any(group is not None for group, _obj in entries):      # objects inside a group
                if event.key() in PLAIN_COMMANDS:
                    self.objects_panel.delete_rows_requested.emit(entries)
                    return True
                if key_command(event) == "cut":                 # would cut the whole group, chosen on the canvas
                    return True
            self.canvas.keyPressEvent(event)
            return True
        return super().eventFilter(watched, event)

    def enable_combine(self, _obj=None):
        """Boolean buttons enabled from two chosen objects (or a group, whose operation they change); "Divide" asks
        for two objects.

        Args:
            _obj: argument of the connected signal, not used.
        """
        objects = [item.obj for item in self.canvas.selected_items_vector()]
        one_group = len(objects) == 1 and isinstance(objects[0], GroupObject)
        for name in COMBINE_COMMANDS:
            self.edit_actions[name].setEnabled(len(objects) >= 2 or (one_group and name != "divide"))

    def show_image_toolbar(self, visible):
        """Image actions: shown when an image is selected alone (VectorPropertiesPanel).

        Args:
            visible: True when an image is selected alone.
        """
        self._image_shown = bool(visible)
        self.update_edit_bar()

    def update_edit_bar(self, *_args):
        """The edit bar follows the selection: nothing chosen, an image, a shape or a text, several objects. The
        big import buttons only remain on an empty canvas; "Ajouter un fichier" (add a file) then replaces them.

        Args:
            _args: arguments of the connected signals, not used.
        """
        objects = [item.obj for item in self.canvas.selected_items_vector()]
        n, image = len(objects), getattr(self, "_image_shown", False)
        shapes = n > 0 and not image
        shown = {"edit": shapes, "rotate": shapes, "duplicate": n > 0, "delete": shapes,
                 "to_path": any(path_ops.can_convert_to_path(obj) for obj in objects)}
        for name, visible in shown.items():
            self.edit_actions[name].setVisible(visible)
        self.group_actions["arrange"].setVisible(not image)
        self.group_actions["paths"].setVisible(shapes)
        self.group_actions["combine"].setVisible(n >= 2 or (n == 1 and isinstance(objects[0], GroupObject)))
        self.more_action.setVisible(n > 0)
        for action in self._image_bar_actions:
            action.setVisible(image)
        for button in self.top_buttons.values():
            button.setVisible(not self.canvas.document.objects)
        self.add_file_action.setVisible(bool(self.canvas.document.objects))
        self._fit_edit_bar()

    def _fit_edit_bar(self):
        """Names written in the edit bar as long as it fits; otherwise icons only, the name staying in a tooltip: on
        a small screen, no button goes under "»".
        """
        if self._fitting:
            return
        self._fitting = True
        try:
            self._name_edit_buttons(True)
            if self.edit_toolbar.sizeHint().width() > self.edit_toolbar.width():
                self._name_edit_buttons(False)
        finally:
            self._fitting = False

    def _name_edit_buttons(self, named):
        """Buttons of the edit bar with their written name (`named`) or as icon only; ICON_ONLY does not change."""
        style = Qt.ToolButtonStyle.ToolButtonTextBesideIcon if named else Qt.ToolButtonStyle.ToolButtonIconOnly
        icon_only = {self.edit_actions.get(name) or self.image_actions.get(name) for name in ICON_ONLY}
        for action in self.edit_toolbar.actions():
            button = self.edit_toolbar.widgetForAction(action)
            if isinstance(button, QToolButton) and action not in icon_only:
                button.setToolButtonStyle(style)

    def _fill_more_menu(self, menu):
        """"Plus" (more) menu: all actions of the selection (Path, Transform, Lock, Select…)."""
        menu.clear()
        selected = self.canvas.items.selected()
        if selected:
            add_selection_entries(menu, self.canvas, selected)
            add_select_entries(menu, self.canvas, selected)

    def _group_action(self, group):
        """Menu button of a group of tools (EDIT_GROUPS): icon, label in a tooltip, titled menu."""
        key, icon, _names = EDIT_GROUPS[group]
        action = self._action(tr(key), tr(f"{key}_tip"), icon_name=icon)
        action.setMenu(QMenu(tr(key), self))
        action.menu().setToolTipsVisible(True)
        self.group_actions[group] = action
        return action

    def _align_menu(self):
        """"⋯" button of alignment: align on the selection, the first chosen object or the bed; distribute with a
        typed gap.

        Returns:
            The "⋯" action with its alignment menu.
        """
        button = self._action("⋯", tr("ui.vector_align_more_tip"))
        menu = QMenu(self)
        group = QActionGroup(menu)
        for entry in ALIGN_MENU:
            if entry is None:
                menu.addSeparator()
                continue
            action = menu.addAction(tr(entry[1]))
            action.triggered.connect(lambda _checked=False, name=entry[0]: self.command.emit(name))
            if entry in ALIGN_REFERENCES:
                action.setCheckable(True)
                action.setChecked(entry is ALIGN_REFERENCES[0])
                group.addAction(action)
        button.setMenu(menu)
        return button

    @staticmethod
    def _actions(entries, make):
        """Actions of a toolbar: make(*entry) for each entry, None (separator) kept as is."""
        return [make(*entry) if entry else None for entry in entries]

    def _top_row(self):
        """Import (empty canvas), the edit bar, then "View" on the right: snapping, laser view, camera. Full screen
        is that of the main toolbar.

        Returns:
            The layout of the top row.
        """
        row = QHBoxLayout()
        row.setSpacing(4)
        # Same big button as "Charger Image" (load image); an SVG / DXF dropped on it is imported (window dropEvent).
        button = import_button(tr("ui.vector_import_drop"), palette_icon("document-import", self.palette()))
        button.setToolTip(tr("ui.vector_import_svg"))
        button.clicked.connect(lambda: self.command.emit("import"))
        row.addWidget(button)
        # Next to it: a bitmap image to turn into a drawing first ("Vectorisation d'image" (image vectorisation) tab).
        vectorize = import_button(tr("ui.vector_vectorize"), palette_icon("path-simplify", self.palette()))
        vectorize.setToolTip(tr("ui.vector_vectorize_tip"))
        vectorize.clicked.connect(lambda: self.vectorize_requested.emit())
        row.addWidget(vectorize)
        self.top_buttons = {"import": button, "vectorize": vectorize}
        row.addWidget(self.edit_toolbar, 1)
        # Zoom −, + and Fit, always there: with the display, on the right, the edit bar changing with the selection.
        self.zoom_toolbar = _toolbar(self._actions(ZOOM_ACTIONS, lambda name, key, icon: self._action(
            tr(key), tr(key), name, icon)))
        self.zoom_toolbar.setObjectName("edit_bar")              # same look as the edit bar
        self.zoom_toolbar.setIconSize(QSize(20, 20))
        self.zoom_toolbar.addSeparator()
        self.sheet_button = SheetButton()                        # size of the canvas: bed, A4, panel…
        self.zoom_toolbar.addWidget(self.sheet_button)
        self.zoom_toolbar.addAction(self.camera_refresh)          # one-click camera refresh, next to zoom
        row.addWidget(self.zoom_toolbar)
        # Laser view: cut order and direction, kerf, tabs and geometry problems, over the drawing.
        # Switch always visible, separated from the "Affichage" (display) button so as not to hit it.
        self.laser_view_check = QCheckBox(tr("ui.vector_laser_view"))
        self.laser_view_check.setToolTip(tr("ui.vector_laser_view_tip"))
        row.addSpacing(8)
        row.addWidget(self.laser_view_check)
        row.addSpacing(12)
        # Material: the material profile of "Configurer", chosen here too (same choice, see show_materials).
        self.material_combo = QComboBox()
        self.material_combo.setToolTip(tr("vector.material_tip"))
        self.material_combo.setAccessibleName(tr("vector.material"))
        # Width of its text: the free room stays with the toolbar, which otherwise stores buttons in "»".
        self.material_combo.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
        self.material_combo.activated.connect(lambda index: self.material_chosen.emit(
            self.material_combo.itemData(index)))
        row.addWidget(QLabel(tr("vector.material")))
        row.addWidget(self.material_combo)
        row.addSpacing(8)
        # "Affichage": a menu button, camera background and snapping in submenus.
        self.view_button = QToolButton()
        self.view_button.setText(tr("vector.view_menu"))
        self.view_button.setToolTip(tr("vector.view_menu_tip"))
        self.view_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        view_menu = QMenu(self.view_button)
        view_menu.addAction(self.camera_toggle)
        view_menu.addAction(self.camera_refresh)
        view_menu.addAction(self.camera_settings)
        view_menu.addSeparator()
        # Snap targets of the drawing, to tick; Ctrl held cuts them all for the duration of a gesture.
        snap_menu = view_menu.addMenu(tr("snap.menu"))
        snap_menu.setToolTip(tr("snap.menu_tip"))
        snap_menu.setToolTipsVisible(True)
        view_menu.setToolTipsVisible(True)
        self.snap_menu = snap_menu
        self.snap_actions = {}
        for kind in snap_targets.KINDS:
            action = snap_menu.addAction(tr(f"snap.{kind}"))
            action.setCheckable(True)
            action.setChecked(kind in self.canvas.snap.kinds)
            action.toggled.connect(lambda on, kind=kind: self.canvas.snap.set_kind(kind, on))
            self.snap_actions[kind] = action
        # Snap radius and shape of the magnetic grid: a choice among three, each in its submenu.
        self.snap_choices = {}
        for title, choices, apply in (
                ("snap.radius_menu", tuple(RADIUS_PX), lambda key: setattr(self.canvas.snap, "radius_px",
                                                                          RADIUS_PX[key])),
                ("snap.grid_menu", snap_targets.GRID_KINDS, self.canvas.set_grid_kind)):
            submenu = snap_menu.addMenu(tr(title))
            group = QActionGroup(submenu)
            for key in choices:
                action = submenu.addAction(tr(f"{title[:-5]}_{key}"))
                action.setCheckable(True)
                action.setChecked(key in ("medium", "square"))
                action.triggered.connect(lambda _checked=False, key=key, apply=apply: apply(key))
                group.addAction(action)
                self.snap_choices[key] = action
        # Snap to grid and its step, in the same menu as the other snaps (they were separated by
        # "Vue laser" (laser view)); a box in the menu leaves it open to set the step.
        self.snap_check = QCheckBox(tr("ui.vector_snap_enable"))
        self.snap_check.toggled.connect(self.canvas.set_snap_enabled)
        self.snap_step_spin = double_spin(0.1, 100.0, 5.0, suffix=" mm")
        self.snap_step_spin.valueChanged.connect(self.canvas.set_snap_step)
        grid_row = QWidget()
        grid_row.setObjectName("snap_grid_row")
        grid_row.setStyleSheet("#snap_grid_row { background: transparent; }")       # the menu background
        grid_layout = QHBoxLayout(grid_row)
        grid_layout.setContentsMargins(8, 2, 8, 2)
        grid_layout.addWidget(self.snap_check)
        grid_layout.addWidget(self.snap_step_spin)
        snap_menu.addSeparator()
        grid_action = QWidgetAction(snap_menu)
        grid_action.setDefaultWidget(grid_row)
        snap_menu.addAction(grid_action)
        self.view_button.setMenu(view_menu)
        row.addWidget(self.view_button)
        return row

    def show_materials(self, names, current):
        """Material profiles `names`, `current` chosen (without emitting material_chosen).

        Args:
            names: names of the material profiles.
            current: name of the chosen one.
        """
        combo = self.material_combo
        blocked = combo.blockSignals(True)
        combo.clear()
        for name in names:
            combo.addItem(material_label(name), name)
        combo.setCurrentIndex(combo.findData(current))
        combo.blockSignals(blocked)

    def _toolbars(self):
        # Selection editing: name written without shortcut (the tooltip gives it).
        edit_actions = self._actions(EDIT_ACTIONS, lambda name, key, icon: self._action(
            tr(key).split(" (")[0], tr(key), name, icon))
        # List made from the plugins: a tool added or removed is there right away.
        edit_actions[0].setToolTip("\n• ".join([tr("ui.vector_generators_tip"),
                                               *(_without_emoji(tr(tool.title)) for tool in tool_plugins())]))
        # Short name in the bar ("Modifier la sélection" in a tooltip): with zoom and laser view, the bar
        # fits at 1366 px for two chosen objects.
        edit_actions[EDIT_ACTIONS.index(("edit", "ui.vector_edit_selection", "document-edit"))].setText(
            tr("vector.edit_short"))
        self.edit_actions = {entry[0]: action for entry, action in zip(EDIT_ACTIONS, edit_actions) if entry}
        self.edit_actions["to_path"].setToolTip(with_shortcut(tr("vector.to_path_tip"), "to_path"))
        for name in COMBINE_COMMANDS:
            self.edit_actions[name].setIcon(operation_icon(self.palette(), name))
            self.edit_actions[name].setToolTip(with_shortcut(tr(f"objects.op.{name}_tip") + tr("vector.fuse_tip")
                                                             if name != "divide" else tr("vector.divide_tip"), name))
        # Create and draw: text adds an object; mouse tools (shapes included) are checkable,
        # only one at a time (show_draw_tool).
        self._create_actions = [self._action(tr(key), tr(key + "_tip") if name == "sketch_toggle"
                                             else tr(key).lstrip("+ "), name, icon)
                                for name, key, icon in CREATE_ACTIONS]
        # Sketch: switch, pressed as long as a sketch is open (show_sketch_mode follows the canvas: double-click,
        # Esc, "Rendre paramétrique"…). After a click, it takes back the real state (sketch refused: no layer).
        self.sketch_button = self._create_actions[[entry[0] for entry in CREATE_ACTIONS].index("sketch_toggle")]
        self.sketch_button.setCheckable(True)
        self._sketch_on = False
        self.sketch_button.triggered.connect(lambda _checked=False: self.show_sketch_mode(self._sketch_on))
        # Camera background: switch (captures and displays the camera image under the grid, to place the
        # work on the real material) and button to recapture it, without going through the Camera window; in the
        # "Affichage" menu.
        self.camera_toggle = QAction(tr("ui.vector_camera_toggle"), self)
        self.camera_toggle.setToolTip(tr("ui.vector_camera_toggle_tip"))
        self.camera_toggle.setIcon(palette_icon("camera-photo", self.palette(),
                                                self.style().standardIcon(QStyle.StandardPixmap.SP_ComputerIcon)))
        self.camera_toggle.setCheckable(True)
        self.camera_toggle.toggled.connect(self.camera_background_toggled.emit)
        self.camera_refresh = self._action(tr("ui.vector_camera_refresh"), tr("ui.vector_camera_refresh_tip"),
                                           icon_name="view-refresh")
        self.camera_refresh.triggered.connect(lambda _checked=False: self.camera_refresh_requested.emit())
        # F4: recapture the camera without going through the "Affichage" menu.
        self.camera_refresh.setShortcut(QKeySequence(CAMERA_REFRESH_KEY))
        self.camera_refresh.setShortcutContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self.camera_refresh.setToolTip(f"{tr('ui.vector_camera_refresh_tip')} ({CAMERA_REFRESH_KEY})")
        self.addAction(self.camera_refresh)
        # Object thickness and X / Y offset of the camera background: a separate setting (the refresh asks nothing).
        self.camera_settings = self._action(tr("ui.vector_camera_settings"), tr("ui.vector_camera_settings_tip"),
                                            icon_name="preferences-system")
        self.camera_settings.triggered.connect(lambda _checked=False: self.camera_settings_requested.emit())
        self.draw_buttons = {}
        self.draw_modes = {}                # multi-mode button: the mode it resumes
        for tool, key, icon in DRAW_TOOLS:
            action = self._action(tr(key), f"{with_shortcut(tr(key), tool or 'select')} — {tr(key + '_tip')}",
                                  icon_name=icon)
            action.setCheckable(True)
            action.triggered.connect(lambda _checked=False, t=tool: self.draw_tool_requested.emit(
                self.draw_modes.get(t, t)))
            self.draw_buttons[tool] = action
            if tool in TOOL_VARIANTS:
                # Button modes (3 point rectangle, slot…): click held, or its letter typed again.
                self.draw_modes[tool] = tool
                menu = QMenu(self)
                for mode in TOOL_VARIANTS[tool]:
                    menu.addAction(tr(f"ui.vector_mode_{mode}")).triggered.connect(
                        lambda _checked=False, m=mode: self.draw_tool_requested.emit(m))
                action.setMenu(menu)
                action.setToolTip(f"{action.toolTip()} {tr('ui.vector_modes_tip')}")
        self.draw_buttons["trim"].setIcon(modify_icon(self.palette()))
        self.draw_buttons["scissors"].setIcon(scissors_icon(self.palette()))
        self.draw_buttons[None].setChecked(True)
        # Alignment / distribution: the button only keeps the pictogram of the label ("⊢"); the tooltip
        # says the action ("Aligner à gauche" (align left)).
        align_actions = self._actions(ALIGN_ACTIONS, lambda name, key: self._action(
            tr(key).split(" ", 1)[0], tr(f"{key}_tip"), name))
        # Editing: horizontal bar at the top of the canvas, names written; "Plus" (more) gives all the actions of the
        # selection (those that left the right click), then the actions of the image chosen alone.
        self.group_actions = {}
        self.more_action = self._action(tr("vector.more_actions"), tr("vector.more_actions_tip"))
        more_menu = QMenu(tr("vector.more_actions"), self)
        more_menu.aboutToShow.connect(lambda: self._fill_more_menu(more_menu))
        self.more_action.setMenu(more_menu)
        separator = QAction(self)
        separator.setSeparator(True)
        self._image_bar_actions = [separator, *filter(None, self._image_actions())]
        # Drawing already started: the big import button is gone, this one adds a file to it.
        self.add_file_action = self._action(tr("ui.vector_add_file"), tr("ui.vector_add_file_tip"), "import",
                                            "document-import")
        self.edit_toolbar = _toolbar([self.add_file_action] + _grouped(EDIT_ACTIONS, edit_actions, self._group_action)
                                     + [self.more_action] + self._image_bar_actions)
        self.edit_toolbar.setObjectName("edit_bar")
        self.edit_toolbar.setIconSize(QSize(20, 20))
        self.edit_toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.edit_toolbar.installEventFilter(self)          # its width changes: names written or icons alone
        for name in ICON_ONLY:
            action = self.edit_actions.get(name) or self.image_actions.get(name)
            self.edit_toolbar.widgetForAction(action).setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        combine = self.group_actions["combine"]
        combine.setIcon(operation_icon(self.palette(), "union"))
        combine.menu().setToolTipsVisible(True)
        # Hover on an operation: preview of the result on the canvas, until the menu closes.
        combine.menu().hovered.connect(lambda action: self.operation_hovered.emit(next(
            (name for name in COMBINE_COMMANDS if self.edit_actions[name] is action and action.isEnabled()), "")))
        combine.menu().aboutToHide.connect(lambda: self.operation_hovered.emit(""))
        for group in [*self.group_actions.values(), self.more_action]:   # a click opens the menu
            self.edit_toolbar.widgetForAction(group).setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        more = self._align_menu()
        self.align_toolbar = _toolbar(align_actions + [None, more])
        self.align_toolbar.widgetForAction(more).setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.align_toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        # Pictograms bigger than the running text, to stay readable.
        self.align_toolbar.setStyleSheet("QToolButton { font-size: 16px; padding: 2px 2px; }")
        self.align_toolbar.setToolTip(tr("ui.vector_align_box"))

    def _properties_box(self):
        """Properties of the selection, under the object list: description, position, rotation, layer; size (with
        "keep the ratio") and anchor (shapes only). Hidden without selection; filled by VectorPropertiesPanel.

        Returns:
            The QGroupBox of the properties of the selection.
        """
        box = QGroupBox(tr("ui.selection_props_box"))
        form = QVBoxLayout(box)
        form.setContentsMargins(8, 6, 8, 6)
        form.setSpacing(4)

        label = QLabel(tr("ui.no_selection_label"))
        label.setWordWrap(True)
        label.setStyleSheet("color: palette(placeholder-text); font-size: 12px;")
        form.addWidget(label)

        grid = QGridLayout()
        grid.setHorizontalSpacing(6)
        grid.setVerticalSpacing(4)
        x, y, rotation = (self._spin(-1000.0, 1000.0, 2, 110), self._spin(-1000.0, 1000.0, 2, 110),
                          self._spin(-360.0, 360.0, 1, 110))
        layer = QComboBox()
        layer.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)   # "Gravure [Gravure Remplie]" whole
        for row, (key, widget) in enumerate((("ui.vector_x_mm", x), ("ui.vector_y_mm", y),
                                              ("ui.vector_rotation_deg", rotation), ("ui.vector_layer", layer))):
            grid.addWidget(QLabel(tr(key)), row, 0)
            # Aligned fields: their maximum width (110 px) no longer caps the column, the layer list
            # takes the width of its text there.
            if widget is layer:
                grid.addWidget(widget, row, 1)
            else:
                grid.addWidget(widget, row, 1, Qt.AlignmentFlag.AlignLeft)
        grid.setColumnStretch(1, 1)
        form.addLayout(grid)

        # Text alone: its settings, as in its dialog (except the layout: arc, path).
        text_row = QWidget()
        text_grid = QGridLayout(text_row)
        text_grid.setContentsMargins(0, 0, 0, 0)
        text_grid.setHorizontalSpacing(6)
        text_grid.setVerticalSpacing(4)
        text_edit = QLineEdit()
        font = FontComboBox()
        bold, italic = QCheckBox(tr("vector.dlg.bold")), QCheckBox(tr("vector.dlg.italic"))
        style = QHBoxLayout()
        style.setContentsMargins(0, 0, 0, 0)
        style.addWidget(bold)
        style.addWidget(italic)
        style.addStretch(1)
        font_size, spacing = self._spin(1.0, 500.0, 2, 110, " mm"), self._spin(-5.0, 500.0, 2, 110, " mm")
        stretch = self._spin(10.0, 1000.0, 1, 110, " %")
        for row, (key, widget) in enumerate((("vector.dlg.text_label", text_edit), ("vector.dlg.font", font),
                                              ("vector.dlg.style", style), ("vector.dlg.size_height", font_size),
                                              ("vector.dlg.letter_spacing", spacing),
                                              ("ui.vector_text_stretch", stretch))):
            text_grid.addWidget(QLabel(tr(key)), row, 0)
            if isinstance(widget, QHBoxLayout):
                text_grid.addLayout(widget, row, 1)
            elif widget in (font_size, spacing, stretch):
                text_grid.addWidget(widget, row, 1, Qt.AlignmentFlag.AlignLeft)
            else:
                text_grid.addWidget(widget, row, 1)
        text_grid.setColumnStretch(1, 1)
        text_row.setVisible(False)
        form.addWidget(text_row)

        # Image alone: its photo, dithering and resolution settings (its size and layer are those of
        # the object, above and below).
        image_row = ImageSettingsPanel()
        image_row.layout().setContentsMargins(0, 0, 0, 0)
        image_row.setVisible(False)
        form.addWidget(image_row)

        # Size of the selection, with the "conserver le ratio" button to the right of the two fields; anchor for a
        # shape alone (other objects keep the bottom left corner of their bounding box).
        size_row = QWidget()
        size = QGridLayout(size_row)
        size.setContentsMargins(0, 0, 0, 0)
        size.setHorizontalSpacing(6)
        size.setVerticalSpacing(4)
        width, height = self._spin(0.05, 5000.0, 2, 110, " mm"), self._spin(0.05, 5000.0, 2, 110, " mm")
        size.addWidget(QLabel(tr("ui.vector_width_mm")), 0, 0)
        size.addWidget(width, 0, 1)
        size.addWidget(QLabel(tr("ui.vector_height_mm")), 1, 0)
        size.addWidget(height, 1, 1)
        ratio_lock = QToolButton()
        ratio_lock.setCheckable(True)
        # Closed chain: ratio kept; crossed open chain: free. The state shows whatever the theme
        # (a pressed button cannot always be told from a released one).
        ratio_icon = QIcon()
        for name, state in (("edit-link", QIcon.State.On), ("remove-link", QIcon.State.Off)):
            ratio_icon.addPixmap(palette_icon(name, self.palette()).pixmap(QSize(22, 22)), QIcon.Mode.Normal, state)
        ratio_lock.setIcon(ratio_icon)
        ratio_lock.setToolTip(tr("ui.vector_keep_ratio_tip"))
        ratio_lock.setAccessibleName(tr("ui.vector_keep_ratio"))
        size.addWidget(ratio_lock, 0, 2, 2, 1)
        anchor_row = QWidget()
        anchor_grid = QGridLayout(anchor_row)
        anchor_grid.setContentsMargins(0, 0, 0, 0)
        anchor_grid.setHorizontalSpacing(6)
        anchor_grid.setVerticalSpacing(4)
        anchor_lock = QCheckBox(tr("ui.vector_anchor_lock"))
        anchor_lock.setChecked(True)
        anchor_lock.setToolTip(tr("ui.vector_anchor_lock_tip"))
        anchor_grid.addWidget(anchor_lock, 0, 0, 1, 2)
        anchor_grid.addWidget(QLabel(tr("ui.vector_anchor")), 1, 0)
        anchor = QComboBox()
        for anchor_id, key in (("origin", "ui.vector_anchor_origin"), ("bl", "ui.vector_anchor_bl"),
                               ("br", "ui.vector_anchor_br"), ("tl", "ui.vector_anchor_tl"),
                               ("tr", "ui.vector_anchor_tr")):
            anchor.addItem(tr(key), anchor_id)
        anchor.setCurrentIndex(0)
        anchor.setToolTip(tr("ui.vector_anchor_tip"))
        anchor_grid.addWidget(anchor, 1, 1)
        anchor_grid.setColumnStretch(1, 1)
        size.addWidget(anchor_row, 2, 0, 1, 3)
        size.setColumnStretch(3, 1)
        size_row.setVisible(False)
        form.addWidget(size_row)
        # Polygon or star alone: sides or points, inner radius of the star; rectangle, polygon, star:
        # corner radius.
        sides_row = QWidget()
        sides_layout = QGridLayout(sides_row)
        sides_layout.setContentsMargins(0, 0, 0, 0)
        sides_label = QLabel(tr("vector.dlg.sides"))
        sides_layout.addWidget(sides_label, 0, 0)
        sides = int_spin(3, 24, 6)
        sides_layout.addWidget(sides, 0, 1)
        inner_label = QLabel(tr("vector.star_inner"))
        sides_layout.addWidget(inner_label, 1, 0)
        inner_ratio = int_spin(5, 95, 50)
        inner_ratio.setSuffix(" %")
        sides_layout.addWidget(inner_ratio, 1, 1)
        corner_label = QLabel(tr("vector.corner_radius"))
        sides_layout.addWidget(corner_label, 2, 0)
        corner_radius = double_spin(0.0, 500.0, 0.0, suffix=" mm")
        sides_layout.addWidget(corner_radius, 2, 1)
        sides_layout.setColumnStretch(2, 1)
        sides_row.setVisible(False)
        form.addWidget(sides_row)
        self.align_toolbar.setVisible(False)
        form.addWidget(self.align_toolbar)

        box.setEnabled(False)
        box.setVisible(False)
        self.properties_widgets = PropertiesWidgets(
            label=label, box=box, x=x, y=y, rotation=rotation, layer=layer, text_row=text_row, text=text_edit,
            font=font, bold=bold, italic=italic, font_size=font_size, letter_spacing=spacing, stretch=stretch,
            image_row=image_row, size_row=size_row,
            width=width, height=height, ratio_lock=ratio_lock, anchor_row=anchor_row, anchor_lock=anchor_lock,
            anchor=anchor, sides_row=sides_row, sides=sides, sides_label=sides_label, inner_ratio=inner_ratio,
            inner_label=inner_label, corner_radius=corner_radius, corner_label=corner_label,
            align_row=self.align_toolbar)
        return box

    @staticmethod
    def _spin(low, high, decimals, max_width, suffix=""):
        spin = QDoubleSpinBox()
        spin.setRange(low, high)
        spin.setDecimals(decimals)
        if suffix:
            spin.setSuffix(suffix)
        spin.setMaximumWidth(max_width)
        return spin

    # -- state

    def show_camera_background(self, shown):
        """Tick or untick the "Camera background" switch, without emitting a request.

        Args:
            shown: state of the "Camera background" switch.
        """
        blocked = self.camera_toggle.blockSignals(True)
        self.camera_toggle.setChecked(shown)
        self.camera_toggle.blockSignals(blocked)

    def set_camera_correction(self, summary):
        """Current camera background settings ("5 mm · X +2.25 · Y +1.7") in the View menu and the tooltips: what is
        applied shows without opening the window again.

        Args:
            summary: text of the current camera background settings.
        """
        self.camera_settings.setText(f"{tr('ui.vector_camera_settings')}  ({summary})")
        for action, key in ((self.camera_refresh, "ui.vector_camera_refresh_tip"),
                            (self.camera_toggle, "ui.vector_camera_toggle_tip")):
            tip = tr(key) + (f" ({CAMERA_REFRESH_KEY})" if action is self.camera_refresh else "")
            action.setToolTip(f"{tip}\n{summary}")

    def show_nodes_toolbar(self, active):
        """Node bar visible during node editing (canvas.nodes_mode_changed).

        Args:
            active: True during node editing.
        """
        self.nodes_toolbar.setVisible(active)
        if active:
            self.nodes_toolbar.place()

    def show_hint(self, text):
        """Hint of the active tool (VectorCanvasView.hint_changed): in the status bar, or under the canvas.

        Args:
            text: translated hint.
        """
        self.hint_label.setText(text)
        self._publish_hint()

    def _publish_hint(self):
        """Small screen (compact density): in the main window, the hint goes into its status bar (hint_shown), on
        one line. Otherwise, and in full screen (separate window, without status bar), it stays under the canvas.
        """
        in_status_bar = isinstance(self.window(), QMainWindow) and compact_density()
        self.hint_label.setVisible(not in_status_bar)
        self.hint_shown.emit(self.hint_label.text() if in_status_bar and self.isVisible() else "")

    def showEvent(self, event):
        """Publish the hint again when the tab is shown.

        Args:
            event: Qt show event.
        """
        super().showEvent(event)
        self._publish_hint()

    def hideEvent(self, event):
        """Withdraw the hint from the status bar when the tab is hidden.

        Args:
            event: Qt hide event.
        """
        super().hideEvent(event)
        self.hint_shown.emit("")

    def show_sketch_mode(self, on):
        """Press the Sketch button if a sketch is open, without emitting a request.

        Args:
            on: True if a sketch is open.
        """
        self._sketch_on = bool(on)
        blocked = self.sketch_button.blockSignals(True)
        self.sketch_button.setChecked(self._sketch_on)
        self.sketch_button.blockSignals(blocked)

    def show_draw_tool(self, tool):
        """Tick the button of the mouse tool `tool` (None: selection; a mode ticks its button, which will take it
        again), without emitting a request.

        Args:
            tool: name of the mouse tool, None for selection.
        """
        family = next((name for name, modes in TOOL_VARIANTS.items() if tool in modes), tool)
        if family in self.draw_modes:
            self.draw_modes[family] = tool
        for key, action in self.draw_buttons.items():
            blocked = action.blockSignals(True)
            action.setChecked(key == family)
            action.blockSignals(blocked)
