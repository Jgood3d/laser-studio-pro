"""Boolean operations on paths (QPainterPath, QtGui without widget): what a group of objects fills according to its
operation.

Each path is taken with the even-odd rule, like the fill of a single object (a hole in a letter stays a hole).
Order matters for the difference: from bottom to top, the first path minus all the others.

    combine([bottom, top], DIFFERENCE)      # the inside of the bottom one, minus that of the top one
"""
from functools import reduce

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPainterPath, QPainterPathStroker, QTransform

from laser_studio.vector import bezier_nodes, bezier_path

GROUP = "group"                  # simple groupe : chaque objet garde son remplissage et son calque
UNION = "union"                  # la surface couverte par au moins un objet
DIFFERENCE = "difference"        # l'objet du dessous moins ceux du dessus
INTERSECTION = "intersection"    # la surface commune à tous les objets
EXCLUSION = "exclusion"          # la surface couverte par un nombre impair d'objets
OPERATIONS = (GROUP, UNION, DIFFERENCE, INTERSECTION, EXCLUSION)
BOOLEAN_OPERATIONS = OPERATIONS[1:]

# Qt aplatit les courbes des opérations booléennes avec une tolérance d'environ une unité : en mm, un
# cercle de 5 mm s'écarterait de 0,1 mm. Les tracés sont donc combinés à cette échelle, puis ramenés en mm.
BOOLEAN_SCALE = 100.0
# Courbes des objets combinés au-delà desquelles elles ne sont plus retrouvées dans le résultat (temps de calcul).
MAX_CURVES = 2000


def _even_odd(path):
    path = QPainterPath(path)
    path.setFillRule(Qt.FillRule.OddEvenFill)
    return path


def _scaled(path, factor):
    mapped = QTransform.fromScale(factor, factor).map(path)
    mapped.setFillRule(path.fillRule())
    return mapped


def _xor(a, b):
    return a.united(b).subtracted(a.intersected(b))


def _united(paths):
    """Union of the paths, two by two: one after the other, each union would process again everything already
    merged.

    Args:
        paths: non empty list of paths.

    Returns:
        Their union.
    """
    while len(paths) > 1:
        paths = [a.united(b) for a, b in zip(paths[::2], paths[1::2])] + (paths[-1:] if len(paths) % 2 else [])
    return paths[0]


def combine(paths, operation, curves=True):
    """Path resulting from `paths` (from bottom to top) for `operation`. GROUP juxtaposes the paths without merging
    them. `curves` false: curves left as small straight lines, five times faster (preview).

    Args:
        paths: `QPainterPath` list, from bottom to top.
        operation: one of `OPERATIONS`.
        curves: find the curves again.

    Returns:
        The resulting path, empty without paths.

    Raises:
        ValueError: unknown operation.
    """
    if operation not in OPERATIONS:
        raise ValueError(f"opération inconnue : {operation!r}")
    paths = [_even_odd(p) for p in paths]
    if not paths:
        return QPainterPath()
    if operation == GROUP or len(paths) == 1:
        out = QPainterPath()
        for p in paths:
            out.addPath(p)
        return out
    paths = [_scaled(p, BOOLEAN_SCALE) for p in paths]
    if operation == UNION:
        result = _united(paths)
    elif operation == DIFFERENCE:
        result = paths[0].subtracted(_united(paths[1:]))
    elif operation == INTERSECTION:
        result = reduce(lambda a, b: a.intersected(b), paths)
    else:
        result = reduce(_xor, paths)
    return _even_odd(_with_curves(_scaled(result.simplified(), 1 / BOOLEAN_SCALE), paths if curves else [],
                                  1 / BOOLEAN_SCALE))


def _with_curves(result, sources, factor):
    """`result`, flattened into small straight lines by Qt, with the Bézier curves of the `sources` paths (at scale
    `factor`) found again where it follows them: a union of curves remains editable curve by curve.

    Args:
        result: path flattened by Qt.
        sources: original paths.
        factor: scale of `result` relative to `sources`.

    Returns:
        The path with its curves, or `result`.
    """
    curves = [seg for path in sources for sub in bezier_path.path_to_subpaths(_scaled(path, factor), kinds=False)
              for seg in (sub.segment(i) for i in range(sub.segment_count())) if seg[1] is not None]
    # shortcut: au-delà de MAX_CURVES (gros textes), les courbes ne sont pas retrouvées ; à revoir si c'est lent.
    if not curves or len(curves) > MAX_CURVES:
        return result
    subpaths = bezier_nodes.restore_curves(bezier_path.path_to_subpaths(result, kinds=False), curves)
    return bezier_path.subpaths_to_path(subpaths)


def paint_region(items):
    """Area painted by superimposed paths, in drawing order: [(path, erases)]; a path adds itself, or erases what is
    below (used for the content of an SVG <mask>: light visible, dark hidden). Each path with the even-odd rule;
    empty path if nothing remains.

    Args:
        items: (path, light) pairs, in drawing order.

    Returns:
        The painted area, possibly empty.
    """
    region = None
    for path, light in items:
        scaled = _scaled(_even_odd(path), BOOLEAN_SCALE)
        if region is None:
            if not light:
                region = scaled
            continue
        region = region.subtracted(scaled) if light else region.united(scaled)
    if region is None:
        return QPainterPath()
    return _even_odd(_scaled(region.simplified(), 1 / BOOLEAN_SCALE))


def _has_area(path):
    box = path.boundingRect()
    return not path.isEmpty() and box.width() > 1e-3 and box.height() > 1e-3


def divide(paths, curves=True):
    """All the distinct regions cut out by overlapping paths (like "Division" in Inkscape): each area covered by a
    same combination of paths becomes a separate path. Used for marquetry and stencils. Regions in mm, even-odd
    rule; the order of the paths does not count. `curves`: see combine.

    Args:
        paths: overlapping paths.
        curves: see `combine`.

    Returns:
        One path per region.
    """
    sources = [_scaled(_even_odd(p), BOOLEAN_SCALE) for p in paths]
    regions, covered = [], QPainterPath()
    for path in sources:
        split = []
        for region in regions:
            split += [region.intersected(path), region.subtracted(path)]
        split.append(path.subtracted(covered))
        covered = covered.united(path)
        regions = [region for region in split if _has_area(region)]
    return [_even_odd(_with_curves(_scaled(region.simplified(), 1 / BOOLEAN_SCALE), sources if curves else [],
                                   1 / BOOLEAN_SCALE))
            for region in regions]


def islands(path):
    """The separate parts of a path, each with its holes: an outer contour (even depth) keeps the contours it
    directly contains. Used by "Couper avec le trait" (cut with the line), whose result falls into pieces.

    Args:
        path: path with several contours.

    Returns:
        One path per part.
    """
    polygons = [poly for poly in path.toSubpathPolygons() if len(poly) >= 3]

    def inside(inner, outer):
        return outer.containsPoint(inner[0], Qt.FillRule.OddEvenFill)

    depth = [sum(1 for j, other in enumerate(polygons) if j != i and inside(poly, other))
             for i, poly in enumerate(polygons)]
    pieces = {i: [i] for i, d in enumerate(depth) if d % 2 == 0}
    for i, d in enumerate(depth):
        if d % 2:
            # Le trou va au contour extérieur qui le contient d'un niveau au-dessus.
            owner = next((j for j in pieces if depth[j] == d - 1 and inside(polygons[i], polygons[j])), None)
            if owner is not None:
                pieces[owner].append(i)
    result = []
    for members in pieces.values():
        piece = QPainterPath()
        for i in members:
            piece.addPolygon(polygons[i])
            piece.closeSubpath()
        result.append(_even_odd(piece))
    return result


def stencil_bridges(path, width):
    """Stencil: each island (the inside of an "O", of an "A") would fall off when cutting. A vertical bar of `width`
    mm, removed from the path, connects it to the surrounding material, at the top and bottom. None without
    island.

    Args:
        path: the area.
        width: bridge width in mm.

    Returns:
        The path with bridges, None without island.
    """
    polygons = [poly for poly in path.toSubpathPolygons() if len(poly) >= 3]
    bars = QPainterPath()
    for i, poly in enumerate(polygons):
        owners = [other for j, other in enumerate(polygons)
                  if j != i and other.containsPoint(poly[0], Qt.FillRule.OddEvenFill)]
        if len(owners) % 2:                    # profondeur impaire : un trou, donc un îlot dedans
            box, outer = poly.boundingRect(), min(owners, key=lambda o: o.boundingRect().height()).boundingRect()
            bars.addRect(box.center().x() - width / 2, outer.top() - 1, width, outer.height() + 2)
    if bars.isEmpty():
        return None
    return _even_odd(path).subtracted(bars)


def cut_with_lines(path, lines, width=0.02):
    """`path` (area) cut along the strokes `lines` (open QPainterPaths): its pieces, separated by a slit of `width`
    mm (invisible to the laser). Empty list if the strokes do not cross it.

    Args:
        path: the area.
        lines: open paths.
        width: slit width in mm.

    Returns:
        The pieces, or an empty list.
    """
    stroker = QPainterPathStroker()
    stroker.setWidth(width * BOOLEAN_SCALE)
    slit = QPainterPath()
    slit.setFillRule(Qt.FillRule.WindingFill)
    for line in lines:
        slit.addPath(stroker.createStroke(_scaled(line, BOOLEAN_SCALE)))
    cut = _scaled(_even_odd(path), BOOLEAN_SCALE).subtracted(slit.simplified())
    pieces = [piece for piece in islands(_scaled(cut.simplified(), 1 / BOOLEAN_SCALE)) if _has_area(piece)]
    return pieces if len(pieces) >= 2 else []
