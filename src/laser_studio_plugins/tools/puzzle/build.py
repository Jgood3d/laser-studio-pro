"""Puzzle: arguments of the window and placement of the pieces in the editor."""
from laser_studio.plugin_api import GENERATOR_OFFSET_MM, compound_path_object, generator_error_text, path_object, tr

from . import geometry


def request(ctx, saved):
    """Arguments of the window: layers, bed, saved settings and the canvas image if any.

    Args:
        ctx: `ToolContext` of the editor.
        saved: settings remembered from the last window, or None.

    Returns:
        The arguments of `PuzzleGeneratorDialog`: (layers, bed width in mm, bed height in mm, saved,
        image frame (x, y, width, height) in mm or None, `ctx.image_picture` or None without image).
    """
    # Frame of the canvas image (selected, or the only one): the puzzle aligns on it. The image itself is only
    # copied if the preview shows it (the function, not the image: the generators window opens every page).
    frame = ctx.image_frame()
    return ctx.layers, ctx.bed_w, ctx.bed_h, saved, frame, ctx.image_picture if frame else None


def build(ctx, choice):
    """The pieces on the cutting layer, fitted to the image if there is one; with the photo chosen in the window,
    that image too.

    Args:
        ctx: `ToolContext` of the editor.
        choice: choice of the window: `params`, `cut_layer`, `result` (puzzle of the preview or None)
            and `image_path` (photo to place under the cut, or None).
    """
    params = choice.params
    try:
        # The preview's puzzle, already computed; otherwise the same one, rebuilt (closed pieces are not needed here)
        result = getattr(choice, "result", None) or geometry.build_puzzle(params, with_pieces=False)
    except geometry.PuzzleError as e:
        ctx.dialogs.warning(tr("puzzle.title"), generator_error_text("puzzle", e))
        return
    except Exception as e:
        ctx.dialogs.warning(tr("puzzle.error"), str(e))
        return
    objects = to_objects(result, choice.cut_layer, GENERATOR_OFFSET_MM, GENERATOR_OFFSET_MM)
    if not objects:
        ctx.dialogs.warning(tr("puzzle.title"), tr("puzzle.empty"))
        return
    image_path = getattr(choice, "image_path", None)
    if image_path:
        # Photo chosen in the window: an image object like the image import, at (0, 0) as in the preview,
        # under the cut. Both are placed at once (a single undo step) and positioned together like
        # an imported image.
        raster = ctx.image_object(image_path)
        if raster is None:
            return
        objects.insert(0, raster)
    # Without a photo: position chosen in the puzzle window (by default aligned on the canvas image) kept,
    # unless the user places it next to the objects present. Never spread over plates: the photo and its cut
    # stay together, as in Stencil Studio.
    if not ctx.import_objects(objects, keep_position=not image_path, plates=False):
        return
    ctx.dialogs.notify(tr("puzzle.done").format(
        nx=params.nx, ny=params.ny, w=params.width, h=params.height, count=params.nx * params.ny))


def to_objects(result, layer_id, offset_x_mm=10.0, offset_y_mm=10.0):
    """Puzzle -> cutting objects: the outer contour (closed) and ONE object which gathers all the inner edges (open
    paths, each only once).

    Above all, no closed contour is created per piece: two neighbouring pieces share their border, the laser
    would cut it twice.

    Args:
        result: computed `PuzzleResult`.
        layer_id: cutting layer of the objects.
        offset_x_mm: shift along X in mm.
        offset_y_mm: shift along Y in mm.

    Returns:
        The list of editor objects (outline, then inner edges), without those that are empty.
    """
    objects = []
    outline = path_object(result.outline, True, "puzzle:outline", layer_id, offset_x_mm, offset_y_mm) \
        if result.outline else None
    if outline is not None:
        objects.append(outline)
    # All the edges in a single path built at once (1.6 to 1.8 times faster than one object per edge
    # merged afterwards).
    edges = compound_path_object(result.edges, "puzzle:edges", layer_id, offset_x_mm, offset_y_mm, closed=False) \
        if result.edges else None
    if edges is not None:
        objects.append(edges)
    return objects
