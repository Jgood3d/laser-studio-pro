"""Name or image keychain: arguments of the window and making of the parts (alone or as a board)."""
import copy
import dataclasses
import os
import threading
from collections import OrderedDict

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
    # Position du job actuelle : sans elle (None), la fenêtre n'affiche pas le champ. La feuille : celle où la
    # planche sera rangée, montrée telle quelle dans l'aperçu.
    return ctx.layers, saved, ctx.job_offset(), ctx.sheet_default()


def for_value(params, value):
    """The common settings `params` applied to one row of the list: its name, or its file in image mode.

    Args:
        params: common `KeychainParams`.
        value: name, or image path when `params.image` is set.

    Returns:
        A copy of `params` for this row.
    """
    single = copy.copy(params)
    if params.image is not None:
        single.image = dataclasses.replace(params.image, image_path=value)
    else:
        single.text = value
    return single


# Porte-clés déjà calculés pour un prénom (clé : prénom + réglages communs + police) : changer un prénom de la liste
# ne recalcule que lui. Pas les images : leur fichier peut changer sous le même nom (image.py a son propre cache).
_NAME_CACHE = OrderedDict()
_NAME_CACHE_MAX = 300          # au-delà des MAX_COPIES (200) de la planche
_NAME_LOCK = threading.Lock()  # fil de l'aperçu et fil de l'interface


def clear_cache():
    """Forget the kept keychains (window closed)."""
    with _NAME_LOCK:
        _NAME_CACHE.clear()


def _keychain(params, font):
    from . import generator as keychain_generator
    if params.image is not None:
        return keychain_generator.build_keychain(params, *font)
    key = repr(vars(params)), tuple(font)
    with _NAME_LOCK:
        if key in _NAME_CACHE:
            _NAME_CACHE.move_to_end(key)
            return _NAME_CACHE[key]
    result = keychain_generator.build_keychain(params, *font)   # hors du verrou : peut durer
    with _NAME_LOCK:
        _NAME_CACHE[key] = result
        while len(_NAME_CACHE) > _NAME_CACHE_MAX:
            _NAME_CACHE.popitem(last=False)
    return result


def sheet_entries(params, font, rows):
    """Models of the board (sheet.SheetEntry): one keychain per row `rows` [(value, copies)], with the common
    settings. Raises KeychainError if a row is impossible.

    Args:
        params: common `KeychainParams`.
        font: (family, bold, italic).
        rows: list of (value, copies).

    Returns:
        The list of `SheetEntry`.

    Raises:
        KeychainError: a row cannot be made.
    """
    from . import sheet as keychain_sheet

    return [keychain_sheet.SheetEntry(os.path.basename(value) if params.image is not None else value,
                                      _keychain(for_value(params, value), font), copies)
            for value, copies in rows]


def plan_sheet(params, font, rows, sheet_w, sheet_h, gap):
    """Board of the rows `rows`, arranged on the sheet. Also raises sheet.SheetError (impossible board).

    Args:
        params: common `KeychainParams`.
        font: (family, bold, italic).
        rows: list of (value, copies).
        sheet_w: sheet width in mm.
        sheet_h: sheet height in mm.
        gap: space between parts in mm.

    Returns:
        The `SheetPlan`.

    Raises:
        SheetError: the board is impossible.
    """
    from . import sheet as keychain_sheet
    return keychain_sheet.build_sheet(sheet_entries(params, font, rows), sheet_w, sheet_h, gap)


def build(ctx, choice):
    """The cut base and the engraving. With a board (`choice.sheet_entries`: one keychain per row of the list,
    copies included), all are arranged together on the sheet.

    Args:
        ctx: `ToolContext` of the editor.
        choice: choice of the window: `params`, `font`, layers, `sheet_entries` (board, or None) and
            `result` (preview, or None).
    """
    from . import generator as keychain_generator   # à la première utilisation (polices)

    entries = getattr(choice, "sheet_entries", None)
    if entries:
        _sheet_place(ctx, entries, choice)
        return
    try:
        family, bold, italic = choice.font
        result = getattr(choice, "result", None) or keychain_generator.build_keychain(
            choice.params, family, bold, italic)
    except keychain_generator.KeychainError as e:
        ctx.dialogs.warning(tr("keychain.title"), generator_error_text("keychain", e))
        return
    place_at_job_offset(ctx, choice, lambda: place(ctx, result, choice))


def _sheet_place(ctx, entries, choice):
    """Arrange all the models of the board on the sheet (nesting) and place them: cuts, vector engravings and, if
    there are raster images, one image linked to each part. The board of the preview (`choice.plan`), if it is up
    to date, is placed as is, without arranging again.

    Args:
        ctx: `ToolContext` of the editor.
        entries: list of `SheetEntry` of the board.
        choice: choice of the window: `plan` (board of the preview or None) and `gap`.
    """
    from . import sheet as keychain_sheet

    sheet_w, sheet_h = ctx.sheet_default()
    plan = getattr(choice, "plan", None)
    try:
        with ctx.busy():
            if plan is None:
                plan = keychain_sheet.build_sheet(entries, sheet_w, sheet_h,
                                                  float(getattr(choice, "gap", keychain_sheet.DEFAULT_GAP_MM)))
            keychain_sheet.save_image(plan)
    except keychain_sheet.SheetError as e:
        ctx.dialogs.warning(tr("keychain.title"), tr(f"keychain.sheet.err.{e.code}").format(**e.info))
        return
    if not place_at_job_offset(ctx, choice, lambda: place(ctx, plan.result, choice)):
        return
    if plan.unplaced:
        ctx.dialogs.warning(tr("keychain.title"), tr("keychain.sheet.unplaced").format(
            n=len(plan.unplaced), w=sheet_w, h=sheet_h, names=", ".join(sorted(set(plan.unplaced)))))


def place(ctx, result, choice):
    """Place the made keychain: raster image, vector objects, final message. False if nothing was placed (image
    refused, placement window cancelled).

    Args:
        ctx: `ToolContext` of the editor.
        result: `KeychainResult`: single, batch or board.
        choice: choice of the window, for its layers.

    Returns:
        True if the objects are imported.
    """
    raster_for = None
    if getattr(result, "engrave", "") == "raster" and getattr(result, "image_box", None):
        # Chaque pièce (porte-clés seul, de lot ou de planche) porte son image : elle la suit partout.
        raster_for = piece_images(ctx, result.image_path, result.crop_px, result.image_box, choice.engrave_layer,
                                  algo=raster_algo(choice), brightness=getattr(result, "brightness", 0),
                                  contrast=getattr(result, "contrast", 0))
        if raster_for is None:
            return False
    objects = keychain_to_objects(result, cut_layer_id=choice.cut_layer, engrave_layer_id=choice.engrave_layer,
                                  offset_x_mm=GENERATOR_OFFSET_MM, offset_y_mm=GENERATOR_OFFSET_MM,
                                  raster_for=raster_for)
    if not objects or not ctx.import_objects(objects):
        return False
    if getattr(result, "glue_letters", False):
        done_key = "keychain.done_glue"
    elif getattr(result, "two_layers", False):
        done_key = "keychain.done_two_layers"
    else:
        done_key = "keychain.done"
    ctx.dialogs.notify(tr(done_key).format(w=result.width, h=result.height))
    return True


def keychain_to_objects(result, cut_layer_id, engrave_layer_id, offset_x_mm=10.0, offset_y_mm=10.0, raster_for=None):
    """Keychain -> vector objects.

    Classic mode:
      - hole + outer contour of the base on `cut_layer_id`
      - text (fill) on `engrave_layer_id`

    2 layer mode (two keychains side by side per name):
      - LEFT (back): cut base + name contour as engraving (guide)
      - RIGHT (top): cut base + solid letters as cut

    Glued letters mode (two parts side by side per name):
      - LEFT: cut base + engraved name (fill): the placement mark
      - RIGHT: the letters alone, as cut, to glue on the engraving

    In batch mode (several names), each name is treated as an independent part so that automatic nesting groups
    them correctly.

    `raster_for(res, offset_x, offset_y)`: raster image of a part (RasterObject) or None; it is linked to its
    plate in a group (see plugin_api.group_piece_image).

    Args:
        result: `KeychainResult`.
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

    def _add_merged(contours, closed, tag, layer_id, ox, oy):
        if not contours:
            return
        objs = [
            o for o in (path_object(c, closed, tag, layer_id, ox, oy)
                        for c in contours)
            if o is not None
        ]
        if not objs:
            return
        merged = merge_path_objects(objs, tag)
        objects.append(merged if merged is not None else objs[0])

    def _add_base(base_contours, tag_prefix, ox, oy):
        """Outer contour + hole(s) in ONE object (nesting keeps them together)."""
        if not base_contours:
            return
        # Un seul SvgPathObject compound : la plaque et son anneau restent liés
        obj = compound_path_object(
            base_contours, f"{tag_prefix}:plate", cut_layer_id, ox, oy
        )
        if obj is not None:
            objects.append(obj)

    def _emit_one(res, ox, oy):
        """Emit the objects of a single keychain (possibly 2 layers)."""
        start = len(objects)
        two = getattr(res, "two_layers", False)
        if two:
            _add_base(res.base_contours, "keychain:bottom", ox, oy)
            _add_merged(
                getattr(res, "outline_contours", None) or [],
                True, "keychain:glue_guide", engrave_layer_id, ox, oy
            )
            _add_base(getattr(res, "top_base_contours", None) or [], "keychain:top", ox, oy)
            _add_merged(
                getattr(res, "top_text_contours", None) or [],
                True, "keychain:letters", cut_layer_id, ox, oy
            )
        else:
            if res.text_contours:
                _add_merged(res.text_contours, True, "keychain:text", engrave_layer_id, ox, oy)
            _add_base(res.base_contours, "keychain", ox, oy)
            if getattr(res, "glue_letters", False):
                _add_merged(
                    getattr(res, "top_text_contours", None) or [],
                    True, "keychain:letters", cut_layer_id, ox, oy
                )
        if raster_for is not None:
            multi = two or getattr(res, "glue_letters", False)
            group_piece_image(objects, start, raster_for(res, ox, oy), only_plate=multi)

    pieces = getattr(result, "pieces", None) or []
    if pieces:
        # Lot : chaque prénom a déjà ses coordonnées locales ; on applique seulement le décalage global
        for res in pieces:
            _emit_one(res, offset_x_mm, offset_y_mm)
    else:
        # Un seul prénom
        _emit_one(result, offset_x_mm, offset_y_mm)

    return objects
