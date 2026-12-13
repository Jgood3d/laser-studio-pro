"""Ponts de maintien (micro-joints) des découpes, sans Qt.

Un pont est un court tronçon du contour que le laser ne coupe pas : la pièce reste attachée à la plaque
jusqu'à la fin du job, puis se détache d'un geste (un coup de cutter ou de pince). Sans pont, une pièce
détachée peut bouger, basculer ou tomber dans le nid d'abeille, et le laser qui passe ensuite la brûle ou
la déplace.

Règles :
  * seuls les contours FERMÉS sont concernés (un tracé ouvert n'enferme aucune pièce) ;
  * `count` ponts, répartis à égale distance le long du contour ; la largeur `width` (mm) se mesure le
    long du tracé ;
  * un contour trop court pour porter ses ponts en garde moins (voir `effective_count`), voire aucun : on
    préfère couper complètement une petite pièce plutôt que de la laisser tenir par un pont plus large que
    ce qui reste coupé ;
  * le résultat est la liste des tronçons À COUPER (les ponts en sont exclus) ;
  * des ponts peuvent aussi être posés à la souris (outil Modifier › Pont) : `manual_centres` retrouve ceux d'un
    contour, `cut_runs_at` coupe entre eux ; ils remplacent alors les ponts répartis de ce contour.
"""
import math

from laser_studio.vector.contour import closed_points, is_closed, lerp

# Longueur minimale de coupe (en nombre de largeurs de pont) entre deux ponts : en dessous, les ponts se
# touchent presque et la pièce n'est plus vraiment découpée.
MIN_CUT_RUN_FACTOR = 2.0


def effective_count(total_length, count, width):
    """Nombre de ponts réellement posés sur un contour de longueur `total_length`.

    Chaque tronçon coupé entre deux ponts doit faire au moins MIN_CUT_RUN_FACTOR fois la largeur d'un
    pont. Renvoie 0 quand même un seul pont ne respecte pas cette règle (petite pièce) ou quand les
    réglages n'ont pas de sens (nombre ou largeur nuls)."""
    if count <= 0 or width <= 0 or total_length <= 0:
        return 0
    # N ponts : N tronçons coupés de (total_length / N - width) chacun.
    n = int(count)
    while n >= 1 and total_length / n - width < MIN_CUT_RUN_FACTOR * width:
        n -= 1
    return max(n, 0)


def _slice(pts2, cum2, a, b):
    """Points du tracé entre les abscisses curvilignes a < b (tracé « doublé » : le contour deux fois de
    suite, pour pouvoir passer par le point de départ sans cas particulier)."""
    out = []
    n = len(pts2)
    for i in range(n - 1):
        s0, s1 = cum2[i], cum2[i + 1]
        if s1 <= a or s0 >= b or s1 - s0 <= 1e-12:
            continue
        lo, hi = max(a, s0), min(b, s1)
        p_lo = lerp(pts2[i], pts2[i + 1], (lo - s0) / (s1 - s0))
        p_hi = lerp(pts2[i], pts2[i + 1], (hi - s0) / (s1 - s0))
        if not out:
            out.append(p_lo)
        out.append(p_hi)
    return out


def cut_runs(poly, count, width, offset_fraction=0.5):
    """Tronçons À COUPER d'un contour fermé auquel on pose `count` ponts de `width` mm.

    Renvoie une liste de tracés (liste de points (x, y)), dans le sens du contour. Si aucun pont ne peut
    être posé (tracé ouvert, contour trop court, réglages nuls), renvoie `[poly]` : le tracé d'origine,
    inchangé.

    offset_fraction : place le centre du premier pont à cette fraction de l'écart entre deux ponts (0,5 :
    ponts centrés entre le point de départ et le suivant, donc jamais sur le point de départ du tracé)."""
    if not is_closed(poly):
        return [poly]
    pts = closed_points(poly)
    cum = [0.0]
    for i in range(len(pts) - 1):
        cum.append(cum[-1] + math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]))
    total = cum[-1]
    n = effective_count(total, count, width)
    if n == 0:
        return [poly]

    # Le contour deux fois de suite : un tronçon qui passe par le point de départ n'est plus un cas à part.
    pts2 = pts[:-1] + pts
    cum2 = cum[:-1] + [c + total for c in cum]
    pitch = total / n
    runs = []
    for k in range(n):
        centre = (k + offset_fraction) * pitch
        start = centre + width / 2.0            # fin du pont k
        end = centre + pitch - width / 2.0      # début du pont k + 1
        run = _slice(pts2, cum2, start, end)
        if len(run) >= 2:
            runs.append(run)
    return runs or [poly]


def tab_positions(poly, count, width, offset_fraction=0.5):
    """Centres (x, y) des ponts posés sur `poly` (pour un aperçu ou un test) ; liste vide si aucun."""
    if not is_closed(poly):
        return []
    pts = closed_points(poly)
    cum = [0.0]
    for i in range(len(pts) - 1):
        cum.append(cum[-1] + math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]))
    total = cum[-1]
    n = effective_count(total, count, width)
    if n == 0:
        return []
    pts2 = pts[:-1] + pts
    cum2 = cum[:-1] + [c + total for c in cum]
    out = []
    for k in range(n):
        s = ((k + offset_fraction) * total / n)
        for i in range(len(pts2) - 1):
            if cum2[i] <= s <= cum2[i + 1] and cum2[i + 1] - cum2[i] > 1e-12:
                out.append(lerp(pts2[i], pts2[i + 1], (s - cum2[i]) / (cum2[i + 1] - cum2[i])))
                break
    return out



# Un pont posé à la souris appartient au contour qui passe à moins de cela (le kerf déplace un peu le contour).
MANUAL_SNAP_MM = 1.0


def _lengths(poly):
    pts = closed_points(poly)
    cum = [0.0]
    for i in range(len(pts) - 1):
        cum.append(cum[-1] + math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]))
    return pts, cum


def position_on(poly, point):
    """(abscisse curviligne, distance) du point du contour fermé `poly` le plus proche de `point`."""
    pts, cum = _lengths(poly)
    best = (0.0, float("inf"))
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        dx, dy = x1 - x0, y1 - y0
        length2 = dx * dx + dy * dy
        t = 0.0 if length2 < 1e-12 else min(1.0, max(0.0, ((point[0] - x0) * dx + (point[1] - y0) * dy) / length2))
        dist = math.hypot(x0 + dx * t - point[0], y0 + dy * t - point[1])
        if dist < best[1]:
            best = (cum[i] + (cum[i + 1] - cum[i]) * t, dist)
    return best


def manual_centres(poly, points, snap=MANUAL_SNAP_MM):
    """Abscisses (triées) des ponts posés à la souris (`points`, (x, y) en mm) qui tombent sur ce contour fermé."""
    if not is_closed(poly):
        return []
    found = (position_on(poly, point) for point in points)
    return sorted(s for s, dist in found if dist <= snap)


def cut_runs_at(poly, centres, width):
    """Tronçons À COUPER d'un contour fermé dont les ponts, larges de `width` mm, sont centrés aux abscisses
    `centres` (triées) ; `[poly]` s'il n'y en a aucun. Deux ponts trop proches se fondent en un."""
    if not centres or not is_closed(poly) or width <= 0:
        return [poly]
    pts, cum = _lengths(poly)
    total = cum[-1]
    pts2 = pts[:-1] + pts
    cum2 = cum[:-1] + [c + total for c in cum]
    runs = []
    for k, centre in enumerate(centres):
        following = centres[k + 1] if k + 1 < len(centres) else centres[0] + total
        start, end = centre + width / 2.0, following - width / 2.0
        if end - start > 1e-6:
            run = _slice(pts2, cum2, start, end)
            if len(run) >= 2:
                runs.append(run)
    return runs or [poly]
