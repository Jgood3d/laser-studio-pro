"""Bibliothèque : arguments de sa page (catalogue, taille des vignettes) et import du modèle choisi.

Le modèle est lu comme un SVG ordinaire (plugin_api.svg_tree_import) : chaque tracé va sur le calque du rôle de
sa couleur (découpe, gravure, marquage) ; sans calque de ce rôle, sur le calque SVG par défaut.
"""
from laser_studio.plugin_api import get_current_language, raster_algo, tr, ui_preferences

from . import parametric
from .catalog import library_roots, load_catalog

# Clé de UIConfig : taille des vignettes de la bibliothèque (px).
ICON_SIZE_SETTING = "library_icon_size"
ICON_SIZE_DEFAULT = 160


def request(ctx, saved, roots=library_roots):
    """(catégories, taille des vignettes, rappel qui la mémorise, réglages retenus, plateau (l, h) en mm ou None),
    ou None si la bibliothèque est vide (pas de page). `roots()` : dossiers de la bibliothèque, remplaçable
    pour les tests."""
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
    """Vignettes de tous les modèles, calculées d'avance (ToolPlugin.preload, hors du fil de l'interface) : la
    bibliothèque s'ouvre ensuite sans attendre, même quand elle grossit."""
    from .thumbnails import thumbnail   # Qt : chargé ici, pas à la découverte des outils

    for category in load_catalog(roots(), get_current_language()):
        for item in category.items:
            thumbnail(item)


def build(ctx, choice):
    """Importe le modèle choisi (avec ses variantes, ses textes remplacés, ses images et, pour un modèle
    paramétrique, ses dimensions : `choice.params`, absent ou vide = dimensions par défaut). Renvoie les objets
    ajoutés (liste
    vide en cas d'erreur)."""
    from laser_studio.plugin_api import svg_import, svg_tree_import   # Qt : chargé au premier import

    try:
        svg_path = parametric.svg_path(choice.item, getattr(choice, "params", None))
        images = getattr(choice, "images", None)
        objects = svg_tree_import.import_library_svg(svg_path, ctx.layer_for_role, ctx.bed_h,
                                                     variants=choice.variants, texts=choice.texts, images=images,
                                                     raster_algo=raster_algo(choice) if images else "")
    except svg_import.SvgImportError as e:
        ctx.dialogs.error(tr("vector.svg_error_title"), tr("vector.svg_error").format(error=e))
        return []
    if not objects or all(obj.is_ignored() for obj in objects):
        ctx.dialogs.info(tr("vector.svg_empty_title"), tr("vector.svg_empty"))
        return []
    ctx.import_objects(objects)
    return objects
