"""Puzzle : arguments de la fenêtre et fabrication des pièces."""
from laser_studio.i18n import tr
from laser_studio.i18n.errors import generator_error_text
from laser_studio.plugin_api import GENERATOR_OFFSET_MM
from laser_studio.vector import puzzle_generator
from laser_studio.vector.importers import puzzle_to_objects


def request(ctx, saved):
    # Cadre de l'image de « Graver une image » : le puzzle se cale dessus.
    return ctx.layers, ctx.bed_w, ctx.bed_h, saved, ctx.image_frame()


def build(ctx, choice):
    """Les pièces sur le calque de découpe, calées sur l'image s'il y en a une."""
    params = choice.params
    try:
        result = puzzle_generator.build_puzzle(params)
    except puzzle_generator.PuzzleError as e:
        ctx.dialogs.warning(tr("puzzle.title"), generator_error_text("puzzle", e))
        return
    except Exception as e:
        ctx.dialogs.warning(tr("puzzle.error"), str(e))
        return
    objects = puzzle_to_objects(result, choice.cut_layer, offset_x_mm=GENERATOR_OFFSET_MM,
                                offset_y_mm=GENERATOR_OFFSET_MM)
    if not objects:
        ctx.dialogs.warning(tr("puzzle.title"), tr("puzzle.empty"))
        return
    # Position choisie dans la fenêtre du puzzle (par défaut calée sur l'image) : gardée, sauf si
    # l'utilisateur le place à côté des objets présents.
    if not ctx.import_objects(objects, keep_position=True):
        return
    ctx.dialogs.notify(tr("puzzle.done").format(
        nx=params.nx, ny=params.ny, w=params.width, h=params.height, count=len(result.pieces)))
