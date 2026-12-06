"""Planche de dessous de verre : plusieurs modèles (texte, image, texte+image) sur la même feuille.

Sans Qt. Chaque modèle est un `CoasterResult` (`coaster_generator.build_coaster`), avec un nombre
d'exemplaires. La découpe de chaque exemplaire est une pièce rigide donnée à l'imbrication
(`vector.nesting.nest`). Gravure vectorielle (texte, art) et raster suivent chaque pièce comme pour
les porte-clés (`keychain_sheet`).

Repère : mm, Y vers le haut, coin bas-gauche de la planche en (0, 0).
"""
from __future__ import annotations

import atexit
import math
import os
import shutil
import tempfile
from dataclasses import dataclass, field

import numpy as np
from PIL import Image, ImageChops

from laser_studio.plugin_api import nesting as ng

Polygon = list[tuple[float, float]]

MAX_COPIES = 200
DEFAULT_GAP_MM = 2.0
MAX_PPM = 20.0
MIN_PPM = 4.0
MAX_PIXELS = 36_000_000

_TEMP_PATHS: list[str] = []


def _cleanup_temp() -> None:
    for path in _TEMP_PATHS:
        try:
            if os.path.isdir(path):
                shutil.rmtree(path, ignore_errors=True)
            elif os.path.exists(path):
                os.remove(path)
        except OSError:
            pass


def register_temp(path: str) -> str:
    """Retient un fichier ou dossier temporaire (image raster composée) pour le supprimer à la fermeture."""
    if not _TEMP_PATHS:
        atexit.register(_cleanup_temp)
    _TEMP_PATHS.append(path)
    return path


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
    image: Image.Image | None = None
    ppm: float = 0.0
    placed: int = 0
    unplaced: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


class SheetCoaster:
    """Même surface qu'un CoasterResult, pour importers / contrôleur (getattr)."""

    def __init__(
        self,
        base_contours,
        text_contours,
        width,
        height,
        art_contours=None,
        pieces=None,
        engrave="",
        image_box=None,
        crop_px=(0, 0, 0, 0),
        image_path="",
        warnings=None,
        is_sheet=False,
    ):
        # is_sheet : planche déjà rangée (imbrication faite) : le contrôleur ne la range pas une 2e fois
        self.is_sheet = is_sheet
        self.base_contours = base_contours or []
        self.text_contours = text_contours or []
        self.art_contours = art_contours or []
        self.width = width
        self.height = height
        self.pieces = pieces or []
        self.engrave = engrave
        self.image_box = image_box
        self.crop_px = crop_px
        self.image_path = image_path or ""
        self.warnings = warnings or []


def _units(entries: list[SheetEntry]):
    units = []
    total = 0
    for entry in entries:
        copies = max(1, int(entry.copies))
        singles = list(getattr(entry.result, "pieces", None) or [entry.result])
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


def _is_raster(res) -> bool:
    return (
        getattr(res, "engrave", "") == "raster"
        and bool(getattr(res, "image_box", None))
        and bool(getattr(res, "image_path", ""))
    )


def _moved(polys, fn) -> list[Polygon]:
    return [[fn(pt) for pt in poly] for poly in (polys or [])]


def _clone(res, fn):
    out = SheetCoaster(
        base_contours=_moved(res.base_contours, fn),
        text_contours=_moved(getattr(res, "text_contours", None), fn),
        art_contours=_moved(getattr(res, "art_contours", None), fn),
        width=res.width,
        height=res.height,
        engrave=getattr(res, "engrave", ""),
        image_path=getattr(res, "image_path", ""),
        warnings=list(getattr(res, "warnings", None) or []),
    )
    # image_box follows the piece for raster bookkeeping on singles (composite overrides later)
    box = getattr(res, "image_box", None)
    if box is not None:
        x, y, w, h = box
        x0, y0 = fn((x, y))
        x1, y1 = fn((x + w, y + h))
        out.image_box = (min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0))
        out.crop_px = getattr(res, "crop_px", (0, 0, 0, 0))
    out.brightness = int(getattr(res, "brightness", 0) or 0)
    out.contrast = int(getattr(res, "contrast", 0) or 0)
    return out


def flatten_gray(path: str) -> Image.Image:
    try:
        img = Image.open(path)
        if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
            img = img.convert("RGBA")
            img = Image.alpha_composite(Image.new("RGBA", img.size, (255, 255, 255, 255)), img)
        return img.convert("L")
    except Exception as e:
        raise SheetError("image_unreadable", error=str(e)) from e


def _piece_image(res, ppm_target: float) -> tuple[Image.Image, float, float]:
    """Image raster d'UN dessous, blanchie hors découpe, à ppm_target."""
    try:
        from laser_studio.plugin_api import image_masks
        piece_mask = image_masks.piece_mask
    except Exception:
        # repli minimal si piece_mask indisponible
        def piece_mask(contours, box, size):
            return np.ones((size[1], size[0]), dtype=np.uint8) * 255

    img = flatten_gray(res.image_path)
    bright = int(getattr(res, "brightness", 0) or 0)
    contrast = int(getattr(res, "contrast", 0) or 0)
    if bright or contrast:
        from laser_studio.plugin_api import dithering
        apply_tone = dithering.apply_tone
        img = apply_tone(img, bright, contrast)
    left, top, right, bottom = res.crop_px
    if right - left < 1 or bottom - top < 1:
        raise SheetError("image_unreadable", error="zone vide")
    sheet = Image.new("L", (right - left, bottom - top), 255)
    sheet.paste(img, (-left, -top))
    arr = np.array(sheet)
    arr[piece_mask(res.base_contours, res.image_box, sheet.size) == 0] = 255
    sheet = Image.fromarray(arr, "L")
    bx, by, bw, bh = res.image_box
    k = sheet.width / max(bw, 1e-9)
    if ppm_target < k * 0.999:
        size = (max(1, int(round(bw * ppm_target))), max(1, int(round(bh * ppm_target))))
        sheet = sheet.resize(size, Image.Resampling.BOX)
    return sheet, sheet.width / max(bw, 1e-9), sheet.height / max(bh, 1e-9)


def _affine_out_to_src(placement_matrix, box, kx, ky, ppm, sheet_h_mm, u0, v0):
    bx, by, bw, bh = box
    out_to_mm = np.array(
        [[1.0 / ppm, 0.0, u0 / ppm], [0.0, -1.0 / ppm, sheet_h_mm - v0 / ppm], [0.0, 0.0, 1.0]]
    )
    mm_to_piece = np.linalg.inv(placement_matrix)
    piece_to_src = np.array([[kx, 0.0, -bx * kx], [0.0, -ky, (by + bh) * ky], [0.0, 0.0, 1.0]])
    m = piece_to_src @ mm_to_piece @ out_to_mm
    return (m[0, 0], m[0, 1], m[0, 2], m[1, 0], m[1, 1], m[1, 2])


def _placement_matrix(pl: ng.Placement, shift: tuple[float, float]) -> np.ndarray:
    a = math.radians(pl.angle)
    c, s = math.cos(a), math.sin(a)
    cx, cy = pl.pivot
    rot = np.array([[c, -s], [s, c]])
    b = np.array([cx, cy]) - rot @ np.array([cx, cy]) + np.array([pl.tx, pl.ty]) - np.array(shift)
    mat = np.eye(3)
    mat[:2, :2] = rot
    mat[:2, 2] = b
    return mat


def build_sheet(
    entries: list[SheetEntry],
    sheet_w: float,
    sheet_h: float,
    gap_mm: float = DEFAULT_GAP_MM,
    angles=None,
    cell: float = 1.0,
    progress=None,
) -> SheetPlan:
    """Range les dessous de `entries` sur la feuille et prépare découpes + gravures + raster composite."""
    if angles is None:
        angles = ng.ANGLE_SETS["quarters"]
    if not entries:
        raise SheetError("empty")
    units = _units(entries)
    pieces = [_cut_polygons(res) for _, res in units]
    if not any(pieces):
        raise SheetError("empty")
    nested = ng.nest(
        pieces, sheet_w, sheet_h, spacing=gap_mm, margin=0.0, angles=angles, cell=cell, progress=progress
    )
    if not nested.placements:
        raise SheetError("nothing_fits", w=sheet_w, h=sheet_h)

    posed = [(pl, label, res) for pl in nested.placements for label, res in [units[pl.index]]]
    xs, ys = [], []
    for pl, _, res in posed:
        for poly in _cut_polygons(res):
            for pt in poly:
                x, y = pl.apply(pt)
                xs.append(x)
                ys.append(y)
    min_x, min_y = min(xs), min(ys)
    width, height = max(xs) - min_x, max(ys) - min_y
    shift = (min_x, min_y)

    out_pieces = []
    raster_jobs = []
    for pl, _, res in posed:
        def fn(pt, pl=pl):
            return (pl.apply(pt)[0] - min_x, pl.apply(pt)[1] - min_y)
        piece = _clone(res, fn)
        if _is_raster(res):
            # vector art/text already in piece; raster replaces image art
            piece.art_contours = []
            raster_jobs.append((res, pl, _placement_matrix(pl, shift)))
        out_pieces.append(piece)

    all_cut = [poly for piece in out_pieces for poly in _cut_polygons(piece)]
    all_text = [poly for piece in out_pieces for poly in (piece.text_contours or [])]
    all_art = [poly for piece in out_pieces for poly in (piece.art_contours or [])]

    plan = SheetPlan(
        result=SheetCoaster(
            base_contours=all_cut,
            text_contours=all_text,
            art_contours=all_art,
            width=width,
            height=height,
            pieces=out_pieces,
            is_sheet=True,
        ),
        width=width,
        height=height,
        placed=len(posed),
        unplaced=[units[i][0] for i in nested.unplaced],
    )

    if raster_jobs:
        plan.image, plan.ppm = _compose_raster(raster_jobs, width, height)
        result = plan.result
        result.engrave = "raster"
        result.image_box = (0.0, 0.0, width, height)
        result.crop_px = (0, 0, plan.image.width, plan.image.height)
        result.image_path = ""
    return plan


def _compose_raster(jobs, width_mm, height_mm) -> tuple[Image.Image, float]:
    ppm = 0.0
    for res, _, _ in jobs:
        bw = res.image_box[2]
        ppm = max(ppm, (res.crop_px[2] - res.crop_px[0]) / max(bw, 1e-9))
    ppm = max(MIN_PPM, min(MAX_PPM, ppm))
    area = max(width_mm * height_mm, 1e-6)
    ppm = max(MIN_PPM, min(ppm, math.sqrt(MAX_PIXELS / area)))
    sheet_w_px = max(1, int(math.ceil(width_mm * ppm)))
    sheet_h_px = max(1, int(math.ceil(height_mm * ppm)))
    sheet = Image.new("L", (sheet_w_px, sheet_h_px), 255)
    height_img_mm = sheet_h_px / ppm
    for res, _pl, mat in jobs:
        img, kx, ky = _piece_image(res, ppm)
        bx, by, bw, bh = res.image_box
        corners = np.array(
            [[bx, by, 1.0], [bx + bw, by, 1.0], [bx, by + bh, 1.0], [bx + bw, by + bh, 1.0]]
        ).T
        placed = mat @ corners
        u_vals = placed[0] * ppm
        v_vals = (height_img_mm - placed[1]) * ppm
        u0 = max(0, int(math.floor(u_vals.min())) - 1)
        u1 = min(sheet_w_px, int(math.ceil(u_vals.max())) + 1)
        v0 = max(0, int(math.floor(v_vals.min())) - 1)
        v1 = min(sheet_h_px, int(math.ceil(v_vals.max())) + 1)
        if u1 <= u0 or v1 <= v0:
            continue
        coeffs = _affine_out_to_src(mat, res.image_box, kx, ky, ppm, height_img_mm, u0, v0)
        sub = img.transform(
            (u1 - u0, v1 - v0),
            Image.Transform.AFFINE,
            coeffs,
            resample=Image.Resampling.BILINEAR,
            fillcolor=255,
        )
        region = sheet.crop((u0, v0, u1, v1))
        sheet.paste(ImageChops.darker(region, sub), (u0, v0))
    return sheet, ppm


def save_image(plan: SheetPlan, folder: str | None = None) -> str:
    if plan.image is None:
        return ""
    folder = folder or register_temp(tempfile.mkdtemp(prefix="lsp_planche_coaster_"))
    path = os.path.join(folder, "planche_dessous_verre.png")
    plan.image.save(path)
    plan.result.image_path = path
    return path
