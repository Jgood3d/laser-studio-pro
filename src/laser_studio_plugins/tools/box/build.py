"""Boîte à encoches : arguments de la fenêtre, fabrication des pièces et conversion en objets de l'éditeur."""
from laser_studio.plugin_api import (
    GENERATOR_OFFSET_MM, center_group, generator_error_text, path_object, svg_file_objects, text_object, tr,
)

from . import geometry


def request(ctx, saved):
    return ctx.layers, ctx.bed_w, ctx.bed_h, saved


def build(ctx, choice):
    """Les panneaux (calque de découpe) et le décor texte / SVG (calque de gravure)."""
    try:
        result = geometry.build_box(choice.params)
    except geometry.BoxError as e:
        ctx.dialogs.warning(tr("box.title"), generator_error_text("box", e, generic_key="box.err.generic"))
        return
    offset = GENERATOR_OFFSET_MM
    panels = box_to_objects(result, choice.cut_layer, offset, offset)
    by_name = result.face_panels()          # y compris le couvercle d'une charnière (porté par l'arrière)
    decor_objects = []
    for decor in choice.decors:
        panel = by_name.get(decor.face)
        if panel is None:
            continue                       # face absente (ex. dessus d'une boîte ouverte)
        try:
            decor_objects += decor_to_objects(decor, panel, choice.engrave_layer, ctx.bed_h, offset, offset)
        except Exception as e:
            ctx.dialogs.warning(tr("box.title"), tr("box.decor_error").format(error=e))
    decor_objects += motif_to_objects(result, choice.engrave_layer, offset, offset)
    decor_objects += index_to_objects(result, choice.engrave_layer, offset, offset)
    if not ctx.import_objects([obj for _, obj in panels] + decor_objects):
        return
    message = tr("box.done").format(count=len(result.panels), decor=len(decor_objects),
                                    w=result.width, h=result.height)
    if result.width > ctx.bed_w or result.height > ctx.bed_h:
        message += "\n\n" + tr("box.too_big").format(bed_w=ctx.bed_w, bed_h=ctx.bed_h)
    ctx.dialogs.info(tr("box.title"), message)


def box_to_objects(result, layer_id, offset_x_mm=10.0, offset_y_mm=10.0):
    """[(panneau, objet)] : les fentes de charnière (traits ouverts), les trous (fentes de cloison) puis le
    contour de découpe de chaque panneau, posés selon la disposition calculée. Un panneau peut donc
    apparaître plusieurs fois."""
    out = []
    for panel in result.panels:
        for slit in panel.placed_slits():
            obj = path_object(slit, False, f"box:{panel.name}:hinge", layer_id, offset_x_mm, offset_y_mm)
            if obj is not None:
                out.append((panel, obj))
        for hole in panel.placed_holes():
            obj = path_object(hole, True, f"box:{panel.name}:hole", layer_id, offset_x_mm, offset_y_mm)
            if obj is not None:
                out.append((panel, obj))
        obj = path_object(panel.placed(), True, f"box:{panel.name}", layer_id, offset_x_mm, offset_y_mm)
        if obj is not None:
            out.append((panel, obj))
    return out


def motif_to_objects(result, layer_id, offset_x_mm=10.0, offset_y_mm=10.0):
    """Contours gravés du papillon (un objet fermé par contour)."""
    out = []
    for loop in result.motif:
        obj = path_object(loop, True, "box:motif", layer_id, offset_x_mm, offset_y_mm)
        if obj is not None:
            out.append(obj)
    return out


def index_to_objects(result, layer_id, offset_x_mm=10.0, offset_y_mm=10.0):
    """Numéros de pièce gravés : un texte centré sur chaque emplacement trouvé par le générateur."""
    out = []
    for text, x, y, size in result.index:
        out += center_group([text_object(text, layer_id, size_mm=size)], x + offset_x_mm, y + offset_y_mm)
    return out


def decor_to_objects(decor, panel, layer_id, bed_h_mm, offset_x_mm=10.0, offset_y_mm=10.0):
    """Objets de décor (texte ou SVG, groupé par défaut) centrés sur la face `panel` de la boîte."""
    fx, fy = panel.face_center()
    cx, cy = fx + offset_x_mm + decor.dx, fy + offset_y_mm + decor.dy
    if decor.kind == "svg":
        return center_group(svg_file_objects(decor.svg_path, layer_id, bed_h_mm), cx, cy, decor.width_mm)
    if not decor.text.strip():
        return []
    obj = text_object(decor.text, layer_id, decor.font_family, decor.size_mm, decor.bold, decor.italic)
    return center_group([obj], cx, cy)
