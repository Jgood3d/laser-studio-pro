"""Finger jointed box: arguments of the window, making of the parts and conversion into objects of the editor."""
from laser_studio.plugin_api import (
    GENERATOR_OFFSET_MM, center_group, format_numbers, generator_error_text, merge_path_objects, path_object,
    svg_file_objects, text_object, tr,
)

from . import geometry
from .labels import panel_label

SHEET_MARGIN_MM = 20.0          # marge laissée autour de la planche sur le plateau (comme la disposition)


def request(ctx, saved):
    """Arguments of the window: layers, bed size and saved settings.

    Args:
        ctx: `ToolContext` of the editor.
        saved: settings remembered from the last window, or None.

    Returns:
        The arguments of the window: (layers, bed width in mm, bed height in mm, saved).
    """
    return ctx.layers, ctx.bed_w, ctx.bed_h, saved


def fits_bed(result, bed_w, bed_h):
    """Does the board fit on the bed, margin included?

    Args:
        result: `BoxResult` after layout.
        bed_w: bed width in mm.
        bed_h: bed height in mm.

    Returns:
        True if the layout fits within the bed less `SHEET_MARGIN_MM`.
    """
    return (result.width <= bed_w - SHEET_MARGIN_MM + 1e-6
            and result.height <= bed_h - SHEET_MARGIN_MM + 1e-6)


def missing_faces(result, decors):
    """Decorations placed on a face that the box does not have (top of an open box): they will not be engraved.

    Args:
        result: computed `BoxResult`.
        decors: list of `BoxDecor`.

    Returns:
        The decorations whose face does not exist on this box.
    """
    faces = result.face_panels()
    return [decor for decor in decors if decor.face not in faces]


def build(ctx, choice):
    """The panels (one object per part, cutting layer) and the text / SVG decoration (engraving layer).

    Args:
        ctx: `ToolContext` of the editor.
        choice: choice of the window: `params`, `cut_layer`, `engrave_layer`, `decors` (dictionaries or
            `BoxDecor`) and `result` (box of the preview or None).
    """
    result = getattr(choice, "result", None)          # l'aperçu déjà calculé, s'il est à jour
    if result is None:
        try:
            result = geometry.build_box(choice.params)
        except geometry.BoxError as e:
            ctx.dialogs.warning(tr("box.title"), generator_error_text("box", e, generic_key="box.err.generic"))
            return
    offset = GENERATOR_OFFSET_MM
    panels = box_to_objects(result, choice.cut_layer, offset, offset)
    decors = [d for d in (geometry.BoxDecor.from_dict(d) for d in choice.decors) if d is not None]
    by_name = result.face_panels()          # y compris le couvercle d'une charnière (porté par l'arrière)
    decor_objects, notes = [], []
    for decor in decors:
        panel = by_name.get(decor.face)
        if panel is None:
            continue                       # face absente (ex. dessus d'une boîte ouverte) : dit plus bas
        try:
            decor_objects += decor_to_objects(decor, panel, choice.engrave_layer, ctx.bed_h, offset, offset)
        except Exception as e:             # SVG illisible… : les pièces sont tout de même posées
            notes.append(tr("box.decor_error").format(error=e))
    decor_objects += motif_to_objects(result, choice.engrave_layer, offset, offset)
    decor_objects += index_to_objects(result, choice.engrave_layer, offset, offset)
    items = ctx.import_objects([obj for _, obj in panels] + decor_objects)
    if not items:
        return
    for decor in missing_faces(result, decors):
        notes.append(tr("box.decor_missing_face").format(face=panel_label(decor.face)))
    message = format_numbers(tr("box.done"), count=len(panels), decor=len(decor_objects),
                             w=float(result.width), h=float(result.height))
    if not fits_bed(result, ctx.bed_w, ctx.bed_h):
        # La planche dépasse : l'import reste permis ; les pièces sont sélectionnées, prêtes pour l'imbrication.
        select = getattr(ctx, "select", None)
        if select is not None:
            select(items)
        notes.append(format_numbers(tr("box.too_big_nest"), bed_w=float(ctx.bed_w), bed_h=float(ctx.bed_h)))
    ctx.dialogs.notify(" ".join([message] + notes))


def box_to_objects(result, layer_id, offset_x_mm=10.0, offset_y_mm=10.0):
    """[(panel, object)]: a single object per panel, which gathers its cutting contour, its holes (divider slots)
    and its hinge slits (open strokes), placed according to the computed layout. The cut goes through the inner
    contours before the outer one (gcode/vector.py).

    Args:
        result: computed `BoxResult`.
        layer_id: cutting layer.
        offset_x_mm: shift along X in mm.
        offset_y_mm: shift along Y in mm.

    Returns:
        The list of pairs (panel, editor object).
    """
    out = []
    for panel in result.panels:
        parts = [path_object(slit, False, f"box:{panel.name}:hinge", layer_id, offset_x_mm, offset_y_mm)
                 for slit in panel.placed_slits()]
        parts += [path_object(hole, True, f"box:{panel.name}:hole", layer_id, offset_x_mm, offset_y_mm)
                  for hole in panel.placed_holes()]
        parts.append(path_object(panel.placed(), True, f"box:{panel.name}", layer_id, offset_x_mm, offset_y_mm))
        obj = merge_path_objects([part for part in parts if part is not None], f"box:{panel.name}")
        if obj is not None:
            out.append((panel, obj))
    return out


def motif_to_objects(result, layer_id, offset_x_mm=10.0, offset_y_mm=10.0):
    """Engraved contours of the butterfly (one closed object per contour).

    Args:
        result: computed `BoxResult`.
        layer_id: engraving layer.
        offset_x_mm: shift along X in mm.
        offset_y_mm: shift along Y in mm.

    Returns:
        The list of editor objects, empty without motif.
    """
    out = []
    for loop in result.motif:
        obj = path_object(loop, True, "box:motif", layer_id, offset_x_mm, offset_y_mm)
        if obj is not None:
            out.append(obj)
    return out


def index_to_objects(result, layer_id, offset_x_mm=10.0, offset_y_mm=10.0):
    """Engraved part numbers: a text centred on each spot found by the generator.

    Args:
        result: computed `BoxResult`.
        layer_id: engraving layer.
        offset_x_mm: shift along X in mm.
        offset_y_mm: shift along Y in mm.

    Returns:
        The list of text objects, empty without part numbers.
    """
    out = []
    for text, x, y, size in result.index:
        out += center_group([text_object(text, layer_id, size_mm=size)], x + offset_x_mm, y + offset_y_mm)
    return out


def decor_to_objects(decor, panel, layer_id, bed_h_mm, offset_x_mm=10.0, offset_y_mm=10.0):
    """Decoration objects (text or SVG, grouped by default) centred on the face `panel` of the box.

    Args:
        decor: `BoxDecor` of kind text or svg.
        panel: object with `face_center()`, the face to decorate.
        layer_id: engraving layer.
        bed_h_mm: bed height in mm, used to read the SVG.
        offset_x_mm: shift along X in mm.
        offset_y_mm: shift along Y in mm.

    Returns:
        The list of editor objects, empty for a blank text.
    """
    fx, fy = panel.face_center()
    cx, cy = fx + offset_x_mm + decor.dx, fy + offset_y_mm + decor.dy
    if decor.kind == "svg":
        return center_group(svg_file_objects(decor.svg_path, layer_id, bed_h_mm), cx, cy, decor.width_mm)
    if not decor.text.strip():
        return []
    obj = text_object(decor.text, layer_id, decor.font_family, decor.size_mm, decor.bold, decor.italic)
    return center_group([obj], cx, cy)
