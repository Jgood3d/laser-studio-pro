"""Série de dessous de verre : plusieurs modèles (texte, image, texte+image) et leurs exemplaires sur la feuille.

Chaque modèle est un `CoasterResult` (`generator.build_coaster`), avec un nombre d'exemplaires. La découpe de chaque
exemplaire est une pièce rigide. Rangement : le meilleur de l'imbrication (`vector.nesting.nest`) et d'une grille,
droite ou en quinconce pour des ronds (l'imbrication pose 5 ronds de 90 mm sur 300 × 200 mm, la grille 6). Ce qui ne
tient pas sur la feuille va sur une 2e feuille posée à droite, puis une 3e… Gravure vectorielle (texte, art) et
raster suivent chaque pièce ; l'image raster de la planche est composée par `plugin_api.sheet_raster`.

Repère : mm, Y vers le haut, coin bas-gauche de la planche en (0, 0).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

from laser_studio.plugin_api import nesting as ng
from laser_studio.plugin_api import sheet_raster as sr

from .generator import CoasterResult

Polygon = list[tuple[float, float]]

MAX_COPIES = 200
MAX_SHEETS = 20
DEFAULT_GAP_MM = 2.0
SHEET_SPACING_MM = 20.0        # entre deux feuilles posées côte à côte
MIN_PPM, MAX_PPM, MAX_PIXELS = sr.MIN_PPM, sr.MAX_PPM, sr.MAX_PIXELS
flatten_gray = sr.flatten_gray       # repris par image.py (aperçu raster d'une pièce)


class SheetError(ValueError):
    """Planche impossible (clé `coaster.sheet.err.<code>`)."""

    def __init__(self, code: str, **info):
        super().__init__(code)
        self.code = code
        self.info = info


@dataclass
class SheetEntry:
    label: str
    result: object  # CoasterResult
    copies: int = 1


@dataclass
class SheetPlan:
    result: object
    width: float = 0.0
    height: float = 0.0
    image: object = None                                  # PIL.Image de la gravure raster, ou None
    ppm: float = 0.0
    placed: int = 0
    unplaced: list[str] = field(default_factory=list)     # exemplaires plus grands que la feuille
    sheets: list[int] = field(default_factory=list)       # exemplaires posés sur chaque feuille
    sheet_size: tuple[float, float] = (0.0, 0.0)
    origin: tuple[float, float] = (0.0, 0.0)              # coin bas-gauche de la 1re feuille dans le repère du résultat


def _units(entries: list[SheetEntry]):
    units = []
    total = 0
    for entry in entries:
        copies = max(1, int(entry.copies))
        singles = list(entry.result.pieces or [entry.result])
        total += copies * len(singles)
        # avant de créer les copies : un nombre énorme ne remplit pas la mémoire
        if total > MAX_COPIES:
            raise SheetError("too_many", count=total, limit=MAX_COPIES)
        for _ in range(copies):
            for single in singles:
                units.append((entry.label, single))
    return units


def _cut_polygons(res) -> list[Polygon]:
    """Découpe du dessous : contour extérieur + trou éventuel."""
    return [p for p in (res.base_contours or []) if len(p) >= 3]


def _bbox(polys):
    xs = [x for poly in polys for x, _ in poly]
    ys = [y for poly in polys for _, y in poly]
    return min(xs), min(ys), max(xs), max(ys)


def _is_disc(polys) -> bool:
    """Le contour extérieur tient dans le cercle inscrit dans son cadre (rond lisse ou à bordure)."""
    x0, y0, x1, y1 = _bbox(polys[:1])
    cx, cy, r = (x0 + x1) / 2.0, (y0 + y1) / 2.0, max(x1 - x0, y1 - y0) / 2.0
    return all(math.hypot(x - cx, y - cy) <= r * 1.001 + 0.01 for x, y in polys[0])


def _grid(pieces: list[list[Polygon]], sheet_w: float, sheet_h: float, gap: float, origin=(0.0, 0.0)):
    """Rangement en grille, dans l'ordre, de la 1re ligne (en haut) vers le bas : droite, ou en quinconce quand toutes
    les pièces sont des ronds. Une case a la taille de la plus grande pièce. NestResult de l'imbrication."""
    boxes = [_bbox(p) for p in pieces]
    cw = max(b[2] - b[0] for b in boxes)
    ch = max(b[3] - b[1] for b in boxes)
    slots = []
    if cw <= sheet_w + 1e-9 and ch <= sheet_h + 1e-9:
        cols, rows = int((sheet_w + gap) // (cw + gap)), int((sheet_h + gap) // (ch + gap))
        slots = [(c * (cw + gap), sheet_h - ch - r * (ch + gap)) for r in range(rows) for c in range(cols)]
        if abs(cw - ch) < 0.01 and all(_is_disc(p) for p in pieces):
            pitch_x, pitch_y = cw + gap, (cw + gap) * math.sqrt(3.0) / 2.0
            staggered = []
            for r in range(int((sheet_h - ch) // pitch_y) + 1):
                shift = pitch_x / 2.0 if r % 2 else 0.0
                staggered += [(shift + c * pitch_x, sheet_h - ch - r * pitch_y)
                              for c in range(int((sheet_w - cw - shift) // pitch_x) + 1)]
            if len(staggered) > len(slots):
                slots = staggered
    result = ng.NestResult()
    for i, box in enumerate(boxes):
        if i >= len(slots):
            result.unplaced.append(i)
            continue
        x, y = slots[i]
        result.placements.append(ng.Placement(i, 0.0, (0.0, 0.0), origin[0] + x - box[0], origin[1] + y - box[1]))
    return result


def arrange(pieces: list[list[Polygon]], sheet_w: float, sheet_h: float, gap: float, angles=None, cell=1.0,
            origin=(0.0, 0.0), progress=None):
    """Le meilleur rangement d'une feuille : celui de l'imbrication ou de la grille qui pose le plus de pièces (à
    égalité, l'imbrication, plus serrée)."""
    grid = _grid(pieces, sheet_w, sheet_h, gap, origin)
    if not grid.unplaced:
        return grid                       # tout tient en grille : l'imbrication n'en posera pas plus
    nested = ng.nest(pieces, sheet_w, sheet_h, spacing=gap, margin=0.0,
                     angles=angles or ng.ANGLE_SETS["quarters"], cell=cell, origin=origin, progress=progress)
    return grid if len(grid.placements) > len(nested.placements) else nested


def build_sheet(
    entries: list[SheetEntry],
    sheet_w: float,
    sheet_h: float,
    gap_mm: float = DEFAULT_GAP_MM,
    angles=None,
    cell: float = 1.0,
    progress=None,
    compose: bool = True,
) -> SheetPlan:
    """Range les dessous de `entries` sur la feuille, puis sur d'autres feuilles posées à droite si besoin, et
    prépare découpes + gravures. `compose` faux : pas d'image raster (aperçu)."""
    if not entries:
        raise SheetError("empty")
    units = _units(entries)
    pieces = [_cut_polygons(res) for _, res in units]
    if not any(pieces):
        raise SheetError("empty")

    placements = []                                   # (Placement, indice dans units)
    sheets: list[int] = []
    remaining = [i for i, p in enumerate(pieces) if p]
    full = None                                       # (placements, x) d'une feuille pleine d'un seul modèle
    while remaining and len(sheets) < MAX_SHEETS:
        origin = (len(sheets) * (sheet_w + SHEET_SPACING_MM), 0.0)
        one_model = len({id(units[i][1]) for i in remaining}) == 1
        if one_model and full and len(remaining) > len(full[0]):
            # Encore une feuille pleine du même modèle : le même rangement, décalé, sans refaire l'imbrication
            dx = origin[0] - full[1]
            placements += [(replace(pl, tx=pl.tx + dx), remaining[j]) for j, pl in enumerate(full[0])]
            sheets.append(len(full[0]))
            remaining = remaining[len(full[0]):]
            continue
        nested = arrange([pieces[i] for i in remaining], sheet_w, sheet_h, gap_mm, angles, cell, origin, progress)
        if not nested.placements:
            break                                     # plus grands que la feuille : sans place
        placements += [(pl, remaining[pl.index]) for pl in nested.placements]
        sheets.append(len(nested.placements))
        full = (nested.placements, origin[0]) if one_model and nested.unplaced else None
        remaining = [remaining[i] for i in nested.unplaced]
    if not placements:
        raise SheetError("nothing_fits", w=sheet_w, h=sheet_h)

    xs, ys = [], []
    for pl, i in placements:
        for poly in pieces[i]:
            for pt in poly:
                x, y = pl.apply(pt)
                xs.append(x)
                ys.append(y)
    min_x, min_y = min(xs), min(ys)
    width, height = max(xs) - min_x, max(ys) - min_y
    shift = (min_x, min_y)

    out_pieces = []
    raster_jobs = []
    for pl, i in placements:
        res = units[i][1]

        def fn(pt, pl=pl):
            x, y = pl.apply(pt)
            return (x - min_x, y - min_y)
        piece = _clone(res, fn)
        if sr.is_raster(res):
            piece.art_contours = []                   # la gravure de l'image est dans l'image composée
            raster_jobs.append((res, sr.placement_matrix(pl, shift)))
        out_pieces.append(piece)

    plan = SheetPlan(
        result=CoasterResult(
            base_contours=[poly for piece in out_pieces for poly in _cut_polygons(piece)],
            text_contours=[poly for piece in out_pieces for poly in piece.text_contours],
            art_contours=[poly for piece in out_pieces for poly in piece.art_contours],
            width=width,
            height=height,
            pieces=out_pieces,
            is_sheet=True,
        ),
        width=width,
        height=height,
        placed=len(placements),
        unplaced=[units[i][0] for i in remaining],
        sheets=sheets,
        sheet_size=(sheet_w, sheet_h),
        origin=(-min_x, -min_y),
    )
    if raster_jobs and compose:
        try:
            plan.image, plan.ppm = sr.compose(raster_jobs, width, height)
        except sr.UnreadableImage as e:
            raise SheetError("image_unreadable", error=e.detail) from e
        result = plan.result
        result.engrave = "raster"
        result.image_box = (0.0, 0.0, width, height)
        result.crop_px = (0, 0, plan.image.width, plan.image.height)
    return plan


def _clone(res, fn) -> CoasterResult:
    def moved(polys):
        return [[fn(pt) for pt in poly] for poly in (polys or [])]

    box = res.image_box
    if box is not None:                              # le cadre de l'image suit la pièce (pour la pose seule)
        x, y, w, h = box
        (x0, y0), (x1, y1) = fn((x, y)), fn((x + w, y + h))
        box = (min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0))
    return CoasterResult(
        base_contours=moved(res.base_contours),
        text_contours=moved(res.text_contours),
        art_contours=moved(res.art_contours),
        width=res.width,
        height=res.height,
        engrave=res.engrave,
        image_path=res.image_path,
        image_box=box,
        crop_px=res.crop_px,
        warnings=list(res.warnings),
        brightness=res.brightness,
        contrast=res.contrast,
    )


def save_image(plan: SheetPlan) -> str:
    if plan.image is None:
        return ""
    path = sr.save_temp(plan.image, "planche_dessous_verre.png", prefix="lsp_planche_coaster_")
    plan.result.image_path = path
    return path
