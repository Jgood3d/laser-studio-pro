"""Guirlande de lettres ou prénom à poser : arguments de la fenêtre et fabrication des pièces."""
from laser_studio.i18n import tr
from laser_studio.i18n.errors import garland_warning_text, generator_error_text
from laser_studio.plugin_api import GENERATOR_OFFSET_MM, raster_algo
from laser_studio.vector.importers import garland_to_objects


def request(ctx, saved):
    return ctx.layers, saved


def build(ctx, choice):
    """Une pièce par lettre (ou mot), avec ses pieds ou son socle."""
    from laser_studio.vector import garland_generator   # à la première utilisation (polices, Qt)

    try:
        family, bold, italic = choice.font
        with ctx.busy():
            result = garland_generator.build_garland(choice.params, family, bold, italic)
    except garland_generator.GarlandError as e:
        ctx.dialogs.warning(tr("garland.title"), generator_error_text("garland", e))
        return
    raster = bool(choice.params.decor_raster)
    rasters = None
    if raster:
        rasters = rasters_by_piece(ctx, result, choice.params)
        if rasters is None:
            return
    objects = garland_to_objects(result, cut_layer_id=choice.cut_layer, engrave_layer_id=choice.engrave_layer,
                                 offset_x_mm=GENERATOR_OFFSET_MM, offset_y_mm=GENERATOR_OFFSET_MM,
                                 rasters=rasters, algo=raster_algo(choice))
    if not objects or not ctx.import_objects(objects):
        return
    if raster:
        ctx.dialogs.notify(tr("garland.raster_note"))
    done_key = "garland.done_garland" if choice.params.mode == "garland" else "garland.done_stand"
    ctx.dialogs.notify(tr(done_key).format(n=len(result.pieces), w=result.width, h=result.height))
    if result.warnings:
        ctx.dialogs.warning(tr("garland.title"), "\n".join(garland_warning_text(w) for w in result.warnings))


def rasters_by_piece(ctx, result, params):
    """Image de la guirlande en raster : compose une image au format de l'ensemble (hors des lettres : blanc)
    puis la découpe par pièce : {indice de la pièce: image} (vector.garland_raster.piece_rasters). Chaque image
    est liée à sa pièce (RasterObject), donc suit ses déplacements, rotations et imbrications. None : impossible."""
    from laser_studio.vector import garland_raster

    try:
        with ctx.busy():
            composed = garland_raster.compose_raster(
                result, params.decor_image, params.decor_zoom_pct, params.decor_scope, params.decor_dx_pct,
                params.decor_dy_pct, params.decor_margin_mm, params.decor_invert,
                brightness=getattr(params, "decor_brightness", 0),
                contrast=getattr(params, "decor_contrast", 0))
            if composed is None:
                return None
            image, w_mm, h_mm = composed
            return garland_raster.piece_rasters(result, image, w_mm, h_mm)
    except garland_raster.gl.GarlandError as e:
        ctx.dialogs.warning(tr("garland.title"), generator_error_text("garland", e))
        return None
