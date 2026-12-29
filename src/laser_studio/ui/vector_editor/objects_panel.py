"""Object list of the vector editor (ObjectsPanel), to the right of the canvas, like the outliner of Blender: from
the top of the stack to the bottom, an expanded group shows its objects. Before each object at the top of the
stack, an eye hides it from display; at the end of each row, "X" puts it on the "Ignored" layer (neither engraved
nor cut) or gives it its layer back, and the trash deletes it.

Plain view: it shows what it is given (show_objects, show_selection) and emits signals when the user acts; the
controller of the editor modifies the document.

    panel = ObjectsPanel()
    panel.selection_requested.connect(canvas.select_objects)
    panel.move_requested.connect(editor.object_list.move)
    document.order_changed.connect(lambda: panel.show_objects(document.objects, layers.get))
"""
from PyQt6.QtCore import (
    QItemSelection, QItemSelectionModel, QItemSelectionRange, QPointF, QRectF, QSize, Qt, pyqtSignal,
)
from PyQt6.QtGui import QColor, QFont, QIcon, QPainterPath, QPen, QPixmap
from PyQt6.QtWidgets import (
    QAbstractItemView, QCheckBox, QHBoxLayout, QHeaderView, QMenu, QToolButton, QTreeWidget, QTreeWidgetItem,
    QVBoxLayout, QWidget,
)

from laser_studio.i18n import tr
from laser_studio.models.vector_objects import GroupObject, RasterObject, ShapeObject, SvgPathObject, TextObject
from laser_studio.ui.utils import painted_icon, palette_icon
from laser_studio.vector import boolean_ops

# Columns: eye, padlock, laser (engraved or ignored), name, layer, bin.
EYE_COLUMN, LOCK_COLUMN, IGNORE_COLUMN, NAME_COLUMN, LAYER_COLUMN, DELETE_COLUMN = range(6)
COLUMNS = 6
# Colour of the "Ignoré" layer in the list.
IGNORED_COLOR = "#7a7a7a"
OBJECT_ROLE = Qt.ItemDataRole.UserRole
PARENT_ROLE = Qt.ItemDataRole.UserRole + 1     # group containing the object (None at the top of the stack)
TOP_ROLE = Qt.ItemDataRole.UserRole + 2        # document object containing it (itself at the top)
# Maximum length of a text shown in the list.
MAX_TEXT_CHARS = 28


# Stored shape type (kept as is in the projects) -> translation key of its displayed name.
SHAPE_KEYS = {"Rectangle": "objects.shape.rectangle", "Ellipse": "objects.shape.ellipse",
              ShapeObject.POLYGON: "objects.shape.polygon", ShapeObject.STAR: "objects.shape.star",
              ShapeObject.SPIRAL: "objects.shape.spiral", "Ligne": "objects.shape.line"}


def shape_label(shape_type):
    """Displayed name of a shape type, in the language of the interface.

    Args:
        shape_type: stored type of the shape ("Rectangle", ShapeObject.POLYGON…).

    Returns:
        The translated name; an unknown type is shown as stored.
    """
    key = SHAPE_KEYS.get(shape_type)
    return tr(key) if key else shape_type


def object_label(obj):
    """Displayed name: that given by the user, otherwise what the object is.

    Args:
        obj: object of the document.

    Returns:
        The name given by the user, otherwise a description of the object.
    """
    name = (getattr(obj, "name", "") or "").strip()
    if name:
        return name
    if isinstance(obj, GroupObject):
        return tr(f"objects.op.{obj.operation}")
    if isinstance(obj, TextObject):
        text = " ".join(str(obj.text).split())
        if len(text) > MAX_TEXT_CHARS:
            text = text[:MAX_TEXT_CHARS - 1] + "…"
        return tr("objects.quoted_text").format(text=text)
    if isinstance(obj, ShapeObject):
        return shape_label(obj.shape_type)
    if isinstance(obj, SvgPathObject):
        return tr("objects.path")
    if isinstance(obj, RasterObject):
        return tr("objects.raster")
    if obj.kind == "sketch":
        return tr("sketch.title")
    return obj.kind


def operation_icon(palette, operation):
    """Two overlapping squares, the surface kept by `operation` filled; "divide": the three regions, in alternating
    shades.

    Args:
        palette: QPalette giving the colour of the theme.
        operation: boolean operation, or "divide".

    Returns:
        The icon of the operation.
    """
    a, b = QPainterPath(), QPainterPath()
    a.addRect(QRectF(3, 3, 18, 18))
    b.addRect(QRectF(11, 11, 18, 18))

    def draw(painter, color):
        painter.setPen(Qt.PenStyle.NoPen)
        if operation == "divide":
            regions = ((a.subtracted(b), 0.35), (a.intersected(b), 0.8), (b.subtracted(a), 0.35))
        else:
            regions = ((boolean_ops.combine([a, b], operation), 0.75),)
        for region, alpha in regions:
            fill = QColor(color)
            fill.setAlphaF(alpha)
            painter.setBrush(fill)
            painter.drawPath(region)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(color, 1.5))
        painter.drawPath(a)
        painter.drawPath(b)
    return painted_icon(palette, draw)


def modify_icon(palette):
    """Modify tool: a rounded corner (fillet), its former tip dotted.

    Args:
        palette: QPalette giving the colour of the theme.

    Returns:
        The icon of the Modify tool.
    """
    def draw(painter, color):
        painter.setBrush(Qt.BrushStyle.NoBrush)
        corner = QPainterPath()
        corner.moveTo(4, 28)
        corner.lineTo(4, 14)
        corner.quadTo(4, 4, 14, 4)
        corner.lineTo(28, 4)
        painter.setPen(QPen(color, 2.5))
        painter.drawPath(corner)
        dashed = QPen(color, 1.2)
        dashed.setStyle(Qt.PenStyle.DashLine)
        painter.setPen(dashed)
        painter.drawPolyline(QPointF(4, 14), QPointF(4, 4), QPointF(14, 4))
    return painted_icon(palette, draw)


def scissors_icon(palette):
    """Scissors tool: two crossed blades, two rings, and a dotted cutting line.

    Args:
        palette: QPalette giving the colour of the theme.

    Returns:
        The icon of the Scissors tool.
    """
    def draw(painter, color):
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(color, 2.4))
        painter.drawLine(QPointF(9, 3), QPointF(21, 19))
        painter.drawLine(QPointF(23, 3), QPointF(11, 19))
        painter.drawEllipse(QPointF(9, 24), 4.0, 4.0)
        painter.drawEllipse(QPointF(23, 24), 4.0, 4.0)
        dashed = QPen(color, 1.2)
        dashed.setStyle(Qt.PenStyle.DashLine)
        painter.setPen(dashed)
        painter.drawLine(QPointF(16, 1), QPointF(16, 12))
    return painted_icon(palette, draw)


def eye_icon(palette, open_eye):
    """Open eye (object shown) or crossed out (hidden).

    Args:
        palette: QPalette giving the colour of the theme.
        open_eye: True for a shown object, False for a hidden one.

    Returns:
        The eye icon.
    """
    def draw(painter, color):
        painter.setPen(QPen(color, 2))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        lid = QPainterPath()
        lid.moveTo(3, 16)
        lid.quadTo(16, 4, 29, 16)
        lid.quadTo(16, 28, 3, 16)
        painter.drawPath(lid)
        if open_eye:
            painter.setBrush(color)
            painter.drawEllipse(QPointF(16, 16), 4.5, 4.5)
        else:
            painter.drawLine(QPointF(5, 27), QPointF(27, 5))
    return painted_icon(palette, draw)


def lock_icon(palette, locked):
    """Closed padlock (locked object) or open and pale (free).

    Args:
        palette: QPalette giving the colour of the theme.
        locked: True for the closed padlock.

    Returns:
        The padlock icon.
    """
    def draw(painter, color):
        shade = QColor(color)
        if not locked:
            shade.setAlphaF(0.35)
        painter.setPen(QPen(shade, 2))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        shackle = QPainterPath()
        shackle.moveTo(10, 15)
        shackle.lineTo(10, 10)
        shackle.arcTo(10, 4, 12, 12, 180, -180)
        shackle.lineTo(22, 15 if locked else 11)
        painter.drawPath(shackle)
        painter.setBrush(shade)
        painter.drawRoundedRect(QRectF(7, 15, 18, 13), 2, 2)
    return painted_icon(palette, draw)


def ignore_icon(palette, ignored):
    """Laser head: its beam for an engraved object, crossed out in red for an ignored one.

    Args:
        palette: QPalette giving the colour of the theme.
        ignored: True for an object that is not engraved.

    Returns:
        The laser head icon.
    """
    def draw(painter, color):
        head = QColor(color)
        if ignored:
            head.setAlphaF(0.45)
        painter.setPen(QPen(head, 2))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(QRectF(10, 3, 12, 11))                  # head
        painter.drawLine(QPointF(13, 14), QPointF(19, 14))
        painter.drawLine(QPointF(14, 17), QPointF(18, 17))       # nozzle
        if ignored:
            painter.setPen(QPen(QColor("#ff453a"), 3))
            painter.drawLine(QPointF(5, 27), QPointF(27, 5))
            return
        painter.setPen(QPen(QColor("#ff453a"), 2.5))
        painter.drawLine(QPointF(16, 18), QPointF(16, 26))      # beam
        painter.setPen(QPen(QColor("#ff9f0a"), 1.5))
        for dx, dy in ((-4, 0), (4, 0), (-3, 3), (3, 3)):       # spark at the impact point
            painter.drawLine(QPointF(16, 28), QPointF(16 + dx, 28 + dy))
    return painted_icon(palette, draw)


def _color_icon(color):
    pixmap = QPixmap(12, 12)
    pixmap.fill(QColor(color))
    return QIcon(pixmap)


class ObjectsPanel(QWidget):
    """Object list, and move up / move down / group / ungroup / boolean operation buttons.

    Signals:
    - selection_requested(objects): chosen objects of the document (an object of a group chooses the group);
    - move_requested([(group or None, object)], step): move up (+1) or down (-1);
    - group_requested(operation): group the selection (boolean_ops.GROUP) or combine it (UNION…);
    - ungroup_requested();
    - rename_requested(object, name);
    - visibility_requested(object, shown): eye (display only, the object is still engraved);
    - ignore_requested(object): "X", "Ignored" layer or back to the previous layer;
    - delete_requested(group or None, object): trash, delete the object (or remove it from its group);
    - delete_rows_requested([(group or None, object)]): Delete key, the chosen rows, including an object of a
      group.
    """

    selection_requested = pyqtSignal(list)
    move_requested = pyqtSignal(list, int)
    group_requested = pyqtSignal(str)
    ungroup_requested = pyqtSignal()
    rename_requested = pyqtSignal(object, str)
    visibility_requested = pyqtSignal(object, bool)
    ignore_requested = pyqtSignal(object)
    lock_requested = pyqtSignal(object)
    delete_requested = pyqtSignal(object, object)
    delete_rows_requested = pyqtSignal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._updating = False
        self._expanded = set()
        self.tree = QTreeWidget()
        self.tree.setColumnCount(COLUMNS)
        headers = [""] * COLUMNS
        headers[NAME_COLUMN], headers[LAYER_COLUMN] = tr("objects.col_name"), tr("objects.col_layer")
        self.tree.setHeaderLabels(headers)
        header = self.tree.header()
        for column in range(COLUMNS):
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.Stretch if column == NAME_COLUMN
                                        else QHeaderView.ResizeMode.ResizeToContents)
        header.setStretchLastSection(False)
        self.tree.headerItem().setToolTip(EYE_COLUMN, tr("objects.eye_tip"))
        self.tree.headerItem().setToolTip(IGNORE_COLUMN, tr("objects.ignore_tip"))
        self.tree.headerItem().setToolTip(LOCK_COLUMN, tr("objects.lock_tip"))
        self.tree.headerItem().setToolTip(DELETE_COLUMN, tr("objects.delete_tip"))
        # The tree (group arrows) is in the name column, after the eye and the laser.
        self.tree.setTreePosition(NAME_COLUMN)
        self.tree.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        # Rename: double-click on the name only (the eye, the laser and the bin are buttons).
        self.tree.setEditTriggers(QAbstractItemView.EditTrigger.EditKeyPressed)
        # Right click: group or combine the selection (union, difference…), ungroup.
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._show_context_menu)
        self.tree.itemDoubleClicked.connect(self._on_double_clicked)
        self.tree.itemClicked.connect(self._on_clicked)
        self.tree.setIconSize(QSize(18, 18))
        self.tree.itemSelectionChanged.connect(self._on_selection_changed)
        self.tree.itemChanged.connect(self._on_item_changed)
        self.tree.itemExpanded.connect(lambda item: self._expanded.add(id(item.data(0, OBJECT_ROLE))))
        self.tree.itemCollapsed.connect(lambda item: self._expanded.discard(id(item.data(0, OBJECT_ROLE))))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        layout.addWidget(self.tree, 1)
        layout.addLayout(self._buttons())
        # Bound to GrblConfig.object_order by the builder of the editor.
        self.order_check = QCheckBox(tr("objects.follow_order"))
        self.order_check.setToolTip(tr("objects.follow_order_tip"))
        layout.addWidget(self.order_check)
        self._icons = {
            "text": palette_icon("insert-text", self.palette()),
            "shape": palette_icon("shape-choose", self.palette()),
            "svg_path": palette_icon("format-node-curve", self.palette()),
            boolean_ops.GROUP: palette_icon("object-group", self.palette()),
        }
        for operation in boolean_ops.BOOLEAN_OPERATIONS:
            self._icons[operation] = operation_icon(self.palette(), operation)
        self._eye_icons = {shown: eye_icon(self.palette(), shown) for shown in (True, False)}
        self._lock_icons = {locked: lock_icon(self.palette(), locked) for locked in (True, False)}
        self._ignore_icons = {ignored: ignore_icon(self.palette(), ignored) for ignored in (True, False)}
        self._delete_icon = palette_icon("edit-delete", self.palette())

    # -- construction

    def _button(self, icon, tip, slot):
        button = QToolButton()
        button.setIcon(icon)
        button.setToolTip(tip)
        button.setAutoRaise(True)
        button.clicked.connect(slot)
        return button

    def _buttons(self):
        row = QHBoxLayout()
        row.setSpacing(2)
        self.up_button = self._button(palette_icon("go-up", self.palette()), tr("objects.up_tip"),
                                      lambda: self._move(1))
        self.down_button = self._button(palette_icon("go-down", self.palette()), tr("objects.down_tip"),
                                        lambda: self._move(-1))
        self.group_button = self._button(palette_icon("object-group", self.palette()), tr("objects.group_tip"),
                                         lambda: self.group_requested.emit(boolean_ops.GROUP))
        self.ungroup_button = self._button(palette_icon("object-ungroup", self.palette()),
                                           tr("objects.ungroup_tip"), lambda: self.ungroup_requested.emit())
        # Boolean operations: a menu, each entry with its pictogram.
        self.boolean_button = QToolButton()
        self.boolean_button.setIcon(operation_icon(self.palette(), boolean_ops.UNION))
        self.boolean_button.setToolTip(tr("objects.boolean_tip"))
        self.boolean_button.setAutoRaise(True)
        self.boolean_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = QMenu(self.boolean_button)
        self.boolean_actions = {}
        for operation in boolean_ops.BOOLEAN_OPERATIONS:
            action = menu.addAction(operation_icon(self.palette(), operation), tr(f"objects.op.{operation}"))
            action.setToolTip(tr(f"objects.op.{operation}_tip"))
            action.triggered.connect(lambda _checked=False, op=operation: self.group_requested.emit(op))
            self.boolean_actions[operation] = action
        menu.setToolTipsVisible(True)
        self.boolean_button.setMenu(menu)
        for button in (self.up_button, self.down_button, self.group_button, self.ungroup_button,
                       self.boolean_button):
            row.addWidget(button)
        row.addStretch()
        return row

    def context_menu(self):
        """Right click menu for the selection: group and boolean operations (at least 2 objects, or a group whose
        operation is changed), ungroup. None if there is nothing to offer.

        Returns:
            The QMenu for the selection, or None if there is nothing to offer.
        """
        objects = self.selected_objects()
        one_group = len(objects) == 1 and isinstance(objects[0], GroupObject)
        menu = QMenu(self)
        if len(objects) >= 2 or one_group:
            group = menu.addAction(self._icons[boolean_ops.GROUP], tr("objects.op.group"))
            group.triggered.connect(lambda: self.group_requested.emit(boolean_ops.GROUP))
            for operation in boolean_ops.BOOLEAN_OPERATIONS:
                action = menu.addAction(self._icons[operation], tr(f"objects.op.{operation}"))
                action.setToolTip(tr(f"objects.op.{operation}_tip"))
                action.triggered.connect(lambda _checked=False, op=operation: self.group_requested.emit(op))
        if any(isinstance(o, GroupObject) for o in objects):
            menu.addSeparator()
            menu.addAction(palette_icon("object-ungroup", self.palette()), tr("objects.ungroup")).triggered.connect(
                lambda: self.ungroup_requested.emit())
        menu.setToolTipsVisible(True)
        return menu if menu.actions() else None

    def _show_context_menu(self, position):
        menu = self.context_menu()
        if menu is not None:
            menu.exec(self.tree.viewport().mapToGlobal(position))

    # -- display

    def show_objects(self, objects, layer_of):
        """Fill the list: `objects` from bottom to top (document order), shown from top to bottom; `layer_of(id)`
        gives the layer (name, colour) or None.

        Args:
            objects: objects of the document, bottom to top.
            layer_of: returns the layer of a layer identifier, or None.
        """
        selected = {id(o) for o in self.selected_objects()}
        self._updating = True
        try:
            self.tree.clear()
            for obj in reversed(objects):
                item = self._item(obj, None, layer_of, obj)
                self.tree.addTopLevelItem(item)
                self._add_children(item, obj, obj, layer_of)
            self._select_rows(selected)
        finally:
            self._updating = False
        self._update_buttons()

    def _add_children(self, item, obj, top, layer_of):
        """Objects of a group, from top to bottom, and those of its subgroups."""
        if not isinstance(obj, GroupObject):
            return
        for child in reversed(obj.children):
            child_item = self._item(child, obj, layer_of, top)
            item.addChild(child_item)
            self._add_children(child_item, child, top, layer_of)
        item.setExpanded(id(obj) in self._expanded)

    def _item(self, obj, parent, layer_of, top):
        item = QTreeWidgetItem([""] * COLUMNS)
        item.setText(NAME_COLUMN, object_label(obj))
        item.setData(0, OBJECT_ROLE, obj)
        item.setData(0, PARENT_ROLE, parent)
        item.setData(0, TOP_ROLE, top)
        icon_key = obj.operation if isinstance(obj, GroupObject) else obj.kind
        item.setIcon(NAME_COLUMN, self._icons.get(icon_key, QIcon()))
        item.setToolTip(NAME_COLUMN, tr(f"objects.op.{obj.operation}_tip") if isinstance(obj, GroupObject) else "")
        ignored, hidden = obj.is_ignored(), obj.is_hidden()
        # Eye: for each object, groups included (display only, the object stays engraved).
        item.setIcon(EYE_COLUMN, self._eye_icons[not hidden])
        item.setToolTip(EYE_COLUMN, tr("objects.show_tip" if hidden else "objects.hide_tip"))
        if parent is None:                  # the padlock acts on what is clickable on the canvas: the top of the stack
            locked = obj.is_locked()
            item.setIcon(LOCK_COLUMN, self._lock_icons[locked])
            item.setToolTip(LOCK_COLUMN, tr("objects.unlock_tip" if locked else "objects.lock_tip"))
        item.setIcon(IGNORE_COLUMN, self._ignore_icons[ignored])
        item.setIcon(DELETE_COLUMN, self._delete_icon)
        item.setToolTip(DELETE_COLUMN, tr("objects.delete_tip" if parent is None else "objects.delete_child_tip"))
        item.setToolTip(IGNORE_COLUMN, tr("objects.restore_tip" if ignored else "objects.ignore_tip"))
        if ignored:
            item.setText(LAYER_COLUMN, tr("objects.ignored_layer"))
            item.setIcon(LAYER_COLUMN, _color_icon(IGNORED_COLOR))
        else:
            layer = layer_of(obj.layer_id)
            if layer is not None:
                item.setText(LAYER_COLUMN, layer.name)
                item.setIcon(LAYER_COLUMN, _color_icon(layer.color))
        if ignored or hidden:
            # Hidden or ignored object: greyed name (and struck through if it is no longer engraved).
            item.setForeground(NAME_COLUMN, QColor(IGNORED_COLOR))
            font = QFont(item.font(NAME_COLUMN))
            font.setStrikeOut(ignored)
            font.setItalic(hidden and not ignored)
            item.setFont(NAME_COLUMN, font)
        # Only objects at the top of the stack can be renamed (a grouped object is renamed once ungrouped).
        flags = item.flags()
        if parent is None:
            flags |= Qt.ItemFlag.ItemIsEditable
        item.setFlags(flags)
        return item

    def show_selection(self, objects):
        """Select in the list the objects chosen on the canvas.

        Args:
            objects: objects selected on the canvas.
        """
        self._updating = True
        try:
            self._select_rows({id(o) for o in objects})
        finally:
            self._updating = False
        self._update_buttons()

    def _select_rows(self, wanted):
        """Choose exactly the document objects whose id() is in `wanted`, in one go and by runs of neighbouring
        rows: row by row, Qt reads again each time everything already chosen.

        Args:
            wanted: set of `id()` of the document objects to select.
        """
        model, selection, first = self.tree.model(), QItemSelection(), None
        count = self.tree.topLevelItemCount()
        for row in range(count + 1):
            chosen = row < count and id(self.tree.topLevelItem(row).data(0, OBJECT_ROLE)) in wanted
            if chosen and first is None:
                first = row
            elif not chosen and first is not None:
                selection.append(QItemSelectionRange(model.index(first, 0), model.index(row - 1, COLUMNS - 1)))
                first = None
        self.tree.selectionModel().select(selection, QItemSelectionModel.SelectionFlag.ClearAndSelect)

    def tighten_icon_columns(self):
        """Eye, padlock, laser and trash columns at the width of their icon (and not the minimum of the style,
        wider): on a small screen, the room goes to the names.
        """
        self.tree.header().setMinimumSectionSize(self.tree.iconSize().width())

    def selected_entries(self):
        """[(group or None, object)] of the selected rows, from top to bottom.

        Returns:
            The list of (group or None, object) of the selected rows, top to bottom.
        """
        entries = []
        for item in self.tree.selectedItems():
            entries.append((item.data(0, PARENT_ROLE), item.data(0, OBJECT_ROLE)))
        return entries

    def keep_inner_rows(self, objects):
        """List rebuilt: the rows of `objects` (chosen before) which are in a chosen group become chosen again,
        instead of that of the group; otherwise a second action would apply to the whole group.

        Args:
            objects: objects selected before the list was rebuilt.
        """
        wanted = {id(obj) for obj in objects}
        self._updating = True
        try:
            for top in self.tree.selectedItems():
                stack, inner = [top.child(i) for i in range(top.childCount())], []
                while stack:
                    row = stack.pop()
                    stack += [row.child(i) for i in range(row.childCount())]
                    if id(row.data(0, OBJECT_ROLE)) in wanted:
                        inner.append(row)
                if inner:
                    top.setSelected(id(top.data(0, OBJECT_ROLE)) in wanted)
                for row in inner:
                    row.setSelected(True)
        finally:
            self._updating = False
        self._update_buttons()

    def selected_objects(self):
        """Chosen document objects: an object of a group gives the group at the top of the stack.

        Returns:
            The selected top-level objects of the document, without duplicates.
        """
        objects, seen = [], set()
        for item in self.tree.selectedItems():
            target = item.data(0, TOP_ROLE)
            if id(target) not in seen:
                seen.add(id(target))
                objects.append(target)
        return objects

    def _update_buttons(self):
        entries = self.selected_entries()
        objects = self.selected_objects()
        self.up_button.setEnabled(bool(entries))
        self.down_button.setEnabled(bool(entries))
        self.group_button.setEnabled(len(objects) >= 2 or (
            len(objects) == 1 and isinstance(objects[0], GroupObject) and objects[0].is_boolean()))
        self.ungroup_button.setEnabled(any(isinstance(o, GroupObject) for o in objects))
        self.boolean_button.setEnabled(len(objects) >= 2 or (
            len(objects) == 1 and isinstance(objects[0], GroupObject)))

    # -- user actions

    def _on_selection_changed(self):
        if self._updating:                    # one row ticked among others: the buttons will follow, once
            return
        self._update_buttons()
        self.selection_requested.emit(self.selected_objects())

    def _on_clicked(self, item, column):
        obj, parent = item.data(0, OBJECT_ROLE), item.data(0, PARENT_ROLE)
        if column == EYE_COLUMN:
            self.visibility_requested.emit(obj, obj.is_hidden())
        elif column == LOCK_COLUMN and parent is None:
            self.lock_requested.emit(obj)
        elif column == IGNORE_COLUMN:
            self.ignore_requested.emit(obj)
        elif column == DELETE_COLUMN:
            self.delete_requested.emit(parent, obj)

    def _on_double_clicked(self, item, column):
        if column == NAME_COLUMN and item.flags() & Qt.ItemFlag.ItemIsEditable:
            self.tree.editItem(item, NAME_COLUMN)

    def _on_item_changed(self, item, column):
        if self._updating or column != NAME_COLUMN:
            return
        obj = item.data(0, OBJECT_ROLE)
        name = item.text(NAME_COLUMN).strip()
        if name != object_label(obj):
            self.rename_requested.emit(obj, name)

    def _move(self, step):
        entries = self.selected_entries()
        if entries:
            self.move_requested.emit(entries, step)
