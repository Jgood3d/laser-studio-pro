"""Garland of letters and name to stand: settings and pure geometry (without Qt).

Two modes share the same letters:

    garland   each letter is a separate part, with 1 or 2 hanging holes aligned on a string (one or several lines
    of text);
    stand     a name (or a word) which stands on a piece of furniture: a base bar under the letters, a notch in
    this bar and a plywood foot which fits into it (cross feet), or a flat base with a slot into which a tenon
    goes, or a notch under each letter (without bar) for cross feet.

In both modes, a drawing (stars, hearts, flakes, dots, or an SVG) can decorate the inside of the letters,
engraved or cut (openwork).

This module only computes on polygons (lists of points in mm, Y up): the settings, the validation, the position
of the holes, feet and motifs. The operations which need Qt (contour of the letters, welds, cuts) are in
`generator.py`.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from collections.abc import Sequence

from laser_studio.plugin_api import plate_shapes

# Communs avec les autres outils de plaques (vector/plate_shapes.py).
circle_poly, star_polygon = plate_shapes.circle, plate_shapes.star_polygon
point_in_polygon, rounded_rect = plate_shapes.point_in_polygon, plate_shapes.rounded_rect

Point = tuple[float, float]
Polygon = list[Point]

MODES = ("garland", "stand")
SOCLES = ("none", "cross", "base", "notch")
HOLE_STYLES = ("ears", "inside")
DECOR_KINDS = ("none", "stars", "dots", "hearts", "snowflakes", "svg", "image")
DECOR_LAYOUTS = ("single", "pattern", "fill")
DECOR_SCOPES = ("letter", "line")
DECOR_MODES = ("engrave", "cut")

# Plus petite largeur de matière que le laser tient proprement dans du contreplaqué (mm).
MIN_WALL_MM = 1.6
# Plus petit motif (rayon, mm) qu'on grave ou qu'on perce dans une lettre.
MIN_MOTIF_R_MM = 1.0
MAX_LINES = 6
MAX_CHARS = 80


class GarlandError(ValueError):
    """Invalid settings (the code is the translation key `garland.err.<code>`)."""

    def __init__(self, code: str, **info):
        super().__init__(code)
        self.code = code
        self.info = info


@dataclass
class GarlandParams:
    """Input parameters of a garland or of a standing name."""

    mode: str = "garland"
    text: str = "Joyeux\nNoël"                 # une ligne de texte par ligne de guirlande
    text_height_mm: float = 50.0               # hauteur des majuscules
    letter_gap_mm: float = 4.0                 # écart entre deux lettres (pièces distinctes)
    line_gap_mm: float = 6.0                   # écart entre deux lignes
    outline_mm: float = 0.0                    # contour épaissi autour des lettres (0 : lettres telles quelles)
    bridge_parts: bool = True                  # relie les morceaux détachés (points, accents, tiret)

    # Guirlande
    holes: int = 2                             # trous d'accroche par lettre : 0, 1 ou 2
    hole_style: str = "ears"                   # ears : oreille au-dessus de la lettre ; inside : trou dans la lettre
    hole_d_mm: float = 4.0
    hole_wall_mm: float = 2.5                  # matière autour du trou

    # Prénom à poser
    socle: str = "cross"                       # none | cross | base | notch
    joined: bool = True                        # un mot = une pièce (embase commune) ; sinon une lettre = une pièce
    plinth_bar: bool = True                    # socle plat : barre sous chaque lettre ; sinon tenon dans la lettre
    thickness_mm: float = 3.0                  # épaisseur du contreplaqué
    clearance_mm: float = 0.1                  # jeu ajouté à la largeur des fentes
    plinth_h_mm: float = 9.0                   # hauteur de l'embase sous les lettres
    notch_depth_mm: float = 5.0                # profondeur de l'encoche (dans l'embase) et de la fente du pied
    foot_width_mm: float = 40.0                # profondeur du pied (vers l'avant / l'arrière)
    foot_height_mm: float = 14.0
    feet_per_piece: int = 2                    # pieds par pièce (1 ou 2 : à 2, la pièce tient dans les deux sens)
    foot_every_mm: float = 80.0                # un pied de plus tous les ... mm sur un mot long
    plate_depth_mm: float = 40.0               # socle plat : profondeur
    plate_margin_mm: float = 8.0               # socle plat : débord de chaque côté

    # Dessin dans les lettres
    decor: str = "none"
    decor_layout: str = "single"
    decor_mode: str = "engrave"
    decor_size_mm: float = 12.0
    decor_gap_mm: float = 4.0
    decor_margin_mm: float = 2.0               # matière gardée entre le dessin et le bord de la lettre
    decor_svg: str = ""
    decor_image: str = ""                      # image à vectoriser (comme les porte-clés et les dessous de verre)
    decor_invert: bool = False                 # image : prendre le clair pour le dessin
    decor_brightness: int = 0                  # luminosité de la gravure (−100…+100), comme ImageSettings
    decor_contrast: int = 0                    # contraste de la gravure (−100…+100)
    # Disposition « fill » (SVG ou image) : le dessin recouvre la lettre (ou toute la ligne) et se coupe à son bord.
    decor_zoom_pct: float = 100.0              # 100 : juste de quoi recouvrir ; plus : agrandi, ça dépasse (rogné)
    decor_scope: str = "letter"                # letter : l'image recouvre chaque lettre ; line : toute la ligne
    decor_dx_pct: float = 0.0                  # décalage de l'image, en % de la zone recouverte
    decor_dy_pct: float = 0.0
    # Image « fill » gravée en raster (niveaux de gris, tramée au moment du job), pas vectorisée.
    decor_raster: bool = False

    def lines(self) -> list[str]:
        """Non empty lines of the text.

        Returns:
            The list of stripped lines.
        """
        return [line.strip() for line in (self.text or "").splitlines() if line.strip()]

    @property
    def slot_w_mm(self) -> float:
        """Width of the slots: the thickness of the plywood and a small clearance."""
        return self.thickness_mm + self.clearance_mm


def validate(p: GarlandParams) -> None:
    """Check the parameters; raises GarlandError.

    Args:
        p: `GarlandParams` to check.

    Raises:
        GarlandError: a setting is invalid; its `code` and `info` say which.
    """
    lines = p.lines()
    if not lines:
        raise GarlandError("empty_text")
    if len(lines) > MAX_LINES:
        raise GarlandError("too_many_lines", max=MAX_LINES)
    if sum(len(line) for line in lines) > MAX_CHARS:
        raise GarlandError("too_long", max=MAX_CHARS)
    if p.mode not in MODES:
        raise GarlandError("mode", value=p.mode)
    if not 10.0 <= p.text_height_mm <= 300.0:
        raise GarlandError("text_height", value=p.text_height_mm)
    min_gap = 1.0 if p.mode == "garland" else 0.0
    if not min_gap <= p.letter_gap_mm <= 50.0:
        raise GarlandError("letter_gap", value=p.letter_gap_mm, min=min_gap)
    if not 0.0 <= p.line_gap_mm <= 100.0:
        raise GarlandError("line_gap", value=p.line_gap_mm)
    if not 0.0 <= p.outline_mm <= 10.0:
        raise GarlandError("outline", value=p.outline_mm)
    if p.mode == "garland":
        if p.holes not in (0, 1, 2):
            raise GarlandError("holes", value=p.holes)
        if p.hole_style not in HOLE_STYLES:
            raise GarlandError("hole_style", value=p.hole_style)
        if p.holes and not 2.0 <= p.hole_d_mm <= 15.0:
            raise GarlandError("hole_d", value=p.hole_d_mm)
        if p.holes and not 1.5 <= p.hole_wall_mm <= 10.0:
            raise GarlandError("hole_wall", value=p.hole_wall_mm)
    else:
        _validate_stand(p)
    if p.decor not in DECOR_KINDS:
        raise GarlandError("decor", value=p.decor)
    if p.decor != "none":
        if p.decor_layout not in DECOR_LAYOUTS or p.decor_mode not in DECOR_MODES:
            raise GarlandError("decor", value=p.decor)
        if p.decor_raster and not (p.decor == "image" and p.decor_layout == "fill"):
            raise GarlandError("raster_needs_fill")
        if p.decor_layout == "fill":
            if p.decor not in ("svg", "image"):
                raise GarlandError("fill_needs_image")
            if p.decor_mode != "engrave":
                raise GarlandError("fill_engrave")
            if not 10.0 <= p.decor_zoom_pct <= 1000.0:
                raise GarlandError("decor_zoom", value=p.decor_zoom_pct)
            if p.decor_scope not in DECOR_SCOPES:
                raise GarlandError("decor", value=p.decor_scope)
            if abs(p.decor_dx_pct) > 200.0 or abs(p.decor_dy_pct) > 200.0:
                raise GarlandError("decor_offset", value=max(abs(p.decor_dx_pct), abs(p.decor_dy_pct)))
        elif not 3.0 <= p.decor_size_mm <= 60.0:
            raise GarlandError("decor_size", value=p.decor_size_mm)
        if not 0.5 <= p.decor_margin_mm <= 10.0:
            raise GarlandError("decor_margin", value=p.decor_margin_mm)
        if p.decor == "svg" and not p.decor_svg.strip():
            raise GarlandError("svg_missing")
        if p.decor == "image" and not p.decor_image.strip():
            raise GarlandError("image_missing")
        if not (-100 <= int(p.decor_brightness) <= 100):
            raise GarlandError("brightness", value=p.decor_brightness)
        if not (-100 <= int(p.decor_contrast) <= 100):
            raise GarlandError("contrast", value=p.decor_contrast)


def _validate_stand(p: GarlandParams) -> None:
    if p.socle not in SOCLES:
        raise GarlandError("socle", value=p.socle)
    if p.socle == "none":
        return
    if not 1.0 <= p.thickness_mm <= 20.0:
        raise GarlandError("thickness", value=p.thickness_mm)
    if not 0.0 <= p.clearance_mm <= 1.0:
        raise GarlandError("clearance", value=p.clearance_mm)
    if p.feet_per_piece not in (1, 2):
        raise GarlandError("feet", value=p.feet_per_piece)
    if p.socle == "base" and not p.plinth_bar and p.joined:
        raise GarlandError("bar_joined")
    if p.socle == "notch":
        # Encoche dans chaque lettre, sans barre : une lettre = une pièce, posée sur ses pieds en croix.
        if p.joined:
            raise GarlandError("notch_joined")
        if not 2.0 <= p.notch_depth_mm <= max(2.0, 0.5 * p.text_height_mm):
            raise GarlandError("notch_depth", value=p.notch_depth_mm, max=max(2.0, 0.5 * p.text_height_mm))
        if p.foot_height_mm < p.notch_depth_mm + 3.0:
            raise GarlandError("foot_height", value=p.foot_height_mm, min=p.notch_depth_mm + 3.0)
        if p.foot_width_mm < p.slot_w_mm + 4.0 * MIN_WALL_MM:
            raise GarlandError("foot_width", value=p.foot_width_mm, min=p.slot_w_mm + 4.0 * MIN_WALL_MM)
        return
    if p.plinth_h_mm < MIN_WALL_MM + 1.0 or p.plinth_h_mm > 60.0:
        raise GarlandError("plinth", value=p.plinth_h_mm)
    if p.socle == "cross":
        if not 2.0 <= p.notch_depth_mm <= p.plinth_h_mm - MIN_WALL_MM:
            # L'encoche reste dans l'embase, avec au moins une épaisseur de matière au-dessus.
            raise GarlandError("notch_depth", value=p.notch_depth_mm, max=p.plinth_h_mm - MIN_WALL_MM)
        if p.foot_height_mm < p.notch_depth_mm + 3.0:
            raise GarlandError("foot_height", value=p.foot_height_mm, min=p.notch_depth_mm + 3.0)
        if p.foot_width_mm < p.slot_w_mm + 4.0 * MIN_WALL_MM:
            raise GarlandError("foot_width", value=p.foot_width_mm, min=p.slot_w_mm + 4.0 * MIN_WALL_MM)
        if p.foot_every_mm < 30.0:
            raise GarlandError("foot_every", value=p.foot_every_mm)
    else:
        if p.plate_depth_mm < p.slot_w_mm + 4.0 * MIN_WALL_MM:
            raise GarlandError("plate_depth", value=p.plate_depth_mm, min=p.slot_w_mm + 4.0 * MIN_WALL_MM)
        if not 0.0 <= p.plate_margin_mm <= 50.0:
            raise GarlandError("plate_margin", value=p.plate_margin_mm)


def split_suggestion(text: str) -> tuple[int, int] | None:
    """Where to cut the text for a narrower whole: (index of the line, position of the space) which cuts the longest
    line into two halves as close as possible. None: no line with several words, or already MAX_LINES lines.

    Args:
        text: full text, lines separated by newlines.

    Returns:
        The pair (line index, position of the space), or None.
    """
    lines = text.splitlines()
    if sum(1 for line in lines if line.strip()) >= MAX_LINES:
        return None
    best = None
    for index, line in enumerate(lines):
        spaces = [k for k, c in enumerate(line) if c == " " and line[:k].strip() and line[k:].strip()]
        if spaces and (best is None or len(line.strip()) > len(lines[best[0]].strip())):
            best = (index, min(spaces, key=lambda k: abs(k - len(line) / 2.0)))
    return best


# -- résultat --------------------------------------------------------------------------------------------------


@dataclass
class GarlandPiece:
    """A part to cut. `kind`: "letter" (garland letter), "word" (one part word), "foot" (cross foot), "plate" (flat
    base). `cut`: closed contours, the outer one and its holes; `engrave`: contours of the drawing to engrave;
    `bridges`: the bridges added to link the detached pieces (already in `cut`, shown in green by the preview).
    """
    kind: str
    label: str
    cut: list[Polygon]
    engrave: list[Polygon] = field(default_factory=list)
    bridges: list[Polygon] = field(default_factory=list)


@dataclass
class GarlandResult:
    """Result of the generator: the parts and the size of the whole."""

    pieces: list[GarlandPiece]
    width: float
    height: float
    # Ficelle (aperçu seulement) : un trait ((x0, y), (x1, y)) par ligne de guirlande.
    strings: list[tuple[Point, Point]] = field(default_factory=list)
    # Avertissements non bloquants : « no_hole:E » = aucune place pour un trou dans cette lettre.
    warnings: list[str] = field(default_factory=list)

    @property
    def cut_contours(self) -> list[Polygon]:
        """Cutting contours of all parts."""
        return [c for piece in self.pieces for c in piece.cut]

    @property
    def engrave_contours(self) -> list[Polygon]:
        """Engraving contours of all parts."""
        return [c for piece in self.pieces for c in piece.engrave]


# -- polygones simples -----------------------------------------------------------------------------------------


def rect_poly(x0: float, y0: float, x1: float, y1: float) -> Polygon:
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


def arc_points(cx: float, cy: float, r: float, a0: float, a1: float, n: int = 6) -> Polygon:
    """Points of an arc, from angle `a0` to `a1` (degrees, counterclockwise), ends included.

    Args:
        cx: X of the centre in mm.
        cy: Y of the centre in mm.
        r: radius in mm.
        a0: start angle in degrees.
        a1: end angle in degrees.
        n: number of segments.

    Returns:
        The list of n + 1 (x, y) points.
    """
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def foot_polygon(width: float, height: float, slot_w: float, depth: float, corner_r: float = 2.0) -> Polygon:
    """Cross foot: a rectangle with rounded corners whose top edge has a centred slot (width `slot_w`, depth
    `depth`). Bottom left corner at (0, 0), counterclockwise.

    Args:
        width: width in mm.
        height: height in mm.
        slot_w: width of the slot in mm.
        depth: depth of the slot in mm.
        corner_r: corner radius in mm, reduced if it does not fit.

    Returns:
        The contour of the foot.
    """
    r = max(0.0, min(corner_r, width / 2.0 - slot_w / 2.0, height / 2.0))
    left, right = (width - slot_w) / 2.0, (width + slot_w) / 2.0
    bottom = [(r, 0.0), (width - r, 0.0)] if r else [(0.0, 0.0), (width, 0.0)]
    pts: Polygon = list(bottom)
    pts += arc_points(width - r, r, r, -90, 0, 5)[1:] if r else []
    pts += [(width, height - r)] if r else [(width, height)]
    pts += arc_points(width - r, height - r, r, 0, 90, 5)[1:] if r else []
    pts += [(right, height), (right, height - depth), (left, height - depth), (left, height)]
    pts += arc_points(r, height - r, r, 90, 180, 5) if r else [(0.0, height)]
    pts += arc_points(r, r, r, 180, 270, 5)[:-1] if r else []
    # Sans arrondi : (0, 0) est le premier point ; avec arrondi, l'arc bas-gauche l'a déjà fourni.
    return _dedupe(pts)


def _dedupe(points: Sequence[Point]) -> Polygon:
    out: Polygon = []
    for p in points:
        if not out or (abs(p[0] - out[-1][0]) > 1e-9 or abs(p[1] - out[-1][1]) > 1e-9):
            out.append((p[0], p[1]))
    if len(out) > 1 and abs(out[0][0] - out[-1][0]) < 1e-9 and abs(out[0][1] - out[-1][1]) < 1e-9:
        out.pop()
    return out


def shift_polygons(polys: Sequence[Sequence[Point]], dx: float, dy: float) -> list[Polygon]:
    """Polygons moved by (dx, dy).

    Args:
        polys: list of contours in mm.
        dx: shift along X in mm.
        dy: shift along Y in mm.

    Returns:
        The moved copies.
    """
    return [[(x + dx, y + dy) for x, y in poly] for poly in polys]


def bounds_of(polys: Sequence[Sequence[Point]]) -> tuple[float, float, float, float] | None:
    """(xmin, ymin, xmax, ymax) of the polygons, or None if empty.

    Args:
        polys: list of contours in mm.

    Returns:
        The tuple (xmin, ymin, xmax, ymax), or None.
    """
    xs = [p[0] for poly in polys for p in poly]
    ys = [p[1] for poly in polys for p in poly]
    if not xs:
        return None
    return min(xs), min(ys), max(xs), max(ys)


# -- positions : trous, pieds, tenons --------------------------------------------------------------------------


def hole_xs(x0: float, x1: float, count: int, ear_r: float) -> list[float]:
    """Abscissas of the hanging holes of a letter whose box goes from `x0` to `x1`. Two holes near the edges; if the
    letter is too narrow for two ears, only one in the centre.

    Args:
        x0: left of the letter in mm.
        x1: right of the letter in mm.
        count: wanted holes: 0, 1 or 2.
        ear_r: radius of an ear in mm.

    Returns:
        The list of X of the holes in mm.
    """
    if count <= 0:
        return []
    centre = (x0 + x1) / 2.0
    if count == 1:
        return [centre]
    inset = max(ear_r + 0.5, 0.2 * (x1 - x0))
    left, right = x0 + inset, x1 - inset
    if right - left < 2.0 * ear_r + 1.0:
        return [centre]
    return [left, right]


def min_unit_width(count: int, slot_w: float) -> float:
    """Minimum width of a part which carries `count` notches of width `slot_w`: material on each side and between
    the notches.

    Args:
        count: number of notches.
        slot_w: width of a notch in mm.

    Returns:
        The width in mm.
    """
    return count * slot_w + (count + 1) * 2.0 * MIN_WALL_MM + max(0, count - 1) * 4.0


def attach_points(x0: float, x1: float, per_piece: int, slot_w: float, every_mm: float) -> list[float]:
    """Abscissas of the notches (or tenons) of a part going from `x0` to `x1`. `per_piece`: 1 or 2 at least; a long
    word gets one more every `every_mm`. Too narrow for two: a single one, in the centre.

    Args:
        x0: left of the part in mm.
        x1: right of the part in mm.
        per_piece: wanted notches, 1 or 2.
        slot_w: width of a notch in mm.
        every_mm: spacing in mm of the extra notches on a long part.

    Returns:
        The list of X in mm.
    """
    width = x1 - x0
    count = max(per_piece, int(round(width / every_mm)) + 1 if per_piece > 1 else 1)
    if count > 1 and width < min_unit_width(count, slot_w):
        count = 1
    if count == 1:
        return [(x0 + x1) / 2.0]
    inset = max(slot_w / 2.0 + 2.0 * MIN_WALL_MM, 0.15 * width)
    first, last = x0 + inset, x1 - inset
    return [first + (last - first) * i / (count - 1) for i in range(count)]


def notch_spots(solid, x0: float, x1: float, y0: float, depth: float, slot_w: float, count: int,
                wall: float = MIN_WALL_MM, step: float = 0.5) -> list[float]:
    """Abscissas where to cut the notch of a letter standing on `y0` (flat bottom of the letter): the notch goes up
    by `depth`, and material is needed on both sides, from the bottom up to `wall` above the notch (the letter
    rests on the bottom of the slot of the foot). `solid(x, y)` says whether there is material. A single notch:
    the closest to the centre; two: the farthest apart, if the letter is wide enough. Empty list: no room (V,
    tip…).

    Args:
        solid: function (x, y) in mm, True where there is material.
        x0: left of the letter in mm.
        x1: right of the letter in mm.
        y0: bottom of the letter in mm.
        depth: depth of the notch in mm.
        slot_w: width of the notch in mm.
        count: wanted notches.
        wall: material kept around in mm.
        step: search step in mm.

    Returns:
        The X of at most two notches in mm, empty without room.
    """
    half = slot_w / 2.0 + wall
    ys = []
    y = y0 + 0.3
    while y < y0 + depth + wall:
        ys.append(y)
        y += 1.0
    ys.append(y0 + depth + wall * 0.75)
    xs_rel = (-half, -half / 2.0, 0.0, half / 2.0, half)

    def ok(x):
        return all(solid(x + dx, y) for y in ys for dx in xs_rel)

    good = []
    x = x0 + half
    while x <= x1 - half + 1e-9:
        if ok(x):
            good.append(x)
        x += step
    if not good:
        return []
    mid = (x0 + x1) / 2.0
    if count >= 2 and good[-1] - good[0] >= 2.0 * half + 4.0:
        return [good[0], good[-1]]
    return [min(good, key=lambda g: abs(g - mid))]


def tenon_length(unit_w: float, count: int) -> float:
    """Length of a tenon of the flat base.

    Args:
        unit_w: width of the part in mm.
        count: number of tenons.

    Returns:
        The length in mm, between 6 and 24.
    """
    return max(6.0, min(24.0, 0.3 * unit_w if count == 1 else 0.12 * unit_w))


# -- contours : extérieurs, trous, sommet ----------------------------------------------------------------------


def _bbox_area(poly: Sequence[Point]) -> float:
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    return (max(xs) - min(xs)) * (max(ys) - min(ys))


def classify_contours(contours: Sequence[Polygon]) -> tuple[list[Polygon], list[Polygon]]:
    """(outer, inner): a contour is a void if it is inside an odd number of other contours (the hole of an o); the
    island placed in this void (the dot of an i inside a large o…) becomes outer again.

    Args:
        contours: closed contours that do not cross.

    Returns:
        The pair (outer contours, hole contours).
    """
    outers: list[Polygon] = []
    inners: list[Polygon] = []
    for i, poly in enumerate(contours):
        probe = poly[0]
        depth = sum(1 for j, other in enumerate(contours) if j != i and point_in_polygon(probe[0], probe[1], other))
        (inners if depth % 2 else outers).append(poly)
    return outers, inners


def largest(contours: Sequence[Polygon]) -> Polygon:
    """Contour with the largest bounding box.

    Args:
        contours: non empty list of contours.

    Returns:
        The contour.
    """
    return max(contours, key=_bbox_area)


def top_y_at(outers: Sequence[Polygon], x: float) -> float | None:
    """Ordinate of the highest point of the outer contours on the vertical `x`, or None if it misses them.

    Args:
        outers: outer contours.
        x: abscissa in mm.

    Returns:
        The Y in mm, or None.
    """
    best: float | None = None
    for poly in outers:
        n = len(poly)
        for i in range(n):
            (ax, ay), (bx, by) = poly[i], poly[(i + 1) % n]
            if ax == bx or not min(ax, bx) <= x < max(ax, bx):
                continue
            y = ay + (by - ay) * (x - ax) / (bx - ax)
            if best is None or y > best:
                best = y
    return best


def attach_point(outers: Sequence[Polygon], x: float, x0: float, x1: float, step: float = 0.25) -> Point | None:
    """Point of the top of the letter closest to the vertical `x` (that one, otherwise the closest which touches the
    letter): where the neck of an ear hooks. None if the letter is empty.

    Args:
        outers: outer contours of the letter.
        x: wanted abscissa in mm.
        x0: left of the letter in mm.
        x1: right of the letter in mm.
        step: search step in mm.

    Returns:
        The point (x, y) in mm, or None.
    """
    reach = max(x - x0, x1 - x) + step
    d = 0.0
    while d <= reach:
        for cx in ((x,) if d == 0 else (x - d, x + d)):
            y = top_y_at(outers, cx)
            if y is not None:
                return cx, y
        d += step
    return None


def _segments(contours: Sequence[Polygon]):
    import numpy as np

    return np.array([(a[0], a[1], b[0], b[1]) for poly in contours for a, b in zip(poly, list(poly[1:]) + [poly[0]])],
                    dtype=float)


def depth_at(segs, px, py):
    """For each point (numpy arrays `px`, `py`): its distance to the closest edge if it is in the material (even-odd
    rule on the contours `segs`), otherwise -1. Computed in batches: little memory.

    Args:
        segs: array (n, 4) of the edges (ax, ay, bx, by).
        px: array of X in mm.
        py: array of Y in mm.

    Returns:
        The array of distances in mm, -1 outside the material.
    """
    import numpy as np

    ax, ay, bx, by = segs.T
    dx, dy = bx - ax, by - ay
    l2 = np.where(dx * dx + dy * dy == 0, 1e-12, dx * dx + dy * dy)
    safe_dy = np.where(dy == 0, 1e-12, dy)
    out = np.empty(len(px))
    for start in range(0, len(px), 600):
        x, y = px[start:start + 600], py[start:start + 600]
        crossing = (ay[None, :] > y[:, None]) != (by[None, :] > y[:, None])
        x_at = ax[None, :] + (y[:, None] - ay[None, :]) * dx[None, :] / safe_dy[None, :]
        inside = (crossing & (x[:, None] < x_at)).sum(axis=1) % 2 == 1
        t = np.clip(((x[:, None] - ax) * dx + (y[:, None] - ay) * dy) / l2, 0.0, 1.0)
        dist = np.hypot(x[:, None] - (ax + t * dx), y[:, None] - (ay + t * dy)).min(axis=1)
        out[start:start + 600] = np.where(inside, dist, -1.0)
    return out


def pole_of_inaccessibility(contours: Sequence[Polygon], resolution: int = 28):
    """(x, y, distance): the point of the surface (even-odd rule) farthest from all edges, with this distance. Where
    the largest drawing fits. None if the surface is empty. Grid of `resolution` points on the long side, then a
    refinement around the best point.

    Args:
        contours: closed contours in mm.
        resolution: grid points on the long side.

    Returns:
        The tuple (x, y, distance) in mm, or None.
    """
    import numpy as np

    box = bounds_of(contours)
    if box is None:
        return None
    segs = _segments(contours)
    x0, y0, x1, y1 = box
    step = max(x1 - x0, y1 - y0) / resolution
    best = None
    for _ in range(2):
        gx, gy = np.meshgrid(np.arange(x0, x1 + step, step), np.arange(y0, y1 + step, step))
        px, py = gx.ravel(), gy.ravel()
        score = depth_at(segs, px, py)
        k = int(score.argmax())
        if score[k] <= 0:
            return None
        best = (float(px[k]), float(py[k]), float(score[k]))
        x0, x1, y0, y1 = best[0] - step, best[0] + step, best[1] - step, best[1] + step
        step /= 6.0
    return best


def inside_hole_targets(x0: float, x1: float, count: int) -> list[float]:
    """Targeted abscissas for the holes drilled IN a letter: in the centre, or at two fifths of each edge.

    Args:
        x0: left of the letter in mm.
        x1: right of the letter in mm.
        count: wanted holes.

    Returns:
        The list of X in mm.
    """
    if count <= 0:
        return []
    if count == 1:
        return [(x0 + x1) / 2.0]
    w = x1 - x0
    return [x0 + 0.22 * w, x1 - 0.22 * w]


def hole_spots(contours: Sequence[Polygon], count: int, hole_r: float, wall: float, y_target: float):
    """Centres of holes (at most `count`) to drill in the material of a letter, near its height `y_target`: as close
    as possible to their targeted abscissas, with `wall` of material all around (down to MIN_WALL_MM if the
    letter is thin, never less). A letter without room for a hole gets none; if two holes touch, only one
    remains. Returns a list of (x, y).

    The depth of each point comes from a distance map (OpenCV) of the rasterized letter: a few ms instead of 360
    ms; the chosen point is checked with the exact computation (depth_at).

    Args:
        contours: contours of the letter.
        count: maximum number of holes.
        hole_r: hole radius in mm.
        wall: wanted material around each hole in mm.
        y_target: wanted height of the holes in mm.

    Returns:
        A list of (x, y) centres, possibly empty.
    """
    import cv2
    import numpy as np

    box = bounds_of(contours)
    if box is None or count <= 0:
        return []
    x0, y0, x1, y1 = box
    ppmm = min(10.0, 1000.0 / max(x1 - x0, y1 - y0, 1.0))
    mask = np.zeros((int((y1 - y0) * ppmm) + 3, int((x1 - x0) * ppmm) + 3), np.uint8)
    for contour in contours:                 # pair-impair, comme la découpe : chaque contour inverse la matière
        layer = np.zeros_like(mask)
        cv2.fillPoly(layer, [np.round((np.asarray(contour) - (x0, y0)) * ppmm).astype(np.int32) + 1], 1)
        mask ^= layer
    # Distance au bord, moins un pixel de sûreté (le bord rastérisé est à un demi-pixel près).
    depth = (cv2.distanceTransform(mask, cv2.DIST_L2, cv2.DIST_MASK_PRECISE).ravel() - 1.0) / ppmm
    rows, cols = np.indices(mask.shape)
    px, py = x0 + (cols.ravel() - 1) / ppmm, y0 + (rows.ravel() - 1) / ppmm
    segs = _segments(contours)
    spots: list[Point] = []
    for target in inside_hole_targets(x0, x1, count):
        chosen = None
        for margin in (max(wall, MIN_WALL_MM), MIN_WALL_MM):
            need = hole_r + margin
            cost = np.where(depth >= need, (px - target) ** 2 + 4.0 * (py - y_target) ** 2, np.inf)
            best = np.argpartition(cost, min(20, cost.size - 1))[:20]
            for k in best[np.argsort(cost[best])]:     # le plus proche visé qui tient au calcul exact
                if not np.isfinite(cost[k]):
                    break
                if depth_at(segs, px[k:k + 1], py[k:k + 1])[0] >= need:
                    chosen = (float(px[k]), float(py[k]))
                    break
            if chosen is not None:
                break
        if chosen is None:
            continue
        if all(math.dist(chosen, other) >= 2.0 * (hole_r + MIN_WALL_MM) for other in spots):
            spots.append(chosen)
    return spots


# -- motifs ----------------------------------------------------------------------------------------------------


def heart_polygon(cx: float, cy: float, size: float, n: int = 48) -> Polygon:
    """Heart whose box is `size` wide; centred on (cx, cy).

    Args:
        cx: X of the centre in mm.
        cy: Y of the centre in mm.
        size: width in mm.
        n: number of points.

    Returns:
        The contour.
    """
    pts = []
    for i in range(n):
        t = 2.0 * math.pi * i / n
        pts.append((16.0 * math.sin(t) ** 3,
                    13.0 * math.cos(t) - 5.0 * math.cos(2 * t) - 2.0 * math.cos(3 * t) - math.cos(4 * t)))
    s = size / 32.0
    return [(cx + x * s, cy + (y + 1.5) * s) for x, y in pts]


def snowflake_polygons(cx: float, cy: float, size: float) -> list[Polygon]:
    """Snowflake: three crossed straight branches, plus small tips (overlapping polygons: to be welded).

    Args:
        cx: X of the centre in mm.
        cy: Y of the centre in mm.
        size: diameter in mm.

    Returns:
        A list of 3 overlapping contours.
    """
    r = size / 2.0
    w = max(0.9, size * 0.11)
    polys: list[Polygon] = []
    for k in range(3):
        a = math.radians(90 + 60 * k)
        ux, uy = math.cos(a), math.sin(a)
        nx, ny = -uy, ux
        polys.append([(cx - ux * r + nx * w / 2, cy - uy * r + ny * w / 2),
                      (cx + ux * r + nx * w / 2, cy + uy * r + ny * w / 2),
                      (cx + ux * r - nx * w / 2, cy + uy * r - ny * w / 2),
                      (cx - ux * r - nx * w / 2, cy - uy * r - ny * w / 2)])
    return polys


def motif_polygons(kind: str, cx: float, cy: float, size: float) -> list[Polygon]:
    """Polygons of a motif of size `size` (diameter) centred on (cx, cy); several polygons = to be welded.

    Args:
        kind: "stars", "dots", "hearts" or "snowflakes".
        cx: X of the centre in mm.
        cy: Y of the centre in mm.
        size: diameter in mm.

    Returns:
        A list of contours.

    Raises:
        GarlandError: unknown kind.
    """
    if kind == "stars":
        return [star_polygon(cx, cy, size / 2.0, 5)]
    if kind == "dots":
        return [circle_poly(cx, cy, size / 2.0, 32)]
    if kind == "hearts":
        return [heart_polygon(cx, cy, size)]
    if kind == "snowflakes":
        return snowflake_polygons(cx, cy, size)
    raise GarlandError("decor", value=kind)


def tile_centers(box: tuple[float, float, float, float], pitch: float) -> list[Point]:
    """Centres of a staggered grid (every other row) which covers `box`.

    Args:
        box: (x0, y0, x1, y1) to cover, in mm.
        pitch: spacing of the centres in mm.

    Returns:
        The list of (x, y) centres.
    """
    x0, y0, x1, y1 = box
    out: list[Point] = []
    row = 0
    y = y0 + pitch / 2.0
    while y <= y1 + 1e-9:
        x = x0 + pitch / 2.0 + (pitch / 2.0 if row % 2 else 0.0)
        while x <= x1 + 1e-9:
            out.append((x, y))
            x += pitch
        y += pitch * 0.87
        row += 1
    return out
