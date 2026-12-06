"""Boules de Noël : arguments de la fenêtre et fabrication des pièces."""
from laser_studio.plugin_api import (
    GENERATOR_OFFSET_MM, compound_path_object, generator_error_text, merge_path_objects, path_object, tr,
)


def request(ctx, saved):
    # Taille de la feuille de matière : à choisir dans la fenêtre (dernière saisie, sinon le plateau).
    return ctx.layers, saved, ctx.sheet_default()


def build(ctx, choice):
    """Contours soudés (découpe) et prénom gravé ; un prénom par ligne donne une boule par prénom, rangées en
    grille, avec proposition d'imbrication."""
    sheet_w, sheet_h = choice.sheet
    ctx.remember_sheet(sheet_w, sheet_h)        # l'imbrication reprendra cette taille de feuille
    # Importés ici : chargés à la première boule (polices, géométrie).
    from . import batch as ornament_batch
    from . import geometry as ornament_generator
    from .region import build_ornament_parts
    family, bold, italic = choice.font
    built, failed, single_error = [], [], None
    with ctx.busy():                     # une série de boules peut prendre un moment
        for name, params in choice.balls:
            try:
                built.append((name, build_ornament_parts(params, family, bold, italic)))
            except ornament_generator.OrnamentError as e:
                if len(choice.balls) == 1:
                    single_error = e
                    break
                failed.append(name)
    if single_error is not None:
        ctx.dialogs.warning(tr("ornament.title"), generator_error_text("ornament", single_error))
        return
    # Rangement en grille d'après la boîte réelle de chaque boule (découpe + gravure du prénom et du filet).
    boxes = []
    for _name, parts in built:
        box = ornament_batch.contours_bounds(list(parts.cut) + list(parts.name) + list(parts.frame))
        boxes.append(box or (0.0, 0.0, 0.0, 0.0))
    # Colonnes : autant que la largeur du matériau le permet (10 mm de marge de chaque côté).
    widest = max((b[2] - b[0] for b in boxes), default=0.0)
    cols = ornament_batch.columns_for_width(len(boxes), widest, sheet_w - 2 * ornament_batch.SHEET_MARGIN_MM)
    offsets, extent = ornament_batch.grid_offsets(boxes, max_cols=cols)
    objects, ball_count = [], 0
    for (_name, parts), (dx, dy) in zip(built, offsets):
        ox, oy = GENERATOR_OFFSET_MM + dx, GENERATOR_OFFSET_MM + dy
        ball = ornament_to_objects(parts.cut, choice.cut_layer, offset_x_mm=ox, offset_y_mm=oy)
        # Prénom gravé sur la bande : le prénom et le filet vont sur le calque de gravure, au même repère.
        ball += ornament_engrave_to_objects(parts.name, parts.frame, choice.engrave_layer,
                                            offset_x_mm=ox, offset_y_mm=oy)
        if ball:
            objects += ball
            ball_count += 1
    if not objects:
        ctx.dialogs.warning(tr("ornament.title"), tr("ornament.empty"))
        return
    new_items = ctx.import_objects(objects)
    if not new_items:
        return
    if ball_count == 1:
        geometry, contours = built[0][1].geometry, built[0][1].cut
        ctx.dialogs.notify(tr("ornament.done").format(w=geometry.width, h=geometry.height, count=len(contours)))
        return
    message = tr("ornament.done_batch").format(n=ball_count, w=extent[0], h=extent[1])
    if failed:
        message += "\n\n" + tr("ornament.batch_failed").format(names=", ".join(failed))
    if (extent[0] + 2 * ornament_batch.SHEET_MARGIN_MM > sheet_w
            or extent[1] + 2 * ornament_batch.SHEET_MARGIN_MM > sheet_h):
        message += "\n\n" + tr("ornament.batch_overflow").format(w=sheet_w, h=sheet_h)
    message += "\n\n" + tr("ornament.batch_nest_ask")
    if ctx.dialogs.confirm_yes_no(tr("ornament.title"), message):
        # Les boules créées sont sélectionnées : l'imbrication s'ouvre avec « sélection » comme périmètre.
        ctx.nest(new_items)


def ornament_to_objects(contours, layer_id, offset_x_mm=10.0, offset_y_mm=10.0):
    """Boule de Noël -> objets de découpe : le contour extérieur, et UN objet qui regroupe tous les contours
    intérieurs (trou de la ficelle, contreformes des lettres, vides entre les flocons).

    `contours` vient de `region.assemble` : le premier est l'extérieur. Chaque contour y est déjà
    unique (la matière est soudée), donc rien n'est découpé deux fois."""
    if not contours:
        return []
    objects = []
    outline = path_object(contours[0], True, "ornament:outline", layer_id, offset_x_mm, offset_y_mm)
    if outline is not None:
        objects.append(outline)
    inner = [o for o in (path_object(c, True, "ornament:inner", layer_id, offset_x_mm, offset_y_mm)
                         for c in contours[1:]) if o is not None]
    if inner:
        merged = merge_path_objects(inner, "ornament:inner")
        objects.append(merged if merged is not None else inner[0])
    return objects


def ornament_engrave_to_objects(name_contours, frame_contours, layer_id, offset_x_mm=10.0, offset_y_mm=10.0):
    """Boule de Noël, prénom gravé -> objets de gravure : UN objet pour le prénom (ses contreformes y restent des
    trous) et UN pour le filet de la bande. Les contours viennent de `region.assemble_engraving`, dans le
    même repère que ceux de la découpe : la gravure tombe donc exactement sur la bande."""
    objects = []
    for contours, tag in ((name_contours, "ornament:name"), (frame_contours, "ornament:frame")):
        if contours:
            obj = compound_path_object(contours, tag, layer_id, offset_x_mm, offset_y_mm)
            if obj is not None:
                objects.append(obj)
    return objects
