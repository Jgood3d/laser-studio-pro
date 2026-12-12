"""Puzzle : arguments de la fenêtre et pose des pièces dans l'éditeur."""
from laser_studio.plugin_api import GENERATOR_OFFSET_MM, generator_error_text, merge_path_objects, path_object, tr

from . import geometry


def request(ctx, saved):
    # Cadre de l'image du canevas (sélectionnée, ou la seule) : le puzzle se cale dessus.
    return ctx.layers, ctx.bed_w, ctx.bed_h, saved, ctx.image_frame()


def build(ctx, choice):
    """Les pièces sur le calque de découpe, calées sur l'image s'il y en a une."""
    params = choice.params
    try:
        result = geometry.build_puzzle(params)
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
    # Position choisie dans la fenêtre du puzzle (par défaut calée sur l'image) : gardée, sauf si
    # l'utilisateur le place à côté des objets présents.
    if not ctx.import_objects(objects, keep_position=True):
        return
    ctx.dialogs.notify(tr("puzzle.done").format(
        nx=params.nx, ny=params.ny, w=params.width, h=params.height, count=len(result.pieces)))


def to_objects(result, layer_id, offset_x_mm=10.0, offset_y_mm=10.0):
    """Puzzle -> objets de découpe : le contour extérieur (fermé) et UN objet qui regroupe toutes les arêtes
    internes (tracés ouverts, chacune une seule fois).

    On ne crée surtout pas un contour fermé par pièce : deux pièces voisines partagent leur frontière, le
    laser la découperait deux fois."""
    objects = []
    outline = path_object(result.outline, True, "puzzle:outline", layer_id, offset_x_mm, offset_y_mm) \
        if result.outline else None
    if outline is not None:
        objects.append(outline)
    edges = [e for e in (path_object(points, False, "puzzle:edge", layer_id, offset_x_mm, offset_y_mm)
                         for points in result.edges) if e is not None]
    if edges:
        merged = merge_path_objects(edges, "puzzle:edges")
        objects.append(merged if merged is not None else edges[0])
    return objects
