"""Géométrie des contours fermés, sans Qt : fermeture, points, périmètre et point de départ.

Fonctions communes aux traitements des découpes : ponts de maintien (`tabs.py`), kerf (`kerf.py`), arcs
d'entrée et de sortie (`lead.py`), perforation (`perforate.py`) et G-Code des passes (`gcode/vector.py`).
Un contour est une liste de points (x, y) en mm ; il est fermé quand son dernier point revient sur le
premier.
"""
import math

# Écart (mm) sous lequel le dernier point d'un tracé est confondu avec le premier.
CLOSED_TOLERANCE_MM = 0.01


def is_closed(poly, tolerance=CLOSED_TOLERANCE_MM):
    """True si le tracé revient à son point de départ (au plus `tolerance` mm d'écart)."""
    if len(poly) < 3:
        return False
    return math.hypot(poly[0][0] - poly[-1][0], poly[0][1] - poly[-1][1]) <= tolerance


def closed_points(poly):
    """Points du contour fermé, premier point répété à la fin, sans doublon consécutif."""
    pts = [tuple(poly[0])]
    for p in poly[1:]:
        if math.hypot(p[0] - pts[-1][0], p[1] - pts[-1][1]) > 1e-9:
            pts.append(tuple(p))
    if math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) > 1e-9:
        pts.append(pts[0])
    return pts


def perimeter(poly):
    """Longueur (mm) du contour fermé `poly`."""
    pts = closed_points(poly)
    return sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))


def lerp(a, b, t):
    """Point situé à la fraction `t` du segment allant de `a` à `b`."""
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def _restart_on_edge(pts, i, t):
    """Le contour fermé `pts` (voir `closed_points`) reparti du point situé à la fraction `t` de son côté
    `i`, dans le même sens de parcours."""
    start = lerp(pts[i], pts[i + 1], t)
    body = pts[:-1]                                            # sommets sans le point de fermeture répété
    rotated = [start] + [body[(i + 1 + k) % len(body)] for k in range(len(body))] + [start]
    # Départ confondu avec un sommet (t proche de 0 ou de 1) : pas de point en double.
    cleaned = [rotated[0]]
    for q in rotated[1:]:
        if math.hypot(q[0] - cleaned[-1][0], q[1] - cleaned[-1][1]) > 1e-9:
            cleaned.append(q)
    if math.hypot(cleaned[0][0] - cleaned[-1][0], cleaned[0][1] - cleaned[-1][1]) > 1e-9:
        cleaned.append(cleaned[0])
    return cleaned


def restart_at(poly, fraction, snap_edge_mm=1.0):
    """Le même contour fermé, reparti d'un autre point : celui qui se trouve à `fraction` (0 à 1) du périmètre
    depuis le départ d'origine. Le tracé garde son sens et sa forme ; seul le point de départ (et d'arrivée)
    change, pour que des passes successives ne démarrent pas, et ne finissent pas, toujours au même endroit
    (le départ et l'arrivée sont les deux points qui reçoivent le plus d'énergie : la tête y accélère, y
    ralentit, et le point de fermeture est touché deux fois).

    Si le point tombe sur un côté droit d'au moins `snap_edge_mm`, le départ est ramené au milieu de ce côté
    (jamais dans un coin, où la tête ralentit encore plus et où un arc d'entrée n'a pas de place). Sur une
    courbe faite de petits côtés, le point est pris tel quel. Un tracé ouvert, ou `fraction` nulle, renvoie
    le tracé d'origine, inchangé."""
    if not is_closed(poly):
        return poly
    frac = fraction % 1.0
    if frac <= 1e-9:
        return poly
    pts = closed_points(poly)
    cum = [0.0]
    for i in range(len(pts) - 1):
        cum.append(cum[-1] + math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]))
    total = cum[-1]
    if total <= 0:
        return poly
    target = frac * total
    i = 0
    while i < len(pts) - 2 and cum[i + 1] < target:
        i += 1
    seg = cum[i + 1] - cum[i]
    if seg <= 1e-12:
        return poly
    t = 0.5 if seg >= snap_edge_mm else (target - cum[i]) / seg
    return _restart_on_edge(pts, i, t)


def restart_mid_longest_edge(pts):
    """Le contour fermé `pts` (voir `closed_points`) reparti du milieu de son plus long côté : un départ au
    milieu d'un côté droit laisse la place à l'arc d'entrée des deux côtés (au coin d'un trou, il sortirait
    du trou)."""
    n = len(pts) - 1
    i = max(range(n), key=lambda k: math.hypot(pts[k + 1][0] - pts[k][0], pts[k + 1][1] - pts[k][1]))
    return _restart_on_edge(pts, i, 0.5)
