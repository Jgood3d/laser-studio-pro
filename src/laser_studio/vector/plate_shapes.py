"""Formes simples communes aux outils de plaques (boules de Noël, guirlande, dessous de verre, boîte) et au gabarit :
polygones en mm, sans Qt. Cercle, étoile, rectangle arrondi, point dans un polygone."""
import math

Point = tuple[float, float]
Polygon = list[Point]

# Rapport rayon intérieur / rayon extérieur selon le nombre de branches : branches fines mais jamais filiformes.
_STAR_INNER = {4: 0.32, 5: 0.42, 8: 0.50}


def circle(cx, cy, r, n=48) -> Polygon:
    """Cercle en polygone de `n` points."""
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


def point_in_polygon(x, y, poly) -> bool:
    """Lancer de rayon (règle pair-impair) ; polygone ouvert ou fermé indifféremment."""
    inside = False
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i - 1]
        x1, y1 = poly[i]
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            inside = not inside
    return inside


def rounded_rect(x, y, w, h, radius=0.0, segments=8) -> Polygon:
    """Rectangle (coin bas-gauche x, y) aux coins arrondis, polygone fermé dans le sens trigonométrique. Le rayon est
    borné à la moitié du plus petit côté ; nul : un rectangle simple."""
    r = max(0.0, min(float(radius), w / 2.0, h / 2.0))
    if r <= 1e-9:
        return [(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)]
    pts = []
    corners = ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180))
    for cx, cy, start in corners:
        for i in range(segments + 1):
            a = math.radians(start + 90.0 * i / segments)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    pts.append(pts[0])
    return pts
