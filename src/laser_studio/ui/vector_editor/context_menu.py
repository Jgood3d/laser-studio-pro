"""Menu du clic droit sur le canevas vectoriel : actions sur la sélection (calque, taille, groupe, texte sur
contour, nœuds, rotation, duplication…) puis, toujours, « Ajouter une forme » à l'endroit cliqué. Chaque
entrée émet un signal du canevas (traité par VectorEditorController), sauf le mode nœuds, outil du canevas."""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QKeySequence
from PyQt6.QtWidgets import QMenu

from laser_studio.i18n import tr
from laser_studio.models.layers import layer_label
from laser_studio.models.vector_objects import GroupObject, RasterObject, SketchObject, SvgPathObject, TextObject
from laser_studio.ui.vector_editor.shortcuts import with_shortcut
from laser_studio.ui.vector_editor.tools.sketch_edit import KEYS
from laser_studio.vector import bezier_nodes, bezier_path, boolean_ops, path_ops, text_follow


def build_context_menu(canvas, selected, click_mm):
    """Menu pour les éléments `selected` (VectorGraphicsItem) et le point cliqué `click_mm` (x, y) mm."""
    menu = QMenu(canvas)
    if selected:
        add_selection_entries(menu, canvas, selected)
        menu.addSeparator()
    add_insert_entries(menu, canvas, click_mm)
    if canvas.objects:
        add_select_entries(menu, canvas, selected)
    if any(obj.is_locked() for obj in canvas.objects):
        # Un objet verrouillé ne se clique plus : il se libère d'ici (ou du cadenas de la liste).
        menu.addAction(tr("vector.unlock_all")).triggered.connect(
            lambda _checked=False: canvas.command_requested.emit("unlock_all"))
    return menu


# Menu du clic droit pendant l'édition d'un croquis : (commande, clé du libellé) ; None = séparateur.
SKETCH_ENTRIES = (("sketch_horizontal", "sketch.horizontal"), ("sketch_vertical", "sketch.vertical"),
                  ("sketch_parallel", "sketch.parallel"), ("sketch_perpendicular", "sketch.perpendicular"),
                  ("sketch_equal", "sketch.equal"), ("sketch_midpoint", "sketch.midpoint"),
                  ("sketch_fix", "sketch.fix"), None, ("sketch_dimension", "sketch.dimension"),
                  ("sketch_unconstrain", "sketch.unconstrain"), None, ("sketch_parameters", "sketch.parameters"),
                  ("sketch_exit", "sketch.exit"))


def build_sketch_menu(canvas):
    """Contraintes et cotes à poser sur le choix du croquis édité (tools/sketch_edit.py, touches dans KEYS)."""
    letters = {command: key for key, command in KEYS.items()}
    menu = QMenu(canvas)
    for entry in SKETCH_ENTRIES:
        if entry is None:
            menu.addSeparator()
            continue
        name, key = entry
        label = tr(key)
        if name in letters:
            key_code, shift = letters[name]
            code = key_code.value | (Qt.KeyboardModifier.ShiftModifier.value if shift else 0)
            label += "\t" + QKeySequence(code).toString(QKeySequence.SequenceFormat.NativeText)
        action = menu.addAction(label)
        action.triggered.connect(lambda _checked=False, n=name: canvas.command_requested.emit(n))
    return menu


def add_selection_entries(menu, canvas, selected):
    """Entrées qui agissent sur la sélection courante : chacune émet un signal du canevas (commande de
    l'éditeur, calque, opération booléenne…), traité par VectorEditorController."""
    n = len(selected)
    objects = [it.obj for it in selected]
    label_suffix = tr("vector.n_objects").format(n=n) if n > 1 else ""

    def command(name):
        return lambda _checked=False: canvas.command_requested.emit(name)

    layer_menu = menu.addMenu(tr("vector.assign_to_layer") + label_suffix)
    for layer in canvas.layer_manager.layers:
        action = layer_menu.addAction(layer_label(layer))
        action.triggered.connect(lambda _checked=False, lid=layer.id: canvas.layer_requested.emit(lid))

    menu.addAction(tr("vector.resize_ellipsis") + label_suffix).triggered.connect(command("resize"))
    if any(isinstance(o, SketchObject) for o in objects):
        menu.addAction(tr("sketch.edit")).triggered.connect(command("sketch_edit"))
    elif any(not isinstance(o, (TextObject, RasterObject, GroupObject)) for o in objects):
        menu.addAction(tr("sketch.make")).triggered.connect(command("sketch_make"))
    menu.addAction(with_shortcut(tr("vector.transform"), "transform")).triggered.connect(command("transform"))
    if canvas.measure.last_length:
        menu.addAction(tr("vector.scale_measure_ellipsis")).triggered.connect(command("scale_by_measure"))

    if n >= 2:
        menu.addAction(tr("vector.group_objects").format(n=n)).triggered.connect(command("group"))
    if n >= 2 or (n == 1 and isinstance(objects[0], GroupObject)):
        # Opérations booléennes : grouper en combinant (ou changer l'opération d'un groupe).
        combine = menu.addMenu(tr("objects.boolean_menu"))
        for operation in boolean_ops.OPERATIONS:
            label = tr(f"objects.op.{operation}")
            combine.addAction(with_shortcut(label, operation) if n >= 2 else label).triggered.connect(
                lambda _checked=False, op=operation: canvas.combine_requested.emit(op))
    if n >= 2:
        menu.addAction(with_shortcut(tr("vector.divide"), "divide")).triggered.connect(command("divide"))
        menu.addAction(tr("vector.punch")).triggered.connect(command("punch"))
    closed = [path_ops.can_offset(o) for o in objects]
    if any(closed) and any(not c and path_ops.can_retouch(o) for c, o in zip(closed, objects)):
        menu.addAction(tr("vector.cut_with_line")).triggered.connect(command("cut_with_line"))
    if any(isinstance(o, GroupObject) and o.is_boolean() for o in objects):
        menu.addAction(tr("vector.flatten")).triggered.connect(command("flatten"))
    kinds = {getattr(o, "shape_type", None) for o in objects}
    if "Ellipse" in kinds:
        menu.addAction(tr("vector.concentric_ellipsis")).triggered.connect(command("concentric"))
    if "Rectangle" in kinds:
        menu.addAction(tr("vector.notches_ellipsis")).triggered.connect(command("notches"))
    if any(path_ops.can_offset(o) for o in objects):
        menu.addAction(tr("vector.stencil_bridges_ellipsis")).triggered.connect(command("stencil_bridges"))
    if any(path_ops.can_retouch(o) for o in objects):
        # Retouches du tracé entier (controllers/path_actions.py).
        path_menu = menu.addMenu(tr("vector.path_menu"))
        for name in ("simplify", "smooth", "reverse", "close_gaps", "stroke_outline"):
            path_menu.addAction(with_shortcut(tr(f"vector.{name}"), name)).triggered.connect(command(name))
        if any(isinstance(o, SvgPathObject) for o in objects):
            path_menu.addAction(tr("vector.weld")).triggered.connect(command("weld"))
    if any(isinstance(o, GroupObject) or path_ops.can_ungroup(o) for o in objects):
        menu.addAction(tr("vector.ungroup_objects")).triggered.connect(command("ungroup"))
    if any(path_ops.can_explode(o) for o in objects):
        menu.addAction(tr("vector.explode_path")).triggered.connect(command("explode"))
    if any(path_ops.can_offset(o) for o in objects):
        menu.addAction(tr("vector.offset_path")).triggered.connect(command("offset"))
    menu.addAction(tr("vector.circular_array") + label_suffix).triggered.connect(command("circular"))

    pair = text_follow.text_follow_pair(objects)
    if pair is not None:
        already = bool(getattr(pair[0], "follow_points", None))
        menu.addAction(tr("vector.text_resync" if already else "vector.text_follow")).triggered.connect(
            command("text_follow"))
    elif n == 1 and isinstance(objects[0], TextObject) \
            and text_follow.linked_guide(objects[0], canvas.document.objects) is not None:
        menu.addAction(tr("vector.text_resync")).triggered.connect(
            lambda _checked=False: canvas.text_resync_requested.emit(objects[0]))
    if text_follow.medal_guide(objects) is not None:
        menu.addAction(tr("vector.medal")).triggered.connect(canvas.medal_text_requested.emit)

    if n == 1 and isinstance(objects[0], SvgPathObject) and any(
            bezier_nodes.can_close(sub) for sub in bezier_path.path_to_subpaths(objects[0].local_path(), kinds=False)):
        menu.addAction(tr("vector.close_path")).triggered.connect(command("close_path"))
    if n == 1:
        menu.addAction(tr("vector.edit_nodes")).triggered.connect(lambda: canvas.nodes.enter(selected[0]))
    if canvas.nodes.active:
        menu.addSeparator()
        menu.addAction(tr("vector.exit_nodes")).triggered.connect(canvas.nodes.exit)
        menu.addAction(tr("vector.delete_node")).triggered.connect(canvas.nodes.delete_selected_node)

    menu.addSeparator()
    menu.addAction(with_shortcut(tr("ui.vector_rotate_90"), "rotate")).triggered.connect(command("rotate"))
    menu.addAction(with_shortcut(tr("vector.mirror_h"), "mirror_h")).triggered.connect(command("mirror_h"))
    menu.addAction(with_shortcut(tr("vector.mirror_v"), "mirror_v")).triggered.connect(command("mirror_v"))
    order = menu.addMenu(tr("vector.order_menu"))
    for name in ("raise_top", "raise", "lower", "lower_bottom"):
        order.addAction(with_shortcut(tr(f"vector.{name}"), name)).triggered.connect(command(name))
    menu.addAction(tr("vector.lock")).triggered.connect(command("lock"))
    construction = menu.addAction(with_shortcut(tr("vector.construction"), "construction"))
    construction.setCheckable(True)
    construction.setChecked(all(obj.is_construction() for obj in objects))
    construction.triggered.connect(command("construction"))
    menu.addAction(tr("ui.vector_duplicate")).triggered.connect(command("duplicate"))
    menu.addAction(tr("ui.vector_serial_duplicate")).triggered.connect(
        lambda: canvas.serial_duplicate_requested.emit())
    menu.addAction(tr("ui.vector_jig")).triggered.connect(lambda: canvas.jig_requested.emit())
    menu.addAction(tr("ui.vector_delete")).triggered.connect(command("delete"))


def add_select_entries(menu, canvas, selected):
    """Sous-menu « Sélectionner » : semblables à la sélection (calque, type, taille), inverser, tracés ouverts."""
    select = menu.addMenu(tr("vector.select_menu"))
    names = (["select_same_layer", "select_same_kind", "select_same_size"] if selected else []) \
        + ["select_invert", "select_open"]
    for name in names:
        select.addAction(with_shortcut(tr(f"vector.{name}"), name)).triggered.connect(
            lambda _checked=False, name=name: canvas.command_requested.emit(name))


def add_insert_entries(menu, canvas, click_mm):
    """Sous-menu « Ajouter une forme » : texte, carré, cercle, centrés sur le point cliqué."""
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
