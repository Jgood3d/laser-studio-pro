"""Right click menu on the vector canvas, according to what is clicked: in node editing, the actions of the chosen
nodes or segments; on a selection, a short menu of eight lines at most (add_short_entries); in empty space, "Add
a shape" at the clicked place, a guide, select, the zooms and "Delete all". Each entry emits a signal of the
canvas (handled by VectorEditorController), except those of the nodes, a tool of the canvas.

The other actions of a selection (Path, Transform, Lock, Select…) are no longer on the right click:
add_selection_entries puts them into the "Plus" (more) menu of the edit bar (tab.py), and the search (F3) uses
them to know which apply.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QKeySequence
from PyQt6.QtWidgets import QApplication, QMenu

from laser_studio.i18n import tr
from laser_studio.models.layers import layer_label
from laser_studio.models.vector_objects import (GroupObject, RasterObject, ShapeObject, SketchObject, SvgPathObject,
                                                TextObject)
from laser_studio.ui.vector_editor.shortcuts import with_shortcut
from laser_studio.ui.vector_editor.tools.sketch_edit import KEYS
from laser_studio.vector import bezier_nodes, bezier_path, boolean_ops, path_cleanup, path_ops, text_follow


# Touches des commandes des nœuds (tools/node_edit.py), montrées dans le menu et par la recherche d'action.
NODE_KEYS = {"segment_delete": "Del", "segment_dissolve": "Ctrl+X", "segment_split": "Ctrl+R", "node_cut": "X",
             "node_dissolve": "Ctrl+X", "node_link": "F", "node_separate": "P"}


def _key_text(sequence):
    """Key as the platform shows it; Qt would write "Del" in all languages."""
    return tr("keys.delete") if sequence == QKeySequence("Del") else sequence.toString(
        QKeySequence.SequenceFormat.NativeText)


def node_shortcut(name):
    """Key of the command `name` in node editing, or "".

    Args:
        name: command name.

    Returns:
        The key text of the command in node editing, or "".
    """
    return _key_text(QKeySequence(NODE_KEYS.get(name, "")))


def _connect(canvas, action, name):
    """The entry `action` launches the command `name` of the editor; its name stays attached to it
    (offered_commands).

    Args:
        canvas: canvas whose `command_requested` signal is emitted.
        action: menu entry.
        name: command name, stored as data of the entry.
    """
    action.setData(name)
    action.triggered.connect(lambda _checked=False: canvas.command_requested.emit(name))


def offered_commands(canvas):
    """Commands the right click offers right now: on the selection, in node editing or in a sketch. The action
    search greys out the others, according to the same conditions as the menu.

    Args:
        canvas: vector canvas.

    Returns:
        The set of command names the right click offers in the current state.
    """
    menu = QMenu()
    selected = canvas.items.selected()
    if selected:
        add_selection_entries(menu, canvas, selected)
    add_select_entries(menu, canvas, selected)
    menus = [menu] + ([build_nodes_menu(canvas)] if canvas.nodes.active else []) \
        + ([build_sketch_menu(canvas)] if canvas.sketch.active else [])
    found = {action.data() for root in menus for action in _leaves(root)}
    for root in menus:
        root.deleteLater()
    return found - {None}


def _leaves(menu):
    for action in menu.actions():
        if action.menu() is not None:
            yield from _leaves(action.menu())
        else:
            yield action


def build_context_menu(canvas, selected, click_mm):
    """Menu suited to what is clicked: in node editing, the actions of the chosen nodes or segments; on a selection,
    what applies to it; in empty space, add a shape or a guide. `selected`: VectorGraphicsItem, `click_mm`:
    clicked point (x, y) mm.

    Args:
        canvas: vector canvas.
        selected: selected VectorGraphicsItem list.
        click_mm: clicked point (x, y) in mm.

    Returns:
        The QMenu, not yet shown.
    """
    if canvas.nodes.active:
        return build_nodes_menu(canvas)
    menu = QMenu(canvas)
    if selected:
        add_short_entries(menu, canvas, selected)
        return menu
    add_insert_entries(menu, canvas, click_mm)
    if canvas.objects:
        add_select_entries(menu, canvas, selected)
    if any(obj.is_locked() for obj in canvas.objects):
        # Un objet verrouillé ne se clique plus : il se libère d'ici (ou du cadenas de la liste).
        _connect(canvas, menu.addAction(tr("vector.unlock_all")), "unlock_all")
    menu.addSeparator()
    for key, name in (("ui.vector_zoom_in", "zoom_in"), ("ui.vector_zoom_out", "zoom_out"),
                      ("ui.vector_zoom_fit", "zoom_fit"), ("search.cmd.zoom_plate", "zoom_plate")):
        _connect(canvas, menu.addAction(with_shortcut(tr(key).split(" (")[0], name)), name)
    if canvas.objects:
        menu.addSeparator()
        _connect(canvas, menu.addAction(tr("ui.vector_delete_all")), "delete_all")
    return menu


def build_nodes_menu(canvas):
    """Node editing: actions of the chosen segments, or of the chosen nodes, then leave.

    Args:
        canvas: canvas in node editing.

    Returns:
        The QMenu of the node or segment actions.
    """
    nodes = canvas.nodes
    menu = QMenu(canvas)

    def command(action, name):
        _connect(canvas, action, name)

    def node_command(key, name):
        command(menu.addAction(f"{tr(key)}\t{node_shortcut(name)}"), name)

    if nodes.selected_segments:
        node_command("vector.delete_segment", "segment_delete")
        node_command("vector.dissolve_segment", "segment_dissolve")
        node_command("vector.split_segment", "segment_split")
        menu.addSeparator()
        for name in ("segment_line", "segment_curve"):
            command(menu.addAction(tr(f"ui.vector_{name}")), name)
    elif nodes.selected:
        node_command("vector.cut_node", "node_cut")
        node_command("vector.dissolve_node", "node_dissolve")
        if nodes.can_merge():
            build_merge_menu(canvas, menu.addMenu(tr("vector.merge_nodes") + "\tM"))
        if len(nodes.selected) == 2 and path_cleanup.link_ends(nodes.subpaths, *nodes.selected) is not None:
            node_command("vector.link_ends", "node_link")
        if len(nodes.selected) > 1:
            node_command("vector.separate_nodes", "node_separate")
        menu.addSeparator()
        for name in ("node_cusp", "node_smooth", "node_symmetric", "node_auto", "segment_line", "segment_curve"):
            command(menu.addAction(tr(f"ui.vector_{name}")), name)
        if len(nodes.selected) == 1:
            command(menu.addAction(tr("ui.vector_node_start")), "node_start")
    menu.addSeparator()
    command(menu.addAction(tr("vector.exit_nodes")), "nodes_exit")
    return menu


def build_merge_menu(canvas, menu=None):
    """Where to merge the two chosen nodes: in the middle, on the first or on the last chosen (M key).

    Args:
        canvas: canvas in node editing.
        menu: menu to fill, None creates one.

    Returns:
        The filled QMenu.
    """
    menu = QMenu(canvas) if menu is None else menu
    for where in ("center", "first", "last"):
        _connect(canvas, menu.addAction(tr(f"vector.merge_{where}")), f"node_merge_{where}")
    return menu


# Menu du clic droit pendant l'édition d'un croquis : (commande, clé du libellé) ; None = séparateur.
SKETCH_ENTRIES = (("sketch_horizontal", "sketch.horizontal"), ("sketch_vertical", "sketch.vertical"),
                  ("sketch_parallel", "sketch.parallel"), ("sketch_perpendicular", "sketch.perpendicular"),
                  ("sketch_equal", "sketch.equal"), ("sketch_midpoint", "sketch.midpoint"),
                  ("sketch_fix", "sketch.fix"), None, ("sketch_dimension", "sketch.dimension"),
                  ("sketch_unconstrain", "sketch.unconstrain"), None, ("sketch_parameters", "sketch.parameters"),
                  ("sketch_exit", "sketch.exit"))


def sketch_shortcut(name):
    """Key of the command `name` in an open sketch (tools/sketch_edit.py), or "".

    Args:
        name: command name.

    Returns:
        The key text of the command in an open sketch, or "".
    """
    key, shift = next((keys for keys, command in KEYS.items() if command == name), (None, False))
    if key is None:
        return ""
    code = key.value | (Qt.KeyboardModifier.ShiftModifier.value if shift else 0)
    return _key_text(QKeySequence(code))


def build_sketch_menu(canvas):
    """Constraints and dimensions to set on the selection of the edited sketch (tools/sketch_edit.py, keys in KEYS).

    Args:
        canvas: canvas with an open sketch.

    Returns:
        The QMenu of constraints and dimensions.
    """
    menu = QMenu(canvas)
    for entry in SKETCH_ENTRIES:
        if entry is None:
            menu.addSeparator()
            continue
        name, key = entry
        shortcut = sketch_shortcut(name)
        _connect(canvas, menu.addAction(f"{tr(key)}\t{shortcut}" if shortcut else tr(key)), name)
    return menu


def add_short_entries(menu, canvas, selected):
    """Right click on a selection: Cut, Copy, Paste, Duplicate, Layer, Order, one line specific to what is chosen
    (nodes, group, ungroup, crop or sketch), Delete.

    Args:
        menu: menu to fill.
        canvas: vector canvas.
        selected: selected VectorGraphicsItem list, not empty.
    """
    objects = [it.obj for it in selected]
    single = objects[0] if len(objects) == 1 else None

    def command(key, name):
        _connect(canvas, menu.addAction(with_shortcut(tr(key), name)), name)

    for key, name in (("vector.cut", "cut"), ("search.cmd.copy", "copy"), ("search.cmd.paste", "paste"),
                      ("ui.vector_duplicate", "duplicate")):
        command(key, name)
    menu.addSeparator()
    if len(canvas.layer_manager.layers) > 1:
        layer_menu = menu.addMenu(tr("vector.assign_to_layer"))
        for layer in canvas.layer_manager.layers:
            action = layer_menu.addAction(layer_label(layer))
            action.triggered.connect(lambda _checked=False, lid=layer.id: canvas.layer_requested.emit(lid))
    order = menu.addMenu(tr("vector.order_menu"))
    for name in ("raise_top", "raise", "lower", "lower_bottom"):
        _connect(canvas, order.addAction(with_shortcut(tr(f"vector.{name}"), name)), name)
    # La ligne qui change avec l'objet.
    if single is None:
        command("vector.group", "group")
    elif isinstance(single, GroupObject):
        command("vector.ungroup_objects", "ungroup")
    elif isinstance(single, RasterObject):
        command("img.crop_tip", "image_crop")
    elif isinstance(single, SketchObject):
        command("sketch.edit", "sketch_edit")
    else:
        edit_nodes = menu.addAction(with_shortcut(tr("vector.edit_nodes"), "nodes"))
        edit_nodes.setData("nodes")
        edit_nodes.triggered.connect(lambda: canvas.nodes.enter(selected[0]))
    menu.addSeparator()
    command("ui.vector_delete", "delete")


def add_selection_entries(menu, canvas, selected):
    """Entries which apply to the current selection, the less common ones put into submenus (Path, Transform, Order,
    Duplicate): each one emits a signal of the canvas, handled by VectorEditorController.

    Args:
        menu: menu to fill.
        canvas: vector canvas.
        selected: selected VectorGraphicsItem list.
    """
    n = len(selected)
    objects = [it.obj for it in selected]
    single = objects[0] if n == 1 else None
    label_suffix = tr("vector.n_objects").format(n=n) if n > 1 else ""

    def command(action, name):
        _connect(canvas, action, name)

    if len(canvas.layer_manager.layers) > 1:
        layer_menu = menu.addMenu(tr("vector.assign_to_layer") + label_suffix)
        for layer in canvas.layer_manager.layers:
            action = layer_menu.addAction(layer_label(layer))
            action.triggered.connect(lambda _checked=False, lid=layer.id: canvas.layer_requested.emit(lid))

    # Ce qui est propre à ces objets.
    if single is not None and not isinstance(single, (RasterObject, GroupObject, SketchObject)):
        edit_nodes = menu.addAction(tr("vector.edit_nodes"))
        edit_nodes.setData("nodes")
        edit_nodes.triggered.connect(lambda: canvas.nodes.enter(selected[0]))
    if isinstance(single, SvgPathObject) and any(
            bezier_nodes.can_close(sub) for sub in bezier_path.path_to_subpaths(single.local_path(), kinds=False)):
        command(menu.addAction(tr("vector.close_path")), "close_path")
    if any(isinstance(o, SketchObject) for o in objects):
        command(menu.addAction(tr("sketch.edit")), "sketch_edit")
    pair = text_follow.text_follow_pair(objects)
    if pair is not None:
        already = bool(getattr(pair[0], "follow_points", None))
        command(menu.addAction(tr("vector.text_resync" if already else "vector.text_follow")), "text_follow")
    elif isinstance(single, TextObject) and text_follow.linked_guide(single, canvas.document.objects) is not None:
        resync = menu.addAction(tr("vector.text_resync"))
        resync.setData("text_resync")
        resync.triggered.connect(lambda _checked=False: canvas.text_resync_requested.emit(single))
    if text_follow.medal_guide(objects) is not None:
        medal = menu.addAction(tr("vector.medal"))
        medal.setData("medal")
        medal.triggered.connect(canvas.medal_text_requested.emit)

    if n >= 2:
        command(menu.addAction(tr("vector.group_objects").format(n=n)), "group")
    if n >= 2 or isinstance(single, GroupObject):
        # Opérations booléennes : grouper en combinant (ou changer l'opération d'un groupe), diviser, percer.
        combine = menu.addMenu(tr("objects.boolean_menu"))
        for operation in boolean_ops.OPERATIONS:
            label = tr(f"objects.op.{operation}")
            action = combine.addAction(with_shortcut(label, operation) if n >= 2 else label)
            action.setData(operation)
            if n >= 2 and operation in boolean_ops.BOOLEAN_OPERATIONS:
                # Comme les boutons : un seul tracé ; Maj + clic, un groupe combiné modifiable.
                action.triggered.connect(lambda _checked=False, op=operation: canvas.command_requested.emit(
                    op + "_group" if QApplication.keyboardModifiers() & Qt.KeyboardModifier.ShiftModifier else op))
            else:                                         # Grouper, ou changer l'opération d'un groupe choisi seul
                action.triggered.connect(lambda _checked=False, op=operation: canvas.combine_requested.emit(op))
        if n >= 2:
            combine.addSeparator()
            command(combine.addAction(with_shortcut(tr("vector.divide"), "divide")), "divide")
            command(combine.addAction(tr("vector.punch")), "punch")
    closed = [path_ops.can_offset(o) for o in objects]
    if any(closed) and any(not c and path_ops.can_retouch(o) for c, o in zip(closed, objects)):
        command(menu.addAction(tr("vector.cut_with_line")), "cut_with_line")
    if any(isinstance(o, GroupObject) and o.is_boolean() for o in objects):
        command(menu.addAction(tr("vector.flatten")), "flatten")
    if any(isinstance(o, GroupObject) or path_ops.can_ungroup(o) for o in objects):
        command(menu.addAction(with_shortcut(tr("vector.ungroup_objects"), "ungroup")), "ungroup")

    if any(path_ops.can_cut_around(o) for o in objects):
        command(menu.addAction(tr("vector.cut_around")), "cut_around")

    # Tracé : retouches et formes dérivées, seulement celles qui s'appliquent.
    entries = []
    if any(path_ops.can_retouch(o) for o in objects):
        entries += [(with_shortcut(tr(f"vector.{name}"), name), name)
                    for name in ("simplify", "smooth", "reverse", "close_gaps", "stroke_outline")]
        if any(isinstance(o, SvgPathObject) for o in objects):
            entries.append((tr("vector.weld"), "weld"))
    if any(path_ops.can_offset(o) for o in objects):
        entries += [(tr("vector.offset_path"), "offset"),
                    *((with_shortcut(tr(f"vector.{name}"), name), name) for name in ("outline_grow", "outline_shrink")),
                    (tr("vector.stencil_bridges_ellipsis"), "stencil_bridges")]
    if any(path_ops.can_explode(o) for o in objects):
        entries.append((tr("vector.explode_path"), "explode"))
    if any(isinstance(o, (TextObject, ShapeObject)) for o in objects):
        entries.append((tr("vector.to_path"), "to_path"))
    kinds = {getattr(o, "shape_type", None) for o in objects}
    if "Ellipse" in kinds:
        entries.append((tr("vector.concentric_ellipsis"), "concentric"))
    if "Rectangle" in kinds:
        entries.append((tr("vector.notches_ellipsis"), "notches"))
    if any(not isinstance(o, (TextObject, RasterObject, GroupObject, SketchObject)) for o in objects):
        entries.append((tr("sketch.make"), "sketch_make"))
    if entries:
        path_menu = menu.addMenu(tr("vector.path_menu"))
        for label, name in entries:
            command(path_menu.addAction(label), name)

    menu.addSeparator()
    transform = menu.addMenu(tr("vector.transform_menu"))
    command(transform.addAction(tr("vector.resize_ellipsis") + label_suffix), "resize")
    command(transform.addAction(with_shortcut(tr("vector.transform"), "transform")), "transform")
    if canvas.measure.last_length:
        command(transform.addAction(tr("vector.scale_measure_ellipsis")), "scale_by_measure")
    transform.addSeparator()
    command(transform.addAction(with_shortcut(tr("ui.vector_rotate_90"), "rotate")), "rotate")
    command(transform.addAction(with_shortcut(tr("vector.mirror_h"), "mirror_h")), "mirror_h")
    command(transform.addAction(with_shortcut(tr("vector.mirror_v"), "mirror_v")), "mirror_v")
    transform.addSeparator()
    command(transform.addAction(tr("vector.circular_array") + label_suffix), "circular")
    order = menu.addMenu(tr("vector.order_menu"))
    for name in ("raise_top", "raise", "lower", "lower_bottom"):
        command(order.addAction(with_shortcut(tr(f"vector.{name}"), name)), name)
    duplicate = menu.addMenu(tr("vector.duplicate_menu"))
    command(duplicate.addAction(tr("ui.vector_duplicate")), "duplicate")
    serial = duplicate.addAction(tr("ui.vector_serial_duplicate"))
    serial.setData("serial")
    serial.triggered.connect(lambda: canvas.serial_duplicate_requested.emit())
    duplicate.addAction(tr("ui.vector_jig")).triggered.connect(lambda: canvas.jig_requested.emit())
    command(menu.addAction(tr("vector.lock")), "lock")
    construction = menu.addAction(with_shortcut(tr("vector.construction"), "construction"))
    construction.setCheckable(True)
    construction.setChecked(all(obj.is_construction() for obj in objects))
    command(construction, "construction")


def add_select_entries(menu, canvas, selected):
    """"Select" submenu: similar to the selection (layer, type, size), invert, open paths.

    Args:
        menu: menu to fill.
        canvas: vector canvas.
        selected: selected VectorGraphicsItem list ; when empty, the "similar" entries are left out.
    """
    select = menu.addMenu(tr("vector.select_menu"))
    names = (["select_same_layer", "select_same_kind", "select_same_size"] if selected else []) \
        + ["select_invert", "select_open"]
    for name in names:
        _connect(canvas, select.addAction(with_shortcut(tr(f"vector.{name}"), name)), name)


def add_insert_entries(menu, canvas, click_mm):
    """"Add a shape" submenu: text, square, circle, centred on the clicked point.

    Args:
        menu: menu to fill.
        canvas: vector canvas.
        click_mm: point (x, y) in mm where the shape is centred.
    """
    add_menu = menu.addMenu(tr("vector.ctx_add_shape"))
    x_mm, y_mm = click_mm
    add_menu.addAction(tr("vector.ctx_text")).triggered.connect(
        lambda checked=False: canvas.insert_text_requested.emit(x_mm, y_mm))
    for key, kind in (("vector.ctx_square", "Carré"), ("vector.ctx_circle", "Cercle"), ("vector.ctx_point", "Point"),
                      ("vector.ctx_screw", "Vis")):
        add_menu.addAction(tr(key)).triggered.connect(
            lambda checked=False, kind=kind: canvas.shape_requested.emit(kind, x_mm, y_mm))
    add_menu.addAction(tr("ui.vector_sketch_new")).triggered.connect(
        lambda checked=False: canvas.command_requested.emit("sketch_new"))
    add_menu.addSeparator()
    add_menu.addAction(tr("ui.vector_jig")).triggered.connect(lambda checked=False: canvas.jig_requested.emit())
    menu.addAction(tr("vector.add_guide")).triggered.connect(
        lambda checked=False: canvas.guide_requested.emit(-1, x_mm, y_mm))
