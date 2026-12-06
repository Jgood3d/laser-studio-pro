"""Objets de l'éditeur vectoriel <-> algorithme d'imbrication (vector/nesting.py) : extrait les contours des
objets, regroupe ceux qui vont ensemble (un trou ou un détail gravé suit sa pièce), puis reporte sur les
objets les positions et rotations calculées en gardant chaque groupe rigide. Sans canevas : le contrôleur
(controllers/layout.py) met ensuite la vue à jour."""
from PyQt6.QtGui import QTransform

from laser_studio.vector import nesting as ng


def object_polygons(obj):
    """Contours de l'objet en mm, repère monde (origine en bas à gauche, Y vers le haut)."""
    return [[(pt.x(), pt.y()) for pt in poly] for poly in obj.world_path().toSubpathPolygons(QTransform())]


def build_pieces(objects):
    """(pièces, membres) : `pièces[i]` = tous les contours du groupe i, `membres[i]` = ses objets."""
    pieces, members, _ = build_pieces_with_flags(objects)
    return pieces, members


def build_pieces_with_flags(objects, is_cut=None):
    """(pièces, membres, drapeaux) : comme `build_pieces`, avec pour chaque contour de chaque pièce un booléen,
    vrai si l'objet qui le porte est de découpe (`is_cut(objet)` ; None : tous). Seuls ces contours font des
    creux pour l'imbrication : une gravure sur la pièce n'en fait pas."""
    shapes = [object_polygons(o) for o in objects]
    groups = ng.group_by_containment(shapes)
    pieces = [[poly for idx in group for poly in shapes[idx]] for group in groups]
    members = [[objects[idx] for idx in group] for group in groups]
    flags = [[True if is_cut is None else bool(is_cut(objects[idx])) for idx in group for _ in shapes[idx]]
             for group in groups]
    return pieces, members, flags


def apply_result(members, result):
    """Déplace et tourne chaque groupe placé, d'un seul bloc (positions écrites dans les objets).

    La transformation d'un objet est : translation (x, y), puis rotation, puis échelle. Tourner un groupe de
    `angle` autour de son pivot revient donc à tourner la position de chaque objet autour du pivot, et à
    ajouter `angle` à sa propre rotation. Renvoie la liste des objets déplacés."""
    moved = []
    for placement in result.placements:
        for obj in members[placement.index]:
            x, y = placement.apply((obj.x_mm, obj.y_mm))
            obj.x_mm, obj.y_mm = x, y
            obj.rotation_deg = (obj.rotation_deg + placement.angle) % 360.0
            moved.append(obj)
    return moved
