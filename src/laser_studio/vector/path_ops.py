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
import numpy as np
from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QColor, QImage, QPainter, QPainterPath, QPainterPathStroker, QPolygonF, QTransform

from laser_studio.models.vector_objects import (
    PLACEMENT_FIELDS, GroupObject, RasterObject, ShapeObject, SvgPathObject, TextObject)
from laser_studio.vector import bezier_path, fill_rule, path_edit
from laser_studio.vector.contour import is_closed
from laser_studio.vector.svg_extract import _qpainterpath_to_subpaths

# Qt aplatit les courbes à environ une unité près : les tracés en mm sont agrandis d'autant avant d'être aplatis,
# sinon un « o » de 10 mm devient un hexagone (précision ici : 0,05 mm, comme les porte-clés).
FLATTEN_SCALE = 20.0
# Décalage du contour : la forme est dessinée sur une image de OFFSET_MAX_PX de côté au plus, à OFFSET_MIN_PX_MM mm
# par pixel au mieux ; le contour suit le bord à un demi-pixel près.
OFFSET_MAX_PX = 4000
OFFSET_MIN_PX_MM = 0.02


def path_to_polylines(path):
    """Convertit un QPainterPath (mm) en polylignes (liste de listes de QPointF), courbes aplaties à 0,05 mm près."""
    polylines = []
    for poly in path.toSubpathPolygons(QTransform.fromScale(FLATTEN_SCALE, FLATTEN_SCALE)):
        pts = [QPointF(p) / FLATTEN_SCALE for p in poly]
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


def can_cut_around(obj):
    """True pour ce qu'on peut entourer d'une découpe : un objet à contour fermé (voir can_offset) ou une image (ni
    celle du calque « Ignoré »)."""
    if isinstance(obj, RasterObject):
        return not obj.is_ignored()
    return can_offset(obj)


def _tuples(path):
    return [[(p.x(), p.y()) for p in pts] for pts in path_to_polylines(path)]


def offset_path(world_path, distance, outer=False):
    """Surface de `world_path` (remplie en pair-impair, comme l'éditeur) agrandie de `distance` mm (négatif :
    rétrécie), coins arrondis, comme la base d'un porte-clés : les lettres qui se rejoignent ne font plus qu'un
    contour et les trous rétrécissent. `outer` : seuls les contours extérieurs, trous bouchés. Tracé vide si rien
    ne reste (détail plus fin que le retrait).

    Calcul sur une image : la forme y est dessinée, puis gardée là où la distance au bord dépasse (ou non) le
    décalage. Une union de traits Qt prenait plusieurs minutes sur un tracé importé de 10 000 points ; ici, quelques
    centièmes de seconde, quelle que soit la forme, à 0,02 mm près pour un objet de 80 mm."""
    import cv2      # lourd à charger : seulement quand un contour est décalé
    box = world_path.boundingRect()
    grow = max(distance, 0.0)
    mm = max(OFFSET_MIN_PX_MM, (max(box.width(), box.height()) + 2 * grow) / OFFSET_MAX_PX)     # mm par pixel
    margin = grow / mm + 4
    width, height = int(box.width() / mm + 2 * margin) + 1, int(box.height() / mm + 2 * margin) + 1
    to_px = QTransform.fromTranslate(margin, margin).scale(1 / mm, 1 / mm).translate(-box.left(), -box.top())
    image = QImage(width, height, QImage.Format.Format_Grayscale8)
    image.fill(0)
    painter = QPainter(image)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(255, 255, 255))
    shape = QPainterPath(world_path)
    shape.setFillRule(Qt.FillRule.OddEvenFill)
    painter.drawPath(to_px.map(shape))
    painter.end()
    rows = np.frombuffer(image.constBits().asstring(image.sizeInBytes()), np.uint8)
    mask = rows.reshape(height, image.bytesPerLine())[:, :width].copy()
    if distance > 0:          # distance de chaque pixel vide à la forme
        kept = cv2.distanceTransform(255 - mask, cv2.DIST_L2, cv2.DIST_MASK_PRECISE) <= distance / mm
    else:                     # distance de chaque pixel de la forme au vide
        kept = cv2.distanceTransform(mask, cv2.DIST_L2, cv2.DIST_MASK_PRECISE) > -distance / mm
    contours, _hierarchy = cv2.findContours(kept.astype(np.uint8) * 255, cv2.RETR_EXTERNAL if outer else cv2.RETR_LIST,
                                            cv2.CHAIN_APPROX_NONE)
    to_mm, _invertible = to_px.inverted()
    result = QPainterPath()
    for contour in contours:
        points = cv2.approxPolyDP(contour, 0.5, True)[:, 0]          # marches d'escalier des pixels effacées
        if len(points) >= 3:
            result.addPolygon(to_mm.map(QPolygonF([QPointF(x + 0.5, y + 0.5) for x, y in points.tolist()])))
            result.closeSubpath()
    result.setFillRule(Qt.FillRule.OddEvenFill)
    return result


def offset_object(obj, distance, outer=False):
    """Contour de `obj` décalé de `distance` mm (offset_path), sur le même calque, en un seul objet ; None si rien
    n'en reste. `obj` n'est pas modifié."""
    path = offset_path(obj.world_path(), distance, outer)
    return None if path.isEmpty() else world_path_to_svg_object(path, obj.layer_id, source_tag="path")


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


def _segment_gap(points, ring):
    """(distance, point de `points`, point de `ring`) : le plus court trait d'un des `points` au contour fermé
    `ring` (tableaux numpy N×2)."""
    a, b = ring, np.roll(ring, -1, axis=0)
    ab = b - a
    length2 = np.maximum((ab * ab).sum(axis=1), 1e-12)
    best = (np.inf, None, None)
    for start in range(0, len(points), 256):            # par paquets : jamais plus de 256 × N valeurs à la fois
        p = points[start:start + 256, None, :]
        t = np.clip(((p - a) * ab).sum(axis=2) / length2, 0.0, 1.0)
        foot = a + t[..., None] * ab
        d2 = ((p - foot) ** 2).sum(axis=2)
        i, j = np.unravel_index(int(d2.argmin()), d2.shape)
        if d2[i, j] < best[0]:
            best = (float(d2[i, j]), points[start + i], foot[i, j])
    return best


def bridge_islands(path, width):
    """Relie au reste de la pièce chaque morceau détaché de `path` (point d'un i, accent, trait d'union, apostrophe,
    barre d'un « = ») : sans cela il tomberait à la découpe. Chaque contour extérieur autre que le plus grand est
    relié au plus grand (à son bord ou à celui de ses trous) par le trait le plus court, de largeur `width`, bouts
    ronds, dans l'unité du chemin. À appeler sur la pièce entière, avant d'y ajouter oreilles, trous ou encoches."""
    rings = [np.array([(p.x(), p.y()) for p in poly]) for poly in path.toSubpathPolygons(QTransform())]
    rings = [r for r in rings if len(r) >= 3]
    polys = [QPolygonF([QPointF(x, y) for x, y in r]) for r in rings]

    def inside(i, j):                                   # le contour i est-il dans le contour j ?
        return polys[j].containsPoint(QPointF(*rings[i][0]), Qt.FillRule.OddEvenFill)

    depth = [sum(inside(i, j) for j in range(len(rings)) if j != i) for i in range(len(rings))]
    outers = [i for i in range(len(rings)) if depth[i] % 2 == 0]
    if len(outers) < 2:
        return path
    main = max(outers, key=lambda i: abs(float((rings[i][:, 0] * np.roll(rings[i][:, 1], -1)
                                                - np.roll(rings[i][:, 0], -1) * rings[i][:, 1]).sum())))
    targets = [main] + [i for i in range(len(rings)) if depth[i] == depth[main] + 1 and inside(i, main)]
    bridges = QPainterPath()
    bridges.setFillRule(Qt.FillRule.WindingFill)
    stroker = QPainterPathStroker()
    stroker.setWidth(width)
    stroker.setCapStyle(Qt.PenCapStyle.RoundCap)
    for part in outers:
        if part == main:
            continue
        gaps = []
        for t in targets:                               # dans les deux sens : un sommet de chaque côté
            d2, src, dst = _segment_gap(rings[part], rings[t])
            gaps.append((d2, src, dst))
            d2, dst, src = _segment_gap(rings[t], rings[part])
            gaps.append((d2, src, dst))
        _d2, src, dst = min(gaps, key=lambda g: g[0])
        line = QPainterPath(QPointF(*src))
        line.lineTo(QPointF(*dst))
        bridges.addPath(stroker.createStroke(line))
    return path.united(bridges).simplified()
