"""Formes toutes prêtes de l'éditeur, sans Qt : trous de passage des vis métriques, cercles concentriques,
contour d'un rectangle à encoches (créneaux d'assemblage d'une boîte). Coordonnées en mm.

    SCREW_HOLES["M3"]                        # 3.4 : perçage de passage, série moyenne (ISO 273)
    notched_rectangle(80, 50, 10, 3)        # [(x, y)…] du contour fermé
"""
import math

# Trous de passage, série moyenne (ISO 273) : la vis passe sans forcer.
SCREW_HOLES = {"M2": 2.4, "M2.5": 2.9, "M3": 3.4, "M4": 4.5, "M5": 5.5, "M6": 6.6, "M8": 9.0}
POINT_DIAMETER_MM = 0.5        # « point » : un petit cercle, un repère de perçage brûlé d'un coup


def concentric_sizes(width, height, count, gap):
    """Tailles (largeur, hauteur) de `count` cercles (ou ellipses) concentriques autour d'une forme
    `width` × `height`, espacés de `gap` mm (positif : vers l'extérieur) ; ceux qui disparaîtraient sont omis."""
    sizes = []
    for k in range(1, int(count) + 1):
        w, h = width + 2 * gap * k, height + 2 * gap * k
        if w > 0 and h > 0:
            sizes.append((w, h))
    return sizes


def _edge(start, direction, length, finger, depth, inward):
    """Points d'un côté à créneaux, de `start` le long de `direction` : un nombre impair de créneaux de largeur
    voisine de `finger`, les creux enfoncés de `depth` vers `inward` (le côté commence et finit plein)."""
    count = max(1, int(length / finger))
    if count % 2 == 0:
        count -= 1
    if count < 3:
        return [start]
    step = length / count
    (x, y), (dx, dy), (nx, ny) = start, direction, inward
    points = [start]
    for k in range(count):
        a, b = (x + dx * step * k, y + dy * step * k), (x + dx * step * (k + 1), y + dy * step * (k + 1))
        if k % 2:                                    # creux : on descend, on longe, on remonte
            points += [(a[0] + nx * depth, a[1] + ny * depth), (b[0] + nx * depth, b[1] + ny * depth), b]
        elif k < count - 1:
            points.append(b)
    return points


def notched_rectangle(width, height, finger, depth):
    """Contour fermé [(x, y)…] d'un rectangle `width` × `height` (coin bas-gauche en 0, 0) dont chaque côté porte
    des encoches de `depth` mm (l'épaisseur du matériau) tous les `finger` mm environ, pour s'emboîter avec un
    panneau voisin. Un côté trop court pour trois créneaux reste droit."""
    finger = max(finger, depth, 0.5)
    sides = (((0.0, 0.0), (1.0, 0.0), (0.0, 1.0), width), ((width, 0.0), (0.0, 1.0), (-1.0, 0.0), height),
             ((width, height), (-1.0, 0.0), (0.0, -1.0), width), ((0.0, height), (0.0, -1.0), (1.0, 0.0), height))
    points = []
    for start, direction, inward, length in sides:
        points += _edge(start, direction, length, finger, depth, inward)
    clean = []
    for p in points:
        if not clean or math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 1e-9:
            clean.append(p)
    return clean
