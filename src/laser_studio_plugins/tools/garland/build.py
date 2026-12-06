"""Guirlande de lettres ou prénom à poser : arguments de la fenêtre et fabrication des pièces."""
from laser_studio.plugin_api import GENERATOR_OFFSET_MM, compound_path_object, generator_error_text, raster_algo, tr


def request(ctx, saved):
    return ctx.layers, saved


def build(ctx, choice):
    """Une pièce par lettre (ou mot), avec ses pieds ou son socle."""
    from . import generator as garland_generator   # à la première utilisation (polices, Qt)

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
        ctx.dialogs.warning(tr("garland.title"), "\n".join(garland_generator.warning_text(w) for w in result.warnings))


def rasters_by_piece(ctx, result, params):
    """Image de la guirlande en raster : compose une image au format de l'ensemble (hors des lettres : blanc)
    puis la découpe par pièce : {indice de la pièce: image} (vector.garland_raster.piece_rasters). Chaque image
    est liée à sa pièce (RasterObject), donc suit ses déplacements, rotations et imbrications. None : impossible."""
    from . import raster as garland_raster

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


def garland_to_objects(result, cut_layer_id, engrave_layer_id, offset_x_mm=10.0, offset_y_mm=10.0, rasters=None,
                       algo=""):
    """Guirlande ou prénom à poser -> objets vectoriels : le dessin gravé de chaque pièce d'abord, puis sa découpe.

    Une pièce (lettre, mot, pied, socle plat) = UN objet de découpe : son contour et ses trous (trous d'accroche,
    contreformes, encoches, fentes, dessin ajouré) y restent ensemble, donc rien n'est découpé deux fois. Le dessin
    gravé d'une pièce est un objet à part, sur le calque de gravure.

    `rasters` : {indice de la pièce: (gris, masque, x, y, largeur, hauteur)} (raster.piece_rasters) :
    l'image raster d'une pièce est liée à sa découpe dans un groupe, donc elle se déplace, pivote et s'imbrique
    avec elle. `algo` : tramage propre à chaque RasterObject ("" = celui de l'onglet « Graver une image »)."""
    from laser_studio.plugin_api import vector_objects   # Qt : chargé à la première pièce

    engraved, cut = [], []
    rasters = rasters or {}
    for index, piece in enumerate(result.pieces):
        if piece.engrave:
            art = compound_path_object(piece.engrave, f"garland:{piece.kind}:art", engrave_layer_id,
                                        offset_x_mm, offset_y_mm)
            if art is not None:
                engraved.append(art)
        outline = compound_path_object(piece.cut, f"garland:{piece.kind}", cut_layer_id, offset_x_mm, offset_y_mm)
        if outline is not None and index in rasters:
            gray, mask, x_mm, y_mm, w_mm, h_mm = rasters[index]
            picture = vector_objects.RasterObject(width_mm=w_mm, height_mm=h_mm, x_mm=x_mm + offset_x_mm,
                                                  y_mm=y_mm + offset_y_mm, layer_id=engrave_layer_id, algo=algo)
            picture.set_image(gray, mask)
            # La découpe en premier : le groupe prend son calque et son contour (l'image n'y compte pas).
            outline = vector_objects.GroupObject([outline, picture])
        if outline is not None:
            cut.append(outline)
    return engraved + cut
