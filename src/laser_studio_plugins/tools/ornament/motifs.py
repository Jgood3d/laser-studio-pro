"""Motifs of the Christmas baubles, pure geometry (without Qt): stars, firs, Santa Claus, snowman, gift.

Local reference of a motif: X to the right, Y upwards, in mm; the "top" of the motif is its summit (tip of the
fir, cap of Santa Claus…), its "bottom" is its foot. A motif is made of three lists of polygons:

    solids  full shapes, which weld together
    cuts    cuts in these full shapes (face of Santa Claus, eyes, slot of the ribbon…)
    late    full shapes added AFTER the cuts (moustache and nose in the hollowed face)

All polygons are read by `region.py`, which puts them counterclockwise before welding them: the orientation
written here does not matter.
"""
from __future__ import annotations

import math
from collections.abc import Sequence

from laser_studio.plugin_api import plate_shapes

# Communs avec la guirlande (vector/plate_shapes.py) ; aussi lus ici : om.star_polygon, om.point_in_polygon.
circle, star_polygon = plate_shapes.circle, plate_shapes.star_polygon
point_in_polygon = plate_shapes.point_in_polygon

Point = tuple[float, float]
Polygon = list[Point]

# Plus petite largeur de matière ou de trou que le laser tient proprement (mm). Un détail plus fin est omis.
MIN_DETAIL_MM = 1.2

STAR_STYLES = ("5 branches", "4 branches", "8 branches", "Mixte")
TREE_STYLES = ("Classique", "Simple", "Fin")
HOLLY_STYLES = ("Trio", "Duo")


def ellipse(cx, cy, rx, ry, n=48) -> Polygon:
    """Ellipse as a polygon.

    Args:
        cx: X of the centre.
        cy: Y of the centre.
        rx: half width.
        ry: half height.
        n: number of points.

    Returns:
        The polygon.
    """
    return [(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n)]


def rect(x0, y0, x1, y1) -> Polygon:
    """Rectangle as a polygon.

    Args:
        x0: left.
        y0: bottom.
        x1: right.
        y1: top.

    Returns:
        The 4 corners, counterclockwise.
    """
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def star_points_for(style, index):
    """Number of branches of the `index`-th star for a style ("Mixed" alternates 5, 4 and 8).

    Args:
        style: star style name.
        index: rank of the star.

    Returns:
        The number of branches: 4, 5 or 8.
    """
    if style == "Mixte":
        return (5, 4, 8)[index % 3]
    return {"4 branches": 4, "8 branches": 8}.get(style, 5)


class MotifShape:
    """Polygons of one motif: solids, cuts and late additions."""

    def __init__(self, solids, cuts=(), late=()):
        self.solids: list[Polygon] = [list(p) for p in solids]
        self.cuts: list[Polygon] = [list(p) for p in cuts]
        self.late: list[Polygon] = [list(p) for p in late]

    def _points(self):
        return [p for poly in self.solids + self.late for p in poly]

    @property
    def ymin(self):
        """Lowest ordinate of the material."""
        return min(p[1] for p in self._points())

    @property
    def ymax(self):
        """Highest ordinate of the material."""
        return max(p[1] for p in self._points())

    @property
    def width(self):
        """Width of the motif."""
        xs = [p[0] for p in self._points()]
        return max(xs) - min(xs)

    @property
    def height(self):
        """Height of the motif."""
        return self.ymax - self.ymin

    def contains(self, x, y):
        """True if (x, y) is in material of the motif (full shapes minus cuts, plus late shapes).

        Args:
            x: abscissa in mm.
            y: ordinate in mm.

        Returns:
            True in the material.
        """
        if any(point_in_polygon(x, y, p) for p in self.late):
            return True
        return any(point_in_polygon(x, y, p) for p in self.solids) and not any(
            point_in_polygon(x, y, c) for c in self.cuts)

    def axis_top(self):
        """Height of the highest point of the axis (x = 0) which is in material: where the hanging rod or the tip
        sinking into the ring is attached.

        Returns:
            The Y in mm.
        """
        return self._scan(self.ymax, self.ymin)

    def axis_bottom(self):
        """Same for the lowest point of the axis: where the motif rests on the ring.

        Returns:
            The Y in mm.
        """
        return self._scan(self.ymin, self.ymax)

    def _scan(self, start, stop, steps=400):
        for i in range(steps + 1):
            y = start + (stop - start) * i / steps
            if self.contains(1e-6, y):  # à peine décalé de l'axe : un sommet exactement sur l'axe fausserait le test
                return y
        return (self.ymax + self.ymin) / 2.0

    def transformed(self, rotation=0.0, dx=0.0, dy=0.0):
        """Copy rotated by `rotation` degrees around the origin then offset by (dx, dy).

        Args:
            rotation: angle in degrees.
            dx: shift along X in mm.
            dy: shift along Y in mm.

        Returns:
            A new `MotifShape`.
        """
        a = math.radians(rotation)
        ca, sa = math.cos(a), math.sin(a)

        def move(poly):
            return [(x * ca - y * sa + dx, x * sa + y * ca + dy) for x, y in poly]

        return MotifShape([move(p) for p in self.solids], [move(p) for p in self.cuts], [move(p) for p in self.late])


# ---------------------------------------------------------------------------------------------------------
# Sapin
# ---------------------------------------------------------------------------------------------------------

def tree_shape(h, style="Classique") -> MotifShape:
    """Tiered fir of height `h`, foot at (0, 0), ONE simple contour.

    Args:
        h: height in mm.
        style: "Simple", "Fin" or any other for three tiers.

    Returns:
        The `MotifShape`.
    """
    tiers = {"Simple": 1, "Fin": 5}.get(style, 3)
    top_w = {"Simple": 0.55, "Fin": 0.50}.get(style, 0.62) * h
    trunk_w = max(1.6, 0.09 * h)
    trunk_h = 0.12 * h
    bottoms = [trunk_h + (h - trunk_h) * k / tiers for k in range(tiers)]
    widths = [top_w * (1.0 - 0.5 * k / max(tiers - 1, 1)) for k in range(tiers)]
    right: Polygon = [(0.0, h)]
    for k in range(tiers - 1, -1, -1):
        right.append((widths[k] / 2.0, bottoms[k]))
        if k > 0:
            # Le bord de l'étage du dessous repart un peu en retrait du coin de l'étage du dessus.
            right.append((widths[k] / 2.0 - 0.18 * widths[k], bottoms[k]))
    right += [(trunk_w / 2.0, trunk_h), (trunk_w / 2.0, 0.0)]
    left = [(-x, y) for x, y in reversed(right)][:-1]  # sans le sommet, déjà dans `right`
    return MotifShape([right + left])


# ---------------------------------------------------------------------------------------------------------
# Père Noël (tête)
# ---------------------------------------------------------------------------------------------------------

def _smooth_closed(points, iterations=2):
    """Rounded closed contour (Chaikin): the corners of the control polygon become curves."""
    for _ in range(iterations):
        out = []
        n = len(points)
        for i in range(n):
            (x0, y0), (x1, y1) = points[i], points[(i + 1) % n]
            out += [(0.75 * x0 + 0.25 * x1, 0.75 * y0 + 0.25 * y1), (0.25 * x0 + 0.75 * x1, 0.25 * y0 + 0.75 * y1)]
        points = out
    return points


def _capsule(x0, y0, x1, y1, n=10) -> Polygon:
    """Rectangle with half circle ends (fur band of the cap)."""
    r = (y1 - y0) / 2.0
    cy = (y0 + y1) / 2.0
    right = [(x1 - r + r * math.cos(math.radians(-90 + 180 * i / n)),
              cy + r * math.sin(math.radians(-90 + 180 * i / n)))
             for i in range(n + 1)]
    left = [(x0 + r + r * math.cos(math.radians(90 + 180 * i / n)), cy + r * math.sin(math.radians(90 + 180 * i / n)))
            for i in range(n + 1)]
    return right + left


def santa_shape(h) -> MotifShape:
    """Head of Santa Claus of height `h`, foot (bottom of the beard) at (0, 0): cap whose tip falls to the side with
    its pompom, rounded fur band, two lobed beard, hollowed face closed at the bottom by the moustache (two
    loops) and the nose. Everything is welded: the pompom touches the tip of the cap, the moustache the beard.
    Under ~17 mm of height, the face would be too thin: a full silhouette remains.

    Args:
        h: height in mm.

    Returns:
        The `MotifShape`.
    """
    s = h
    # Bonnet : le sommet est sur l'axe (là s'attache la suspente), la pointe retombe vers la droite.
    hat_ctrl = [(-0.29, 0.62), (-0.27, 0.78), (-0.17, 0.90), (-0.02, 0.96), (0.15, 0.95), (0.29, 0.90), (0.37, 0.82),
                (0.31, 0.80), (0.24, 0.80), (0.27, 0.70), (0.29, 0.62)]
    hat = _smooth_closed([(x * s, y * s) for x, y in hat_ctrl], 2)
    pompom = circle(0.375 * s, 0.80 * s, 0.075 * s, 32)          # posé à cheval sur la pointe du bonnet
    brim = _capsule(-0.37 * s, 0.555 * s, 0.37 * s, 0.675 * s)
    beard_ctrl = [(-0.36, 0.60), (-0.40, 0.46), (-0.37, 0.31), (-0.29, 0.17), (-0.20, 0.06), (-0.10, 0.0),
                  (-0.03, 0.05), (0.03, 0.05), (0.10, 0.0), (0.20, 0.06), (0.29, 0.17), (0.37, 0.31), (0.40, 0.46),
                  (0.36, 0.60)]
    beard = _smooth_closed([(x * s, y * s) for x, y in beard_ctrl], 2)
    solids = [hat, pompom, brim, beard]
    cuts: list[Polygon] = []
    late: list[Polygon] = []
    if 0.11 * s >= MIN_DETAIL_MM and 0.07 * s >= MIN_DETAIL_MM:
        cuts.append(ellipse(0.0, 0.505 * s, 0.215 * s, 0.085 * s))
        # Moustache : deux boucles qui se chevauchent au centre, soudées à la barbe sous le visage, puis le nez.
        late.append(ellipse(-0.10 * s, 0.425 * s, 0.13 * s, 0.055 * s))
        late.append(ellipse(0.10 * s, 0.425 * s, 0.13 * s, 0.055 * s))
        late.append(circle(0.0, 0.485 * s, 0.05 * s, 24))
    return MotifShape(solids, cuts, late)


# ---------------------------------------------------------------------------------------------------------
# Bonhomme de neige
# ---------------------------------------------------------------------------------------------------------

def snowman_shape(h) -> MotifShape:
    """Snowman of height `h`, foot at (0, 0): two balls and a top hat; eyes and buttons hollowed when it is large
    enough.

    Args:
        h: height in mm.

    Returns:
        The `MotifShape`.
    """
    s = h
    body = circle(0.0, 0.27 * s, 0.27 * s, 64)
    head = circle(0.0, 0.66 * s, 0.19 * s, 64)
    hat_brim = rect(-0.20 * s, 0.82 * s, 0.20 * s, 0.86 * s)
    hat_top = rect(-0.11 * s, 0.85 * s, 0.11 * s, 1.0 * s)
    cuts: list[Polygon] = []
    dot = 0.026 * s  # rayon d'un œil ou d'un bouton
    if 2 * dot >= MIN_DETAIL_MM:
        cuts += [circle(-0.07 * s, 0.69 * s, dot, 24), circle(0.07 * s, 0.69 * s, dot, 24),
                 circle(0.0, 0.34 * s, dot, 24), circle(0.0, 0.22 * s, dot, 24)]
    return MotifShape([body, head, hat_brim, hat_top], cuts)


# ---------------------------------------------------------------------------------------------------------
# Cadeau
# ---------------------------------------------------------------------------------------------------------

def gift_shape(h) -> MotifShape:
    """Gift parcel of height `h`, foot at (0, 0): box, lid, two loop bow; ribbon slot in the box and hollowed loops
    when they are large enough.

    Args:
        h: height in mm.

    Returns:
        The `MotifShape`.
    """
    s = h
    box = rect(-0.42 * s, 0.0, 0.42 * s, 0.57 * s)
    lid = rect(-0.46 * s, 0.56 * s, 0.46 * s, 0.72 * s)
    # Deux boucles écartées : un creux (~0,10 h) reste entre elles au-dessus du nœud, pour y loger la tige de la
    # suspente sans qu'elle recouvre les boucles. Le nœud les chevauche, elles sont soudées.
    loop_l = circle(-0.17 * s, 0.80 * s, 0.12 * s)
    loop_r = circle(0.17 * s, 0.80 * s, 0.12 * s)
    knot = circle(0.0, 0.76 * s, 0.075 * s)
    cuts: list[Polygon] = []
    if 0.07 * s >= MIN_DETAIL_MM:
        cuts.append(rect(-0.035 * s, 0.05 * s, 0.035 * s, 0.55 * s))
    if (0.12 - 0.05) * s >= MIN_DETAIL_MM:
        cuts += [circle(-0.17 * s, 0.80 * s, 0.05 * s), circle(0.17 * s, 0.80 * s, 0.05 * s)]
    return MotifShape([box, lid, loop_l, loop_r, knot], cuts)


# ---------------------------------------------------------------------------------------------------------
# Croissant de lune, houx, bougie, cloche
# ---------------------------------------------------------------------------------------------------------

def _arc(cx, cy, r, a0, a1, n=40):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def moon_shape(h) -> MotifShape:
    """Crescent moon of height `h`, open to the right, foot at (0, 0). The two tips are blunted (stopped before the
    meeting point of the circles) so as not to break.

    Args:
        h: height in mm.

    Returns:
        The `MotifShape`.
    """
    big = h / 2.0
    inner, dx = 0.82 * big, 0.42 * big
    # Les deux cercles se coupent en x = (R² - r² + dx²) / (2 dx).
    x_cut = (big * big - inner * inner + dx * dx) / (2.0 * dx)
    y_cut = math.sqrt(max(big * big - x_cut * x_cut, 0.0))
    a_out = math.degrees(math.atan2(y_cut, x_cut))
    a_in = math.degrees(math.atan2(y_cut, x_cut - dx))
    outer_arc = _arc(0.0, big, big, a_out, 360.0 - a_out)        # grand arc, par la gauche
    # Le petit arc s'arrête 5° avant les pointes : elles sont émoussées au lieu de finir en lame de 0 mm.
    inner_arc = _arc(dx, big, inner, 360.0 - a_in + 5.0, a_in - 5.0)  # petit arc, retour par la gauche
    return MotifShape([outer_arc + inner_arc])


def _holly_leaf(length, width, lobes=3) -> Polygon:
    """Holly leaf along +Y: base at (0, 0), tip at (0, length), `lobes` points on each side."""
    n = 36
    side = []
    for i in range(n + 1):
        t = i / n
        envelope = math.sin(math.pi * t) ** 0.75
        teeth = 0.62 + 0.38 * (1.0 - abs(math.sin(lobes * math.pi * t)))   # pointes vives, creux arrondis
        side.append((width / 2.0 * envelope * teeth, length * t))
    return [(-x, y) for x, y in side] + [(x, y) for x, y in reversed(side[1:-1])]


def holly_shape(h, style="Trio") -> MotifShape:
    """Holly of height `h`, berries at the bottom: three leaves ("Trio", the central one straight) or two ("Duo").

    Args:
        h: height in mm.
        style: "Duo" for two leaves, otherwise three.

    Returns:
        The `MotifShape`.
    """
    leaf_len, leaf_w = 0.82 * h, 0.34 * h
    leaves = []
    angles = (-42.0, 0.0, 42.0) if style != "Duo" else (-30.0, 30.0)
    for a in angles:
        scale = 1.0 if abs(a) < 1 else 0.82
        leaf = _holly_leaf(leaf_len * scale, leaf_w * scale)
        t = math.radians(a)
        leaves.append([(x * math.cos(t) + y * math.sin(t), -x * math.sin(t) + y * math.cos(t) + 0.10 * h)
                       for x, y in leaf])
    r = 0.095 * h
    berries = [circle(-0.8 * r, 0.10 * h, r), circle(0.8 * r, 0.10 * h, r), circle(0.0, 0.10 * h + 1.1 * r, r)]
    shape = MotifShape(leaves + berries)
    # Le bas des baies est le point le plus bas : on remet le pied en y = 0.
    low = min(p[1] for poly in shape.solids for p in poly)
    return shape.transformed(0.0, 0.0, -low)


def _min_gap(inner: Sequence[Point], outer: Sequence[Point], above=-math.inf) -> float:
    """Smallest distance from the vertices of `inner` to the sides of `outer` located above `above`: the wall which
    separates them (lower down, another full shape doubles the wall).

    Args:
        inner: vertices of the inner contour.
        outer: outer contour.
        above: only the sides above this Y count.

    Returns:
        The distance in mm, infinite without side.
    """
    best = math.inf
    for i, (ax, ay) in enumerate(outer):
        bx, by = outer[(i + 1) % len(outer)]
        if min(ay, by) <= above:
            continue
        dx, dy = bx - ax, by - ay
        length = dx * dx + dy * dy or 1e-12
        for px, py in inner:
            t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / length))
            best = min(best, math.hypot(px - ax - t * dx, py - ay - t * dy))
    return best


def candle_shape(h) -> MotifShape:
    """Candle of height `h`, foot at (0, 0): saucer, body, drop shaped flame welded to the body; the flame is
    hollowed when it is large enough.

    Args:
        h: height in mm.

    Returns:
        The `MotifShape`.
    """
    s = h
    body_w = max(0.22 * s, 2 * MIN_DETAIL_MM)
    dish_h = max(0.06 * s, MIN_DETAIL_MM)
    dish = rect(-0.18 * s, 0.0, 0.18 * s, dish_h)
    body = rect(-body_w / 2.0, dish_h - 0.5, body_w / 2.0, 0.68 * s)
    flame_r = 0.075 * s
    cy = 0.74 * s
    flame = [(0.0, 0.97 * s)]                                    # pointe
    # rond de la goutte : du côté droit au côté gauche, par le bas
    for i in range(1, 24):
        a = math.radians(35.0 - 250.0 * i / 23)
        flame.append((flame_r * 1.15 * math.cos(a), cy + flame_r * math.sin(a)))
    cuts: list[Polygon] = []
    # Évidement de la flamme : il laisse au moins MIN_DETAIL_MM de paroi tout autour (le col de la flamme), sinon il
    # est rétréci, et omis s'il devient plus étroit que le laser ne sait le découper.
    rx = 0.42 * flame_r
    while 2 * rx >= MIN_DETAIL_MM:
        hollow = ellipse(0.0, cy + 0.12 * flame_r, rx, rx * 0.55 / 0.42, 24)
        if _min_gap(hollow, flame, above=0.68 * s) >= MIN_DETAIL_MM:     # sous 0,68 h : le corps
            cuts.append(hollow)
            break
        rx *= 0.9
    return MotifShape([dish, body, flame], cuts)


def _chaikin(points, iterations=2):
    for _ in range(iterations):
        out = [points[0]]
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            out += [(0.75 * x0 + 0.25 * x1, 0.75 * y0 + 0.25 * y1), (0.25 * x0 + 0.75 * x1, 0.25 * y0 + 0.75 * y1)]
        out.append(points[-1])
        points = out
    return points


def bell_shape(h) -> MotifShape:
    """Bell of height `h`, foot (bottom of the clapper) at (0, 0): knob, flared dome, rim, clapper.

    Args:
        h: height in mm.

    Returns:
        The `MotifShape`.
    """
    s = h
    half = [(0.0, 0.88), (0.07, 0.86), (0.12, 0.80), (0.15, 0.68), (0.17, 0.54), (0.20, 0.40), (0.25, 0.26),
            (0.31, 0.17), (0.34, 0.14), (0.34, 0.10)]
    half = _chaikin([(x * s, (y * 0.9 + 0.05) * s) for x, y in half], 2)
    right = half + [(0.0, half[-1][1])]
    body = right + [(-x, y) for x, y in reversed(right[1:-1])]
    # Le bouton s'enfonce dans le haut du dôme (sommet à 0,842 h) : sans chevauchement il flotterait au-dessus.
    knob = circle(0.0, 0.875 * s, 0.055 * s, 24)
    clapper = circle(0.0, 0.07 * s, 0.075 * s, 32)
    # Une tige relie le battant à l'intérieur de la cloche : sans elle, il ne toucherait le rebord que d'un point.
    stem_w = max(MIN_DETAIL_MM, 0.06 * s)
    stem = rect(-stem_w / 2.0, 0.07 * s, stem_w / 2.0, 0.24 * s)
    return MotifShape([body, knob, clapper, stem])


def bulb_shape(h) -> MotifShape:
    """Garland bulb of height `h`, the socket at the top (hanging point), foot of the bulb at y = 0.

    Args:
        h: height in mm.

    Returns:
        The `MotifShape`.
    """
    s = h
    return MotifShape([circle(0.0, 0.42 * s, 0.34 * s, 40), rect(-0.13 * s, 0.66 * s, 0.13 * s, s)])


UPRIGHT_BUILDERS = {
    "Sapins": lambda h, style: tree_shape(h, style),
    "Père Noël": lambda h, style: santa_shape(h),
    "Bonhomme de neige": lambda h, style: snowman_shape(h),
    "Cadeaux": lambda h, style: gift_shape(h),
    "Lune": lambda h, style: moon_shape(h),
    "Houx": lambda h, style: holly_shape(h, style),
    "Bougie": lambda h, style: candle_shape(h),
    "Cloche": lambda h, style: bell_shape(h),
}
