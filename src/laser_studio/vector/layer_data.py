"""Objects of the vector editor -> polygons in mm grouped by layer, for G-Code generation (gcode/vector.py). To call
in the interface thread: the result holds no Qt object any more.
"""
import numpy as np
from PyQt6.QtGui import QTransform

from laser_studio.models.layers import ENGRAVE_MODE, LayersModel

# Ancien nom du modèle des calques (models/layers.py).


def _optimize_polygon_order(polygons):
    """Reorder a list of polygons by nearest neighbour (greedy) starting from the first path: at each step, chooses
    the remaining polygon whose starting point is closest to the last point of the previous path. NEVER changes
    the geometry itself, only the order of travel — reduces the G0 moves between the paths of a same layer
    (Cutting/Marking), which otherwise followed the creation/import order of the objects, often far from optimal.

    Capped in practice by the caller (see extract_vector_layer_data): greedy O(n²) algorithm, called in the Qt
    main thread (distances are computed all at once).

    Args:
        polygons: lists of points.

    Returns:
        The reordered list.
    """
    if len(polygons) < 2:
        return polygons
    starts = np.array([poly[0] for poly in polygons], dtype=np.float64)
    ordered = [polygons[0]]
    starts[0] = np.inf                        # déjà placé
    for _ in range(len(polygons) - 1):
        # À distance égale, argmin garde le premier : l'ordre du dessin.
        best = int(((starts - ordered[-1][-1]) ** 2).sum(axis=1).argmin())
        ordered.append(polygons[best])
        starts[best] = np.inf
    return ordered


# Au-delà de ce nombre de tracés dans un même calque, l'optimisation
# glouton (O(n²)) est sautée pour ce calque — évite de bloquer l'UI
# plusieurs secondes sur un design très complexe (des milliers d'objets),
# puisque extract_vector_layer_data s'exécute dans le thread principal Qt.
MAX_POLYGONS_FOR_PATH_OPTIMIZATION = 1500

def _path_polygons(path):
    """Polygons (lists of (x, y) in mm) of a path, without the pieces of fewer than 2 points."""
    polygons = []
    for poly in path.toSubpathPolygons(QTransform()):
        pts = [(p.x(), p.y()) for p in poly]
        if len(pts) >= 2:
            polygons.append(pts)
    return polygons


def extract_vector_layer_data(objects, layer_manager: LayersModel, optimize_path=True):
    """To call in the main (Qt) thread. Converts each VectorObject into purely numeric polygons (mm), grouped by
    layer. No Qt object is kept afterwards -> can be safely passed to a QThread.

    optimize_path (default True): reorders the paths of each layer by nearest neighbour to reduce G0 moves (see
    _optimize_polygon_order) — no effect on layers in 'Gravure Remplie' (filled engraving) mode (scanline sweep
    over the whole area, the order of the paths changes nothing to the real travel there).

    Args:
        objects: drawing objects.
        layer_manager: the `LayersModel`.
        optimize_path: reorder to shorten idle moves.

    Returns:
        {layer id: {"layer", "polygons", "polygon_groups", "tab_points"}}.
    """
    layers_data = {}
    for layer in layer_manager.layers:
        if not layer.enabled:
            continue
        layers_data[layer.id] = {"layer": layer.to_dict(), "polygons": [], "polygon_groups": [], "tab_points": []}

    # Un simple groupe donne chacun de ses objets, sur son calque ; un groupe booléen (union, différence…)
    # donne son tracé résultant (GroupObject.engraving_parts).
    # Les ponts posés à la souris (VectorObject.world_tab_points) vont aux calques de l'objet : gcode/vector.py les
    # pose sur le contour qui passe dessus.
    for obj in objects:
        parts = obj.engraving_parts()
        tabs = obj.world_tab_points() if parts else []
        for layer_id, path in parts:
            if layer_id not in layers_data:
                continue
            poly_points = _path_polygons(path)
            if poly_points:
                layers_data[layer_id]["polygons"].extend(poly_points)
                # Un groupe par objet : le remplissage applique la règle pair-impair DANS un objet (trous),
                # puis réunit les objets entre eux (voir _scanline_fill_union).
                layers_data[layer_id]["polygon_groups"].append(poly_points)
            if tabs and tabs[0] not in layers_data[layer_id]["tab_points"]:
                layers_data[layer_id]["tab_points"].extend(tabs)

    if optimize_path:
        for _layer_id, data in layers_data.items():
            if data["layer"].get("mode") == ENGRAVE_MODE:
                continue  # balayage scanline : l'ordre des tracés n'a pas d'effet
            polys = data["polygons"]
            if 1 < len(polys) <= MAX_POLYGONS_FOR_PATH_OPTIMIZATION:
                data["polygons"] = _optimize_polygon_order(polys)

    return layers_data


def extract_raster_items(objects, layer_manager=None):
    """Images bound to their parts (models.vector_objects.RasterObject, alone or in a group) -> list of
    gcode.raster_objects.RasterItem, with their place on the bed (arrays and numbers, no Qt object any more). To
    call in the main thread. An image on the "Ignoré" (ignored) layer is not engraved; hidden with an eye, it is,
    like a path.

    Args:
        objects: drawing objects.
        layer_manager: the `LayersModel`, or None.

    Returns:
        The `RasterItem` list.
    """
    from laser_studio.gcode.raster_objects import RasterItem
    from laser_studio.image.dithering import THRESHOLD

    items = []
    for obj in objects:
        if obj.is_ignored():
            continue
        for raster, local in obj.raster_parts():
            world = local * obj.world_transform()
            _gray, alpha = raster.cropped_arrays()
            gray = raster.engraving_gray()              # avec ses réglages photo
            as_is = bool(raster.settings.get("as_is"))
            items.append(RasterItem(
                gray=gray, alpha=alpha, w_mm=raster.width_mm, h_mm=raster.height_mm,
                affine=(world.m11(), world.m12(), world.m21(), world.m22(), world.dx(), world.dy()),
                algo=THRESHOLD if as_is else raster.algo, name=getattr(raster, "name", "") or "",
                lines_mm=raster.lines_mm(), as_is=as_is))
    return items
