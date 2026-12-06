"""Boîte à encoches : arguments de la fenêtre et fabrication des pièces."""
from laser_studio.i18n import tr
from laser_studio.i18n.errors import generator_error_text
from laser_studio.plugin_api import GENERATOR_OFFSET_MM
from laser_studio.vector import box_generator
from laser_studio.vector.importers import box_to_objects, decor_to_objects, index_to_objects, motif_to_objects


def request(ctx, saved):
    return ctx.layers, ctx.bed_w, ctx.bed_h, saved


def build(ctx, choice):
    """Les panneaux (calque de découpe) et le décor texte / SVG (calque de gravure)."""
    try:
        result = box_generator.build_box(choice.params)
    except box_generator.BoxError as e:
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
