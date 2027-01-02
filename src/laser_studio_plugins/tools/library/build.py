"""Library: arguments of its page (catalogue, thumbnail size) and import of the chosen model.

The model is read like an ordinary SVG (plugin_api.svg_tree_import): each path goes onto the layer of the role of
its colour (cut, engrave, mark); without a layer of that role, onto the default SVG layer.
"""
from laser_studio.plugin_api import get_current_language, raster_algo, tr, ui_preferences

from . import parametric
from .catalog import library_roots, load_catalog
from .drawing import DrawingError

# UIConfig key: size of the library thumbnails (px).
ICON_SIZE_SETTING = "library_icon_size"
ICON_SIZE_DEFAULT = 160


def drawing_message(error):
    """Why the description of a model (drawing.json) cannot be used, in the language of the interface.

    Args:
        error: `DrawingError`.

    Returns:
        The translated text. Its detail comes from the model: no tag, a label would show it as formatted text.
    """
    detail = error.detail.replace("<", "‹").replace(">", "›")
    return tr(f"library.drawing.err.{error.code}").format(detail=detail)


def request(ctx, saved, roots=library_roots):
    """(categories, thumbnail size, callback which stores it, kept settings, bed (w, h) in mm or None), or None if
    the library is empty (no page). `roots()`: folders of the library, replaceable for tests.

    Args:
        ctx: `ToolContext` of the editor, or None.
        saved: settings kept from the last time, or None.
        roots: function giving the folders of the library.

    Returns:
        The arguments of the window: (categories, thumbnail size in px, callback storing it, saved, (bed
        width, bed height) in mm or None), or None if the library is empty.
    """
    categories = load_catalog(roots(), get_current_language())
    if not categories:
        return None
    try:
        icon_size = ui_preferences().get_int(ICON_SIZE_SETTING, ICON_SIZE_DEFAULT)
    except (TypeError, ValueError):
        icon_size = ICON_SIZE_DEFAULT
    bed = (ctx.bed_w, ctx.bed_h) if ctx is not None else None
    return categories, icon_size, lambda size: ui_preferences().set(ICON_SIZE_SETTING, size), saved, bed


def preload(roots=library_roots):
    """Thumbnails of all models, computed in advance (ToolPlugin.preload, off the interface thread): the library
    then opens without waiting, even when it grows. A generator: the application can stop between two models.

    Args:
        roots: function giving the folders of the library.

    Yields:
        None after each thumbnail.
    """
    from .thumbnails import thumbnail   # Qt: loaded here, not at tool discovery

    for category in load_catalog(roots(), get_current_language()):
        for item in category.items:
            thumbnail(item)
            yield


def build(ctx, choice):
    """Import the chosen model (with its variants, its replaced texts, its images and, for a parametric model, its
    dimensions: `choice.params`, absent or empty = default dimensions). Returns the added objects (empty list on
    error).

    Args:
        ctx: `ToolContext` of the editor.
        choice: choice of the window: `item`, `variants`, `texts`, `images` and `params`.

    Returns:
        The added objects, empty on error or for a model which asks for a more recent application or is wrong.
    """
    from laser_studio.plugin_api import svg_import, svg_tree_import   # Qt: loaded at the first import

    if choice.item.blocked:               # already blocked by the window
        ctx.dialogs.info(choice.item.title, tr(f"library.{choice.item.blocked}"))
        return []
    try:
        svg_path = parametric.svg_path(choice.item, getattr(choice, "params", None))
        images = getattr(choice, "images", None)
        objects = svg_tree_import.import_library_svg(svg_path, ctx.layer_for_role, ctx.bed_h,
                                                     variants=choice.variants, texts=choice.texts, images=images,
                                                     raster_algo=raster_algo(choice) if images else "")
    except DrawingError as e:
        ctx.dialogs.error(choice.item.title, drawing_message(e))
        return []
    except svg_import.SvgImportError as e:
        ctx.dialogs.error(tr("vector.svg_error_title"), tr("vector.svg_error").format(error=e))
        return []
    if not objects or all(obj.is_ignored() for obj in objects):
        ctx.dialogs.info(tr("vector.svg_empty_title"), tr("vector.svg_empty"))
        return []
    ctx.import_objects(objects)
    return objects
