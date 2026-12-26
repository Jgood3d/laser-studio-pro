"""Text placed on the contour of another object, and medal texts: computation on the document objects, without scene
or widget. The canvas (ui/vector_editor/canvas.py) finds the items on screen and calls these functions.

The contour of the guide is COPIED into the text (follow_points, relative to the bottom left corner of the path):
the guide is never modified, and the text keeps the identifier of the guide (follow_guide_id) to be
resynchronized when the guide moves.
"""
from PyQt6.QtGui import QTransform

from laser_studio.models.vector_objects import RasterObject, ShapeObject, TextObject
from laser_studio.vector.text_on_path import (
    default_center_fraction, is_closed, orient_path, path_length, relative_points, side_center_fraction,
)

# Finesse de l'aplatissement des courbes du contour : 1/20 mm.
FLATTEN = 20.0
# Longueur minimale d'un contour pour y poser un texte (mm).
MIN_LENGTH_MM = 1.0
CLOSED_SHAPES = ("Rectangle", "Ellipse", "Polygone Régulier")


def guide_polyline(obj):
    """Longest contour of `obj`, as (x, y) world mm points (Y upwards), curves flattened. Closed again if the object
    is a closed shape. None if the object has no usable contour.

    Args:
        obj: guide object.

    Returns:
        The points, or None.
    """
    k = FLATTEN
    best, best_len = None, 0.0
    for poly in obj.world_path().toSubpathPolygons(QTransform.fromScale(k, k)):
        pts = [(poly.at(i).x() / k, poly.at(i).y() / k) for i in range(poly.count())]
        length = path_length(pts)
        if len(pts) >= 2 and length > best_len:
            best, best_len = pts, length
    if best is None:
        return None
    if isinstance(obj, ShapeObject) and obj.shape_type in CLOSED_SHAPES and not is_closed(best):
        best.append(best[0])
    return best


def follow_path(obj):
    """Contour of `obj` oriented to place a text on it, or None if there is none or if it is too short.

    Args:
        obj: guide object.

    Returns:
        The oriented points, or None.
    """
    pts = guide_polyline(obj)
    if pts is None:
        return None
    pts = orient_path(pts)
    return pts if path_length(pts) >= MIN_LENGTH_MM else None


def closed_follow_path(obj):
    """Closed contour of `obj` (medal texts), or None. Texts are not accepted as guide.

    Args:
        obj: guide object.

    Returns:
        The oriented points, or None.
    """
    if isinstance(obj, TextObject):
        return None
    pts = guide_polyline(obj)
    if pts is None or not is_closed(pts) or path_length(pts) < MIN_LENGTH_MM:
        return None
    return orient_path(pts)


def apply_follow(text, guide_obj, pts, keep_settings=False):
    """Place `text` on the contour `pts` (of `guide_obj`): copy of the path, origin, default position.
    `keep_settings`: text already on a path that is being resynchronized, the chosen position, side and distance
    are kept.

    Args:
        text: text object, modified in place.
        guide_obj: guide object.
        pts: contour points.
        keep_settings: keep position, side and distance.
    """
    origin = (min(x for x, _y in pts), min(y for _x, y in pts))
    # Le texte est calculé directement dans le repère du tracé : ni rotation ni miroir, origine = coin
    # bas-gauche du tracé.
    text.rotation_deg = 0.0
    text.mirror_h = False
    text.mirror_v = False
    text.vertical = False
    text.arc_radius_mm = 0.0
    text.x_mm, text.y_mm = origin
    text.follow_points = relative_points(pts, origin)
    text.follow_closed = is_closed(pts)
    text.follow_guide_id = guide_obj.id
    if not keep_settings:
        text.follow_center = default_center_fraction(pts)
        text.follow_reverse = False
        text.follow_gap_mm = 0.0


def follows_a_path(obj):
    """True if `obj` is a text placed on a contour.

    Args:
        obj: drawing object.

    Returns:
        True for a text on a contour.
    """
    return isinstance(obj, TextObject) and bool(getattr(obj, "follow_points", None))


def medal_texts(guide_obj, pts, top_text, bottom_text, font_family, size_mm, margin_mm, layer_id,
                bold=False, italic=False):
    """Medal texts placed inside the closed contour `pts` of `guide_obj`: `top_text` at the top, `bottom_text` at
    the bottom, both readable the right way up, at `margin_mm` from the stroke. An empty text is ignored. Return
    the created objects (not yet added to the document).

    Args:
        guide_obj: guide object.
        pts: closed contour.
        top_text: upper legend.
        bottom_text: lower legend.
        font_family: font.
        size_mm: text size.
        margin_mm: distance from the stroke.
        layer_id: layer of the texts.
        bold: bold face.
        italic: italic face.

    Returns:
        The created objects.
    """
    created = []
    for text, bottom in ((top_text, False), (bottom_text, True)):
        if not text.strip():
            continue
        obj = TextObject(text=text, font_family=font_family, size_mm=size_mm, bold=bold, italic=italic,
                         layer_id=layer_id)
        apply_follow(obj, guide_obj, pts)
        obj.follow_center = side_center_fraction(pts, "bottom" if bottom else "top")
        if bottom:
            # Lu de gauche à droite en bas : sens inversé, le haut des lettres vise le centre.
            obj.follow_reverse = True
            obj.text_anchor = "above"
            obj.follow_gap_mm = margin_mm
        else:
            # En haut, à l'endroit : lettres accrochées sous le trait, vers le centre.
            obj.follow_reverse = False
            obj.text_anchor = "below"
            obj.follow_gap_mm = -margin_mm
        created.append(obj)
    return created


# -- règles de la sélection (menu du clic droit et contrôleur de l'éditeur)

def text_follow_pair(objects):
    """(text, guide) if `objects` are exactly one text and one other object, otherwise None.

    Args:
        objects: selected objects.

    Returns:
        (text, guide), or None.
    """
    texts = [o for o in objects if isinstance(o, TextObject)]
    guides = [o for o in objects if not isinstance(o, TextObject)]
    if len(objects) == 2 and len(texts) == 1 and len(guides) == 1:
        return texts[0], guides[0]
    return None


def linked_guide(text, objects):
    """Object of `objects` whose contour the text `text` copied, if it still exists (otherwise None).

    Args:
        text: text object.
        objects: objects of the document.

    Returns:
        The guide object, or None.
    """
    guide_id = getattr(text, "follow_guide_id", None)
    if not guide_id or not getattr(text, "follow_points", None):
        return None
    return next((o for o in objects if o.id == guide_id and not isinstance(o, TextObject)), None)


def medal_guide(objects):
    """The object if `objects` is a single object (other than text and image) with a closed contour, otherwise None.

    Args:
        objects: selected objects.

    Returns:
        The object, or None.
    """
    if len(objects) == 1 and not isinstance(objects[0], RasterObject) and closed_follow_path(objects[0]) is not None:
        return objects[0]
    return None

