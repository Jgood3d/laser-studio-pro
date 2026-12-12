"""Géométrie des guides du canevas, sans Qt. Un guide est ("h", y), ("v", x) (format des projets enregistrés)
ou ("a", x, y, angle°) : une droite inclinée qui passe par (x, y) mm. Les guides vivent dans
VectorDocument.guides ; le canevas les dessine (ui/vector_editor/guides.py) et y accroche le dessin."""
import math


def normalized(entry):
    """Guide lisible tiré d'un projet ou d'une saisie, ou None. Un guide incliné à 0° ou 90° redevient horizontal
    ou vertical."""
    try:
        kind = str(entry[0])
        if kind in ("h", "v") and len(entry) == 2:
            return kind, float(entry[1])
        if kind == "a" and len(entry) == 4:
            return from_angle(float(entry[1]), float(entry[2]), float(entry[3]))
    except (TypeError, ValueError, IndexError):
        pass
    return None


def from_angle(x, y, angle_deg):
    """Guide passant par (x, y) mm à `angle_deg` (0 : horizontal, 90 : vertical, sens trigonométrique)."""
    angle = angle_deg % 180.0
    if abs(angle) < 1e-9:
        return "h", y
    if abs(angle - 90.0) < 1e-9:
        return "v", x
    return "a", x, y, angle


def as_angle(guide):
    """(x, y, angle°) d'un guide, pour la fenêtre de saisie (un guide horizontal ou vertical passe par 0 sur
    l'autre axe)."""
    if guide[0] == "h":
        return 0.0, guide[1], 0.0
    if guide[0] == "v":
        return guide[1], 0.0, 90.0
    return guide[1], guide[2], guide[3]


def _point_direction(guide):
    if guide[0] == "h":
        return (0.0, guide[1]), (1.0, 0.0)
    if guide[0] == "v":
        return (guide[1], 0.0), (0.0, 1.0)
    angle = math.radians(guide[3])
    return (guide[1], guide[2]), (math.cos(angle), math.sin(angle))


def project(guide, pos):
    """(point du guide le plus proche de `pos` (mm), distance en mm)."""
    (px, py), (dx, dy) = _point_direction(guide)
    t = (pos[0] - px) * dx + (pos[1] - py) * dy
    foot = (px + t * dx, py + t * dy)
    return foot, math.hypot(pos[0] - foot[0], pos[1] - foot[1])


def moved_to(guide, pos):
    """Le guide déplacé parallèlement à lui-même pour passer par `pos` (mm)."""
    if guide[0] == "h":
        return "h", pos[1]
    if guide[0] == "v":
        return "v", pos[0]
    return "a", pos[0], pos[1], guide[3]


def segment_in(guide, left, bottom, right, top):
    """Extrémités ((x1, y1), (x2, y2)) mm du guide dans le rectangle donné (mm, Y vers le haut), ou None."""
    _point, (dx, dy) = _point_direction(guide)
    span = math.hypot(right - left, top - bottom) * 2
    # Centré sur le pied du centre du rectangle : le segment couvre tout le rectangle.
    (cx, cy), _d = project(guide, ((left + right) / 2, (bottom + top) / 2))
    return (cx - dx * span, cy - dy * span), (cx + dx * span, cy + dy * span)
