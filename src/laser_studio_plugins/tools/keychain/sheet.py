"""Planche de porte-clés : plusieurs modèles (prénoms, images vectorielles ou raster) rangés sur la même feuille.

Sans Qt. Chaque modèle est un `KeychainResult` simple (`generator.build_keychain`), avec un nombre
d'exemplaires. La découpe de chaque exemplaire (plaque, anneau, pièces à coller) est une pièce rigide donnée à
l'imbrication (`vector.nesting.nest`, la même que l'imbrication de l'éditeur : forme réelle, rotations, emboîtement).
Tout ce qui est gravé suit sa pièce :

  - gravure vectorielle (prénom, image vectorisée) : les contours sont déplacés et tournés comme la découpe ;
  - gravure RASTER : la planche est gravée en UNE image du canevas, donc l'image de chaque exemplaire est recadrée,
    blanchie hors de la découpe, tournée comme sa pièce puis collée dans une image unique de la taille de la
    planche (le blanc ne brûle pas). Découpes et image sortent du même calcul : elles ne peuvent pas se décaler.

Le résultat (`SheetPlan.result`) est un `KeychainResult` « en lot » (`pieces`) que `keychain_to_objects` et
`laser_studio_plugins.tools.keychain.build.place` savent déjà poser ; en plus, `image_path` / `image_box` /
`crop_px` quand une image raster est nécessaire. Repère : mm, Y vers le haut, coin bas-gauche de la planche en (0, 0).
"""
from __future__ import annotations

import math
import os
import tempfile
from dataclasses import dataclass, field

import numpy as np
from PIL import Image, ImageChops

from laser_studio.plugin_api import get_logger
from laser_studio.plugin_api import nesting as ng

log = get_logger()

Polygon = list[tuple[float, float]]

MAX_COPIES = 200                  # garde-fou : exemplaires au total
DEFAULT_GAP_MM = 2.0              # écart entre pièces
MAX_PPM = 20.0                    # résolution maximale de l'image composite (pixels / mm)
MIN_PPM = 4.0
MAX_PIXELS = 36_000_000           # garde-fou mémoire pour l'image composite


class SheetError(ValueError):
    """Planche impossible (le code sert de clé de traduction `keychain.sheet.err.<code>`)."""

    def __init__(self, code: str, **info):
        super().__init__(code)
        self.code = code
        self.info = info


@dataclass
class SheetEntry:
    label: str
    result: object                  # KeychainResult d'un seul porte-clés
    copies: int = 1


@dataclass
class SheetPlan:
    result: object                  # KeychainResult « en lot » : pièces posées, coordonnées de la planche
    width: float = 0.0
    height: float = 0.0
    image: Image.Image | None = None      # image raster composite (L), None si aucune gravure raster
    ppm: float = 0.0                         # pixels par mm de l'image composite
    placed: int = 0
    unplaced: list[str] = field(default_factory=list)   # libellés des exemplaires sans place
    entries: list[SheetEntry] = field(default_factory=list)   # les modèles rangés (repris à la pose)
    warnings: list[str] = field(default_factory=list)


class SheetKeychain:
    """Porte-clés de la planche : mêmes attributs que `generator.KeychainResult` (que `build.
    keychain_to_objects` et le contrôleur lisent par `getattr`), sans importer Qt."""

    def __init__(self, base_contours, text_contours, width, height, outline_contours=None, two_layers=False,
                 top_base_contours=None, top_text_contours=None, glue_letters=False, pieces=None):
        self.base_contours = base_contours
        self.text_contours = text_contours
        self.width = width
        self.height = height
        self.outline_contours = outline_contours or []
        self.two_layers = bool(two_layers)
        self.top_base_contours = top_base_contours or []
        self.top_text_contours = top_text_contours or []
        self.glue_letters = bool(glue_letters)
        self.pieces = pieces or []
        self.engrave = ""
        self.image_box = None
        self.crop_px = (0, 0, 0, 0)
        self.image_path = ""
        self.warnings = []


# --------------------------------------------------------------------------------------------------------------
def _units(entries: list[SheetEntry]):
    """[(libellé, KeychainResult d'un seul porte-clés)] : un lot de prénoms est déplié, chaque exemplaire répété."""
    units = []
    total = 0
    for entry in entries:
        copies = max(1, int(entry.copies))
        singles = list(getattr(entry.result, "pieces", None) or [entry.result])
        for _ in range(copies):
            for single in singles:
                units.append((entry.label, single))
        total += copies * len(singles)
        if total > MAX_COPIES:
            raise SheetError("too_many", count=total, limit=MAX_COPIES)
    return units


def _cut_polygons(res) -> list[Polygon]:
    """Tout ce qui est DÉCOUPÉ pour ce porte-clés : plaque(s) et lettres à coller (la pièce rigide de l'imbrication)."""
    polys = list(res.base_contours)
    polys += list(getattr(res, "top_base_contours", None) or [])
    if getattr(res, "two_layers", False) or getattr(res, "glue_letters", False):
        polys += list(getattr(res, "top_text_contours", None) or [])
    return [p for p in polys if len(p) >= 3]


def _is_raster(res) -> bool:
    return (getattr(res, "engrave", "") == "raster" and bool(getattr(res, "image_box", None))
            and bool(getattr(res, "image_path", "")))


def _moved(polys, fn) -> list[Polygon]:
    return [[fn(pt) for pt in poly] for poly in (polys or [])]


def _clone(res, fn):
    """Copie de `res` dont tous les contours sont passés par `fn(point) -> point`."""
    return SheetKeychain(
        base_contours=_moved(res.base_contours, fn),
        text_contours=_moved(res.text_contours, fn),
        width=res.width, height=res.height,
        outline_contours=_moved(getattr(res, "outline_contours", None), fn),
        two_layers=getattr(res, "two_layers", False),
        top_base_contours=_moved(getattr(res, "top_base_contours", None), fn),
        top_text_contours=_moved(getattr(res, "top_text_contours", None), fn),
        glue_letters=getattr(res, "glue_letters", False),
    )


def _flatten_gray(path: str) -> Image.Image:
    try:
        img = Image.open(path)
        if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
            img = img.convert("RGBA")
            img = Image.alpha_composite(Image.new("RGBA", img.size, (255, 255, 255, 255)), img)
        return img.convert("L")
    except Exception as e:                                   # fichier absent, illisible
        log.warning("Porte-clés, planche : image illisible : %s (%s)", path, e)
        raise SheetError("image_unreadable", name=os.path.basename(path)) from e


def _piece_image(res, ppm_target: float) -> tuple[Image.Image, float, float]:
    """Image raster d'UN porte-clés, prête à poser : recadrée sur la pièce entière (le blanc complète), blanchie
    hors de la découpe, ramenée à `ppm_target` pixels / mm. Renvoie (image, kx, ky) = pixels / mm de cette image."""
    from laser_studio.plugin_api import image_masks
    piece_mask = image_masks.piece_mask

    img = _flatten_gray(res.image_path)
    bright = int(getattr(res, "brightness", 0) or 0)
    contrast = int(getattr(res, "contrast", 0) or 0)
    if bright or contrast:
        from laser_studio.plugin_api import dithering
        apply_tone = dithering.apply_tone
        img = apply_tone(img, bright, contrast)
    left, top, right, bottom = res.crop_px
    if right - left < 1 or bottom - top < 1:
        log.warning("Porte-clés, planche : zone d'image vide : %s", res.image_path)
        raise SheetError("image_unreadable", name=os.path.basename(res.image_path))
    sheet = Image.new("L", (right - left, bottom - top), 255)
    sheet.paste(img, (-left, -top))
    arr = np.array(sheet)
    arr[piece_mask(res.base_contours, res.image_box, sheet.size) == 0] = 255
    sheet = Image.fromarray(arr, "L")
    bx, by, bw, bh = res.image_box
    k = sheet.width / max(bw, 1e-9)
    if ppm_target < k * 0.999:                               # on ne réduit qu'une fois, proprement (moyenne de zone)
        size = (max(1, int(round(bw * ppm_target))), max(1, int(round(bh * ppm_target))))
        sheet = sheet.resize(size, Image.Resampling.BOX)
    return sheet, sheet.width / max(bw, 1e-9), sheet.height / max(bh, 1e-9)


def _affine_out_to_src(placement_matrix, box, kx, ky, ppm, sheet_h_mm, u0, v0):
    """Coefficients PIL (a, b, c, d, e, f) : pixel (u', v') de la sous-image de sortie -> pixel (col, row) de l'image
    source. `placement_matrix` : 3x3 pièce (mm) -> planche (mm)."""
    bx, by, bw, bh = box
    out_to_mm = np.array([[1.0 / ppm, 0.0, u0 / ppm],
                          [0.0, -1.0 / ppm, sheet_h_mm - v0 / ppm],
                          [0.0, 0.0, 1.0]])
    mm_to_piece = np.linalg.inv(placement_matrix)
    piece_to_src = np.array([[kx, 0.0, -bx * kx],
                             [0.0, -ky, (by + bh) * ky],
                             [0.0, 0.0, 1.0]])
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


# --------------------------------------------------------------------------------------------------------------
def build_sheet(entries: list[SheetEntry], sheet_w: float, sheet_h: float, gap_mm: float = DEFAULT_GAP_MM,
                angles=ng.ANGLE_SETS["flip"], cell: float = 1.0, progress=None) -> SheetPlan:
    """Range les porte-clés de `entries` sur une feuille sheet_w x sheet_h et prépare découpes, gravures vectorielles
    et image raster composite. Angles par défaut : 0° et 90° seulement, jamais un prénom à l'envers (180°, 270°).
    Les exemplaires sans place sont listés dans `unplaced` (et absents du résultat)."""
    if not entries:
        raise SheetError("empty")
    units = _units(entries)
    pieces = [_cut_polygons(res) for _, res in units]
    if not any(pieces):
        raise SheetError("empty")
    nested = ng.nest(pieces, sheet_w, sheet_h, spacing=gap_mm, margin=0.0, angles=angles, cell=cell,
                     progress=progress)
    if not nested.placements:
        raise SheetError("nothing_fits", w=sheet_w, h=sheet_h)

    # Pièces posées (coordonnées de la feuille), puis recalage : coin bas-gauche de l'ensemble en (0, 0)
    posed = []
    for pl in nested.placements:
        label, res = units[pl.index]
        posed.append((pl, label, res))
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
    raster_jobs = []                                         # (pièce d'origine, placement, matrice)
    for pl, _, res in posed:
        def fn(pt, pl=pl):
            x, y = pl.apply(pt)
            return (x - min_x, y - min_y)
        piece = _clone(res, fn)
        if _is_raster(res):
            piece.text_contours = []                         # rien à vectoriser : la gravure est dans l'image
            raster_jobs.append((res, pl, _placement_matrix(pl, shift)))
        out_pieces.append(piece)

    all_cut = [poly for piece in out_pieces for poly in _cut_polygons(piece)]
    # Le mode des pièces (2 couches, lettres à coller) : pour la légende de l'aperçu et le message après la pose
    plan = SheetPlan(result=SheetKeychain(base_contours=all_cut, text_contours=[], width=width, height=height,
                                           pieces=out_pieces,
                                           two_layers=any(piece.two_layers for piece in out_pieces),
                                           glue_letters=any(piece.glue_letters for piece in out_pieces)),
                     width=width, height=height, placed=len(posed),
                     unplaced=[units[i][0] for i in nested.unplaced], entries=list(entries))

    if raster_jobs:
        plan.image, plan.ppm = _compose_raster(raster_jobs, width, height)
        result = plan.result
        result.engrave = "raster"
        result.image_box = (0.0, 0.0, width, height)
        result.crop_px = (0, 0, plan.image.width, plan.image.height)
        result.image_path = ""                               # renseigné par save_image()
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
    height_img_mm = sheet_h_px / ppm                         # hauteur réelle de l'image (arrondie au pixel)
    for res, _pl, mat in jobs:
        img, kx, ky = _piece_image(res, ppm)
        # Boîte (en pixels de la planche) de la pièce posée : tous ses coins, +1 pixel de marge
        bx, by, bw, bh = res.image_box
        corners = np.array([[bx, by, 1.0], [bx + bw, by, 1.0], [bx, by + bh, 1.0], [bx + bw, by + bh, 1.0]]).T
        placed = mat @ corners
        u_vals = placed[0] * ppm
        v_vals = (height_img_mm - placed[1]) * ppm
        u0, u1 = max(0, int(math.floor(u_vals.min())) - 1), min(sheet_w_px, int(math.ceil(u_vals.max())) + 1)
        v0, v1 = max(0, int(math.floor(v_vals.min())) - 1), min(sheet_h_px, int(math.ceil(v_vals.max())) + 1)
        if u1 <= u0 or v1 <= v0:
            continue
        coeffs = _affine_out_to_src(mat, res.image_box, kx, ky, ppm, height_img_mm, u0, v0)
        sub = img.transform((u1 - u0, v1 - v0), Image.Transform.AFFINE, coeffs,
                            resample=Image.Resampling.BILINEAR, fillcolor=255)
        region = sheet.crop((u0, v0, u1, v1))
        sheet.paste(ImageChops.darker(region, sub), (u0, v0))
    return sheet, ppm


def save_image(plan: SheetPlan, folder: str | None = None) -> str:
    """Enregistre l'image composite (PNG) et renseigne `plan.result.image_path`. Renvoie le chemin."""
    if plan.image is None:
        return ""
    folder = folder or tempfile.mkdtemp(prefix="lsp_planche_")
    path = os.path.join(folder, "planche_porte_cles.png")
    plan.image.save(path)
    plan.result.image_path = path
    return path
