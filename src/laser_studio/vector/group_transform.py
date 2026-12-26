"""Transformations d'un ensemble d'objets traité comme un groupe (menu contextuel de l'éditeur vectoriel, cadre de
transformation du canevas) : encombrement, mise à l'échelle qui garde les positions relatives, rotation autour
d'un point, miroir, calque.
Agit sur les objets du document ; le canevas rafraîchit ensuite leurs éléments."""
import math

from PyQt6.QtGui import QTransform

from laser_studio.models.vector_objects import (GroupObject, RasterObject, ShapeObject, SketchObject, SvgPathObject,
                                                TextObject)
from laser_studio.vector import sketch as sketch_model
from laser_studio.vector.text_on_path import scaled_points


def is_straight_text(obj):
    """Texte droit (ni sur un cercle ni le long d'un tracé, vertical compris) : le seul qui s'étire en largeur."""
    return isinstance(obj, TextObject) and (obj.vertical or not (getattr(obj, "follow_points", None)
                                                                or getattr(obj, "arc_radius_mm", 0.0) > 0))


def group_bounds(objects):
    """(x_min, y_min, largeur, hauteur) en mm de l'encombrement commun des objets (repère monde)."""
    boxes = [obj.world_path().boundingRect() for obj in objects]
    x_min = min(b.left() for b in boxes)
    y_min = min(b.top() for b in boxes)
    width = max(b.right() for b in boxes) - x_min
    height = max(b.bottom() for b in boxes) - y_min
    return x_min, y_min, width, height


def scale_group(objects, factor_x, factor_y, origin):
    """Met les objets à l'échelle comme un seul groupe, autour de `origin` (x, y) mm : positions relatives
    et proportions conservées. Chaque type garde ses propres réglages (taille de police, échelle du tracé)."""
    x0, y0 = origin
    for obj in objects:
        obj.x_mm = x0 + (obj.x_mm - x0) * factor_x
        obj.y_mm = y0 + (obj.y_mm - y0) * factor_y
        if isinstance(obj, (ShapeObject, RasterObject)):
            obj.width_mm *= factor_x
            obj.height_mm *= factor_y
        elif isinstance(obj, TextObject):
            obj.size_mm *= factor_y
            obj.letter_spacing_mm *= factor_x
            if is_straight_text(obj):              # étiré en largeur ; sur un cercle ou un tracé, l'espacement suit
                obj.stretch_x = getattr(obj, "stretch_x", 1.0) * factor_x / max(factor_y, 1e-6)
            obj.arc_radius_mm = getattr(obj, "arc_radius_mm", 0.0) * factor_y
            if getattr(obj, "follow_points", None):
                obj.follow_points = scaled_points(obj.follow_points, factor_x, factor_y)
                obj.follow_gap_mm = getattr(obj, "follow_gap_mm", 0.0) * factor_y
        elif isinstance(obj, SvgPathObject):
            obj.scale_x = getattr(obj, "scale_x", 1.0) * factor_x
            obj.scale_y = getattr(obj, "scale_y", 1.0) * factor_y
        elif isinstance(obj, SketchObject):
            obj.sketch = sketch_model.scaled(obj.sketch, factor_x, factor_y)
        elif isinstance(obj, GroupObject):
            # Les objets du groupe, à leur place au groupement, mis à l'échelle autour de son origine.
            scale_group(obj.children, factor_x, factor_y, obj.origin)
            obj.invalidate()


def resize_group(objects, width_mm, height_mm):
    """Donne au groupe la taille `width_mm` × `height_mm`, coin bas-gauche fixe."""
    x_min, y_min, width, height = group_bounds(objects)
    scale_group(objects, width_mm / max(width, 1e-6), height_mm / max(height, 1e-6), (x_min, y_min))


def rotate_quarter(objects):
    """Tourne chaque objet de 90° sur lui-même."""
    for obj in objects:
        obj.rotation_deg = (obj.rotation_deg + 90.0) % 360.0


def group_center(objects):
    """Centre (x, y) mm de l'encombrement commun."""
    x, y, width, height = group_bounds(objects)
    return x + width / 2, y + height / 2


def rotate_group(objects, angle_deg, pivot):
    """Tourne les objets ensemble de `angle_deg` (sens trigonométrique, repère monde Y vers le haut) autour de
    `pivot` (x, y) mm : chaque objet tourne sur lui-même et sa position tourne autour du pivot."""
    px, py = pivot
    c, s = math.cos(math.radians(angle_deg)), math.sin(math.radians(angle_deg))
    for obj in objects:
        dx, dy = obj.x_mm - px, obj.y_mm - py
        obj.x_mm, obj.y_mm = px + dx * c - dy * s, py + dx * s + dy * c
        obj.rotation_deg = (obj.rotation_deg + angle_deg) % 360.0


def mirror_group(objects, axis, pivot):
    """Miroir des objets ensemble : `axis` "h" retourne de gauche à droite autour de la verticale passant par
    `pivot`, "v" de haut en bas. Un miroir change le sens de la rotation de chaque objet."""
    px, py = pivot
    for obj in objects:
        if axis == "h":
            obj.x_mm = 2 * px - obj.x_mm
            obj.mirror_h = not obj.mirror_h
        else:
            obj.y_mm = 2 * py - obj.y_mm
            obj.mirror_v = not obj.mirror_v
        obj.rotation_deg = (-obj.rotation_deg) % 360.0


def skewed_objects(objects, angle_x_deg, angle_y_deg, pivot):
    """Les objets inclinés autour de `pivot` (x, y) mm : `angle_x_deg` penche les verticales (le haut part vers la
    droite pour un angle positif), `angle_y_deg` les horizontales. Un objet n'a pas d'inclinaison à lui : chacun
    devient un tracé incliné, sur son calque (nouveaux objets, ceux reçus ne changent pas)."""
    from laser_studio.vector import path_ops     # path_ops importe les objets : import ici, pas de boucle
    px, py = pivot
    kx, ky = math.tan(math.radians(angle_x_deg)), math.tan(math.radians(angle_y_deg))
    shear = QTransform(1, ky, kx, 1, -kx * py, -ky * px)    # x' = x + kx·(y - py), y' = y + ky·(x - px)
    return [path_ops.world_path_to_svg_object(shear.map(obj.world_path()), obj.layer_id, source_tag="path")
            for obj in objects]


def assign_layer(objects, layer_id):
    """Place tous les objets sur le calque `layer_id`."""
    for obj in objects:
        obj.set_layer(layer_id)
