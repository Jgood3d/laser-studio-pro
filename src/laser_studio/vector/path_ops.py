"""Opérations de géométrie sur les objets du dessin : séparer un tracé en
sous-tracés, exploser en segments, convertir en tracé (grouper : GroupObject,
models/vector_objects.py). Elles fabriquent de nouveaux
objets sans toucher au document : l'appelant les remplace
(VectorDocument.replace) et prend l'étape d'annulation.

Les tracés sont des QPainterPath (QtGui, sans widget). Repère « monde » :
origine bas-gauche, Y vers le haut ; repère local d'un SvgPathObject : ancré
sur le coin bas-gauche de sa boîte englobante, Y vers le bas (comme
vector/svg_tree_import.py).
"""
from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QPainterPath, QPainterPathStroker, QTransform

from laser_studio.models.vector_objects import (
    PLACEMENT_FIELDS, GroupObject, RasterObject, ShapeObject, SvgPathObject, TextObject)
from laser_studio.vector import bezier_path, fill_rule, path_edit
from laser_studio.vector.contour import is_closed
from laser_studio.vector.kerf import offset_contours
from laser_studio.vector.svg_extract import _qpainterpath_to_subpaths


def path_to_polylines(path):
    """Convertit un QPainterPath en polylignes (liste de listes de QPointF).

    Les courbes sont aplaties via toSubpathPolygons (précision suffisante
    pour l'édition laser : segments / encoches).
    """
    polylines = []
    for poly in path.toSubpathPolygons(QTransform()):
        pts = [QPointF(p) for p in poly]
        if len(pts) >= 2:
            polylines.append(pts)
    return polylines


def polylines_to_path(polylines):
    path = QPainterPath()
    for pts in polylines:
        if len(pts) < 2:
            continue
        path.moveTo(pts[0])
        for p in pts[1:]:
            path.lineTo(p)
    return path


def world_path_to_svg_object(world_path, layer_id, source_tag="segment"):
    """Crée un SvgPathObject ancré sur le bbox monde d'un petit tracé."""
    bbox = world_path.boundingRect()
    # Segment purement horizontal/vertical : bbox peut avoir une dim nulle.
    if bbox.width() <= 0 and bbox.height() <= 0 and world_path.elementCount() == 0:
        return None
    x0, y0 = bbox.left(), bbox.top()
    # Même convention que group/ungroup : Y monde haut -> local avec flip
    to_local = QTransform(1, 0, 0, -1, -x0, y0)
    local = to_local.map(world_path)
    return SvgPathObject(
        local_path_data=local,
        source_tag=source_tag,
        layer_id=layer_id,
        x_mm=x0,
        y_mm=y0,
    )


def can_ungroup(obj):
    """True si l'objet est un SvgPathObject avec au moins 2 sous-tracés."""
    if not isinstance(obj, SvgPathObject):
        return False
    return len(_qpainterpath_to_subpaths(obj.local_path())) >= 2


def ungroup_object(obj):
    """Un objet indépendant par sous-tracé de `obj` (même calque), ou une
    liste vide s'il n'y a rien d'utile à séparer (moins de 2 morceaux)."""
    subs = _qpainterpath_to_subpaths(obj.local_path())
    # Transforme chaque sous-tracé local en objet monde indépendant.
    # world_transform mappe le repère local de l'objet parent.
    wt = obj.world_transform()
    children = []
    for sub in subs:
        if sub.elementCount() == 0:
            continue
        world_sub = wt.map(sub)
        bbox = world_sub.boundingRect()
        if bbox.width() <= 0 and bbox.height() <= 0:
            continue
        x0, y0 = bbox.left(), bbox.top()
        to_local = QTransform(1, 0, 0, -1, -x0, y0)
        local = to_local.map(world_sub)
        children.append(SvgPathObject(
            local_path_data=local,
            source_tag=getattr(obj, "source_tag", "path") or "path",
            layer_id=obj.layer_id,
            x_mm=x0,
            y_mm=y0,
        ))
    return children if len(children) >= 2 else []


def can_explode(obj):
    """True si l'objet a au moins une arête (forme, tracé, texte)."""
    polys = path_to_polylines(obj.world_path())
    return sum(max(0, len(pts) - 1) for pts in polys) >= 1


def explode_object(obj):
    """Un objet par segment de `obj` (une ligne = un objet), même calque."""
    segments = []
    for pts in path_to_polylines(obj.world_path()):
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            if (a - b).manhattanLength() < 1e-6:
                continue
            seg = QPainterPath()
            seg.moveTo(a)
            seg.lineTo(b)
            child = world_path_to_svg_object(seg, obj.layer_id, source_tag="segment")
            if child is not None:
                segments.append(child)
    return segments


def can_retouch(obj):
    """Objets dont on retouche le tracé entier (simplifier, lisser…) : pas une image, ni un texte (il reste
    modifiable), ni un objet ignoré."""
    return not isinstance(obj, (RasterObject, TextObject)) and not obj.is_ignored()


def can_offset(obj):
    """True si l'objet a au moins un contour fermé à décaler (forme, tracé fermé, texte) ; ni une image, ni un objet
    sur le calque « Ignoré »."""
    if isinstance(obj, RasterObject) or obj.is_ignored():
        return False
    return any(is_closed(pts) for pts in _tuples(obj.world_path()))


def _tuples(path):
    return [[(p.x(), p.y()) for p in pts] for pts in path_to_polylines(path)]


def offset_object(obj, distance):
    """Contour de `obj` décalé de `distance` mm (positif : vers l'extérieur, négatif : vers l'intérieur ; les trous
    vont dans l'autre sens, voir vector.kerf.offset_contours), sur le même calque, en un seul objet : (objet, nombre
    de contours impossibles à décaler). L'objet est None si rien n'a pu être décalé (tracé ouvert, détail plus fin
    que le décalage). `obj` n'est pas modifié."""
    shifted, _done, failed = offset_contours(_tuples(obj.world_path()), distance)
    path = QPainterPath()
    for poly in shifted:
        if poly is None:
            continue
        path.moveTo(*poly[0])
        for x, y in poly[1:]:
            path.lineTo(x, y)
        path.closeSubpath()
    if path.isEmpty():
        return None, failed
    path.setFillRule(Qt.FillRule.OddEvenFill)
    return world_path_to_svg_object(path, obj.layer_id, source_tag="path"), failed


def stroke_outline(obj, width):
    """« Contour du trait » : la surface qu'occupe le trait de `obj` à la largeur `width` mm (bouts et coins
    arrondis), en un tracé fermé à graver rempli ou à découper ; None si le tracé est vide."""
    stroker = QPainterPathStroker()
    stroker.setWidth(width)
    stroker.setCapStyle(Qt.PenCapStyle.RoundCap)
    stroker.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    outline = fill_rule.even_odd_equivalent(stroker.createStroke(obj.world_path()), "nonzero")
    return None if outline.isEmpty() else world_path_to_svg_object(outline, obj.layer_id, source_tag="path")


def world_subpaths(obj):
    """Sous-tracés (vector/bezier_nodes.py) de l'objet en coordonnées monde, courbes comprises."""
    return bezier_path.path_to_subpaths(obj.world_path(), kinds=False)


def subpaths_object(subpaths, like):
    """Tracé (SvgPathObject) fait des sous-tracés monde `subpaths`, sur le calque de `like` ; None s'il n'en reste
    rien. Sert aux retouches de vector/path_edit.py, qui remplacent l'objet retouché."""
    path = bezier_path.subpaths_to_path(subpaths)
    if path.isEmpty():
        return None
    path.setFillRule(Qt.FillRule.OddEvenFill)
    return world_path_to_svg_object(path, like.layer_id, source_tag="path")


def opens_directly(obj):
    """Le bouton Nœuds et Entrée ouvrent-ils les nœuds de `obj` ? Un tracé, ou une forme, changée en tracé ; un texte
    reste un texte modifiable (clic droit › Éditer les nœuds le convertit, à la demande), et un groupe reste un
    groupe : on clique celui de ses objets à éditer (GroupingActions.edit_nodes_at)."""
    return isinstance(obj, (SvgPathObject, ShapeObject))


def nearest_in_group(group, x_mm, y_mm):
    """Objet du groupe (sous-groupes compris) dont le trait passe le plus près du point : [rang dans le groupe, rang
    dans le sous-groupe…, objet], ou None. Les objets masqués, ignorés et les images ne comptent pas."""
    def search(level, point):
        best = (float("inf"), None)
        inverse, _ok = level.placement().inverted()
        point = inverse.map(point)
        for index, child in enumerate(level.children):
            if child.is_hidden() or child.is_ignored() or isinstance(child, RasterObject):
                continue
            if isinstance(child, GroupObject):
                distance, chain = search(child, point)
            else:
                chain = [child]
                distance = min((path_edit.nearest_position(sub, point.x(), point.y())[1]
                                for sub in world_subpaths(child)), default=float("inf"))
            if distance < best[0]:
                best = (distance, [index, *chain])
        return best
    return search(group, QPointF(x_mm, y_mm))[1]


def bake_object(obj):
    """L'objet converti en SvgPathObject à la même place (forme ou texte à
    éditer nœud par nœud), ou None si son tracé est vide."""
    return world_path_to_svg_object(obj.world_path(), obj.layer_id, source_tag=getattr(obj, "kind", "path"))


def as_path(obj):
    """`obj` en tracé, pour éditer ses nœuds : même place, même identifiant, même nom, même calque, mêmes ponts… ;
    ou None si son tracé est vide."""
    outline = obj.local_path()
    if outline.isEmpty():
        return None
    path = SvgPathObject(outline, source_tag=obj.kind)
    path.__dict__.update({name: value for name, value in obj.__dict__.items() if name in PLACEMENT_FIELDS})
    return path


def polygon_path(points):
    """Chemin fermé du polygone, toujours dans le sens trigonométrique : avec le remplissage « winding », deux
    formes qui se chevauchent dans des sens opposés s'annuleraient au lieu de fusionner."""
    area = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(points, list(points[1:]) + [points[0]]))
    if area < 0:
        points = list(reversed(points))
    path = QPainterPath()
    path.moveTo(*points[0])
    for x, y in points[1:]:
        path.lineTo(x, y)
    path.closeSubpath()
    path.setFillRule(Qt.FillRule.WindingFill)
    return path
