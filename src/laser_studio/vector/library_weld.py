"""Prénom « soudé » d'un modèle de la bibliothèque : de la matière qui reste dans une ouverture.

Dans un modèle ajouré (boule de Noël dont la fenêtre est découpée), un prénom écrit en **bleu** dans le SVG n'est
ni gravé ni découpé tel quel : il reste de la matière là où il recouvre une ouverture. L'ouverture est découpée
sans lui, c'est-à-dire que son contour contourne les lettres : le prénom se détache de la fenêtre vide, accroché à
la matière autour de lui (la barre sur laquelle il est posé, le cadre). Les contreformes (a, e, o) sont des
contours de découpe à part.

    weld_names(objects, welds, cut_layer_id)    # appelée par svg_tree_import.import_library_svg

Le prénom est épaissi de WELD_GROW_MM de chaque côté. Il doit toucher la matière en au moins un point (sa
ligne de base légèrement dans la barre) : sinon il tombe avec la chute de l'ouverture. Voir resources/library/README.md.

Barre paramétrable : un texte bleu qui porte l'attribut `data-weld-bar` (voir BarSpec) n'a pas besoin d'une barre
dessinée dans le modèle. La barre est calculée à l'import, sous la ligne de base du texte : elle suit donc sa taille
et sa position, et elle traverse toute l'ouverture pour s'accrocher à la matière de chaque côté.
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
    """Barre d'un prénom soudé, lue dans les attributs du texte du SVG :

    - `data-weld-bar` : épaisseur de la barre en fraction de la taille du texte (0.2 : 3,2 mm pour un prénom de
      16 mm). C'est ce qui rend la barre proportionnelle à la taille saisie dans la fiche ;
    - `data-weld-bar-min` (facultatif) : épaisseur minimale en mm, pour qu'un petit prénom garde une barre solide.

    `baseline` : ordonnée de la ligne de base dans le repère de l'éditeur (Y vers le haut) ; `size_mm` : taille du
    texte telle que la fiche la propose.
    """
    ratio: float
    minimum_mm: float
    baseline: float
    size_mm: float

    @property
    def thickness_mm(self):
        """Épaisseur de la barre : proportionnelle à la taille, entre son minimum et son maximum."""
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
    """`path` (contours de lettres) en polygones simplifiés à WELD_SIMPLIFY_MM près, même règle de remplissage."""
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
    """Barres des textes qui en demandent une (attribut `weld_bar` posé à l'import, voir BarSpec) : un rectangle
    sous la ligne de base, qui va d'un bord à l'autre des ouvertures que le texte recouvre. `paths` : forme de
    chaque texte ; `openings` : contours (listes de points) des ouvertures de la découpe."""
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
    """Retire des ouvertures de la découpe la forme des textes `welds` (objets texte de l'éditeur, non placés
    dans le dessin). Une ouverture est un contour de découpe de profondeur impaire (contenu dans un nombre impair
    d'autres : le trou d'une pièce) ; seules celles que le texte recouvre sont refaites. `objects` : import du
    modèle (modifié en place : les tracés de découpe touchés changent de forme). Renvoie le nombre d'ouvertures
    modifiées."""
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
