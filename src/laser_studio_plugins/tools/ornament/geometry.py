"""Generator of customizable Christmas baubles (name + motifs), pure geometry.

LSP reference: X to the right, Y upwards, in mm. The centre of the bauble is at (0, 0) during the computation;
`OrnamentGeometry.bounds` gives the real extent (the hanger goes beyond the top of the circle).

This module does not depend on Qt. It describes the SHAPES, not their assembly:

    outer   full shapes which form the body of the bauble (disc, hanger)
    voids   zones to hollow out of the body (inner disc: only the ring is kept)
    solids  full shapes added in the void (flakes, hanging rods, support bar); they are clipped to the outer
    disc, never beyond
    holes   holes removed last (string hole)
    text    where and at which scale to place the contour of the name

The welding of all these shapes (union / subtraction, including the counters of the letters a, e, o…) is done by
`region.py`, with the boolean operations of QPainterPath: the laser must never follow a contour which crosses
material, otherwise it cuts out the inside of a letter or of a flake.
"""
from __future__ import annotations

import math
import random
from collections.abc import Sequence

from laser_studio.plugin_api import plate_shapes

from .fills import FILL_KINDS, MIN_PITCH_MM, antler_shapes, fill_shapes
from .motifs import (
    HOLLY_STYLES, STAR_STYLES, TREE_STYLES, UPRIGHT_BUILDERS, MotifShape, bulb_shape, star_points_for, star_polygon,
)

Point = tuple[float, float]
Polygon = list[Point]

# Le contour du prénom (region.text_path) a des majuscules de TEXT_CAP_REF unités : « Taille du prénom » réglée à
# la main est la hauteur des majuscules en mm, comme dans les autres outils à texte.
TEXT_CAP_REF = 100.0
HANGERS = ("Anneau", "Bouchon", "Capuchon", "Aucun")
RADIAL_MOTIFS = ("Flocons", "Étoiles")                       # symétriques : une pointe vers l'anneau
UPRIGHT_MOTIFS = tuple(UPRIGHT_BUILDERS)                    # ont un haut et un bas
GARLAND_MOTIFS = ("Guirlande",)                            # un fil d'ampoules d'un côté à l'autre du haut
MOTIFS = ("Flocons", "Étoiles", "Sapins", "Père Noël", "Bonhomme de neige", "Cadeaux", "Lune", "Houx", "Bougie",
          "Cloche", "Guirlande", "Aucun")
FLAKE_LAYOUTS = ("Suspendus", "Haut et bas", "Haut", "Bas")
FLAKE_STYLES = ("Classique", "Dentelle", "Étoile")
# Styles proposés selon le motif.
MOTIF_STYLES = {
    "Flocons": FLAKE_STYLES,
    "Étoiles": STAR_STYLES,
    "Sapins": TREE_STYLES,
    "Père Noël": ("Classique",),
    "Bonhomme de neige": ("Classique",),
    "Cadeaux": ("Classique",),
    "Lune": ("Classique",),
    "Houx": HOLLY_STYLES,
    "Bougie": ("Classique",),
    "Cloche": ("Classique",),
    "Guirlande": ("Classique",),
}
# Taille proposée par défaut selon le motif (mm).
MOTIF_DEFAULT_SIZE = {"Flocons": 16.0, "Étoiles": 12.0, "Sapins": 20.0, "Père Noël": 26.0,
                      "Bonhomme de neige": 24.0, "Cadeaux": 18.0, "Lune": 16.0, "Houx": 18.0, "Bougie": 22.0,
                      "Cloche": 18.0, "Guirlande": 10.0}
NAME_MODES = ("Découpé", "Gravé")        # Découpé : lettres soudées à l'anneau ; Gravé : lettres gravées sur une bande
FILLS = ("Aucun",) + FILL_KINDS          # remplissages à motif des zones au-dessus et au-dessous du prénom
FILL_ZONES = ("Haut et bas", "Haut", "Bas")
CROWNS = ("Aucune", "Bois de renne")
SUPPORTS = ("Barre", "Bandeau", "Aucun")  # Bandeau : une barre sous le prénom ET une au niveau du haut des lettres

# Précision des cercles : l'écart à un vrai cercle reste sous 0,03 mm jusqu'à 400 mm de diamètre.
CIRCLE_POINTS = 180
# Largeur de matière minimale d'un flocon ou d'une suspente que le laser tient sans casser (mm).
MIN_STEM_MM = 1.2
# Suspente d'un motif (le fil qui le relie à l'anneau) : largeur automatique, plus large que la tige d'un flocon.
STEM_AUTO_MIN_MM = 2.0
STEM_AUTO_RATIO = 0.12
# Paroi autour du trou de la ficelle : jamais sous 1,8 mm, et 3 % du diamètre sur une grande boule (plus lourde).
HOLE_WALL_MIN_MM = 1.8
HOLE_WALL_RATIO = 0.03
# Lettres trop petites pour tenir (découpées) ou pour se lire (gravées) : hauteur des majuscules, en mm.
SMALL_CUT_LETTERS_MM = 4.0
SMALL_ENGRAVED_LETTERS_MM = 3.0


class OrnamentError(ValueError):
    """Invalid parameters (the code is the translation key `ornament.err.<code>`)."""

    def __init__(self, code, **info):
        super().__init__(code)
        self.code = code
        self.info = info


class OrnamentParams:
    """Input parameters of a bauble."""

    def __init__(
        self,
        diameter=80.0,
        ring_width=4.0,
        hanger="Anneau",
        hole_diameter=3.0,
        name="",
        name_size=0.0,
        name_offset=None,
        support="Barre",
        bar_thickness=2.0,
        motif="Flocons",
        flake_layout="Suspendus",
        flake_style=None,
        flake_count=3,
        flake_size=16.0,
        motif_drop=0.0,
        stem_width=0.0,
        seed=1,
        name_mode="Découpé",
        band_height=0.0,
        band_frame=False,
        crown="Aucune",
        fill="Aucun",
        fill_zone="Haut et bas",
        fill_pitch=6.0,
        bridge=True,
    ):
        self.diameter = float(diameter)
        self.ring_width = float(ring_width)
        self.hanger = hanger
        self.hole_diameter = float(hole_diameter)
        self.name = name or ""
        # Hauteur du prénom en mm ; 0 = automatique (le prénom remplit la largeur de la boule).
        self.name_size = float(name_size)
        # Décalage vertical du prénom en mm (positif = vers le haut) ; None = selon la disposition.
        self.name_offset = None if name_offset is None else float(name_offset)
        self.support = support
        self.bar_thickness = float(bar_thickness)
        self.motif = motif
        self.flake_layout = flake_layout
        # None = le premier style du motif (« Classique » pour les flocons, « 5 branches » pour les étoiles…).
        self.flake_style = flake_style if flake_style is not None else MOTIF_STYLES.get(motif, ("Classique",))[0]
        self.flake_count = int(flake_count)
        self.flake_size = float(flake_size)
        # Écart du motif à l'anneau, en mm, vers le centre de la boule : positif = les motifs du haut ou suspendus
        # descendent (la suspente ou la tige s'allonge), ceux du bas montent ; négatif = ils se rapprochent de
        # l'anneau. Une tige garde toujours le contact avec l'anneau.
        self.motif_drop = float(motif_drop)
        # Largeur de la suspente en mm ; 0 = automatique (selon la taille du motif).
        self.stem_width = float(stem_width)
        self.seed = int(seed)
        # Gravé : le prénom est gravé sur une bande pleine qui traverse la boule (la bande est découpée avec la boule).
        self.name_mode = name_mode
        # Hauteur de la bande en mm ; 0 = automatique. Cadre : un filet gravé tout autour du prénom, dans la bande.
        self.band_height = float(band_height)
        self.band_frame = bool(band_frame)
        self.crown = crown
        self.fill = fill
        self.fill_zone = fill_zone
        self.fill_pitch = float(fill_pitch)
        # Prénom découpé : relier par des ponts les morceaux détachés (point d'un i, accent, tréma, trait d'union).
        self.bridge = bool(bridge)


class Flake:
    """A placed flake: centre, radius (from the centre to the tip) and rotation in degrees."""

    def __init__(self, cx, cy, radius, rotation, polygon):
        self.cx = cx
        self.cy = cy
        self.radius = radius
        self.rotation = rotation
        self.polygon = polygon


class TextPlacement:
    """Transform of the contour of the name: x_mm = scale * x + tx, y_mm = scale * y + ty.

    The contour of the text is Y up, the baseline at y = 0.
    """

    def __init__(self, scale, tx, ty, width, height, center_y=0.0):
        self.scale = scale
        self.tx = tx
        self.ty = ty
        self.center_y = center_y  # hauteur du milieu du prénom
        self.width = width    # largeur du prénom en mm
        self.height = height  # hauteur du prénom en mm (jambages compris)

    @property
    def baseline(self):
        """Ordinate of the baseline (mm)."""
        return self.ty

    @property
    def cap_height(self):
        """Height of the capitals in mm: the "Name size" of the other text tools."""
        return self.scale * TEXT_CAP_REF


class OrnamentGeometry:
    """Shapes of a bauble, before welding."""

    def __init__(self, params, radius, inner_radius):
        self.params = params
        self.radius = radius
        self.inner_radius = inner_radius
        self.outer: list[Polygon] = []
        self.voids: list[Polygon] = []
        self.solids: list[Polygon] = []
        self.holes: list[Polygon] = []
        self.cuts: list[Polygon] = []   # découpes dans les motifs (visage, yeux…), retirées des formes pleines
        self.late: list[Polygon] = []   # formes pleines ajoutées après ces découpes (moustache, nez)
        self.flakes: list[Flake] = []
        self.text: TextPlacement | None = None
        self.bar: Polygon | None = None      # barre à la ligne de base
        self.top_bar: Polygon | None = None  # barre du haut (support « Bandeau »)
        self.hole_center: Point | None = None
        # Limites verticales des motifs : bord bas de ceux du haut, bord haut de ceux du bas (None = aucun). Le prénom
        # se place entre les deux.
        self.upper_edge: float | None = None
        self.lower_edge: float | None = None
        self.engrave_text = False   # le prénom est gravé (sur la bande) au lieu d'être découpé
        self.band: Polygon | None = None            # bande pleine du prénom gravé
        self.band_span: tuple[float, float] | None = None  # (bas, haut) de la bande
        self.frame: list[Polygon] = []                 # filet gravé autour du prénom (contour extérieur puis intérieur)
        self.name_block: tuple[float, float] | None = None  # (bas, haut) de la zone du prénom
        # Remplissages : [(barres, zone de découpe rectangulaire)] ; ils sont rognés à la zone puis soudés.
        self.fills: list[tuple[list[Polygon], Polygon]] = []
        self.bounds = (-radius, -radius, radius, radius)

    @property
    def width(self):
        """Width of the real extent (mm)."""
        return self.bounds[2] - self.bounds[0]

    @property
    def height(self):
        """Height of the real extent (mm)."""
        return self.bounds[3] - self.bounds[1]


# ---------------------------------------------------------------------------------------------------------
# Formes de base
# ---------------------------------------------------------------------------------------------------------

def circle_polygon(cx, cy, r, n=CIRCLE_POINTS) -> Polygon:
    """Circle as a polygon.

    Args:
        cx: X of the centre in mm.
        cy: Y of the centre in mm.
        r: radius in mm.
        n: number of points.

    Returns:
        The polygon.
    """
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def rect_polygon(x0, y0, x1, y1) -> Polygon:
    """Rectangle as a polygon.

    Args:
        x0: left in mm.
        y0: bottom in mm.
        x1: right in mm.
        y1: top in mm.

    Returns:
        The 4 corners, counterclockwise.
    """
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def _rotate(points: Sequence[Point], degrees, cx=0.0, cy=0.0) -> Polygon:
    a = math.radians(degrees)
    ca, sa = math.cos(a), math.sin(a)
    return [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in points]


# Demi-profil d'un bras de flocon, du pied (x_v, w) à la pointe (1, 0), en unités de rayon : liste de (x, hauteur
# au-dessus de l'axe du bras). Les pointes latérales (« branches ») restent sous la bissectrice entre deux bras,
# avec de la marge : jamais de contact, même quand la tige est épaissie sur un petit flocon.
_TAN30 = math.tan(math.radians(30.0))


def _spike(x, length, w, lean=0.13):
    """Branch placed on the edge of the arm at `x`: (foot, tip, back to the edge). Its height is limited to stay
    well away from the bisector; empty if the rod is too wide to hold it.

    Args:
        x: abscissa of the foot on the arm, in units of the arm length.
        length: wanted length of the branch.
        w: half width of the rod.
        lean: forward shift of the tip.

    Returns:
        The list of points: foot, tip, return; a single point if there is no room.
    """
    apex_x = x + lean
    room = _TAN30 * apex_x - w
    g = min(length, 0.45 * room)
    if g < 0.02:
        return [(x, w)]
    return [(x, w), (apex_x, w + g), (x + lean - 0.03, w)]


def _arm_profile(style, w):
    xv = w * math.sqrt(3.0)  # là où le bord du bras croise la bissectrice à 30° du bras voisin
    if style == "Étoile":
        w = w * 1.7
        return [(w * math.sqrt(3.0), w), (1.0, 0.0)]
    pts = [(xv, w)]
    if style == "Dentelle":
        for x in (0.30, 0.50, 0.68):
            pts += _spike(x, 0.075 + 0.05 * x, w, lean=0.07)
        pts += [(0.84, w), (1.0, 0.0)]
        return pts
    for x, g in ((0.34, 0.10), (0.58, 0.13)):
        pts += _spike(x, g, w)
    pts += [(0.80, w), (1.0, 0.0)]
    return pts


def snowflake_polygon(cx, cy, radius, rotation=0.0, style="Classique") -> Polygon:
    """Six armed flake, a SINGLE simple contour (no self-intersection), ready to cut.

    `radius`: from the centre to the tip of an arm. `rotation`: angle of the first arm in degrees (90 = one arm
    upwards). The rod keeps at least MIN_STEM_MM of width, even for a small flake.

    Args:
        cx: X of the centre in mm.
        cy: Y of the centre in mm.
        radius: centre to tip of an arm in mm.
        rotation: angle of the first arm in degrees.
        style: flake style name.

    Returns:
        The contour.

    Raises:
        OrnamentError: radius not positive.
    """
    if radius <= 0:
        raise OrnamentError("flake_size", value=radius)
    w = max(0.075, (MIN_STEM_MM / 2.0) / radius)
    upper = _arm_profile(style, w)
    lower = [(x, -y) for x, y in upper[:-1]]  # côté bas, du pied vers la pointe (la pointe n'est pas dupliquée)
    arm = lower + [upper[-1]] + list(reversed(upper[1:-1]))
    # Le pied haut (upper[0]) d'un bras est le pied bas (lower[0]) du suivant : on ne le répète pas.
    pts: Polygon = []
    for k in range(6):
        pts += _rotate([(x * radius, y * radius) for x, y in arm], rotation + 60.0 * k)
    return [(cx + x, cy + y) for x, y in pts]


def polygon_area(points: Sequence[Point]) -> float:
    """Signed area (positive if the points turn counterclockwise).

    Args:
        points: vertices of the polygon.

    Returns:
        The signed area.
    """
    return 0.5 * sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(points, list(points[1:]) + [points[0]]))


def is_simple(points: Sequence[Point]) -> bool:
    """True if no non adjacent side crosses another.

    Args:
        points: vertices of the closed polygon.

    Returns:
        True if it does not cross itself.
    """
    n = len(points)
    segs = [(points[i], points[(i + 1) % n]) for i in range(n)]

    def ccw(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    for i in range(n):
        for j in range(i + 1, n):
            if j == i + 1 or (i == 0 and j == n - 1):
                continue
            a, b = segs[i]
            c, d = segs[j]
            d1, d2, d3, d4 = ccw(a, b, c), ccw(a, b, d), ccw(c, d, a), ccw(c, d, b)
            if d1 * d2 < 0 and d3 * d4 < 0:
                return False
    return True


# ---------------------------------------------------------------------------------------------------------
# Accroche
# ---------------------------------------------------------------------------------------------------------

def hole_wall(params):
    """Wall of material around the string hole (mm): max(1.8 mm, 3 % of the diameter), and at least half of the
    ring, so that the small loop does not look thinner than it.

    Args:
        params: `OrnamentParams`.

    Returns:
        The wall in mm.
    """
    return max(HOLE_WALL_MIN_MM, HOLE_WALL_RATIO * params.diameter, params.ring_width * 0.5)


def _hanger_shapes(params, radius):
    """(full shapes, centre of the hole) of the hanger, or ([], None)."""
    if params.hanger == "Aucun":
        return [], None
    hole_r = params.hole_diameter / 2.0
    ring_r = hole_r + hole_wall(params)  # rayon extérieur de la petite boucle
    shapes: list[Polygon] = []
    if params.hanger in ("Bouchon", "Capuchon"):
        wide = params.hanger == "Capuchon"
        cap_w = max(params.diameter * (0.24 if wide else 0.18), 2 * ring_r + 2.0)
        cap_h = params.diameter * (0.08 if wide else 0.10)
        c = 1.5  # chanfrein des coins du bouchon
        y0, y1 = radius - 2.0, radius + cap_h
        shapes.append([(-cap_w / 2, y0), (cap_w / 2, y0), (cap_w / 2, y1 - c), (cap_w / 2 - c, y1),
                       (-cap_w / 2 + c, y1), (-cap_w / 2, y1 - c)])
        center = (0.0, y1 + ring_r - 1.0)
    else:
        center = (0.0, radius + ring_r - 1.5)
    shapes.append(circle_polygon(center[0], center[1], ring_r))
    return shapes, center


def _cap_slots(params, radius) -> list[Polygon]:
    """The three vertical slots of the cap (ribs), or [] if the cap is too small to hold them."""
    if params.hanger != "Capuchon":
        return []
    ring_r = params.hole_diameter / 2.0 + hole_wall(params)
    cap_w = max(params.diameter * 0.24, 2 * ring_r + 2.0)
    cap_h = params.diameter * 0.08
    slot_w, margin = 1.2, 1.0
    y0, y1 = radius + margin, radius + cap_h - margin
    if cap_w < 12.0 or y1 - y0 < 2.0:
        return []
    pitch = cap_w / 4.0
    return [rect_polygon(x - slot_w / 2.0, y0, x + slot_w / 2.0, y1) for x in (-pitch, 0.0, pitch)]


# ---------------------------------------------------------------------------------------------------------
# Motifs
# ---------------------------------------------------------------------------------------------------------

def _note_edge(geo, upper=None, lower=None):
    """Keep the lowest bottom edge of the top motifs (`upper`) and the highest top edge of the bottom ones."""
    if upper is not None:
        geo.upper_edge = upper if geo.upper_edge is None else min(geo.upper_edge, upper)
    if lower is not None:
        geo.lower_edge = lower if geo.lower_edge is None else max(geo.lower_edge, lower)


def _radial_polygon(params, index, cx, cy, radius, rotation):
    """Shape of a symmetrical motif (flake or star) centred at (cx, cy), one tip at `rotation` degrees."""
    if params.motif == "Étoiles":
        return star_polygon(cx, cy, radius, star_points_for(params.flake_style, index), rotation)
    return snowflake_polygon(cx, cy, radius, rotation, params.flake_style)


def _stem_polygon(x0, y0, x1, y1, w):
    """Rod of width `w` between two points (oriented rectangle)."""
    dx, dy = x1 - x0, y1 - y0
    n = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / n * w / 2.0, dx / n * w / 2.0
    return [(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)]


def _stem_width(params, size):
    """Width of the hanging rod of a motif: the requested one, otherwise automatic; never below MIN_STEM_MM."""
    if params.stem_width > 0.0:
        return max(params.stem_width, MIN_STEM_MM)
    return max(STEM_AUTO_MIN_MM, STEM_AUTO_RATIO * size)


def _stem_embed(size):
    """Depth by which the hanging rod sinks into the motif: enough to get out of the thin tip of the motif and
    anchor where it is wider (instead of a narrow neck under the rod).

    Args:
        size: size of the motif in mm.

    Returns:
        The depth in mm.
    """
    return min(max(1.5, 0.12 * size), 3.0)


def _pointed(params):
    """Motif hung by a tapered tip (stars, "Star" flake): at a few millimetres from the tip, the branch is less than
    MIN_STEM_MM; the rod must go down to the body of the motif.

    Args:
        params: `OrnamentParams`.

    Returns:
        True for such a motif.
    """
    return params.motif == "Étoiles" or (params.motif == "Flocons" and params.flake_style == "Étoile")


def _stem_shapes(x0, y0, x1, y1, w, r_in=None, r_out=None):
    """Hanging rod from (x0, y0), motif side, to (x1, y1), ring side: a SINGLE contour.

    - ring side: the rod of width `w` goes straight up and ends with an arc in the middle of the band of the
      ring: its two sides are always sunk in it, even off centre, without notch on the centre side nor overshoot
      on the outer side. No flaring: at large width, it drew a tip which stuck out of the ring;
    - motif side: the rod narrows smoothly (S curve) down to MIN_STEM_MM, the width of the arm of the motif,
      instead of ending with an abrupt step on a thin arm. This narrowing starts inside the motif: it is only
      visible when the rod is wide.

    The contour is merged with the ring and the motif further on.

    Args:
        x0: X of the motif end in mm.
        y0: Y of the motif end in mm.
        x1: X of the ring end in mm.
        y1: Y of the ring end in mm.
        w: width of the rod in mm.
        r_in: inner radius of the ring in mm, or None.
        r_out: outer radius of the ring in mm, or None.

    Returns:
        A list holding the single contour.
    """
    dx, dy = x1 - x0, y1 - y0
    n = math.hypot(dx, dy)
    if n < 1e-9:
        return [_stem_polygon(x0, y0, x1, y1, w)]
    ux, uy = dx / n, dy / n
    nx, ny = -uy, ux

    half = w / 2.0
    rm = None                       # côté anneau : arc au milieu de la bande de l'anneau
    if r_in is not None and r_out is not None and r_out > r_in:
        rm = (r_in + r_out) / 2.0

    def wall_end(sign):
        """Point of the side (sign = +1 left, -1 right) which reaches the radius `rm`, or the end `x1, y1`.

        Args:
            sign: 1 for the left side, -1 for the right one.

        Returns:
            The point (x, y).
        """
        if rm is None:
            return x1 + sign * nx * half, y1 + sign * ny * half
        lo, hi = 0.0, n + r_out
        for _ in range(40):
            mid = (lo + hi) / 2.0
            if math.hypot(x0 + ux * mid + sign * nx * half, y0 + uy * mid + sign * ny * half) < rm:
                lo = mid
            else:
                hi = mid
        return x0 + ux * hi + sign * nx * half, y0 + uy * hi + sign * ny * half

    end_l, end_r = wall_end(+1), wall_end(-1)
    n = max(math.hypot(end_l[0] - x0, end_l[1] - y0), math.hypot(end_r[0] - x0, end_r[1] - y0)) if rm else n

    narrow = min(w, MIN_STEM_MM)
    neck = min(2.5 * (w - narrow) / 2.0, 0.6 * n)   # longueur du resserrement
    left, right = [], []
    steps = 10 if neck > 1e-6 and w - narrow > 1e-6 else 0
    for i in range(steps + 1):
        t = i / steps if steps else 0.0
        smooth = t * t * (3.0 - 2.0 * t)
        half = (narrow + (w - narrow) * smooth) / 2.0
        d = neck * t
        px, py = x0 + ux * d, y0 + uy * d
        left.append((px + nx * half, py + ny * half))
        right.append((px - nx * half, py - ny * half))
    if not steps:
        half = w / 2.0
        left.append((x0 + nx * half, y0 + ny * half))
        right.append((x0 - nx * half, y0 - ny * half))
    cap = [end_l]
    if rm is not None:
        a0, a1 = math.atan2(end_l[1], end_l[0]), math.atan2(end_r[1], end_r[0])
        da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        cap += [(rm * math.cos(a0 + da * k / 6.0), rm * math.sin(a0 + da * k / 6.0)) for k in range(1, 6)]
    cap.append(end_r)
    return [left + cap + right[::-1]]


def _hanging_flakes(params, geo, rng):
    """Flakes hung from the ring by a thin rod, as on the "Emma" bauble."""
    n, size, r_in = params.flake_count, params.flake_size, geo.inner_radius
    a = size / 2.0
    stem = _stem_width(params, size)
    x_max = min(0.58 * r_in, 0.5 * (n - 1) * (size + 3.0)) if n > 1 else 0.0
    for i in range(n):
        x = 0.0 if n == 1 else -x_max + 2 * x_max * i / (n - 1)
        top = math.sqrt(max(r_in * r_in - x * x, 0.0))  # bord intérieur de l'anneau à cet x
        # Plus long au milieu, plus court sur les côtés : la ligne des flocons suit la courbure.
        centrality = 1.0 - (abs(x) / x_max if x_max > 0 else 0.0)
        base_hang = size * (0.30 + 0.40 * centrality) + 1.0
        extra = max(params.motif_drop, 1.0 - base_hang)   # il reste toujours 1 mm de suspente
        # Le décalage demandé ne doit pas faire sortir le flocon du disque : on le réduit jusqu'à ce qu'il rentre.
        while extra > 0.0 and math.hypot(x, top - (base_hang + extra) - 2 * a) > geo.radius - 0.8:
            extra = max(extra - 0.2, 0.0)
        hang = base_hang + extra
        cy = top - hang - a
        geo.flakes.append(Flake(x, cy, a, 90.0, _radial_polygon(params, i, x, cy, a, 90.0)))
        # La suspente s'enfonce dans le flocon (ancrage) et de 1 mm dans l'anneau, où elle s'évase.
        # Ancrage : dans le corps du motif (son centre) pour une pointe effilée, sinon juste sous la pointe.
        anchor = cy if _pointed(params) else cy + a - _stem_embed(size)
        geo.solids += _stem_shapes(x, anchor, x, top + 1.0, stem, r_in, geo.radius)
        _note_edge(geo, upper=cy - a)


def _ring_flakes(params, geo, rng, top, bottom):
    """Flakes placed against the ring, at the top and/or bottom, as on the "Daniela" bauble."""
    n, size, r_in = params.flake_count, params.flake_size, geo.inner_radius
    a = size / 2.0
    # Un bras du flocon pointe vers l'anneau et s'y enfonce de 2 mm : le flocon est soudé à l'anneau.
    rho = r_in + 2.0 - a
    step = max(math.degrees((size + 2.5) / max(rho, 1.0)), 28.0)
    for side, enabled in ((+1, top), (-1, bottom)):
        if not enabled:
            continue
        base = 90.0 if side > 0 else 270.0
        # En bas, on décale un peu les flocons pour qu'ils ne soient pas le miroir exact de ceux du haut.
        shift = 0.0 if side > 0 else step / 2.0 * (1 if n % 2 == 0 else 0)
        for i in range(n):
            ang = base + shift + (i - (n - 1) / 2.0) * step * (-1 if side < 0 else 1)
            ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            # Décalage vers le centre (réglage « descendre ») : au plus jusqu'à laisser 1 mm au centre de la boule.
            move = min(max(params.motif_drop, -2.0), max(rho - a - 1.0, 0.0))
            r_flake = rho - move
            cx, cy = r_flake * ca, r_flake * sa
            # le bras (qui s'enfonce de 2 mm) ne touche plus l'anneau : une tige radiale relie le flocon à l'anneau
            if move > 1.7:
                geo.solids += _stem_shapes(cx, cy, (r_in + 1.0) * ca, (r_in + 1.0) * sa, _stem_width(params, size),
                                           r_in, geo.radius)
            rot = ang
            geo.flakes.append(Flake(cx, cy, a, rot, _radial_polygon(params, len(geo.flakes), cx, cy, a, rot)))
            _note_edge(geo, upper=cy - a if side > 0 else None, lower=cy + a if side < 0 else None)


def _add_shape(geo, shape: MotifShape, cx, cy, radius, rotation):
    geo.solids += shape.solids
    geo.cuts += shape.cuts
    geo.late += shape.late
    geo.flakes.append(Flake(cx, cy, radius, rotation, None))


def _axis_y(shape: MotifShape, side):
    """Height of the attach point of a placed motif, on its axis: the top (side > 0) or the bottom (side < 0)."""
    return shape.axis_top() if side > 0 else shape.axis_bottom()


def _upright_motifs(params, geo):
    """Motifs with a top and a bottom (fir, Santa Claus, snowman, gift). Hung: attached to the ring by a rod. At the
    top: the summit sinks directly into the ring. At the bottom: the foot rests in the ring (the forest of firs
    at the bottom of the bauble, the head of Santa Claus placed on the ring). Against the ring, they stay UPRIGHT
    (a slanted fir or a lying Santa Claus would look odd); if the `flake_count` motifs do not fit side by side at
    the requested size, they are reduced (by 7 % at a time, down to 8 mm) rather than overlapping.

    Args:
        params: `OrnamentParams`.
        geo: `OrnamentGeometry`, completed in place.
    """
    n, r_in = params.flake_count, geo.inner_radius
    build = UPRIGHT_BUILDERS[params.motif]
    size = params.flake_size
    base = build(size, params.flake_style)
    a_top, a_bot, width = base.axis_top(), base.axis_bottom(), base.width
    radius = max(width, base.height) / 2.0
    drop = params.motif_drop

    def inside(shape):
        return all(math.hypot(px, py) <= geo.radius - 0.8 for poly in shape.solids + shape.late for px, py in poly)

    if params.flake_layout == "Suspendus":
        stem = _stem_width(params, size)
        x_max = min(0.58 * r_in, 0.5 * (n - 1) * (width + 3.0)) if n > 1 else 0.0
        for i in range(n):
            x = 0.0 if n == 1 else -x_max + 2 * x_max * i / (n - 1)
            top = math.sqrt(max(r_in * r_in - x * x, 0.0))
            centrality = 1.0 - (abs(x) / x_max if x_max > 0 else 0.0)
            base_hang = size * (0.30 + 0.40 * centrality) + 1.0
            # Réglage « descendre » : la suspente s'allonge (ou se raccourcit, mais il en reste toujours 1 mm) ; le
            # décalage est réduit jusqu'à ce que le motif reste dans le disque. Sans réglage, rien ne change.
            extra = max(drop, 1.0 - base_hang)
            while True:
                hang = base_hang + extra
                anchor_y = top - hang
                placed = base.transformed(0.0, x, anchor_y - a_top)
                if extra == 0.0 or inside(placed):
                    break
                extra = max(extra - 0.2, 0.0) if extra > 0 else min(extra + 0.2, 0.0)
            geo.solids += _stem_shapes(x, anchor_y - _stem_embed(size), x, top + 1.0, stem, r_in, geo.radius)
            _add_shape(geo, placed, x, anchor_y - base.height / 2.0, radius, 0.0)
            _note_edge(geo, upper=placed.ymin)
        return

    depth = 2.5

    def make_placement(shape, top_anchor, bottom_anchor):
        def placement(x, side):
            """Upright motif placed at abscissa x against the top ring (side > 0) or bottom ring (side < 0). The
            support point sinks into the ring as much as possible (2.5 mm at most) as long as the rest of the
            motif stays in the disc: a wide flat base can only sink a little.

            Args:
                x: abscissa of the motif in mm.
                side: positive for the top of the ring, otherwise the bottom.

            Returns:
                The placed `MotifShape`.
            """
            ring_y = math.sqrt(max(r_in * r_in - x * x, 0.0))
            d = depth
            while True:
                if side > 0:
                    placed = shape.transformed(0.0, x, ring_y + d - top_anchor)
                else:
                    placed = shape.transformed(0.0, x, -ring_y - d - bottom_anchor)
                if d <= 0.8 or inside(placed):
                    return placed
                d = max(0.8, d - 0.1)
        return placement

    while True:
        placement = make_placement(base, a_top, a_bot)
        # Plus loin du centre, la base plate d'un motif large sortirait du disque : on borne l'écart des motifs.
        x_lim = 0.0
        while x_lim + 0.5 < r_in and inside(placement(x_lim + 0.5, +1)) and inside(placement(x_lim + 0.5, -1)):
            x_lim += 0.5
        if n == 1 or (width + 3.0) * (n - 1) <= 2.0 * x_lim or size * 0.93 < 8.0:
            break
        size *= 0.93
        base = build(size, params.flake_style)
        a_top, a_bot, width = base.axis_top(), base.axis_bottom(), base.width
        radius = max(width, base.height) / 2.0
    step_x = min(width + 3.0, 2.0 * x_lim / (n - 1)) if n > 1 else 0.0
    for side, enabled in ((+1, params.flake_layout in ("Haut", "Haut et bas")),
                          (-1, params.flake_layout in ("Bas", "Haut et bas"))):
        if not enabled:
            continue
        for i in range(n):
            x = (i - (n - 1) / 2.0) * step_x
            placed = placement(x, side)
            # Réglage « descendre » : le motif s'écarte de l'anneau vers le centre (les motifs du bas montent). Il
            # reste dans le disque ; une tige entre le motif et l'anneau garde le contact quand il ne le touche plus.
            move = drop
            while move != 0.0:
                moved = placed.transformed(0.0, 0.0, -move * side)
                if inside(moved):
                    break
                move = move - 0.1 if move > 0 else move + 0.1
                if abs(move) < 0.1:
                    move = 0.0
            if move != 0.0:
                placed = moved
                if move > 0.0:
                    ring_y = math.sqrt(max(r_in * r_in - x * x, 0.0))
                    stem = _stem_width(params, size)
                    embed = _stem_embed(size)
                    if side > 0:
                        y_a = _axis_y(placed, +1)
                        geo.solids += _stem_shapes(x, y_a - embed, x, ring_y + 1.0, stem, r_in, geo.radius)
                    else:
                        y_a = _axis_y(placed, -1)
                        geo.solids += _stem_shapes(x, y_a + embed, x, -ring_y - 1.0, stem, r_in, geo.radius)
            _note_edge(geo, upper=placed.ymin if side > 0 else None, lower=placed.ymax if side < 0 else None)
            _add_shape(geo, placed, x, (placed.ymin + placed.ymax) / 2.0, radius, 0.0)


def _garland(params, geo):
    """Garland: a wire which dips from one side of the top of the ring to the other, with `flake_count` bulbs
    hanging. The wire and its two ends sink into the ring; each bulb is welded to the wire.

    Args:
        params: `OrnamentParams`.
        geo: `OrnamentGeometry`, completed in place.
    """
    n, size, r_in = params.flake_count, params.flake_size, geo.inner_radius
    string_w = max(MIN_STEM_MM, 0.03 * params.diameter)
    end_angle = math.radians(36.0)
    xe = (r_in + 1.5) * math.cos(end_angle)
    ye = (r_in + 1.5) * math.sin(end_angle)
    sag = 0.26 * 2.0 * xe

    def y_at(x):
        return ye - sag * (1.0 - (x / xe) ** 2)

    def slope(x):
        return 2.0 * sag * x / (xe * xe)

    # Ruban du fil : points décalés de chaque côté de la courbe, perpendiculairement à elle.
    steps = 48
    left, right = [], []
    for i in range(steps + 1):
        x = -xe + 2.0 * xe * i / steps
        norm = math.hypot(1.0, slope(x))
        nx, ny = -slope(x) / norm, 1.0 / norm
        left.append((x + nx * string_w / 2.0, y_at(x) + ny * string_w / 2.0))
        right.append((x - nx * string_w / 2.0, y_at(x) - ny * string_w / 2.0))
    geo.solids.append(left + list(reversed(right)))

    bulb = bulb_shape(size)
    a_top = bulb.axis_top()
    reach = 0.74 * xe
    for i in range(n):
        x = 0.0 if n == 1 else -reach + 2.0 * reach * i / (n - 1)
        # La douille remonte de 0,8 mm dans l'épaisseur du fil : l'ampoule est soudée.
        placed = bulb.transformed(0.0, x, y_at(x) - string_w / 2.0 + 0.8 - a_top)
        _add_shape(geo, placed, x, (placed.ymin + placed.ymax) / 2.0, size / 2.0, 0.0)
        _note_edge(geo, upper=placed.ymin)


# ---------------------------------------------------------------------------------------------------------
# Prénom
# ---------------------------------------------------------------------------------------------------------

def _auto_name_offset(params, radius):
    layout = params.flake_layout if params.motif != "Aucun" else None
    return {"Suspendus": -0.18, "Haut": -0.14, "Bas": 0.14}.get(layout, 0.0) * radius


def place_text(params, geo, bounds):
    """Scale and position of the name. `bounds` = (x0, y0, x1, y1) of its contour (Y up, baseline at 0, any units).

    Args:
        params: `OrnamentParams`.
        geo: `OrnamentGeometry`.
        bounds: (x0, y0, x1, y1) of the name, any units.

    Returns:
        The `TextPlacement`, or None for an empty box.
    """
    x0, y0, x1, y1 = bounds
    tw, th = x1 - x0, y1 - y0
    if tw <= 0 or th <= 0:
        return None
    radius, r_in = geo.radius, geo.inner_radius
    band = None
    if params.name_offset is not None:
        offset = params.name_offset
    elif geo.upper_edge is not None or geo.lower_edge is not None:
        # Le prénom occupe la bande libre entre les motifs du haut et ceux du bas.
        gap = 2.0
        hi = geo.upper_edge - gap if geo.upper_edge is not None else 0.85 * r_in
        lo = geo.lower_edge + gap if geo.lower_edge is not None else -0.85 * r_in
        band = max(hi - lo, 6.0)
        offset = (hi + lo) / 2.0
    else:
        offset = _auto_name_offset(params, radius)
    if params.name_size > 0:
        scale = params.name_size / TEXT_CAP_REF        # taille du prénom = hauteur des majuscules
    else:
        chord = 2.0 * math.sqrt(max(r_in * r_in - offset * offset, 0.0))
        max_h = 0.34 * params.diameter if band is None else min(band, 0.34 * params.diameter)
        scale = min((chord + params.ring_width) / tw, max_h / th)
    # Jamais plus large que le disque extérieur à la hauteur du prénom.
    outer_chord = 2.0 * math.sqrt(max(radius * radius - offset * offset, 0.0)) - 1.0
    scale = min(scale, outer_chord / tw)
    return TextPlacement(scale, -scale * (x0 + x1) / 2.0, offset - scale * (y0 + y1) / 2.0, tw * scale, th * scale,
                         offset)


def _band_geometry(params, geo):
    """(bottom, top) of the band of the engraved name. It sits directly under the top motifs, directly above the
    bottom ones, or in the middle of the free band when there are motifs on both sides.

    Args:
        params: `OrnamentParams`.
        geo: `OrnamentGeometry`.

    Returns:
        The pair (bottom, top) in mm.
    """
    r_in = geo.inner_radius
    bh = params.band_height if params.band_height > 0 else 0.24 * params.diameter
    bh = min(max(bh, 6.0), 0.6 * params.diameter)
    gap = 2.0
    up, lo = geo.upper_edge, geo.lower_edge
    if params.name_offset is not None:
        c = params.name_offset
    elif up is not None and lo is not None:
        c = ((up - gap) + (lo + gap)) / 2.0
    elif up is not None:
        c = up - gap - bh / 2.0
    elif lo is not None:
        c = lo + gap + bh / 2.0
    else:
        c = 0.0
    limit = max(0.85 * r_in - bh / 2.0, 0.0)
    c = max(-limit, min(limit, c))
    return c - bh / 2.0, c + bh / 2.0


def _place_name_in_band(params, geo, bounds, span):
    x0, y0, x1, y1 = bounds
    tw, th = x1 - x0, y1 - y0
    if tw <= 0 or th <= 0:
        return None
    lo, hi = span
    c, bh = (lo + hi) / 2.0, hi - lo
    pad = max(1.5, 0.12 * bh)
    target = params.name_size * th / TEXT_CAP_REF if params.name_size > 0 else bh - 2.0 * pad
    # Largeur disponible : celle du disque intérieur au bord de la bande le plus éloigné du centre, moins une marge.
    far = max(abs(lo), abs(hi))
    avail = 2.0 * math.sqrt(max(geo.inner_radius ** 2 - far ** 2, 0.0)) - 2.0 * 2.0
    scale = min(target / th, max(avail, 1.0) / tw)
    return TextPlacement(scale, -scale * (x0 + x1) / 2.0, c - scale * (y0 + y1) / 2.0, tw * scale, th * scale, c)


def _band_frame(geo, span, line=0.6, inset=1.2) -> list[Polygon]:
    """Engraved rule inset from the edges of the band: [outer contour, inner contour] (a stroke of `line`)."""
    lo, hi = span
    y0, y1 = lo + inset, hi - inset
    if y1 - y0 < 3.0:
        return []
    far = max(abs(y0), abs(y1))
    half = math.sqrt(max(geo.inner_radius ** 2 - far ** 2, 0.0)) - 2.0
    if half < 6.0:
        return []
    r = min(3.0, (y1 - y0) / 2.0)
    rounded_rect = plate_shapes.rounded_rect           # polygone fermé : le dernier point (le premier) retiré
    return [rounded_rect(-half, y0, 2 * half, y1 - y0, r)[:-1],
            rounded_rect(-half + line, y0 + line, 2 * (half - line), y1 - y0 - 2 * line, max(r - line, 0.2))[:-1]]


def _add_fills(params, geo):
    """Patterned fills above and/or below the name."""
    if params.fill == "Aucun" or geo.name_block is None:
        return
    lo, hi = geo.name_block
    radius = geo.radius
    box_x = (-radius - 2.0, radius + 2.0)
    overlap = 0.8  # les barres mordent un peu dans la bande, pour y être soudées
    zones = []
    if params.fill_zone in ("Haut", "Haut et bas"):
        zones.append((hi - overlap, radius + 1.0))
    if params.fill_zone in ("Bas", "Haut et bas"):
        zones.append((-radius - 1.0, lo + overlap))
    for y0, y1 in zones:
        if y1 - y0 < 1.0:
            continue
        clip = rect_polygon(box_x[0], y0, box_x[1], y1)
        geo.fills.append((fill_shapes(params.fill, params.fill_pitch, (box_x[0], y0, box_x[1], y1)), clip))


# ---------------------------------------------------------------------------------------------------------
# Assemblage
# ---------------------------------------------------------------------------------------------------------

def validate(params):
    """Check the parameters; raises OrnamentError.

    Args:
        params: `OrnamentParams` to check.

    Raises:
        OrnamentError: a setting is invalid; its `code` and `info` say which.
    """
    d = params.diameter
    if not 30.0 <= d <= 400.0:
        raise OrnamentError("diameter", value=d)
    if not 1.5 <= params.ring_width <= d * 0.25:
        raise OrnamentError("ring_width", value=params.ring_width, lo=1.5, hi=d * 0.25)
    if params.hanger not in HANGERS:
        raise OrnamentError("hanger", value=params.hanger)
    if params.hanger != "Aucun" and not 1.5 <= params.hole_diameter <= 10.0:
        raise OrnamentError("hole", value=params.hole_diameter)
    if params.motif not in MOTIFS:
        raise OrnamentError("motif", value=params.motif)
    if params.support not in SUPPORTS:
        raise OrnamentError("support", value=params.support)
    if params.name_mode not in NAME_MODES:
        raise OrnamentError("name_mode", value=params.name_mode)
    if params.crown not in CROWNS:
        raise OrnamentError("crown", value=params.crown)
    if params.fill not in FILLS or params.fill_zone not in FILL_ZONES:
        raise OrnamentError("fill", value=params.fill)
    if params.fill != "Aucun" and not MIN_PITCH_MM <= params.fill_pitch <= d * 0.4:
        raise OrnamentError("fill_pitch", value=params.fill_pitch, lo=MIN_PITCH_MM, hi=d * 0.4)
    if params.name_mode == "Gravé" and params.band_height != 0 and not 6.0 <= params.band_height <= 0.6 * d:
        raise OrnamentError("band_height", value=params.band_height, lo=6.0, hi=0.6 * d)
    if len(params.name) > 40:
        raise OrnamentError("name_too_long", value=len(params.name))
    if params.motif in RADIAL_MOTIFS + UPRIGHT_MOTIFS + GARLAND_MOTIFS:
        if params.motif not in GARLAND_MOTIFS and params.flake_layout not in FLAKE_LAYOUTS:
            raise OrnamentError("layout", value=params.flake_layout)
        if params.flake_style not in MOTIF_STYLES[params.motif]:
            raise OrnamentError("style", value=params.flake_style)
        if not 1 <= params.flake_count <= 7:
            raise OrnamentError("flake_count", value=params.flake_count)
        if not 8.0 <= params.flake_size <= d * 0.6:
            raise OrnamentError("flake_size", value=params.flake_size, lo=8.0, hi=d * 0.6)
    if params.support in ("Barre", "Bandeau") and not 1.0 <= params.bar_thickness <= 6.0:
        raise OrnamentError("bar", value=params.bar_thickness)


def build_ornament(params, text_bounds=None) -> OrnamentGeometry:
    """Compute the shapes of a bauble. `text_bounds`: extent of the contour of the name (see `place_text`), or None
    if there is no name.

    Args:
        params: `OrnamentParams`.
        text_bounds: (x0, y0, x1, y1) of the name, or None.

    Returns:
        The `OrnamentGeometry`, in mm, centred on (0, 0).

    Raises:
        OrnamentError: invalid settings.
    """
    validate(params)
    radius = params.diameter / 2.0
    geo = OrnamentGeometry(params, radius, radius - params.ring_width)
    rng = random.Random(params.seed)

    geo.outer.append(circle_polygon(0.0, 0.0, radius))
    hanger_shapes, hole_center = _hanger_shapes(params, radius)
    geo.outer += hanger_shapes
    geo.voids.append(circle_polygon(0.0, 0.0, geo.inner_radius))
    geo.holes += _cap_slots(params, radius)
    if params.crown == "Bois de renne":
        geo.outer += antler_shapes(radius, max(2.0, 0.045 * params.diameter))
    if hole_center is not None:
        geo.hole_center = hole_center
        geo.holes.append(circle_polygon(hole_center[0], hole_center[1], params.hole_diameter / 2.0))

    if params.motif in RADIAL_MOTIFS:
        if params.flake_layout == "Suspendus":
            _hanging_flakes(params, geo, rng)
        else:
            _ring_flakes(params, geo, rng, top=params.flake_layout in ("Haut", "Haut et bas"),
                         bottom=params.flake_layout in ("Bas", "Haut et bas"))
        geo.solids += [f.polygon for f in geo.flakes]
    elif params.motif in UPRIGHT_MOTIFS:
        _upright_motifs(params, geo)
    elif params.motif in GARLAND_MOTIFS:
        _garland(params, geo)

    engraved = params.name_mode == "Gravé"
    has_name = bool(params.name.strip()) and text_bounds is not None
    if engraved:
        span = _band_geometry(params, geo)
        geo.band_span = span
        geo.name_block = span
        geo.band = rect_polygon(-radius, span[0], radius, span[1])
        geo.solids.append(geo.band)
        geo.engrave_text = True
        if has_name:
            geo.text = _place_name_in_band(params, geo, text_bounds, span)
        if params.band_frame:
            geo.frame = _band_frame(geo, span)
    elif has_name:
        geo.text = place_text(params, geo, text_bounds)
        if geo.text is not None:
            t = geo.text
            geo.name_block = (t.center_y - t.height / 2.0, t.center_y + t.height / 2.0)
            if params.support in ("Barre", "Bandeau"):
                thick = params.bar_thickness
                # La barre est à cheval sur la ligne de base : 70 % au-dessus, là où les lettres la croisent.
                geo.bar = rect_polygon(-radius, t.baseline - 0.3 * thick, radius, t.baseline + 0.7 * thick)
                geo.solids.append(geo.bar)
                if params.support == "Bandeau":
                    # Bandeau : une seconde barre au sommet du prénom, à cheval sur la ligne du haut des lettres.
                    top = t.center_y + t.height / 2.0
                    geo.top_bar = rect_polygon(-radius, top - 0.7 * thick, radius, top + 0.3 * thick)
                    geo.solids.append(geo.top_bar)
    if geo.name_block is None:
        c = params.name_offset if params.name_offset is not None else _auto_name_offset(params, radius)
        geo.name_block = (c - 0.12 * params.diameter, c + 0.12 * params.diameter)
    _add_fills(params, geo)

    xs = [p[0] for poly in geo.outer for p in poly]
    ys = [p[1] for poly in geo.outer for p in poly]
    geo.bounds = (min(xs), min(ys), max(xs), max(ys))
    return geo
