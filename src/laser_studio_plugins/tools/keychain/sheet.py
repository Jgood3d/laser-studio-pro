"""Board of keychains: several models (names, vector or raster images) arranged on the same sheet.

Without Qt. Each model is a simple `KeychainResult` (`generator.build_keychain`), with a number of copies. The
cut of each copy (plate, ring, parts to glue) is a rigid part given to nesting (`vector.nesting.nest`, the same
as the nesting of the editor: real shape, rotations, interlocking). Everything engraved follows its part:

  - vector engraving (name, vectorized image): the contours are moved and rotated like the cut;
  - RASTER engraving: the board is engraved as ONE canvas image, so the image of each copy is cropped, whitened
    outside the cut, rotated like its part then pasted into a single image of the size of the board (white does
    not burn), by `plugin_api.sheet_raster`, shared with the coaster.

The result (`SheetPlan.result`) is a "batch" `KeychainResult` (`pieces`) that `keychain_to_objects` and
`laser_studio_plugins.tools.keychain.build.place` already know how to place; in addition, `image_path` /
`image_box` / `crop_px` when a raster image is needed. Reference: mm, Y up, bottom left corner of the board at
(0, 0).
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field

from PIL import Image

from laser_studio.plugin_api import get_logger
from laser_studio.plugin_api import nesting as ng
from laser_studio.plugin_api import sheet_raster as sr

log = get_logger()

Polygon = list[tuple[float, float]]

MAX_COPIES = 200                  # garde-fou : exemplaires au total
DEFAULT_GAP_MM = 2.0              # écart entre pièces


class SheetError(ValueError):
    """Impossible board (the code is the translation key `keychain.sheet.err.<code>`)."""

    def __init__(self, code: str, **info):
        super().__init__(code)
        self.code = code
        self.info = info


@dataclass
class SheetEntry:
    """One model of the board and its number of copies."""

    label: str
    result: object                  # KeychainResult d'un seul porte-clés
    copies: int = 1


@dataclass
class SheetPlan:
    """Result of the arrangement of a board."""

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
    """Keychain of the board: same attributes as `generator.KeychainResult` (which `build.keychain_to_objects` and
    the controller read through `getattr`), without importing Qt.
    """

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
    """[(label, KeychainResult of a single keychain)]: a batch of names is unfolded, each copy repeated."""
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
    """Everything which is CUT for this keychain: plate(s) and letters to glue (the rigid part of the nesting)."""
    polys = list(res.base_contours)
    polys += list(getattr(res, "top_base_contours", None) or [])
    if getattr(res, "two_layers", False) or getattr(res, "glue_letters", False):
        polys += list(getattr(res, "top_text_contours", None) or [])
    return [p for p in polys if len(p) >= 3]


def _moved(polys, fn) -> list[Polygon]:
    return [[fn(pt) for pt in poly] for poly in (polys or [])]


def _clone(res, fn):
    """Copy of `res` whose contours all went through `fn(point) -> point`."""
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


def _flatten_gray(path: str):
    try:
        return sr.flatten_gray(path)
    except sr.UnreadableImage as e:                          # fichier absent, illisible
        log.warning("Porte-clés, planche : image illisible : %s (%s)", path, e.detail)
        raise SheetError("image_unreadable", name=os.path.basename(path)) from e


# --------------------------------------------------------------------------------------------------------------
def build_sheet(entries: list[SheetEntry], sheet_w: float, sheet_h: float, gap_mm: float = DEFAULT_GAP_MM,
                angles=ng.ANGLE_SETS["flip"], cell: float = 1.0, progress=None) -> SheetPlan:
    """Arrange the keychains of `entries` on a sheet of sheet_w x sheet_h and prepare cuts, vector engravings and
    composite raster image. Default angles: 0° and 90° only, never a name upside down (180°, 270°). The copies
    without room are listed in `unplaced` (and absent from the result).

    Args:
        entries: models of the board with their number of copies.
        sheet_w: sheet width in mm.
        sheet_h: sheet height in mm.
        gap_mm: space between parts in mm.
        angles: rotations allowed for the nesting in degrees.
        cell: grid step of the nesting in mm.
        progress: progress callback of the nesting, or None.

    Returns:
        The `SheetPlan`.

    Raises:
        SheetError: empty board, nothing fits, or unreadable image.
    """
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
        if sr.is_raster(res):
            piece.text_contours = []                         # rien à vectoriser : la gravure est dans l'image
            raster_jobs.append((res, pl, sr.placement_matrix(pl, shift)))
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


def _compose_raster(jobs, width_mm, height_mm):
    """Composite image of the board (plugin_api.sheet_raster); an unreadable image becomes a SheetError."""
    try:
        return sr.compose([(res, mat) for res, _pl, mat in jobs], width_mm, height_mm)
    except sr.UnreadableImage as e:
        log.warning("Porte-clés, planche : image illisible : %s (%s)", e.path, e.detail)
        raise SheetError("image_unreadable", name=os.path.basename(e.path)) from e


def save_image(plan: SheetPlan, folder: str | None = None) -> str:
    """Save the composite image (PNG) and fill `plan.result.image_path`. Returns the path.

    Args:
        plan: `SheetPlan`.
        folder: target folder, None for a temporary file deleted on exit.

    Returns:
        The path of the PNG, or "" without image.
    """
    if plan.image is None:
        return ""
    if folder is None:
        path = sr.save_temp(plan.image, "planche_porte_cles.png")      # supprimée à la fermeture
    else:
        path = os.path.join(folder, "planche_porte_cles.png")
        plan.image.save(path)
    plan.result.image_path = path
    return path
