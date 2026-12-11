"""Réseau circulaire, côté objets du dessin (la logique pure est dans vector/circular_array.py).

    copies = circular_copies(objects, count=8, radius_mm=25.0)      # 7 copies, l'original reste en place

Les copies ne sont pas ajoutées au document : l'appelant les ajoute (une étape d'annulation).
"""
from PyQt6.QtGui import QTransform

from laser_studio.models.vector_objects import RasterObject, ShapeObject, SvgPathObject, TextObject
from laser_studio.vector import circular_array as ca
from laser_studio.vector.path_ops import world_path_to_svg_object
from laser_studio.vector.serial_apply import clone_object, object_bounds
from laser_studio.vector.serial_duplicate import union_bounds


def _has_own_transform(obj):
    """Vrai si la place et l'angle de l'objet suffisent à le déplacer (x_mm, y_mm, rotation_deg) : une forme, un
    tracé, une image, un texte droit. Un groupe, ou un texte dont les points sont donnés dans le repère du
    dessin (texte le long d'un tracé), est converti en tracé à chaque copie."""
    if isinstance(obj, TextObject):
        return not getattr(obj, "follow_points", None)
    return isinstance(obj, (ShapeObject, SvgPathObject, RasterObject))


def _baked_copy(obj, center, angle_deg, rotate_copy, own_center):
    """Copie de `obj` convertie en tracé, tournée autour de `center` (ou seulement déplacée)."""
    transform = QTransform()
    if rotate_copy:
        transform.translate(center[0], center[1])
        transform.rotate(angle_deg)
        transform.translate(-center[0], -center[1])
    else:
        target = ca.rotate_about(own_center, center, angle_deg)
        transform.translate(target[0] - own_center[0], target[1] - own_center[1])
    return world_path_to_svg_object(transform.map(obj.world_path()), obj.layer_id, source_tag="path")


def circular_copies(objects, count, radius_mm=0.0, sweep_deg=ca.FULL_TURN, rotate_copies=True):
    """Les copies de `objects` (liste d'objets du dessin) disposées sur un cercle : `count` exemplaires en tout,
    l'original compris ; le centre du cercle est à `radius_mm` sous le centre de la sélection (voir
    vector/circular_array.py). `rotate_copies` : chaque copie tourne avec le cercle. Renvoie les nouveaux objets,
    exemplaire après exemplaire ; vide si la sélection n'a aucun tracé."""
    bounds = union_bounds([object_bounds(obj) for obj in objects])
    if bounds is None:
        return []
    center = ca.array_center(bounds, radius_mm)
    copies = []
    for angle in ca.copy_angles(count, sweep_deg):
        for obj in objects:
            own_bounds = object_bounds(obj)
            if own_bounds is None:
                continue
            own_center = ((own_bounds[0] + own_bounds[2]) / 2.0, (own_bounds[1] + own_bounds[3]) / 2.0)
            if _has_own_transform(obj):
                copy = clone_object(obj)
                copy.x_mm, copy.y_mm = ca.moved_anchor((obj.x_mm, obj.y_mm), own_center, center, angle, rotate_copies)
                if rotate_copies:
                    copy.rotation_deg = (obj.rotation_deg + angle) % 360.0
            else:
                copy = _baked_copy(obj, center, angle, rotate_copies, own_center)
            if copy is not None:
                copies.append(copy)
    return copies
