"""Cibles de l'accroche du canevas, calculées sur les tracés des objets (repère monde, mm) : extrémités et coins,
milieux des côtés et des arcs, centres, quadrants des ellipses, intersections des contours. Le calcul est fait sur
des listes de points ; seul `object_targets` lit les tracés Qt d'un objet.

    targets = SnapTargets.build(objects)
    targets.nearest((x, y), radius_mm, kinds={"end", "mid"})      # ((x, y), "end") ou None
    targets.align((x, y), radius_mm)                              # ((x, y), [repères]) ou None
"""
import math

from PyQt6.QtCore import QPointF
from PyQt6.QtGui import QTransform

END, MID, CENTER, QUADRANT, INTERSECTION, ALIGN = "end", "mid", "center", "quadrant", "intersection", "align"
KINDS = (END, MID, CENTER, QUADRANT, INTERSECTION, ALIGN)
# Virage (degrés) au-delà duquel un sommet est un coin ; en dessous, un point d'une courbe aplatie.
CORNER_DEG = 25.0
# Au-delà de ce nombre de segments près du curseur, les intersections ne sont pas cherchées (fluidité).
MAX_NEAR_SEGMENTS = 300


def _turn_deg(a, b, c):
    """Angle (degrés) dont tourne le chemin a -> b -> c en b."""
    v1, v2 = (b[0] - a[0], b[1] - a[1]), (c[0] - b[0], c[1] - b[1])
    n1, n2 = math.hypot(*v1), math.hypot(*v2)
    if n1 < 1e-9 or n2 < 1e-9:
        return 0.0
    cos = max(-1.0, min(1.0, (v1[0] * v2[0] + v1[1] * v2[1]) / (n1 * n2)))
    return math.degrees(math.acos(cos))


def corner_indices(points, closed):
    """Indices des coins d'une polyligne : ses extrémités (ouverte) et les sommets où elle tourne de plus de
    CORNER_DEG. Les points d'une courbe aplatie n'en sont pas."""
    n = len(points)
    if n < 2:
        return list(range(n))
    corners = []
    for i in range(n):
        if closed:
            a, c = points[i - 1], points[(i + 1) % n]
        elif i in (0, n - 1):
            corners.append(i)
            continue
        else:
            a, c = points[i - 1], points[i + 1]
        if _turn_deg(a, points[i], c) > CORNER_DEG:
            corners.append(i)
    return corners


def _point_at_length(points, target):
    walked = 0.0
    for a, b in zip(points, points[1:]):
        step = math.hypot(b[0] - a[0], b[1] - a[1])
        if walked + step >= target and step > 0:
            t = (target - walked) / step
            return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        walked += step
    return points[-1]


def run_midpoints(points, corners, closed):
    """Milieu (à mi-longueur) de chaque côté ou arc entre deux coins consécutifs ; un contour fermé sans coin
    (cercle) n'en a pas."""
    if len(corners) < (1 if closed else 2):
        return []
    runs = []
    stops = corners + ([corners[0] + len(points)] if closed else [])
    ring = points + points if closed else points
    for start, end in zip(stops, stops[1:]):
        runs.append(ring[start:end + 1])
    mids = []
    for run in runs:
        length = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(run, run[1:]))
        if length > 1e-6:
            mids.append(_point_at_length(run, length / 2))
    return mids


def segment_intersection(p1, p2, p3, p4):
    """Point d'intersection des segments [p1 p2] et [p3 p4], ou None (parallèles ou disjoints)."""
    d1 = (p2[0] - p1[0], p2[1] - p1[1])
    d2 = (p4[0] - p3[0], p4[1] - p3[1])
    den = d1[0] * d2[1] - d1[1] * d2[0]
    if abs(den) < 1e-12:
        return None
    t = ((p3[0] - p1[0]) * d2[1] - (p3[1] - p1[1]) * d2[0]) / den
    u = ((p3[0] - p1[0]) * d1[1] - (p3[1] - p1[1]) * d1[0]) / den
    if -1e-9 <= t <= 1 + 1e-9 and -1e-9 <= u <= 1 + 1e-9:
        return p1[0] + d1[0] * t, p1[1] + d1[1] * t
    return None


def object_targets(obj):
    """(points [(x, y, genre)], polylignes [[(x, y)…]]) d'un objet, repère monde (mm)."""
    path = obj.world_path()
    points, polylines = [], []
    for poly in path.toSubpathPolygons(QTransform()):
        pts = [(p.x(), p.y()) for p in poly]
        if len(pts) < 1:
            continue
        closed = len(pts) > 2 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 1e-6
        ring = pts[:-1] if closed else pts
        corners = corner_indices(ring, closed)
        points += [(*ring[i], END) for i in corners]
        points += [(*p, MID) for p in run_midpoints(ring, corners, closed)]
        polylines.append(pts)
    box = path.boundingRect()
    if box.width() > 0 or box.height() > 0:
        points.append((box.center().x(), box.center().y(), CENTER))
    if getattr(obj, "shape_type", None) == "Ellipse":
        # Quadrants : milieux des côtés du cadre local, portés par la transformation (rotation comprise).
        local = obj.local_path().boundingRect()
        transform = obj.world_transform()
        for x, y in ((local.left(), local.center().y()), (local.right(), local.center().y()),
                     (local.center().x(), local.top()), (local.center().x(), local.bottom())):
            p = transform.map(QPointF(x, y))
            points.append((p.x(), p.y(), QUADRANT))
    return points, polylines


class SnapTargets:
    """Cibles de tous les objets, calculées une fois (le canevas les oublie quand le document change)."""

    def __init__(self, points=(), polylines=()):
        self.points = list(points)                          # [(x, y, genre)]
        self.segments = []                                  # [(a, b, n° de polyligne, n° du segment)]
        for k, poly in enumerate(polylines):
            for i, (a, b) in enumerate(zip(poly, poly[1:])):
                self.segments.append((a, b, k, i))

    @classmethod
    def build(cls, objects):
        """Cibles de l'accroche de tous les objets donnés."""
        points, polylines = [], []
        for obj in objects:
            try:
                p, lines = object_targets(obj)
            except Exception:   # objet sans tracé calculable (image sans cadre…) : rien à accrocher
                continue
            points += p
            polylines += lines
        return cls(points, polylines)

    def nearest(self, pos, radius, kinds):
        """((x, y), genre) de la cible la plus proche de `pos` à moins de `radius`, parmi `kinds`, ou None."""
        best, best_d = None, radius
        for x, y, kind in self.points:
            if kind in kinds:
                d = math.hypot(x - pos[0], y - pos[1])
                if d <= best_d:
                    best, best_d = ((x, y), kind), d
        if INTERSECTION in kinds:
            for point in self._intersections(pos, radius):
                d = math.hypot(point[0] - pos[0], point[1] - pos[1])
                if d < best_d:                              # un coin au même endroit garde la priorité
                    best, best_d = (point, INTERSECTION), d
        return best

    def _intersections(self, pos, radius):
        x, y = pos
        near = [s for s in self.segments
                if min(s[0][0], s[1][0]) - radius <= x <= max(s[0][0], s[1][0]) + radius
                and min(s[0][1], s[1][1]) - radius <= y <= max(s[0][1], s[1][1]) + radius]
        if len(near) > MAX_NEAR_SEGMENTS:
            return []
        found = []
        for i, (a, b, poly_a, seg_a) in enumerate(near):
            for c, d, poly_b, seg_b in near[i + 1:]:
                if poly_a == poly_b and abs(seg_a - seg_b) <= 1:
                    continue                                # segments voisins : leur sommet commun
                point = segment_intersection(a, b, c, d)
                if point is not None:
                    found.append(point)
        return found

    def align(self, pos, radius, kinds=(END, MID, CENTER, QUADRANT)):
        """Alignement sur les cibles : ((x, y) recalé, [(x, y) des cibles alignées]) si `pos` tombe à moins de
        `radius` de la verticale ou de l'horizontale d'une cible, sinon None."""
        best_x = best_y = None
        dx_best = dy_best = radius
        for x, y, kind in self.points:
            if kind not in kinds:
                continue
            if abs(x - pos[0]) <= dx_best and abs(y - pos[1]) > 1e-9:
                best_x, dx_best = (x, y), abs(x - pos[0])
            if abs(y - pos[1]) <= dy_best and abs(x - pos[0]) > 1e-9:
                best_y, dy_best = (x, y), abs(y - pos[1])
        if best_x is None and best_y is None:
            return None
        snapped = (best_x[0] if best_x else pos[0], best_y[1] if best_y else pos[1])
        return snapped, [ref for ref in (best_x, best_y) if ref is not None]


def box_lines(box):
    """(x gauche, centre, droite), (y bas, centre, haut) d'un encombrement (x, y, largeur, hauteur)."""
    x, y, w, h = box
    return (x, x + w / 2, x + w), (y, y + h / 2, y + h)


def align_box(moving, others, tolerance):
    """Recalage d'un encombrement déplacé `moving` (x, y, largeur, hauteur) sur les bords et centres des
    encombrements `others` : (dx, dy, x aligné ou None, y aligné ou None), chaque axe à moins de `tolerance`."""
    xs, ys = box_lines(moving)
    result = []
    for axis, mine in ((0, xs), (1, ys)):
        best, best_d = None, tolerance
        for other in others:
            for theirs in box_lines(other)[axis]:
                for value in mine:
                    if abs(theirs - value) <= best_d:
                        best, best_d = (theirs - value, theirs), abs(theirs - value)
        result.append(best)
    (x, y) = result
    return (x[0] if x else 0.0), (y[0] if y else 0.0), (x[1] if x else None), (y[1] if y else None)


# Grille magnétique : carrée, isométrique (triangles équilatéraux, pour le dessin en perspective) ou polaire
# (cercles tous les `step` mm et rayons tous les POLAR_STEP_DEG autour du centre du plateau).
GRID_KINDS = ("square", "iso", "polar")
POLAR_STEP_DEG = 15.0
_ISO_ROW = math.sqrt(3) / 2


def grid_point(pos, step, kind="square", center=(0.0, 0.0)):
    """Nœud de la grille magnétique le plus proche de `pos` (x, y) mm."""
    x, y = pos
    if kind == "iso":
        row_h = step * _ISO_ROW
        best = None
        for j in (math.floor(y / row_h), math.ceil(y / row_h)):
            shift = (j % 2) * step / 2                  # une rangée sur deux décalée d'un demi-pas
            node = (round((x - shift) / step) * step + shift, j * row_h)
            d = math.hypot(node[0] - x, node[1] - y)
            if best is None or d < best[0]:
                best = (d, node)
        return best[1]
    if kind == "polar":
        dx, dy = x - center[0], y - center[1]
        radius = round(math.hypot(dx, dy) / step) * step
        angle = math.radians(round(math.degrees(math.atan2(dy, dx)) / POLAR_STEP_DEG) * POLAR_STEP_DEG)
        return center[0] + radius * math.cos(angle), center[1] + radius * math.sin(angle)
    return round(x / step) * step, round(y / step) * step


def equal_gap(moving, others, tolerance):
    """Espacements égaux (comme Figma) : un encombrement déplacé `moving` (x, y, largeur, hauteur) se cale pour
    laisser, avec un voisin de sa rangée (ou de sa colonne), le même écart qu'entre deux autres objets. Renvoie
    [(décalage, [(début, fin) des deux écarts égaux en mm]) ou None] pour x puis y."""
    result = []
    for axis in (0, 1):
        cross = 1 - axis

        def lo(box, a=axis):
            return box[a]

        def hi(box, a=axis):
            return box[a] + box[a + 2]

        def side_by_side(a, b, c=cross):
            return a[c] < b[c] + b[c + 2] and b[c] < a[c] + a[c + 2]

        row = [box for box in others if side_by_side(box, moving)]
        gaps = [(lo(b) - hi(a), a, b) for a in row for b in row if lo(b) - hi(a) > 1e-6 and side_by_side(a, b)]
        best = None
        for gap, a, b in gaps:
            for neighbour in row:
                for shift in (hi(neighbour) + gap - lo(moving), lo(neighbour) - gap - hi(moving)):
                    if abs(shift) <= tolerance and (best is None or abs(shift) < abs(best[0])):
                        best = (shift, a, b, neighbour)
        if best is None:
            result.append(None)
            continue
        shift, a, b, neighbour = best
        placed = list(moving)
        placed[axis] += shift
        mid = (max(moving[cross], neighbour[cross]) + min(moving[cross] + moving[cross + 2],
                                                         neighbour[cross] + neighbour[cross + 2])) / 2
        ref_mid = (max(a[cross], b[cross]) + min(a[cross] + a[cross + 2], b[cross] + b[cross + 2])) / 2
        new_gap = (hi(neighbour), lo(placed)) if lo(placed) >= hi(neighbour) else (hi(placed), lo(neighbour))

        def segment(start, end, at):
            return ((start, at), (end, at)) if axis == 0 else ((at, start), (at, end))
        result.append((shift, [segment(hi(a), lo(b), ref_mid), segment(*new_gap, mid)]))
    return result
