"""Porte-clés prénom ou image : arguments de la fenêtre et fabrication des pièces (seule ou en planche)."""
from laser_studio.plugin_api import (
    GENERATOR_OFFSET_MM, compound_path_object, generator_error_text, group_piece_image, merge_path_objects,
    path_object, piece_images, place_at_job_offset, raster_algo, tr,
)


def request(ctx, saved):
    # Position du job actuelle : sans elle (None), la fenêtre n'affiche pas le champ.
    return ctx.layers, saved, ctx.job_offset()


def build(ctx, choice):
    """La base découpée et la gravure. Avec une planche (`choice.sheet_entries` : les modèles ajoutés dans la
    fenêtre, ou le modèle affiché en plusieurs exemplaires), tous les modèles sont rangés ensemble sur la feuille."""
    from . import generator as keychain_generator   # à la première utilisation (polices)

    entries = getattr(choice, "sheet_entries", None)
    if entries:
        _sheet_place(ctx, entries, choice)
        return
    try:
        family, bold, italic = choice.font
        result = keychain_generator.build_keychain(choice.params, family, bold, italic)
    except keychain_generator.KeychainError as e:
        ctx.dialogs.warning(tr("keychain.title"), generator_error_text("keychain", e))
        return
    place_at_job_offset(ctx, choice, lambda: place(ctx, result, choice))


def _sheet_place(ctx, entries, choice):
    """Range tous les modèles de la planche sur la feuille (imbrication) et les pose : découpes, gravures
    vectorielles et, s'il y a des images raster, une image liée à chaque pièce."""
    from . import sheet as keychain_sheet

    sheet_w, sheet_h = ctx.sheet_default()
    try:
        with ctx.busy():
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
    if plan.image is not None:
        ctx.dialogs.notify(tr("keychain.sheet.raster_note"))


def place(ctx, result, choice):
    """Pose le porte-clés fabriqué : image raster, objets vectoriels, message final. Faux si rien n'a été posé
    (image refusée, fenêtre de placement annulée)."""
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
    """Porte-clés -> objets vectoriels.

    Mode classique :
      - trou + contour extérieur de la base sur `cut_layer_id`
      - texte (remplissage) sur `engrave_layer_id`

    Mode 2 couches (deux porte-clés côte à côte par prénom) :
      - GAUCHE (fond) : base découpe + contour prénom en gravure (guide)
      - DROITE (dessus) : base découpe + lettres solides en découpe

    Mode lettres à coller (deux pièces côte à côte par prénom) :
      - GAUCHE : base découpe + prénom gravé (remplissage) : le repère de placement
      - DROITE : les lettres seules, en découpe, à coller sur la gravure

    En mode lot (plusieurs prénoms), chaque prénom est traité comme une pièce
    indépendante pour que l'imbrication automatique les regroupe correctement.

    `raster_for(res, offset_x, offset_y)` : image raster d'une pièce (RasterObject) ou None ; elle est liée à sa
    plaque dans un groupe (voir plugin_api.group_piece_image).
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
        """Contour extérieur + trou(s) dans UN seul objet (imbrication les garde ensemble)."""
        if not base_contours:
            return
        # Un seul SvgPathObject compound : la plaque et son anneau restent liés
        obj = compound_path_object(
            base_contours, f"{tag_prefix}:plate", cut_layer_id, ox, oy
        )
        if obj is not None:
            objects.append(obj)

    def _emit_one(res, ox, oy):
        """Émet les objets d'un seul porte-clés (éventuellement 2 couches)."""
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
