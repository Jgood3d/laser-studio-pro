"""Coasters: arguments of the window and making of the parts (a single one, or a series arranged on the sheet)."""
from laser_studio.plugin_api import (
    GENERATOR_OFFSET_MM, compound_path_object, generator_error_text, group_piece_image, merge_path_objects,
    path_object, piece_images, place_at_job_offset, raster_algo, tr,
)


def request(ctx, saved):
    """Arguments of the window: layers, saved settings, job position and sheet size.

    Args:
        ctx: `ToolContext` of the editor.
        saved: settings remembered from the last window, or None.

    Returns:
        The arguments of the window: (layers, saved, job position or None, default sheet size).
    """
    # Current job position: without it (None), the window does not show the field. The sheet: the one where the series
    # will be arranged, shown in the "Série" (Series) preview.
    return ctx.layers, saved, ctx.job_offset(), ctx.sheet_default()


def build(ctx, choice):
    """Text, image or both. With `choice.sheet_entries` (or a batch, one coaster per line), series arranged on the
    sheet.

    Args:
        ctx: `ToolContext` of the editor.
        choice: choice of the window: `params`, `font` (family, bold, italic), layers and
            `sheet_entries` (series, or None).
    """
    from . import generator as coaster_generator   # on first use (fonts)

    entries = getattr(choice, "sheet_entries", None)
    if not entries:
        try:
            family, bold, italic = choice.font
            result = coaster_generator.build_coaster(choice.params, family, bold, italic)
        except coaster_generator.CoasterError as e:
            ctx.dialogs.warning(tr("coaster.title"), generator_error_text("coaster", e))
            return
        if not result.pieces:
            _place_with_warnings(ctx, result, choice)
            return
        from .sheet import SheetEntry
        entries = [SheetEntry(choice.params.text.strip().splitlines()[0], result, 1)]
    _sheet_place(ctx, entries, choice)


def _place_with_warnings(ctx, result, choice, unplaced=(), sheet=None):
    """Place at the chosen job position, then non blocking warnings (reduced text, ignored characters, failed
    vectorization, copies larger than the sheet…).

    Args:
        ctx: `ToolContext` of the editor.
        result: `CoasterResult` to place.
        choice: choice of the window.
        unplaced: names of the copies larger than the sheet.
        sheet: (width, height) of the sheet in mm, needed with `unplaced`.

    Returns:
        True if the objects are placed.
    """
    placed = place_at_job_offset(ctx, choice, lambda: place(ctx, result, choice))
    if placed:
        from .generator import collect_warnings, warning_text

        lines = [warning_text(w) for w in collect_warnings(result)]
        if unplaced:
            lines.append(unplaced_text(unplaced, *sheet))
        if lines:
            ctx.dialogs.warning(tr("coaster.title"), "\n".join(lines))
    return placed


def sheet_error_text(error):
    """Translated text of a SheetError.

    Args:
        error: `SheetError` to describe.

    Returns:
        The translated message.
    """
    return tr(f"coaster.sheet.err.{error.code}").format(**error.info)


def unplaced_text(names, sheet_w, sheet_h):
    """"2 coasters larger than the sheet of 300 × 200 mm: Café".

    Args:
        names: names of the copies not placed, one per copy.
        sheet_w: sheet width in mm.
        sheet_h: sheet height in mm.

    Returns:
        The translated message.
    """
    return tr("coaster.sheet.unplaced").format(n=len(names), w=f"{sheet_w:g}", h=f"{sheet_h:g}",
                                               names=", ".join(sorted(set(names))))


def _sheet_place(ctx, entries, choice):
    """Series: arrangement on the sheet (and the following ones) + placement (with the composed raster if any)."""
    from . import sheet as coaster_sheet

    sheet_w, sheet_h = getattr(choice, "sheet", None) or ctx.sheet_default()
    try:
        with ctx.busy():
            plan = coaster_sheet.build_sheet(entries, sheet_w, sheet_h,
                                             float(getattr(choice, "gap", None) or coaster_sheet.DEFAULT_GAP_MM))
            coaster_sheet.save_image(plan)
    except coaster_sheet.SheetError as e:
        ctx.dialogs.warning(tr("coaster.title"), sheet_error_text(e))
        return
    if _place_with_warnings(ctx, plan.result, choice, plan.unplaced, (sheet_w, sheet_h)):
        ctx.remember_sheet(sheet_w, sheet_h)


def place(ctx, result, choice):
    """Place cuts + engravings; raster image linked to each part, as for the keychain.

    Args:
        ctx: `ToolContext` of the editor.
        result: `CoasterResult`: single, batch or board.
        choice: choice of the window, for its layers.

    Returns:
        True if the objects are imported, False if the image cannot be read or nothing is placed.
    """
    raster_for = None
    if result.engrave == "raster" and result.image_box and result.image_path:
        # Full-size image of the part (or of the sheet): logo placed in image_box, whitened outside the cut.
        # Each part receives its share, linked to it.
        bx, by, bw, bh = result.image_box
        already_full = (abs(bx) < 0.05 and abs(by) < 0.05
                        and abs(bw - result.width) < 1.0 and abs(bh - result.height) < 1.0)
        try:
            if already_full:
                img_path, full_box, full_crop = result.image_path, result.image_box, result.crop_px
            else:
                img_path, full_box, full_crop = _compose_raster(result)
        except Exception as e:
            ctx.dialogs.warning(tr("coaster.title"), str(e))
            return False
        # compose_piece_raster has already applied the tones; on the source image, they are applied here.
        tone_b = result.brightness if already_full else 0
        tone_c = result.contrast if already_full else 0
        raster_for = piece_images(ctx, img_path, full_crop, full_box, choice.engrave_layer,
                                  algo=raster_algo(choice), brightness=tone_b, contrast=tone_c)
        if raster_for is None:
            return False
    objects = coaster_to_objects(result, cut_layer_id=choice.cut_layer, engrave_layer_id=choice.engrave_layer,
                                 offset_x_mm=GENERATOR_OFFSET_MM, offset_y_mm=GENERATOR_OFFSET_MM,
                                 raster_for=raster_for)
    if not objects or not ctx.import_objects(objects):
        return False
    ctx.dialogs.notify(done_text(result))
    return True


def done_text(result):
    """"6 coasters added to the editor (274 × 182 mm)."

    Args:
        result: placed `CoasterResult`.

    Returns:
        The translated message with the number of coasters and the size in mm.
    """
    return tr("coaster.done_count").format(n=len(result.pieces) or 1, w=f"{result.width:.0f}",
                                           h=f"{result.height:.0f}")


def _compose_raster(result):
    """Raster image of the coaster (coaster_image.compose_piece_raster, same rendering as the preview), saved in a
    temporary file: (path, box in mm, crop in pixels).

    Args:
        result: `CoasterResult` with an image to engrave.

    Returns:
        The tuple (path of the temporary PNG, (0, 0, width, height) in mm, (0, 0, width, height) in
        pixels).

    Raises:
        RuntimeError: the image cannot be read.
    """
    from laser_studio.plugin_api import sheet_raster

    from .image import compose_piece_raster

    composed = compose_piece_raster(result)
    if composed is None:
        raise RuntimeError(tr("coaster.err.image_unreadable"))
    img, w_mm, h_mm = composed
    path = sheet_raster.save_temp(img, "dessous_raster.png", prefix="lsp_coaster_")
    width, height = img.size
    return path, (0.0, 0.0, float(w_mm), float(h_mm)), (0, 0, width, height)


def coaster_to_objects(result, cut_layer_id, engrave_layer_id, offset_x_mm=10.0, offset_y_mm=10.0, raster_for=None):
    """Coaster -> vector objects (cut + text/art engraving).

    A simple result or a board (`pieces`: one object per placed copy). `raster_for(res, offset_x, offset_y)`:
    raster image of a part (RasterObject) or None, linked to its part in a group.

    Args:
        result: `CoasterResult`: single, batch or board.
        cut_layer_id: cutting layer.
        engrave_layer_id: engraving layer.
        offset_x_mm: shift along X in mm.
        offset_y_mm: shift along Y in mm.
        raster_for: function (part, offset_x, offset_y) giving a `RasterObject` or None; None for no
            raster image.

    Returns:
        The list of editor objects.
    """
    objects = []

    def _add_merged(contours, tag, ox, oy):
        objs = [o for o in (path_object(c, True, tag, engrave_layer_id, ox, oy) for c in contours) if o is not None]
        if objs:
            merged = merge_path_objects(objs, tag)
            objects.append(merged if merged is not None else objs[0])

    def _emit_one(res, ox, oy):
        start = len(objects)
        if res.text_contours:
            _add_merged(res.text_contours, "coaster:text", ox, oy)
        if res.art_contours:
            _add_merged(res.art_contours, "coaster:art", ox, oy)
        if res.base_contours:
            obj = compound_path_object(res.base_contours, "coaster:plate", cut_layer_id, ox, oy)
            if obj is not None:
                objects.append(obj)
        if raster_for is not None:
            group_piece_image(objects, start, raster_for(res, ox, oy))

    for res in result.pieces or [result]:
        _emit_one(res, offset_x_mm, offset_y_mm)
    return objects
