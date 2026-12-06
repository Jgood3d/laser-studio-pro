"""Porte-clés prénom ou image : arguments de la fenêtre et fabrication des pièces (seule ou en planche)."""
from laser_studio.i18n import tr
from laser_studio.i18n.errors import generator_error_text
from laser_studio.plugin_api import GENERATOR_OFFSET_MM, piece_images, place_at_job_offset, raster_algo
from laser_studio.vector.importers import keychain_to_objects


def request(ctx, saved):
    # Position du job actuelle : sans elle (None), la fenêtre n'affiche pas le champ.
    return ctx.layers, saved, ctx.job_offset()


def build(ctx, choice):
    """La base découpée et la gravure. Avec une planche (`choice.sheet_entries` : les modèles ajoutés dans la
    fenêtre, ou le modèle affiché en plusieurs exemplaires), tous les modèles sont rangés ensemble sur la feuille."""
    from laser_studio.vector import keychain_generator   # à la première utilisation (polices)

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
    from laser_studio.vector import keychain_sheet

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
