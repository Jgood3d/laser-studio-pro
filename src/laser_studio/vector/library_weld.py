""""Welded" first name of a library model: material that remains inside an opening.

In an openwork model (Christmas ornament whose window is cut out), a first name written in **blue** in the SVG is
neither engraved nor cut as is: material remains where it overlaps an opening. The opening is cut without it,
that is, its contour goes around the letters: the first name stands out from the empty window, attached to the
material around it (the bar it sits on, the frame). The counters (a, e, o) are separate cutting contours.

    weld_names(objects, welds, cut_layer_id)    # called by svg_tree_import.import_library_svg

The first name is thickened by WELD_GROW_MM on each side. It must touch the material in at least one point (its
baseline slightly inside the bar): otherwise it falls with the scrap of the opening. See
resources/library/README.md.

Parametric bar: a blue text carrying the `data-weld-bar` attribute (see BarSpec) does not need a bar drawn in the
model. The bar is computed on import, below the baseline of the text: it therefore follows its size and position,
and crosses the whole opening to attach to the material on each side.
"""
from typing import NamedTuple

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QPainterPath, QPainterPathStroker, QPolygonF

from laser_studio.models.vector_objects import SvgPathObject
from laser_studio.vector.contour import is_closed
from laser_studio.vector.kerf import signed_area
from laser_studio.vector.order import nesting_depths
from laser_studio.vector.path_cleanup import _douglas_peucker
from laser_studio.vector.path_ops import path_to_polylines, world_path_to_svg_object

# Les morceaux de contour plus petits sont des éclats du calcul, pas de la découpe.
MIN_AREA_MM2 = 0.01
# Les lettres d'une écriture manuscrite sont fines (moins d'un millimètre) : le prénom est épaissi de ce
# nombre de mm de chaque côté, pour qu'il tienne une fois découpé.
WELD_GROW_MM = 0.35
# Le contour des lettres est simplifié à ce nombre de mm près avant d'être épaissi : bien en dessous du spot
# du laser, et l'union de Qt passe de quelques secondes à quelques centièmes (10 fois moins de points).
WELD_SIMPLIFY_MM = 0.01
# Barre calculée sous le prénom : son bord haut monte de BAR_OVERLAP_MM au-dessus de la ligne de base (le pied des
# lettres est noyé dans la barre, sans fente entre elles), et elle dépasse de BAR_REACH_MM de chaque côté de
# l'ouverture, dans la matière qui l'entoure, pour s'y accrocher.
BAR_OVERLAP_MM = 0.6
BAR_REACH_MM = 1.0
# Épaisseur (mm) de la barre quand le modèle ne donne pas de minimum, et plafond : une barre qui grossit avec le
# prénom ne doit pas boucher la fenêtre.
BAR_DEFAULT_MIN_MM = 2.5
BAR_MAX_MM = 12.0


class BarSpec(NamedTuple):
    """Bar of a welded first name, read from the attributes of the SVG text:

    - `data-weld-bar`: thickness of the bar as a fraction of the text size (0.2: 3.2 mm for a 16 mm first name).
      This is what makes the bar proportional to the size entered in the sheet;
    - `data-weld-bar-min` (optional): minimum thickness in mm, so that a small first name keeps a solid bar.

    `baseline`: ordinate of the baseline in editor coordinates (Y upwards); `size_mm`: size of the text as the
    sheet offers it.
    """
    ratio: float
    minimum_mm: float
    baseline: float
    size_mm: float

    @property
    def thickness_mm(self):
        """Thickness of the bar: proportional to the size, between its minimum and maximum."""
        return min(BAR_MAX_MM, max(self.minimum_mm, self.ratio * self.size_mm))


def _leaves(objects):
    for obj in objects:
        children = getattr(obj, "children", None)
        if children:
            yield from _leaves(children)
        else:
            yield obj


def _tuples(path):
    return [[(p.x(), p.y()) for p in pts] for pts in path_to_polylines(path)]


def _simplified(path):
    """`path` (letter contours) as polygons simplified within WELD_SIMPLIFY_MM, same fill rule."""
    result = QPainterPath()
    result.setFillRule(path.fillRule())
    for poly in _tuples(path):
        if len(poly) >= 3:
            result.addPolygon(QPolygonF([QPointF(x, y) for x, y in _douglas_peucker(poly, WELD_SIMPLIFY_MM)]))
            result.closeSubpath()
    return result


def _polygon_path(points):
    path = QPainterPath()
    path.addPolygon(QPolygonF([QPointF(x, y) for x, y in points]))
    path.closeSubpath()
    return path


def _box(points):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return QRectF(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))


def _bars(welds, paths, openings):
    """Bars of the texts that ask for one (`weld_bar` attribute set on import, see BarSpec): a rectangle below the
    baseline, going from one edge to the other of the openings the text overlaps. `paths`: shape of each text;
    `openings`: contours (lists of points) of the openings of the cut.

    Args:
        welds: text objects.
        paths: shape of each text.
        openings: contours of the openings.

    Returns:
        The bar paths.
    """
    bars = []
    for obj, path in zip(welds, paths):
        spec = getattr(obj, "weld_bar", None)
        if spec is None or path.isEmpty():
            continue
        boxes = [_box(poly) for poly in openings]
        touched = [box for box, poly in zip(boxes, openings)
                   if box.intersects(path.boundingRect()) and _polygon_path(poly).intersects(path)]
        if not touched:
            continue                  # le texte n'est dans aucune ouverture : rien à relier
        left = min(box.left() for box in touched) - BAR_REACH_MM
        right = max(box.right() for box in touched) + BAR_REACH_MM
        top = spec.baseline + BAR_OVERLAP_MM
        bar = QPainterPath()
        bar.addRect(QRectF(left, top - spec.thickness_mm, right - left, spec.thickness_mm))
        bars.append(bar)
    return bars


def weld_names(objects, welds, cut_layer_id):
    """Remove from the openings of the cut the shape of the `welds` texts (editor text objects, not placed in the
    drawing). An opening is a cutting contour of odd depth (contained in an odd number of others: the hole of a
    part); only those the text overlaps are redone. `objects`: import of the model (modified in place: the
    affected cutting paths change shape). Return the number of modified openings.

    Args:
        objects: imported objects, modified in place.
        welds: text objects, not placed.
        cut_layer_id: cutting layer.

    Returns:
        Number of modified openings.
    """
    paths = [_simplified(obj.world_path()) for obj in welds]
    name = paths[0] if paths else QPainterPath()
    for path in paths[1:]:
        name = name.united(path)
    if name.isEmpty():
        return 0
    stroker = QPainterPathStroker()
    stroker.setWidth(2 * WELD_GROW_MM)
    stroker.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    name = name.united(stroker.createStroke(name))

    shapes = [(obj, _tuples(obj.world_path())) for obj in _leaves(objects)
              if isinstance(obj, SvgPathObject) and obj.layer_id == cut_layer_id]
    flat = [(i, j, poly) for i, (_obj, polys) in enumerate(shapes) for j, poly in enumerate(polys)]
    closed = [k for k, (_i, _j, poly) in enumerate(flat) if is_closed(poly)]
    depths = nesting_depths([flat[k][2] for k in closed])

    # La barre (si le modèle en demande une) se calcule sur les ouvertures que le prénom recouvre, puis s'ajoute
    # à lui : elle devient de la matière, comme les lettres.
    for bar in _bars(welds, paths, [flat[k][2] for k, depth in zip(closed, depths) if depth % 2]):
        name = name.united(bar)
    name_box = name.boundingRect()

    replaced = {}                     # (objet, tracé) -> contours qui remplacent le contour d'origine
    for k, depth in zip(closed, depths):
        if depth % 2 == 0:
            continue                  # une pièce ou un îlot de matière : pas une ouverture
        i, j, poly = flat[k]
        if not _box(poly).intersects(name_box):
            continue
        opening = _polygon_path(poly)
        if not opening.intersects(name):
            continue
        pieces = [[(p.x(), p.y()) for p in polygon] for polygon in opening.subtracted(name).toSubpathPolygons()]
        replaced[(i, j)] = [piece for piece in pieces
                            if len(piece) >= 4 and abs(signed_area(piece[:-1])) >= MIN_AREA_MM2]
    if not replaced:
        return 0

    for i, (obj, polys) in enumerate(shapes):
        if not any(key[0] == i for key in replaced):
            continue
        path = QPainterPath()
        path.setFillRule(Qt.FillRule.OddEvenFill)
        for j, poly in enumerate(polys):
            for piece in replaced.get((i, j), [poly]):
                path.moveTo(*piece[0])
                for x, y in piece[1:]:
                    path.lineTo(x, y)
                if is_closed(piece):
                    path.closeSubpath()
        rebuilt = world_path_to_svg_object(path, obj.layer_id, "svg")
        if rebuilt is not None:
            obj._local_path_data, obj.x_mm, obj.y_mm = rebuilt._local_path_data, rebuilt.x_mm, rebuilt.y_mm
            obj.scale_x = obj.scale_y = 1.0
    return len(replaced)
