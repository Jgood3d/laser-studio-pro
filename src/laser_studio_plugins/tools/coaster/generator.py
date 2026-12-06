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

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QPainterPath, QTransform

from laser_studio.plugin_api import tr

Point = tuple[float, float]
Polygon = list[Point]

SHAPES = ("circle", "rounded_square")
BORDERS = ("smooth", "lace", "gear", "wave", "beaded")
HOLE_POSITIONS = ("center", "edge")
SIZE_MIN_MM = 50.0
SIZE_MAX_MM = 150.0
TEXT_REF_PX = 200.0
FLATTEN_SCALE = 20.0
SAMPLES_PER_TOOTH = 8          # points par motif de bordure
MIN_BORDER_POINTS = 160        # un cercle lisse a 160 points : une bordure ne doit pas être plus anguleuse
MAX_BORDER_STEP_MM = 1.0       # pas maximal le long d'un carré arrondi (les coins restent arrondis)
BATCH_GAP_MM = 5.0             # écart de l'aperçu d'un lot (le vrai rangement se fait à la pose)


class CoasterError(ValueError):
    """Paramètres invalides (clé de traduction `coaster.err.<code>`)."""

    def __init__(self, code: str, **info):
        super().__init__(code)
        self.code = code
        self.info = info


class CoasterParams:
    def __init__(
        self,
        shape: str = "circle",
        size_mm: float = 90.0,
        corner_mm: float = 8.0,
        border: str = "smooth",
        border_depth_mm: float = 3.0,
        border_count: int = 24,
        hole: bool = False,
        hole_d: float = 5.0,
        hole_position: str = "edge",
        text: str = "",
        text_height_mm: float = 12.0,
        letter_spacing: float = 100.0,
        text_offset_x_mm: float = 0.0,
        text_offset_y_mm: float = 0.0,
        text_rotation_deg: float = 0.0,
        text_batch: bool = True,
        image=None,
    ):
        self.shape = shape
        self.size_mm = float(size_mm)
        self.corner_mm = float(corner_mm)
        self.border = border
        self.border_depth_mm = float(border_depth_mm)
        self.border_count = int(border_count)
        self.hole = bool(hole)
        self.hole_d = float(hole_d)
        self.hole_position = hole_position
        self.text = text or ""
        self.text_height_mm = float(text_height_mm)
        self.letter_spacing = float(letter_spacing)
        self.text_offset_x_mm = float(text_offset_x_mm)
        self.text_offset_y_mm = float(text_offset_y_mm)
        self.text_rotation_deg = float(text_rotation_deg)
        # Plusieurs lignes = plusieurs dessous (comme les prénoms des porte-clés)
        self.text_batch = bool(text_batch)
        # ImageCoasterParams or None
        self.image = image


class CoasterResult:
    def __init__(
        self,
        base_contours: list[Polygon],
        text_contours: list[Polygon],
        width: float,
        height: float,
        art_contours: list[Polygon] | None = None,
        image_box: tuple[float, float, float, float] | None = None,
        crop_px: tuple[int, int, int, int] | None = None,
        image_path: str = "",
        engrave: str = "none",
        warnings: list[str] | None = None,
        pieces: list[CoasterResult] | None = None,
    ):
        self.base_contours = base_contours
        self.text_contours = text_contours or []
        self.art_contours = art_contours or []
        self.width = width
        self.height = height
        self.image_box = image_box  # x, y, w, h in piece coords
        self.crop_px = crop_px or (0, 0, 0, 0)
        self.image_path = image_path or ""
        self.engrave = engrave  # vector | raster | none
        self.warnings = warnings or []
        self.pieces = pieces or []


def _validate(params: CoasterParams) -> None:
    if params.shape not in SHAPES:
        raise CoasterError("shape", value=params.shape)
    if not (SIZE_MIN_MM <= params.size_mm <= SIZE_MAX_MM):
        raise CoasterError("size", value=params.size_mm)
    if params.shape == "rounded_square" and not (0.0 <= params.corner_mm <= params.size_mm / 2.0):
        raise CoasterError("corner", value=params.corner_mm)
    if params.border not in BORDERS:
        raise CoasterError("border", value=params.border)
    if params.border != "smooth" and not (0.5 <= params.border_depth_mm <= params.size_mm / 4.0):
        raise CoasterError("border_depth", value=params.border_depth_mm)
    if params.border in ("lace", "gear", "wave", "beaded") and not (6 <= params.border_count <= 120):
        raise CoasterError("border_count", value=params.border_count)
    if params.hole:
        if not (2.0 <= params.hole_d <= params.size_mm / 3.0):
            raise CoasterError("hole_d", value=params.hole_d)
        if params.hole_position not in HOLE_POSITIONS:
            raise CoasterError("hole_position", value=params.hole_position)
    if params.text.strip() and not (4.0 <= params.text_height_mm <= params.size_mm * 0.8):
        raise CoasterError("text_height", value=params.text_height_mm)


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
    # edge : près du haut, à au moins 2 mm du bord
    margin = max(3.0, r + 2.0)
    hy = params.size_mm - margin
    # bordure décorative : rentrer le trou de sa profondeur (une bordure lisse n'a pas de relief)
    depth = params.border_depth_mm if params.border != "smooth" else 0.0
    hy = min(hy, params.size_mm - depth - r - 1.0)
    return _circle_poly(cx, hy, r, n=64)


def _poly_to_path(poly: Polygon) -> QPainterPath:
    path = QPainterPath()
    if not poly:
        return path
    path.moveTo(poly[0][0], poly[0][1])
    for x, y in poly[1:]:
        path.lineTo(x, y)
    path.closeSubpath()
    return path


def _build_raw_text_path(
    text: str,
    family: str,
    bold: bool,
    italic: bool,
    letter_spacing: float,
) -> QPainterPath:
    """Tracé multi-lignes, Y vers le haut, centré horizontalement (comme le porte-clés)."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return QPainterPath()

    font = QFont(family)
    font.setPixelSize(int(TEXT_REF_PX))
    font.setBold(bold)
    font.setItalic(italic)
    font.setStyleStrategy(QFont.StyleStrategy.PreferOutline)
    font.setLetterSpacing(QFont.SpacingType.PercentageSpacing, letter_spacing)

    full_path = QPainterPath()
    full_path.setFillRule(Qt.FillRule.WindingFill)
    line_step = TEXT_REF_PX * 1.15

    for idx, line in enumerate(lines):
        line_path = QPainterPath()
        line_path.addText(0.0, 0.0, font, line)
        line_path = QTransform(1, 0, 0, -1, 0, 0).map(line_path)
        rect = line_path.boundingRect()
        if rect.isEmpty():
            continue
        dx = -rect.center().x()
        dy = -idx * line_step
        line_path = QTransform.fromTranslate(dx, dy).map(line_path)
        full_path.addPath(line_path)

    return full_path.simplified()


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
        if len(pts) >= 3:
            out.append(pts)
    return out


def _text_contours(
    params: CoasterParams,
    family: str,
    bold: bool,
    italic: bool,
) -> list[Polygon]:
    """Texte multi-lignes placé par rapport au centre de la pièce + décalage / rotation."""
    if not params.text.strip():
        return []
    raw = _build_raw_text_path(params.text, family, bold, italic, params.letter_spacing)
    if raw.isEmpty():
        return []
    br = raw.boundingRect()
    if br.height() <= 0:
        return []
    # Hauteur d'une ligne de référence → text_height_mm (comme le porte-clés)
    scale = params.text_height_mm / TEXT_REF_PX

    cx = params.size_mm / 2.0 + getattr(params, "text_offset_x_mm", 0.0)
    cy = params.size_mm / 2.0 + getattr(params, "text_offset_y_mm", 0.0)
    rot = getattr(params, "text_rotation_deg", 0.0)

    transform = QTransform()
    transform.translate(cx, cy)
    if abs(rot) > 1e-6:
        transform.rotate(rot)
    transform.scale(scale, scale)
    # raw already Y-up and centered on x=0; center vertically on block
    transform.translate(-br.center().x(), -br.center().y())
    mapped = transform.map(raw)
    mapped.setFillRule(Qt.FillRule.WindingFill)
    return _path_to_polygons_qt(mapped.simplified())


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
) -> list[str]:
    """Avertissements (non bloquants) : texte qui dépasse de la pièce ou qui touche le trou.

    Codes `coaster.warn.<code>`, avec le texte concerné après « : ».
    """
    warnings: list[str] = []
    if not text_polys:
        return warnings
    label = _text_label(params.text)
    points = [p for poly in text_polys for p in poly]
    sample = points[:: max(1, len(points) // 1500)]
    if not _points_in_polygon(sample, outer).all():
        warnings.append(f"text_overflow:{label}")
    if hole:
        hx = sum(x for x, _ in hole) / len(hole)
        hy = sum(y for _, y in hole) / len(hole)
        if _touches_circle(text_polys, hx, hy, params.hole_d / 2.0):
            warnings.append(f"text_hole_overlap:{label}")
    return warnings


def collect_warnings(result) -> list[str]:
    """Avertissements d'un résultat et de ses pièces (lot, planche), sans doublon, dans l'ordre."""
    seen = set()
    out: list[str] = []

    def add(res) -> None:
        for w in getattr(res, "warnings", None) or []:
            if w not in seen:
                seen.add(w)
                out.append(w)
        for piece in getattr(res, "pieces", None) or []:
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
    text_raw = _text_contours(params, family, bold, italic)
    warnings = _layout_warnings(params, outer, hole, text_raw)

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


def _layout_pieces(pieces, gap: float = BATCH_GAP_MM):
    """Grille d'aperçu pour un lot, dans l'ordre de lecture (la planche fera le vrai rangement à la pose)."""
    if not pieces:
        return CoasterResult(base_contours=[], text_contours=[], width=0, height=0, pieces=[])
    cols = min(4, len(pieces))
    rows = (len(pieces) + cols - 1) // cols
    max_w = max(p.width for p in pieces)
    max_h = max(p.height for p in pieces)
    out = []
    for i, piece in enumerate(pieces):
        col, row = i % cols, i // cols
        ox, oy = col * (max_w + gap), (rows - 1 - row) * (max_h + gap)   # Y vers le haut : 1re ligne en haut

        def moved(polys, ox=ox, oy=oy):
            return [[(x + ox, y + oy) for x, y in poly] for poly in (polys or [])]

        def shift_box(box, ox=ox, oy=oy):
            if not box:
                return None
            x, y, w, h = box
            return (x + ox, y + oy, w, h)

        out.append(CoasterResult(
            base_contours=moved(piece.base_contours),
            text_contours=moved(piece.text_contours),
            art_contours=moved(getattr(piece, "art_contours", None)),
            width=piece.width,
            height=piece.height,
            image_box=shift_box(getattr(piece, "image_box", None)),
            crop_px=getattr(piece, "crop_px", (0, 0, 0, 0)),
            image_path=getattr(piece, "image_path", ""),
            engrave=getattr(piece, "engrave", "none"),
            warnings=list(getattr(piece, "warnings", None) or []),
        ))
    total_w = cols * max_w + (cols - 1) * gap
    total_h = rows * max_h + (rows - 1) * gap
    return CoasterResult(
        base_contours=[],
        text_contours=[],
        width=total_w,
        height=total_h,
        pieces=out,
    )


def build_coaster(
    params: CoasterParams,
    family: str = "Sans Serif",
    bold: bool = True,
    italic: bool = False,
) -> CoasterResult:
    """Construit un ou plusieurs dessous de verre.

    Plusieurs lignes de texte + lot activé → un dessous par ligne (avec la même image éventuelle).
    """
    names = [ln.strip() for ln in (params.text or "").splitlines() if ln.strip()]
    do_batch = len(names) > 1 and getattr(params, "text_batch", True)

    if do_batch:
        pieces = []
        for name in names:
            single = CoasterParams(
                shape=params.shape,
                size_mm=params.size_mm,
                corner_mm=params.corner_mm,
                border=params.border,
                border_depth_mm=params.border_depth_mm,
                border_count=params.border_count,
                hole=params.hole,
                hole_d=params.hole_d,
                hole_position=params.hole_position,
                text=name,
                text_height_mm=params.text_height_mm,
                letter_spacing=params.letter_spacing,
                text_offset_x_mm=params.text_offset_x_mm,
                text_offset_y_mm=params.text_offset_y_mm,
                text_rotation_deg=params.text_rotation_deg,
                text_batch=False,
                image=params.image,
            )
            if single.image is not None:
                from . import image as coaster_image
                pieces.append(coaster_image.build_image_coaster(single, family=family, bold=bold, italic=italic))
            else:
                pieces.append(_build_coaster_core(single, family, bold, italic))
        return _layout_pieces(pieces)

    if params.image is not None:
        from . import image as coaster_image
        return coaster_image.build_image_coaster(params, family=family, bold=bold, italic=italic)

    return _build_coaster_core(params, family, bold, italic)


def coaster_faces(result, thickness=3.0):
    """Faces 3D d'un dessous (plaque + gravure texte/art). Lot : premier exemplaire."""
    from laser_studio.plugin_api import plate_3d

    piece = result
    pieces = getattr(result, "pieces", None) or []
    if pieces:
        piece = pieces[0]
    engrave = list(getattr(piece, "text_contours", None) or [])
    engrave += list(getattr(piece, "art_contours", None) or [])
    return plate_3d.plate_faces(piece.base_contours, engrave, thickness)


def warning_text(warning):
    """Texte traduit d'un avertissement de dessous de verre : `code` ou `code:détail` -> `coaster.warn.<code>`
    (le détail remplit `{detail}`). Code inconnu : l'avertissement tel quel."""
    code, _, detail = str(warning).partition(":")
    key = f"coaster.warn.{code}"
    text = tr(key)
    if text == key:
        return str(warning)
    try:
        return text.format(detail=detail)
    except (KeyError, IndexError, ValueError):
        return text
