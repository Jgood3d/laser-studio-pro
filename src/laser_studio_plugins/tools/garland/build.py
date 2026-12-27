"""Garland of letters or name to stand: arguments of the window and making of the parts."""
from laser_studio.plugin_api import (
    GENERATOR_OFFSET_MM, compound_path_object, format_numbers, generator_error_text, raster_algo, tr,
)


def request(ctx, saved):
    """Arguments of the window: layers, saved settings and bed size.

    Args:
        ctx: `ToolContext` of the editor.
        saved: settings remembered from the last window, or None.

    Returns:
        The arguments of the window: (layers, saved, (bed width, bed height) in mm).
    """
    # The bed: the page says whether the whole set fits on it.
    return ctx.layers, saved, (ctx.bed_w, ctx.bed_h)


def build(ctx, choice):
    """One part per letter (or word), with its feet or its base. The warnings (already said in the page) follow the
    notification; larger than the sheet, the whole is selected and nesting is offered.

    Args:
        ctx: `ToolContext` of the editor.
        choice: choice of the window: `params`, `font` (family, bold, italic) and layers.
    """
    from . import generator as garland_generator   # on first use (fonts, Qt)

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
    items = ctx.import_objects(objects) if objects else None
    if not items:
        return
    done_key = "garland.done_garland" if choice.params.mode == "garland" else "garland.done_stand"
    notes = [tr(done_key).format(n=len(result.pieces), w=result.width, h=result.height)]
    if raster:
        notes.append(tr("garland.raster_note"))
    notes += [garland_generator.warning_text(w) for w in result.warnings]
    sheet_w, sheet_h = ctx.sheet_default()
    w, h = result.width, result.height
    if not getattr(ctx, "spread", False) and not (
            (w <= sheet_w and h <= sheet_h) or (w <= sheet_h and h <= sheet_w)):
        # Larger than the sheet: import still happens; the parts are selected, ready for nesting.
        ctx.select(items)
        notes.append(format_numbers(tr("garland.nest"), w=float(sheet_w), h=float(sheet_h)))
    ctx.dialogs.notify(" ".join(notes))


def rasters_by_piece(ctx, result, params):
    """Image of the garland as raster: compose an image in the format of the whole (outside the letters: white) then
    cut it per part: {index of the part: image} (raster.piece_rasters). Each image is linked to its part
    (RasterObject), so it follows its moves, rotations and nestings. None: impossible.

    Args:
        ctx: `ToolContext` of the editor.
        result: `GarlandResult`.
        params: `GarlandParams` with the image settings.

    Returns:
        A dictionary {index of the part: image data} (see `raster.piece_rasters`), or None if the image
        cannot be composed.
    """
    from . import raster as garland_raster

    try:
        with ctx.busy():
            composed = garland_raster.compose_raster(
                result, params.decor_image, params.decor_zoom_pct, params.decor_scope, params.decor_dx_pct,
                params.decor_dy_pct, params.decor_margin_mm, params.decor_invert,
                brightness=params.decor_brightness, contrast=params.decor_contrast)
            if composed is None:
                return None
            image, w_mm, h_mm = composed
            return garland_raster.piece_rasters(result, image, w_mm, h_mm)
    except garland_raster.gl.GarlandError as e:
        ctx.dialogs.warning(tr("garland.title"), generator_error_text("garland", e))
        return None


def garland_to_objects(result, cut_layer_id, engrave_layer_id, offset_x_mm=10.0, offset_y_mm=10.0, rasters=None,
                       algo=""):
    """Garland or name to stand -> vector objects: the engraved drawing of each part first, then its cut.

    A part (letter, word, foot, flat base) = ONE cutting object: its contour and its holes (hanging holes,
    counters, notches, slots, openwork drawing) stay together in it, so nothing is cut twice. The engraved
    drawing of a part is a separate object, on the engraving layer.

    `rasters`: {index of the part: (gray, mask, x, y, width, height)} (raster.piece_rasters): the raster image of
    a part is linked to its cut in a group, so it moves, rotates and nests with it. `algo`: dithering specific to
    each RasterObject ("" = the last chosen).

    Args:
        result: `GarlandResult`.
        cut_layer_id: cutting layer.
        engrave_layer_id: engraving layer.
        offset_x_mm: shift along X in mm.
        offset_y_mm: shift along Y in mm.
        rasters: raster images by part index, or None.
        algo: dithering of each `RasterObject`, "" for the last chosen one.

    Returns:
        The list of editor objects, engravings first.
    """
    from laser_studio.plugin_api import vector_objects   # Qt: loaded at the first part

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
            # The cut first: the group takes its layer and outline (the image does not count there).
            outline = vector_objects.GroupObject([outline, picture])
        if outline is not None:
            cut.append(outline)
    return engraved + cut
