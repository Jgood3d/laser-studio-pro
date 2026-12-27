"""Christmas baubles: arguments of the window and making of the parts."""
from laser_studio.plugin_api import (
    GENERATOR_OFFSET_MM, compound_path_object, format_numbers, generator_error_text, merge_path_objects, path_object,
    tr,
)


def request(ctx, saved):
    """Arguments of the window: layers, saved settings and sheet size.

    Args:
        ctx: `ToolContext` of the editor.
        saved: settings remembered from the last window, or None.

    Returns:
        The arguments of the window: (layers, saved, default sheet size).
    """
    # Size of the material sheet: to choose in the window (last entry, otherwise the bed).
    return ctx.layers, saved, ctx.sheet_default()


def warning_text(code, values):
    """Translated text of a bauble warning (`region.warnings_for`): key `ornament.warn.<code>`.

    Args:
        code: warning code, without prefix.
        values: values of the message.

    Returns:
        The translated text.
    """
    return format_numbers(tr(f"ornament.warn.{code}"), **values)


def build(ctx, choice):
    """One bauble per name: welded contour and inner ones (cut), engraved name and rule, gathered in ONE group per
    bauble. A series is arranged as a grid on sheets of the size of the material; if it takes more than one, the
    baubles are selected and the notification offers nesting.

    Args:
        ctx: `ToolContext` of the editor.
        choice: choice of the window: `balls` (list of (name, params)), `font`, `sheet` (width, height)
            in mm and layers.
    """
    sheet_w, sheet_h = choice.sheet
    ctx.remember_sheet(sheet_w, sheet_h)        # nesting will reuse this sheet size
    # Imported here: loaded at the first ornament (fonts, geometry). Ornaments already computed by the page (preview,
    # series list) are taken from the cache: placing does not redo the computation.
    from laser_studio.plugin_api import vector_objects

    from . import batch as ornament_batch
    from . import geometry as ornament_geometry
    from .region import cached_parts
    family, bold, italic = choice.font
    built, failed = [], []
    with ctx.busy():                     # a series of ornaments may take a while
        for name, params in choice.balls:
            try:
                built.append((name, cached_parts(params, family, bold, italic)))
            except ornament_geometry.OrnamentError as e:
                if len(choice.balls) == 1:
                    ctx.dialogs.warning(tr("ornament.title"), generator_error_text("ornament", e))
                    return
                failed.append(name)
    built = [(name, parts) for name, parts in built if parts.cut]
    if not built:
        ctx.dialogs.warning(tr("ornament.title"), tr("ornament.empty"))
        return
    # Arrangement according to the actual box of each ornament (cut + engraving of the name and the fillet).
    boxes = [ornament_batch.contours_bounds(list(p.cut) + list(p.name) + list(p.frame)) for _n, p in built]
    offsets, sheets = ornament_batch.layout(boxes, sheet_w, sheet_h)
    groups = []
    for (name, parts), (dx, dy) in zip(built, offsets):
        ox, oy = GENERATOR_OFFSET_MM + dx, GENERATOR_OFFSET_MM + dy
        ball = ornament_to_objects(parts.cut, choice.cut_layer, offset_x_mm=ox, offset_y_mm=oy)
        # Name engraved on the band: the name and the fillet go on the engraving layer, at the same reference point.
        ball += ornament_engrave_to_objects(parts.name, parts.frame, choice.engrave_layer,
                                            offset_x_mm=ox, offset_y_mm=oy)
        if ball:
            # One ornament = one group: it moves with one click; the cut first (layer and outline of the group).
            groups.append(vector_objects.GroupObject(ball, name=name))
    new_items = ctx.import_objects(groups)
    if not new_items:
        return
    cell_w = max(b[2] - b[0] for b in boxes)
    cell_h = max(b[3] - b[1] for b in boxes)
    overflow = sheets > 1 or not ornament_batch.fits(cell_w, cell_h, sheet_w, sheet_h)
    engraved = any(p.name or p.frame for _n, p in built)
    if len(groups) == 1:
        geometry = built[0][1].geometry
        message = format_numbers(tr("ornament.done_engraved" if engraved else "ornament.done"),
                                 w=float(geometry.width), h=float(geometry.height))
        notes = [warning_text(code, values) for code, values in built[0][1].warnings]
    else:
        message = format_numbers(tr("ornament.done_batch_engraved" if engraved else "ornament.done_batch"),
                                 n=len(groups), sheets=sheets, w=float(sheet_w), h=float(sheet_h))
        notes = []
        warned = [name for name, parts in built if parts.warnings]
        if warned:
            notes.append(tr("ornament.batch_warned").format(names=", ".join(warned)))
    if failed:
        notes.append(tr("ornament.batch_failed").format(names=", ".join(failed)))
    if overflow and not getattr(ctx, "spread", False):
        # Larger than the sheet: import still happens; the ornaments are selected, ready for nesting.
        ctx.select(new_items)
        notes.append(format_numbers(tr("ornament.batch_nest"), w=float(sheet_w), h=float(sheet_h)))
    ctx.dialogs.notify(" ".join([message] + notes))


def ornament_to_objects(contours, layer_id, offset_x_mm=10.0, offset_y_mm=10.0):
    """Christmas bauble -> cutting objects: the outer contour, and ONE object which gathers all the inner contours
    (string hole, letter counters, voids between the flakes).

    `contours` comes from `region.assemble`: the first is the outer one. Each contour is already unique there
    (the material is welded), so nothing is cut twice.

    Args:
        contours: cut contours from `region.assemble`, the outer one first.
        layer_id: cutting layer.
        offset_x_mm: shift along X in mm.
        offset_y_mm: shift along Y in mm.

    Returns:
        The list of editor objects, empty without contour.
    """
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
    """Christmas bauble, engraved name -> engraving objects: ONE object for the name (its counters stay holes) and
    ONE for the rule of the band. The contours come from `region.assemble_engraving`, in the same reference as
    those of the cut: the engraving therefore falls exactly on the band.

    Args:
        name_contours: engraved contours of the name.
        frame_contours: contours of the rule.
        layer_id: engraving layer.
        offset_x_mm: shift along X in mm.
        offset_y_mm: shift along Y in mm.

    Returns:
        The list of editor objects, possibly empty.
    """
    objects = []
    for contours, tag in ((name_contours, "ornament:name"), (frame_contours, "ornament:frame")):
        if contours:
            obj = compound_path_object(contours, tag, layer_id, offset_x_mm, offset_y_mm)
            if obj is not None:
                objects.append(obj)
    return objects
