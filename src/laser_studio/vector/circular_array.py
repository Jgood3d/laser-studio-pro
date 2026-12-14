"""Réseau circulaire dans l'éditeur vectoriel : logique pure (sans Qt), testable seule.

La sélection est copiée sur un cercle (rosace, roue, couronne de trous). L'original reste en haut du cercle ; le
centre du cercle est sous le centre de la sélection, à `radius_mm` de celui-ci (0 : les copies tournent autour du
centre de la sélection). Repère « monde » : Y vers le haut, angles positifs dans le sens trigonométrique, comme
QTransform.rotate sur les objets du dessin.

    angles = copy_angles(count=8, sweep_deg=360)               # 7 angles : 45, 90, … 315
    center = array_center((10, 10, 30, 20), radius_mm=25)      # (20.0, -10.0)
    x, y = rotate_about((20, 15), center, 45)
"""
import math

MIN_COPIES, MAX_COPIES = 2, 360
FULL_TURN = 360.0
_EPS = 1e-9


def clamp_count(count):
    """Nombre d'exemplaires (original compris) ramené dans MIN_COPIES..MAX_COPIES."""
    return max(MIN_COPIES, min(int(count), MAX_COPIES))


def copy_angles(count, sweep_deg=FULL_TURN):
    """Angles (degrés) des exemplaires AUTRES que l'original, qui est à 0°. Tour complet (360°) : les exemplaires
    se partagent le tour, le dernier n'est pas sur l'original. Moins d'un tour : l'original est au début de l'arc
    et le dernier exemplaire à sa fin."""
    count = clamp_count(count)
    sweep = float(sweep_deg)
    if abs(abs(sweep) - FULL_TURN) <= _EPS:
        step = sweep / count
    else:
        step = sweep / (count - 1)
    return [step * k for k in range(1, count)]


def array_center(bounds, radius_mm):
    """Centre du cercle : sous le centre du rectangle (xmin, ymin, xmax, ymax), à `radius_mm`."""
    xmin, ymin, xmax, ymax = bounds
    return (xmin + xmax) / 2.0, (ymin + ymax) / 2.0 - max(0.0, float(radius_mm))


def rotate_about(point, center, angle_deg):
    """`point` tourné de `angle_deg` autour de `center`."""
    a = math.radians(angle_deg)
    cos_a, sin_a = math.cos(a), math.sin(a)
    dx, dy = point[0] - center[0], point[1] - center[1]
    return center[0] + dx * cos_a - dy * sin_a, center[1] + dx * sin_a + dy * cos_a


def moved_anchor(anchor, own_center, center, angle_deg, rotate_copy=True):
    """Nouveau point d'ancrage (x_mm, y_mm) d'une copie d'objet dont le centre `own_center` va sur le cercle.
    Avec `rotate_copy`, la copie tourne avec le cercle (son ancre tourne autour de `center`, et l'angle de la
    copie augmente de `angle_deg`) ; sinon, elle garde son orientation et seule sa position change."""
    if rotate_copy:
        return rotate_about(anchor, center, angle_deg)
    new_center = rotate_about(own_center, center, angle_deg)
    return anchor[0] + new_center[0] - own_center[0], anchor[1] + new_center[1] - own_center[1]
