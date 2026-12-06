"""Dessous de verre : arguments de la fenêtre et fabrication des pièces (seule, en lot ou en planche)."""
from laser_studio.plugin_api import (
    GENERATOR_OFFSET_MM, compound_path_object, generator_error_text, group_piece_image, merge_path_objects,
    path_object, piece_images, place_at_job_offset, raster_algo, tr,
)


def request(ctx, saved):
    # Position du job actuelle : sans elle (None), la fenêtre n'affiche pas le champ.
    return ctx.layers, saved, ctx.job_offset()


def build(ctx, choice):
    """Texte, image ou les deux. Avec `choice.sheet_entries`, planche multi-modèles."""
    from . import generator as coaster_generator   # à la première utilisation (polices)

    entries = getattr(choice, "sheet_entries", None)
    if entries:
        _sheet_place(ctx, entries, choice)
        return
    try:
        family, bold, italic = choice.font
        result = coaster_generator.build_coaster(choice.params, family, bold, italic)
    except coaster_generator.CoasterError as e:
        ctx.dialogs.warning(tr("coaster.title"), generator_error_text("coaster", e))
        return
    _place_with_warnings(ctx, result, choice)


def _place_with_warnings(ctx, result, choice):
    """Pose à la position du job choisie, puis avertissements non bloquants (texte qui dépasse, vectorisation
    échouée…)."""
    placed = place_at_job_offset(ctx, choice, lambda: place(ctx, result, choice))
    if placed:
        from .generator import collect_warnings, warning_text

        warnings = collect_warnings(result)
        if warnings:
            ctx.dialogs.warning(tr("coaster.title"), "\n".join(warning_text(w) for w in warnings))
    return placed


def _sheet_place(ctx, entries, choice):
    """Planche de dessous de verre : imbrication + pose (raster composite éventuel)."""
    from . import sheet as coaster_sheet

    sheet_w, sheet_h = ctx.sheet_default()
    try:
        with ctx.busy():
            plan = coaster_sheet.build_sheet(entries, sheet_w, sheet_h,
                                             float(getattr(choice, "gap", coaster_sheet.DEFAULT_GAP_MM)))
            coaster_sheet.save_image(plan)
    except coaster_sheet.SheetError as e:
        ctx.dialogs.warning(tr("coaster.title"), tr(f"coaster.sheet.err.{e.code}").format(**e.info))
        return
    if not _place_with_warnings(ctx, plan.result, choice):
        return
    if plan.unplaced:
        ctx.dialogs.warning(tr("coaster.title"), tr("coaster.sheet.unplaced").format(
            n=len(plan.unplaced), w=sheet_w, h=sheet_h, names=", ".join(sorted(set(plan.unplaced)))))
    if plan.image is not None:
        ctx.dialogs.notify(tr("coaster.sheet.raster_note"))


def _at_origin(res):
    """Copie de la pièce `res` ramenée à l'origine (coin bas-gauche de sa découpe), pour l'imbrication."""
    from .generator import CoasterResult

    xs = [x for poly in (res.base_contours or []) for x, _ in poly]
    ys = [y for poly in (res.base_contours or []) for _, y in poly]
    if not xs:
        return res
    mx, my = min(xs), min(ys)

    def shifted(polys):
        return [[(x - mx, y - my) for x, y in poly] for poly in (polys or [])]

    box = getattr(res, "image_box", None)
    return CoasterResult(
        base_contours=shifted(res.base_contours),
        text_contours=shifted(res.text_contours),
        art_contours=shifted(getattr(res, "art_contours", None)),
        width=res.width, height=res.height,
        image_box=(box[0] - mx, box[1] - my, box[2], box[3]) if box else None,
        crop_px=getattr(res, "crop_px", (0, 0, 0, 0)),
        image_path=getattr(res, "image_path", ""),
        engrave=getattr(res, "engrave", "none"),
        warnings=list(getattr(res, "warnings", None) or []),
    )


def place(ctx, result, choice):
    """Pose découpe + gravures ; image raster liée à chaque pièce, comme pour le porte-clés."""
    pieces = getattr(result, "pieces", None) or []
    unplaced = []
    sheet_w = sheet_h = 0.0
    # Lot (un dessous par prénom) : rangé comme une planche, donc écart et plateau respectés, et raster
    # assemblé en une seule image. Une planche déjà rangée (`is_sheet`) ne l'est pas une 2e fois.
    if pieces and not getattr(result, "is_sheet", False):
        from .sheet import SheetEntry, SheetError, build_sheet, save_image

        sheet_w, sheet_h = ctx.sheet_default()
        entries = [SheetEntry(f"#{i + 1}", _at_origin(piece), 1) for i, piece in enumerate(pieces)]
        try:
            with ctx.busy():
                plan = build_sheet(entries, sheet_w, sheet_h, float(getattr(choice, "gap", 2.0)))
                save_image(plan)
            result = plan.result
            unplaced = plan.unplaced
        except SheetError as e:
            ctx.dialogs.warning(tr("coaster.title"), tr(f"coaster.sheet.err.{e.code}").format(**e.info))
            return False

    raster_for = None
    if getattr(result, "engrave", "") == "raster" and getattr(result, "image_box", None) and \
            getattr(result, "image_path", ""):
        # Image plein format de la pièce (ou de la planche) : logo placé dans image_box, hors découpe blanchi.
        # Chaque pièce en reçoit sa part, liée à elle.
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
        # compose_piece_raster a déjà appliqué les tons ; sur l'image source, on les applique ici.
        tone_b = getattr(result, "brightness", 0) if already_full else 0
        tone_c = getattr(result, "contrast", 0) if already_full else 0
        raster_for = piece_images(ctx, img_path, full_crop, full_box, choice.engrave_layer,
                                  algo=raster_algo(choice), brightness=tone_b, contrast=tone_c)
        if raster_for is None:
            return False
    objects = coaster_to_objects(result, cut_layer_id=choice.cut_layer, engrave_layer_id=choice.engrave_layer,
                                 offset_x_mm=GENERATOR_OFFSET_MM, offset_y_mm=GENERATOR_OFFSET_MM,
                                 raster_for=raster_for)
    if not objects or not ctx.import_objects(objects):
        return False
    ctx.dialogs.notify(tr("coaster.done"))
    if unplaced:
        ctx.dialogs.warning(tr("coaster.title"), tr("coaster.sheet.unplaced").format(
            n=len(unplaced), w=sheet_w, h=sheet_h, names=", ".join(sorted(set(unplaced)))))
    return True


def _compose_raster(result):
    """Image raster du dessous (coaster_image.compose_piece_raster, même rendu que l'aperçu), enregistrée dans un
    fichier temporaire : (chemin, cadre en mm, recadrage en pixels)."""
    import tempfile

    from .image import compose_piece_raster
    from .sheet import register_temp

    composed = compose_piece_raster(result)
    if composed is None:
        raise RuntimeError("impossible de composer l'image raster du dessous")
    img, w_mm, h_mm = composed
    with tempfile.NamedTemporaryFile(suffix="_coaster_raster.png", delete=False) as tmp:
        path = tmp.name
    register_temp(path)
    img.save(path)
    width, height = img.size
    return path, (0.0, 0.0, float(w_mm), float(h_mm)), (0, 0, width, height)


def coaster_to_objects(result, cut_layer_id, engrave_layer_id, offset_x_mm=10.0, offset_y_mm=10.0, raster_for=None):
    """Dessous de verre -> objets vectoriels (découpe + gravure texte/art).

    Un résultat simple ou une planche (`pieces` : un objet par exemplaire posé). `raster_for(res, offset_x,
    offset_y)` : image raster d'une pièce (RasterObject) ou None, liée à sa pièce dans un groupe.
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
        if not base_contours:
            return
        obj = compound_path_object(
            base_contours, f"{tag_prefix}:plate", cut_layer_id, ox, oy
        )
        if obj is not None:
            objects.append(obj)

    def _emit_one(res, ox, oy):
        start = len(objects)
        if getattr(res, "text_contours", None):
            _add_merged(res.text_contours, True, "coaster:text", engrave_layer_id, ox, oy)
        if getattr(res, "art_contours", None):
            _add_merged(res.art_contours, True, "coaster:art", engrave_layer_id, ox, oy)
        _add_base(res.base_contours, "coaster", ox, oy)
        if raster_for is not None:
            group_piece_image(objects, start, raster_for(res, ox, oy))

    pieces = getattr(result, "pieces", None) or []
    if pieces:
        for res in pieces:
            _emit_one(res, offset_x_mm, offset_y_mm)
    else:
        _emit_one(result, offset_x_mm, offset_y_mm)
    return objects
