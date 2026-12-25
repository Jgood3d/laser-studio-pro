"""Générateur de dessous de verre (coaster) : forme, bordure décorative, texte, trou optionnel.

Repère LSP : Y vers le haut, en mm, coin bas-gauche de la pièce ramené à (0, 0).

Modes de contenu (combinables) :
  - texte gravé au centre
  - image (voir coaster_image) : gravure vectorielle ou raster à l'intérieur de la forme

Produit :
  - base_contours : contour extérieur (+ trou éventuel) → calque Découpe
  - text_contours  : lettres → calque Gravure
"""
from __future__ import annotations

import bisect
import math
from dataclasses import dataclass, field, replace

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPainterPath, QTransform

from laser_studio.plugin_api import cap_height_ratio, get_current_language, missing_glyphs, text_path, tr

Point = tuple[float, float]
Polygon = list[Point]

SHAPES = ("circle", "rounded_square")
BORDERS = ("smooth", "lace", "gear", "wave", "beaded")
HOLE_POSITIONS = ("center", "edge")
SIZE_MIN_MM = 50.0
SIZE_MAX_MM = 150.0
FLATTEN_SCALE = 20.0
SAMPLES_PER_TOOTH = 8          # points par motif de bordure
MIN_BORDER_POINTS = 160        # un cercle lisse a 160 points : une bordure ne doit pas être plus anguleuse
MAX_BORDER_STEP_MM = 1.0       # pas maximal le long d'un carré arrondi (les coins restent arrondis)
BATCH_GAP_MM = 5.0             # écart de l'aperçu d'un lot (le vrai rangement se fait à la pose)
TEXT_HEIGHT_MIN_MM = 4.0       # hauteur des majuscules demandée : bornes du champ et de la validation
TEXT_HEIGHT_MAX_RATIO = 0.55   # … au plus 55 % de la taille de la pièce
TEXT_WOOD_MM = 1.5             # bois gardé autour d'un texte réduit (« Réduire si le texte dépasse »)
TEXT_SMALL_MM = 4.0            # un texte réduit sous cette hauteur est signalé
NEAR_CUT_MM = 1.0              # gravure plus proche d'une découpe : elle brûle le chant (texte et trou, image)
HOLE_WALL_MM = 2.0             # bois au-dessus du trou au bord, mesuré depuis le creux le plus profond
BORDER_COUNT_MIN = 6
BORDER_COUNT_MAX = 120
HOLE_D_MIN_MM = 2.0
SETTINGS_VERSION = 2           # 2 : « Hauteur du texte » = hauteur des majuscules (avant : taille de la police)

# Pas minimal d'un motif (périmètre ÷ nombre de motifs, mm) selon la profondeur : en dessous, des dents ou des perles
# de moins de 1,5 mm de large cassent à la découpe. Mesuré sur des pièces de 50, 90 et 150 mm (le pire des trois, plus
# 5 %), interpolé entre les profondeurs mesurées. Le carré, avec ses coins, demande plus que le rond. Les dents
# d'engrenage peu profondes cassent aussi : leur pas ne descend pas sous celui de 2 mm.
_PITCH_DEPTHS = (1.0, 2.0, 3.0, 5.0, 8.0, 12.0, 22.5, 37.5)
_MIN_PITCH = {
    ("lace", "circle"): (1.31, 1.92, 2.45, 3.14, 4.36, 5.42, 6.28, 8.73),
    ("lace", "rounded_square"): (1.55, 1.92, 2.45, 3.45, 4.78, 7.76, 11.54, 13.96),
    ("gear", "circle"): (3.14, 3.14, 3.49, 3.83, 4.13, 4.91, 5.05, 5.05),
    ("gear", "rounded_square"): (3.10, 3.10, 3.65, 4.54, 5.48, 7.76, 8.66, 8.66),
    ("wave", "circle"): (1.31, 2.21, 3.14, 4.49, 5.61, 6.83, 11.78, 17.45),
    ("wave", "rounded_square"): (1.55, 2.22, 3.16, 4.54, 6.90, 10.96, 17.31, 20.94),
    ("beaded", "circle"): (1.31, 3.57, 5.24, 8.73, 13.46, 19.63, 23.56, 36.25),
    ("beaded", "rounded_square"): (1.55, 3.27, 5.32, 9.31, 13.30, 23.28, 34.63, 41.88),
}
_PITCH_MARGIN = 1.05


def _min_pitch(border: str, shape: str, depth_mm: float) -> float | None:
    table = _MIN_PITCH.get((border, shape))
    if table is None:
        return None
    d = min(max(depth_mm, _PITCH_DEPTHS[0]), _PITCH_DEPTHS[-1])
    for (d0, p0), (d1, p1) in zip(zip(_PITCH_DEPTHS, table), zip(_PITCH_DEPTHS[1:], table[1:])):
        if d <= d1:
            return _PITCH_MARGIN * (p0 + (p1 - p0) * (d - d0) / (d1 - d0))
    return _PITCH_MARGIN * table[-1]


class CoasterError(ValueError):
    """Paramètres invalides (clé de traduction `coaster.err.<code>`)."""

    def __init__(self, code: str, **info):
        super().__init__(code)
        self.code = code
        self.info = info


@dataclass
class CoasterParams:
    shape: str = "circle"
    size_mm: float = 90.0
    corner_mm: float = 8.0
    border: str = "smooth"
    border_depth_mm: float = 3.0
    border_count: int = 24
    hole: bool = False
    hole_d: float = 5.0
    hole_position: str = "edge"
    text: str = ""
    text_height_mm: float = 8.5        # hauteur des majuscules (le « H »)
    letter_spacing: float = 100.0
    text_offset_x_mm: float = 0.0
    text_offset_y_mm: float = 0.0
    text_rotation_deg: float = 0.0
    text_batch: bool = True            # plusieurs lignes = plusieurs dessous (comme les prénoms des porte-clés)
    shrink_text: bool = True           # le texte qui dépasse rétrécit pour garder TEXT_WOOD_MM de bois autour
    image: object = None               # ImageCoasterParams ou None


@dataclass
class CoasterResult:
    """Un dessous de verre (repère de la pièce, coin bas-gauche de sa découpe en (0, 0)), un lot ou une planche
    (`pieces` : une pièce par dessous, aux coordonnées de la grille ou de la feuille)."""
    base_contours: list = field(default_factory=list)   # contour extérieur (+ trou) : découpe
    text_contours: list = field(default_factory=list)   # lettres : gravure
    width: float = 0.0
    height: float = 0.0
    art_contours: list = field(default_factory=list)    # image vectorisée : gravure
    image_box: tuple | None = None                      # x, y, largeur, hauteur de l'image (mm, repère de la pièce)
    crop_px: tuple = (0, 0, 0, 0)
    image_path: str = ""
    engrave: str = "none"                               # vector | raster | none
    warnings: list = field(default_factory=list)
    pieces: list = field(default_factory=list)
    brightness: int = 0                                 # tons de la gravure raster (−100…+100)
    contrast: int = 0
    is_sheet: bool = False                              # planche déjà rangée : la pose ne la range pas une 2e fois

    def __post_init__(self):
        for name in ("base_contours", "text_contours", "art_contours", "warnings", "pieces"):
            if getattr(self, name) is None:
                setattr(self, name, [])
        self.crop_px = self.crop_px or (0, 0, 0, 0)
        self.image_path = self.image_path or ""


def corner_max(size_mm: float) -> float:
    return size_mm / 2.0


def border_depth_max(size_mm: float) -> float:
    return size_mm / 4.0


def hole_d_max(size_mm: float) -> float:
    return size_mm / 3.0


def text_height_max(size_mm: float) -> float:
    return round(size_mm * TEXT_HEIGHT_MAX_RATIO, 1)


def _perimeter(shape: str, size_mm: float, corner_mm: float) -> float:
    if shape == "circle":
        return math.pi * size_mm
    r = min(max(corner_mm, 0.0), size_mm / 2.0)
    return 4.0 * size_mm - (8.0 - 2.0 * math.pi) * r


def max_border_count(shape: str, size_mm: float, corner_mm: float, border: str, depth_mm: float) -> int:
    """Nombre de motifs le plus grand qui tient à la découpe pour cette profondeur (au moins BORDER_COUNT_MIN)."""
    pitch = _min_pitch(border, shape, depth_mm)
    if pitch is None:
        return BORDER_COUNT_MAX
    count = int(_perimeter(shape, size_mm, corner_mm) / pitch)
    return max(BORDER_COUNT_MIN, min(BORDER_COUNT_MAX, count))


def _validate(params: CoasterParams) -> None:
    size = params.size_mm
    if params.shape not in SHAPES:
        raise CoasterError("shape", value=params.shape)
    if not (SIZE_MIN_MM <= size <= SIZE_MAX_MM):
        raise CoasterError("size", value=size, min=SIZE_MIN_MM, max=SIZE_MAX_MM)
    if params.shape == "rounded_square" and not (0.0 <= params.corner_mm <= corner_max(size)):
        raise CoasterError("corner", value=params.corner_mm, max=corner_max(size))
    if params.border not in BORDERS:
        raise CoasterError("border", value=params.border)
    if params.border != "smooth":
        if not (0.5 <= params.border_depth_mm <= border_depth_max(size)):
            raise CoasterError("border_depth", value=params.border_depth_mm, min=0.5, max=border_depth_max(size))
        top = max_border_count(params.shape, size, params.corner_mm, params.border, params.border_depth_mm)
        if not (BORDER_COUNT_MIN <= params.border_count <= top):
            raise CoasterError("border_count", value=params.border_count, min=BORDER_COUNT_MIN, max=top)
    if params.hole:
        if not (HOLE_D_MIN_MM <= params.hole_d <= hole_d_max(size)):
            raise CoasterError("hole_d", value=params.hole_d, min=HOLE_D_MIN_MM, max=round(hole_d_max(size), 1))
        if params.hole_position not in HOLE_POSITIONS:
            raise CoasterError("hole_position", value=params.hole_position)
    if params.text.strip() and not (TEXT_HEIGHT_MIN_MM <= params.text_height_mm <= text_height_max(size)):
        raise CoasterError("text_height", value=params.text_height_mm, min=TEXT_HEIGHT_MIN_MM,
                           max=text_height_max(size))


def migrate_settings(saved: dict | None, default_font: str) -> dict:
    """Réglages enregistrés d'une version précédente, convertis une seule fois (`settings_version`) :
    la « Hauteur du texte » était la taille de la police, c'est maintenant celle des majuscules. La gravure garde la
    même taille : la hauteur est multipliée par la proportion du « H » de la police enregistrée (environ 0,7)."""
    out = dict(saved or {})
    if not out or int(out.get("settings_version", 1) or 1) >= SETTINGS_VERSION:
        return out
    if "text_height_mm" in out:
        try:
            old = float(out["text_height_mm"])
            ratio = cap_height_ratio(out.get("font") or default_font, out.get("bold", True), out.get("italic", False))
            out["text_height_mm"] = round(max(TEXT_HEIGHT_MIN_MM, old * ratio), 1)
        except (TypeError, ValueError):
            out.pop("text_height_mm")          # valeur illisible : celle par défaut
    out["settings_version"] = SETTINGS_VERSION
    return out


def _circle_poly(cx: float, cy: float, radius: float, n: int = 120) -> Polygon:
    return [
        (cx + radius * math.cos(2 * math.pi * i / n),
         cy + radius * math.sin(2 * math.pi * i / n))
        for i in range(n)
    ]


def _rounded_rect_poly(cx: float, cy: float, size: float, corner: float, n_arc: int = 12) -> Polygon:
    half = size / 2.0
    r = min(corner, half)
    pts: list[Point] = []
    # four corners: BL, BR, TR, TL in CCW with Y up → mathematical angles
    corners = [
        (cx - half + r, cy - half + r, math.pi, 1.5 * math.pi),       # bottom-left
        (cx + half - r, cy - half + r, 1.5 * math.pi, 2 * math.pi),   # bottom-right
        (cx + half - r, cy + half - r, 0.0, 0.5 * math.pi),           # top-right
        (cx - half + r, cy + half - r, 0.5 * math.pi, math.pi),       # top-left
    ]
    for ox, oy, a0, a1 in corners:
        for i in range(n_arc + 1):
            a = a0 + (a1 - a0) * i / n_arc
            pts.append((ox + r * math.cos(a), oy + r * math.sin(a)))
    return _dedupe_closed(pts)


def _dedupe_closed(pts: Polygon, eps: float = 1e-9) -> Polygon:
    """Retire les points consécutifs identiques (coin de rayon 0 : tous les points de l'arc se confondent)."""
    out: Polygon = []
    for p in pts:
        if not out or abs(p[0] - out[-1][0]) > eps or abs(p[1] - out[-1][1]) > eps:
            out.append(p)
    while len(out) > 1 and abs(out[0][0] - out[-1][0]) <= eps and abs(out[0][1] - out[-1][1]) <= eps:
        out.pop()
    return out


def _border_offset(kind: str, frac: float, depth: float) -> float:
    """Relief (de 0 à `depth`) du motif `kind` à la fraction `frac` (0 <= frac < 1) d'une période."""
    if kind == "lace":       # festons : demi-arches vers l'extérieur
        return depth * abs(math.sin(math.pi * frac))
    if kind == "gear":       # dents carrées : moitié haute, moitié basse
        return depth if frac < 0.5 else 0.0
    if kind == "wave":
        return depth * 0.5 * (1.0 + math.sin(2.0 * math.pi * frac))
    if kind == "beaded":     # boules le long du contour
        return depth * max(0.0, math.cos(2.0 * math.pi * frac)) ** 2
    return 0.0


def _radial_border(
    cx: float,
    cy: float,
    base_r: float,
    depth: float,
    count: int,
    kind: str,
    samples_per_tooth: int = SAMPLES_PER_TOOTH,
) -> Polygon:
    """Contour fermé autour d'un cercle : dentelle, engrenage, vague, perlé."""
    n = max(count * samples_per_tooth, MIN_BORDER_POINTS)
    pts: list[Point] = []
    for i in range(n):
        t = 2 * math.pi * i / n
        # fraction de période en entiers : pas d'erreur d'arrondi aux frontières des dents
        frac = ((count * i) % n) / n
        r = base_r + _border_offset(kind, frac, depth)
        pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return pts


def _signed_area(poly: Polygon) -> float:
    return 0.5 * sum(
        poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
        for i in range(len(poly))
    )


def _square_border(
    cx: float,
    cy: float,
    size: float,
    corner: float,
    depth: float,
    count: int,
    kind: str,
) -> Polygon:
    """Bordure décorative sur un carré arrondi.

    Le contour de base est rééchantillonné à pas régulier (abscisse curviligne) : les `count` motifs se répartissent
    sur tout le périmètre, côtés droits compris, et chaque point est décalé le long de la normale sortante.
    """
    base = _dedupe_closed(_rounded_rect_poly(cx, cy, size, corner, n_arc=16))
    m = len(base)
    seg = [math.hypot(base[(i + 1) % m][0] - base[i][0], base[(i + 1) % m][1] - base[i][1]) for i in range(m)]
    cum = [0.0]
    for length in seg:
        cum.append(cum[-1] + length)
    total = cum[-1]
    if total <= 0.0:
        return base
    outward = 1.0 if _signed_area(base) >= 0.0 else -1.0

    def at(s: float) -> Point:
        s %= total
        k = min(bisect.bisect_right(cum, s) - 1, m - 1)
        u = (s - cum[k]) / seg[k] if seg[k] > 0.0 else 0.0
        x0, y0 = base[k]
        x1, y1 = base[(k + 1) % m]
        return (x0 + (x1 - x0) * u, y0 + (y1 - y0) * u)

    n = max(count * SAMPLES_PER_TOOTH, int(math.ceil(total / MAX_BORDER_STEP_MM)), 64)
    delta = 0.5 * total / n
    pts: list[Point] = []
    for i in range(n):
        s = total * i / n
        x, y = at(s)
        ax, ay = at(s - delta)
        bx, by = at(s + delta)
        tx, ty = bx - ax, by - ay
        norm = math.hypot(tx, ty)
        if norm > 1e-12:
            nx, ny = outward * ty / norm, -outward * tx / norm
        else:                                    # tangente nulle : repli, direction depuis le centre
            dx, dy = x - cx, y - cy
            dist = math.hypot(dx, dy) or 1.0
            nx, ny = dx / dist, dy / dist
        frac = ((count * i) % n) / n
        offset = _border_offset(kind, frac, depth)
        pts.append((x + nx * offset, y + ny * offset))
    return pts


def _outer_polygon(params: CoasterParams) -> Polygon:
    cx = cy = params.size_mm / 2.0
    half = params.size_mm / 2.0
    if params.border == "smooth":
        if params.shape == "circle":
            return _circle_poly(cx, cy, half, n=160)
        return _rounded_rect_poly(cx, cy, params.size_mm, params.corner_mm, n_arc=16)

    depth = params.border_depth_mm
    count = params.border_count
    # base radius slightly reduced so decorations stay within size_mm bbox approx
    base_r = half - depth
    if params.shape == "circle":
        return _radial_border(cx, cy, base_r, depth, count, params.border)
    return _square_border(cx, cy, params.size_mm - 2 * depth, params.corner_mm, depth, count, params.border)


def _hole_polygon(params: CoasterParams) -> Polygon | None:
    if not params.hole:
        return None
    r = params.hole_d / 2.0
    cx = cy = params.size_mm / 2.0
    if params.hole_position == "center":
        return _circle_poly(cx, cy, r, n=64)
    # Au bord : HOLE_WALL_MM de bois au-dessus du trou, mesuré depuis le creux de la bordure (une bordure lisse n'a
    # pas de relief), sinon la suspension arrache la paroi
    depth = params.border_depth_mm if params.border != "smooth" else 0.0
    return _circle_poly(cx, params.size_mm - depth - HOLE_WALL_MM - r, r, n=64)


def _poly_to_path(poly: Polygon) -> QPainterPath:
    path = QPainterPath()
    if not poly:
        return path
    path.moveTo(poly[0][0], poly[0][1])
    for x, y in poly[1:]:
        path.lineTo(x, y)
    path.closeSubpath()
    return path


def _path_to_polygons_qt(path: QPainterPath, dx: float = 0.0, dy: float = 0.0) -> list[Polygon]:
    out: list[Polygon] = []
    if path.isEmpty():
        return out
    for poly in path.toSubpathPolygons(QTransform.fromScale(FLATTEN_SCALE, FLATTEN_SCALE)):
        pts: Polygon = []
        for p in poly:
            q = (p.x() / FLATTEN_SCALE + dx, p.y() / FLATTEN_SCALE + dy)
            if not pts or q != pts[-1]:
                pts.append(q)
        if len(pts) > 1 and pts[0] == pts[-1]:      # Qt referme le contour en répétant le premier point
            pts.pop()
        if len(pts) >= 3:
            out.append(pts)
    return out


def _text_anchor(params: CoasterParams) -> Point:
    return params.size_mm / 2.0 + params.text_offset_x_mm, params.size_mm / 2.0 + params.text_offset_y_mm


def _raw_text_contours(params: CoasterParams, family: str, bold: bool, italic: bool) -> list[Polygon]:
    """Texte multi-lignes à la hauteur demandée, centré sur le point d'ancrage (centre + décalage), tourné."""
    if not params.text.strip():
        return []
    path = text_path(params.text, family, params.text_height_mm, bold, italic, params.letter_spacing)
    if path.isEmpty():
        return []
    br = path.boundingRect()
    cx, cy = _text_anchor(params)
    transform = QTransform()
    transform.translate(cx, cy)
    if abs(params.text_rotation_deg) > 1e-6:
        transform.rotate(params.text_rotation_deg)
    transform.translate(-br.center().x(), -br.center().y())
    mapped = transform.map(path)
    mapped.setFillRule(Qt.FillRule.WindingFill)
    return _path_to_polygons_qt(mapped.simplified())


def _convex_hull(polys: list[Polygon]) -> list[Point]:
    """Enveloppe convexe de tous les points des contours (OpenCV)."""
    import cv2
    import numpy as np

    pts = np.asarray([p for poly in polys for p in poly], dtype=np.float32).reshape(-1, 2)
    if len(pts) < 3:
        return [tuple(map(float, p)) for p in pts]
    return [(float(x), float(y)) for x, y in cv2.convexHull(pts).reshape(-1, 2)]


def _edge_distance(points, poly: Polygon):
    """Distance de chaque point au côté le plus proche du polygone (tableau numpy), par paquets : mémoire bornée."""
    import numpy as np

    pts = np.asarray(points, dtype=float).reshape(-1, 2)
    a = np.asarray(poly, dtype=float)
    d = np.roll(a, -1, axis=0) - a
    length2 = np.maximum((d ** 2).sum(axis=1), 1e-18)
    out = np.empty(len(pts))
    step = max(1, 400_000 // max(len(a), 1))
    for start in range(0, len(pts), step):
        chunk = pts[start:start + step]
        rel = chunk[:, None, :] - a[None, :, :]
        t = np.clip((rel * d[None, :, :]).sum(axis=2) / length2[None, :], 0.0, 1.0)
        gap = rel - t[:, :, None] * d[None, :, :]
        out[start:start + step] = np.sqrt((gap ** 2).sum(axis=2)).min(axis=1)
    return out


def _fit_factor(text_polys: list[Polygon], outer: Polygon, anchor: Point, wood: float) -> float | None:
    """Plus grand facteur (<= 1), appliqué autour de `anchor`, qui garde le texte dans `outer` avec `wood` mm de bois
    autour. Contrôle sur l'enveloppe convexe du texte, redécoupée tous les 2 mm (elle ne coupe pas un creux de
    la bordure sans le voir). None si même un texte minuscule ne tient pas (ancrage hors de la pièce)."""
    import numpy as np

    hull = _convex_hull(text_polys)
    if len(hull) < 2:
        return 1.0
    kept = [hull[0]]
    for p in hull[1:]:                        # sommets à moins de 0,5 mm l'un de l'autre (courbes) : un seul suffit
        if math.hypot(p[0] - kept[-1][0], p[1] - kept[-1][1]) >= 0.5:
            kept.append(p)
    hull = kept
    dense: list[Point] = []
    for i, (x0, y0) in enumerate(hull):
        x1, y1 = hull[(i + 1) % len(hull)]
        steps = max(1, int(math.hypot(x1 - x0, y1 - y0) / 2.0))
        dense.extend((x0 + (x1 - x0) * k / steps, y0 + (y1 - y0) * k / steps) for k in range(steps))
    rel = np.asarray(dense, dtype=float) - np.asarray(anchor, dtype=float)

    def fits(factor: float) -> bool:
        pts = rel * factor + np.asarray(anchor, dtype=float)
        return bool(_points_in_polygon(pts, outer).all() and (_edge_distance(pts, outer) >= wood).all())

    if fits(1.0):
        return 1.0
    lo, hi = 0.0, 1.0
    if not fits(0.02):
        return None
    lo = 0.02
    for _ in range(8):                        # 1/256 près : quelques centièmes de millimètre sur la hauteur
        mid = (lo + hi) / 2.0
        if fits(mid):
            lo = mid
        else:
            hi = mid
    return lo


def _text_contours(params: CoasterParams, family: str, bold: bool, italic: bool,
                   outer: Polygon | None = None) -> tuple[list[Polygon], float]:
    """Texte placé sur la pièce : (contours, hauteur des majuscules retenue). Avec `shrink_text` et le contour
    `outer`, un texte qui dépasse est réduit autour de son ancrage pour garder TEXT_WOOD_MM de bois autour."""
    polys = _raw_text_contours(params, family, bold, italic)
    height = params.text_height_mm
    if polys and outer is not None and params.shrink_text:
        factor = _fit_factor(polys, outer, _text_anchor(params), TEXT_WOOD_MM)
        if factor is not None and factor < 1.0:
            ax, ay = _text_anchor(params)
            polys = [[(ax + (x - ax) * factor, ay + (y - ay) * factor) for x, y in poly] for poly in polys]
            height *= factor
    return polys, height


def _points_in_polygon(points, poly: Polygon):
    """Pour chaque point, vrai s'il est dans `poly` (lancer de rayon, règle pair-impair). Tableau numpy de booléens."""
    import numpy as np

    pts = np.asarray(points, dtype=float).reshape(-1, 2)
    verts = np.asarray(poly, dtype=float)
    x1, y1 = verts[:, 0][None, :], verts[:, 1][None, :]
    x2, y2 = np.roll(verts[:, 0], -1)[None, :], np.roll(verts[:, 1], -1)[None, :]
    out = np.zeros(len(pts), dtype=bool)
    step = 4000                                  # par paquets : la mémoire reste bornée
    for start in range(0, len(pts), step):
        chunk = pts[start:start + step]
        x, y = chunk[:, 0][:, None], chunk[:, 1][:, None]
        crosses = (y1 > y) != (y2 > y)
        with np.errstate(divide="ignore", invalid="ignore"):
            x_at = (x2 - x1) * (y - y1) / (y2 - y1) + x1
        out[start:start + step] = (np.sum(crosses & (x < x_at), axis=1) % 2) == 1
    return out


def _touches_circle(polys: list[Polygon], cx: float, cy: float, r: float) -> bool:
    """Vrai si un côté d'un des contours passe à moins de `r` du point (cx, cy)."""
    import numpy as np

    arrays = [np.asarray(p, dtype=float) for p in polys if len(p) >= 2]
    if not arrays:
        return False
    a = np.concatenate(arrays)
    b = np.concatenate([np.roll(p, -1, axis=0) for p in arrays])
    d = b - a
    length2 = np.maximum((d ** 2).sum(axis=1), 1e-18)
    t = np.clip(((cx - a[:, 0]) * d[:, 0] + (cy - a[:, 1]) * d[:, 1]) / length2, 0.0, 1.0)
    return bool((np.hypot(a[:, 0] + t * d[:, 0] - cx, a[:, 1] + t * d[:, 1] - cy) < r).any())


def _text_label(text: str) -> str:
    line = next((ln.strip() for ln in (text or "").splitlines() if ln.strip()), "")
    return line if len(line) <= 24 else line[:23] + "…"


def _layout_warnings(
    params: CoasterParams,
    outer: Polygon,
    hole: Polygon | None,
    text_polys: list[Polygon],
    text_height: float | None = None,
    family: str = "",
    bold: bool = True,
    italic: bool = False,
) -> list[str]:
    """Avertissements (non bloquants) : caractères que la police ne dessine pas, texte réduit sous TEXT_SMALL_MM, texte
    qui dépasse de la pièce, qui touche le trou ou en passe à moins de NEAR_CUT_MM.

    Codes `coaster.warn.<code>`, avec le texte concerné après « : » (et la hauteur avant « | » pour text_small)."""
    warnings: list[str] = []
    label = _text_label(params.text)
    if params.text.strip() and family:
        missing = missing_glyphs(params.text, family, bold, italic)
        if missing:
            warnings.append(f"missing_glyphs:{missing}")
    if not text_polys:
        return warnings
    if text_height is not None and text_height < params.text_height_mm - 1e-6 and text_height < TEXT_SMALL_MM:
        warnings.append(f"text_small:{text_height:.1f}|{label}")
    points = [p for poly in text_polys for p in poly]
    sample = points[:: max(1, len(points) // 1500)]
    if not _points_in_polygon(sample, outer).all():
        warnings.append(f"text_overflow:{label}")
    if hole:
        hx = sum(x for x, _ in hole) / len(hole)
        hy = sum(y for _, y in hole) / len(hole)
        if _touches_circle(text_polys, hx, hy, params.hole_d / 2.0):
            warnings.append(f"text_hole_overlap:{label}")
        elif _touches_circle(text_polys, hx, hy, params.hole_d / 2.0 + NEAR_CUT_MM):
            warnings.append(f"text_near_hole:{label}")
    return warnings


def collect_warnings(result) -> list[str]:
    """Avertissements d'un résultat et de ses pièces (lot, planche), sans doublon, dans l'ordre."""
    seen = set()
    out: list[str] = []

    def add(res) -> None:
        for w in res.warnings:
            if w not in seen:
                seen.add(w)
                out.append(w)
        for piece in res.pieces:
            add(piece)

    add(result)
    return out


def _build_coaster_core(
    params: CoasterParams,
    family: str,
    bold: bool,
    italic: bool,
) -> CoasterResult:
    """Un seul dessous (texte multi-lignes éventuel sur la même pièce)."""
    _validate(params)

    outer = _outer_polygon(params)
    hole = _hole_polygon(params)
    text_raw, text_height = _text_contours(params, family, bold, italic, outer)
    warnings = _layout_warnings(params, outer, hole, text_raw, text_height, family, bold, italic)

    xs = [p[0] for p in outer]
    ys = [p[1] for p in outer]
    min_x, min_y = min(xs), min(ys)
    max_x, max_y = max(xs), max(ys)

    def shift(poly: Polygon) -> Polygon:
        return [(x - min_x, y - min_y) for x, y in poly]

    base = [shift(outer)]
    if hole:
        base.append(shift(hole))

    return CoasterResult(
        base_contours=base,
        text_contours=[shift(p) for p in text_raw],
        width=max_x - min_x,
        height=max_y - min_y,
        engrave="none",
        warnings=warnings,
    )


def moved_piece(piece, dx: float, dy: float):
    """Copie d'une pièce (CoasterResult) déplacée de (dx, dy) : contours et cadre de l'image."""
    def moved(polys):
        return [[(x + dx, y + dy) for x, y in poly] for poly in (polys or [])]

    box = piece.image_box
    return CoasterResult(
        base_contours=moved(piece.base_contours),
        text_contours=moved(piece.text_contours),
        art_contours=moved(piece.art_contours),
        width=piece.width,
        height=piece.height,
        image_box=(box[0] + dx, box[1] + dy, box[2], box[3]) if box else None,
        crop_px=piece.crop_px,
        image_path=piece.image_path,
        engrave=piece.engrave,
        warnings=list(piece.warnings),
        brightness=piece.brightness,
        contrast=piece.contrast,
    )


def _layout_pieces(pieces, gap: float = BATCH_GAP_MM):
    """Grille d'aperçu pour un lot, dans l'ordre de lecture (la planche fera le vrai rangement à la pose)."""
    if not pieces:
        return CoasterResult(base_contours=[], text_contours=[], width=0, height=0, pieces=[])
    cols = min(4, len(pieces))
    rows = (len(pieces) + cols - 1) // cols
    max_w = max(p.width for p in pieces)
    max_h = max(p.height for p in pieces)
    out = [moved_piece(piece, (i % cols) * (max_w + gap), (rows - 1 - i // cols) * (max_h + gap))   # 1re ligne en haut
           for i, piece in enumerate(pieces)]
    return CoasterResult(
        base_contours=[],
        text_contours=[],
        width=cols * max_w + (cols - 1) * gap,
        height=rows * max_h + (rows - 1) * gap,
        pieces=out,
    )


def batch_names(params: CoasterParams) -> list[str]:
    """Les lignes du texte qui font chacune un dessous (lot), ou [] pour un seul dessous."""
    names = [ln.strip() for ln in (params.text or "").splitlines() if ln.strip()]
    return names if len(names) > 1 and params.text_batch else []


def build_single(params: CoasterParams, family: str = "Sans Serif", bold: bool = True,
                 italic: bool = False) -> CoasterResult:
    """Un seul dessous (le texte entier sur la pièce), avec ou sans image."""
    if params.image is not None:
        from . import image as coaster_image
        return coaster_image.build_image_coaster(params, family=family, bold=bold, italic=italic)
    return _build_coaster_core(params, family, bold, italic)


def build_coaster(
    params: CoasterParams,
    family: str = "Sans Serif",
    bold: bool = True,
    italic: bool = False,
) -> CoasterResult:
    """Construit un ou plusieurs dessous de verre.

    Plusieurs lignes de texte + lot activé → un dessous par ligne (avec la même image éventuelle).
    """
    names = batch_names(params)
    if names:
        return _layout_pieces([build_single(replace(params, text=name, text_batch=False), family, bold, italic)
                               for name in names])
    return build_single(params, family, bold, italic)


THIN_MM = 1.5                  # matière plus étroite : fragile à la découpe (zones orange de l'aperçu)
THIN_MAX_POINTS = 2_000_000    # grille de contrôle bornée


def thin_material(piece):
    """Matière de la découpe plus étroite que THIN_MM (dents, perles, cols) : (masque numpy uint8, Y vers le bas,
    pixels par mm) sur le cadre de la pièce, ou None s'il n'y en a pas. Les taches de moins de 1 mm² (marches de la
    grille aux pointes) sont ignorées."""
    import cv2
    import numpy as np

    base = [p for p in piece.base_contours if len(p) >= 3]
    if not base:
        return None
    x0 = min(x for poly in base for x, _ in poly)
    y0 = min(y for poly in base for _, y in poly)
    w = max(x for poly in base for x, _ in poly) - x0
    h = max(y for poly in base for _, y in poly) - y0
    ppm = min(10.0, math.sqrt(THIN_MAX_POINTS / max(w * h, 1.0)))
    rows, cols = int(math.ceil(h * ppm)) + 1, int(math.ceil(w * ppm)) + 1
    mat = np.zeros((rows, cols), np.uint8)
    pts = [np.round(np.array([((x - x0) * ppm, (y0 + h - y) * ppm) for x, y in poly])).astype(np.int32)
           for poly in base]
    cv2.fillPoly(mat, pts, 1)                    # pair-impair : le trou reste vide
    r = max(1, int(round(THIN_MM / 2.0 * ppm)))
    opened = cv2.morphologyEx(mat, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
    thin = (mat > opened).astype(np.uint8)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(thin)
    keep = [k for k in range(1, n) if stats[k, cv2.CC_STAT_AREA] / (ppm * ppm) > 1.0]
    if not keep:
        return None
    return np.isin(labels, keep).astype(np.uint8), ppm


def sturdy_border_count(params: CoasterParams) -> int | None:
    """Plus grand nombre de motifs, sous celui demandé, dont la découpe n'a plus de matière trop fine (THIN_MM) :
    la correction « Passer à N motifs » de la page. None si aucun ne tient (ou bordure lisse)."""
    if params.border == "smooth":
        return None

    def thin(count: int) -> bool:
        shape = replace(params, text="", image=None, text_batch=False, border_count=count)
        return thin_material(_build_coaster_core(shape, "", False, False)) is not None

    lo, hi = BORDER_COUNT_MIN, params.border_count - 1
    if hi < lo or thin(lo):
        return None
    while lo < hi:                               # moins de motifs = motifs plus larges : recherche par moitiés
        mid = (lo + hi + 1) // 2
        if thin(mid):
            hi = mid - 1
        else:
            lo = mid
    return lo


def coaster_faces(result, thickness=3.0):
    """Faces 3D d'un dessous (plaque + gravure texte/art). Lot : premier exemplaire."""
    from laser_studio.plugin_api import plate_3d

    pieces = result.pieces or [result]
    piece = pieces[0]
    return plate_3d.plate_faces(piece.base_contours, list(piece.text_contours) + list(piece.art_contours), thickness)


def _number(value: str) -> str:
    """« 5.5 » écrit « 5,5 » sauf en anglais."""
    return value if get_current_language() == "en" else value.replace(".", ",")


def warning_text(warning):
    """Texte traduit d'un avertissement de dessous de verre : `code` ou `code:détail` -> `coaster.warn.<code>`
    (le détail remplit `{detail}` ; « valeur|détail » remplit aussi `{value}`). Code inconnu : tel quel."""
    code, _, detail = str(warning).partition(":")
    key = f"coaster.warn.{code}"
    text = tr(key)
    if text == key:
        return str(warning)
    value, sep, rest = detail.partition("|")
    fields = {"value": _number(value), "detail": rest} if sep else {"detail": detail}
    try:
        return text.format(**fields)
    except (KeyError, IndexError, ValueError):
        return text
