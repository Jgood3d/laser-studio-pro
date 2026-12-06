"""Formes simples communes aux outils de plaques (boules de Noël, guirlande) : polygones en mm, sans Qt."""
import math

Point = tuple[float, float]
Polygon = list[Point]

# Rapport rayon intérieur / rayon extérieur selon le nombre de branches : branches fines mais jamais filiformes.
_STAR_INNER = {4: 0.32, 5: 0.42, 8: 0.50}


def circle(cx, cy, r, n=48) -> Polygon:
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def star_polygon(cx, cy, radius, points=5, rotation=90.0) -> Polygon:
    """Étoile à `points` branches, UN contour simple. `rotation` : angle de la première pointe en degrés (90 = vers
    le haut). `radius` : du centre à la pointe."""
    inner = radius * _STAR_INNER.get(points, 0.45)
    out: Polygon = []
    for i in range(2 * points):
        r = radius if i % 2 == 0 else inner
        a = math.radians(rotation + 180.0 * i / points)
        out.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return out
