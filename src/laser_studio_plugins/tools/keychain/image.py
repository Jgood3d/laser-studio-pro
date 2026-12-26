"""Keychain from an image: cutting silhouette + engraving of the image (without Qt).

Same reference as `generator.py`: mm, Y up, bottom left corner of the part at (0, 0). All the computation is done
on a mask (OpenCV): image -> mask of the object -> border (distance transform) -> voids filled -> islands linked
-> ring -> contours. No QPainterPath, so testable without interface. The name keychain (`generator.py`) goes
through the same steps (`grow`, `fill_voids`, `weld_ring`, `contours_mm`) once the text is drawn in a mask.

Two ways to engrave the image in the silhouette (`ImageKeychainParams.engrave`):
  - "vector": the image is vectorized with `image.vectorize` (same settings as the PNG -> SVG tab); the closed
    paths are in `art_contours` (Engrave layer, even-odd fill);
  - "raster": nothing is vectorized; the image to engrave covers the WHOLE part (border and ring included):
    `crop_px` is this area in the source image (it goes beyond the image: white, which does not burn, fills in)
    and `image_box` its rectangle in the part (x, y, width, height in mm, that is the part to within a fraction
    of a pixel). As the image is anchored in the job reference, placing the whole part on its box places it like
    any import: no negative coordinate, no job offset.
  - "none": silhouette alone.

The result is an `ImageKeychainGeometry`; `build_image_keychain()` makes a `KeychainResult` of it (imported on
demand: `generator.py` loads Qt).
"""
from __future__ import annotations

import math
import os
import threading
from collections import OrderedDict
from dataclasses import dataclass, field

import cv2
import numpy as np
from PIL import Image

from laser_studio.plugin_api import get_logger, image_masks, subject_mask
object_mask, svg_closed_polygons = image_masks.object_mask, image_masks.svg_closed_polygons

log = get_logger()

Point = tuple[float, float]
Polygon = list[Point]

PX_PER_MM = 20.0                    # résolution du masque (0,05 mm)
MAX_CANVAS_PX = 6000                # garde-fou mémoire
SIMPLIFY_MM = 0.03                  # tolérance de simplification des contours
MIN_ISLAND_MM2 = 0.5                # en dessous, une tache du masque est du bruit
RING_POSITIONS = ("Gauche", "Droite", "Haut", "Aucun")
ENGRAVE_MODES = ("vector", "raster", "none")
SHAPES = ("silhouette", "envelope", "rectangle", "rounded", "ellipse")
MASK_SOURCES = ("auto", "ai", "ai_text")
VECTOR_CACHE_MAX = 8                # vectorisations récentes (aperçu live : anneau / offset ne revectorisent pas)
_VECTOR_CACHE: OrderedDict[tuple, tuple] = OrderedDict()
# Image lue et masque de l'objet (détourage IA compris), gardés d'un cran à l'autre : bouger l'anneau, le décalage
# ou la bordure ne relit plus l'image et ne refait plus le détourage. Clé : fichier (chemin, date, taille) et
# réglages qui changent le masque. Les entrées d'un même fichier partagent l'image lue et le détourage IA.
MASK_CACHE_MAX = 4
_MASK_CACHE: OrderedDict[tuple, dict] = OrderedDict()
_MASK_LOCK = threading.Lock()            # l'aperçu calcule dans un fil, « Importer » dans celui de l'interface


def clear_image_cache() -> None:
    """Forget the read images and their masks (window closed: up to 4 large photos, about 200 MB)."""
    with _MASK_LOCK:
        _MASK_CACHE.clear()


class KeychainImageError(ValueError):
    """Invalid parameters or image (the code is the translation key `keychain.err.<code>`)."""

    def __init__(self, code: str, **info):
        super().__init__(code)
        self.code = code
        self.info = info


@dataclass
class ImageKeychainParams:
    """Input parameters of an image keychain."""

    image_path: str = ""
    height_mm: float = 30.0           # hauteur de l'image dans la pièce
    margin_mm: float = 3.0            # bordure autour de l'objet
    ring_position: str = "Gauche"
    ring_outer_d: float = 9.0
    ring_hole_d: float = 4.0
    ring_overlap_mm: float = 2.0
    bridge_isolated: bool = True      # relier les îlots détachés au plus gros
    shape: str = "silhouette"         # contour : silhouette de l'objet, enveloppe convexe, ou cadre de l'image
    corner_mm: float = 5.0            # rayon des angles (shape "rounded")
    # silhouette : alpha / contraste ("auto"), détourage IA ("ai"), ou IA + tout ce qui
    mask_source: str = "auto"
                                      # tranche sur le fond ("ai_text" : garde le texte fin que l'IA oublie)
    threshold: int = 0                # seuil de contraste 1-254 (0 : automatique, Otsu)
    smooth_mm: float = 0.0            # lissage de la silhouette (arrondit pointes et creux)
    invert: bool = False              # fond sombre / objet clair
    offset_x_mm: float = 0.0          # décalage de l'image dans la découpe (mm, vers la droite)
    offset_y_mm: float = 0.0          # idem, vers le haut
    brightness: int = 0               # luminosité de la gravure (−100…+100), comme ImageSettings
    contrast: int = 0                 # contraste de la gravure (−100…+100)
    engrave: str = "vector"
    vectorize: object | None = None   # image.vectorize.ConversionSettings (None = réglages par défaut)


@dataclass
class ImageKeychainGeometry:
    """Geometry of an image keychain: contours, size, raster box and crop."""

    base_contours: list[Polygon]      # contour extérieur d'abord, puis le trou d'anneau : calque Découpe
    art_contours: list[Polygon]       # gravure vectorielle (vide en raster / sans gravure)
    width: float
    height: float
    image_box: tuple[float, float, float, float]   # x, y, largeur, hauteur (mm) de l'image raster dans la pièce
    crop_px: tuple[int, int, int, int] = (0, 0, 0, 0)   # même zone dans l'image source : gauche, haut, droite, bas
                                                         # (déborde de l'image : le blanc complète)
    image_path: str = ""
    engrave: str = "vector"
    warnings: list[str] = field(default_factory=list)


# --------------------------------------------------------------------------------------------------------------
def _validate(p: ImageKeychainParams) -> None:
    if not p.image_path:
        raise KeychainImageError("no_image")
    if not (4.0 <= p.height_mm <= 150.0):
        raise KeychainImageError("image_height", value=p.height_mm)
    if not (1.0 <= p.margin_mm <= 30.0):
        raise KeychainImageError("margin", value=p.margin_mm)
    if p.ring_position not in RING_POSITIONS:
        raise KeychainImageError("ring_position", value=p.ring_position)
    if p.engrave not in ENGRAVE_MODES:
        raise KeychainImageError("image_engrave", value=p.engrave)
    if p.shape not in SHAPES:
        raise KeychainImageError("shape", value=p.shape)
    if p.mask_source not in MASK_SOURCES:
        raise KeychainImageError("mask_source", value=p.mask_source)
    if not (0 <= p.threshold <= 254):
        raise KeychainImageError("threshold", value=p.threshold)
    if not (0.0 <= p.smooth_mm <= 10.0):
        raise KeychainImageError("smooth", value=p.smooth_mm)
    if not (0.0 <= p.corner_mm <= 100.0):
        raise KeychainImageError("corner", value=p.corner_mm)
    if not (-100.0 <= p.offset_x_mm <= 100.0 and -100.0 <= p.offset_y_mm <= 100.0):
        raise KeychainImageError("offset", value=max(abs(p.offset_x_mm), abs(p.offset_y_mm)))
    if not (-100 <= int(p.brightness) <= 100):
        raise KeychainImageError("brightness", value=p.brightness)
    if not (-100 <= int(p.contrast) <= 100):
        raise KeychainImageError("contrast", value=p.contrast)
    if p.ring_position != "Aucun":
        if not (4.0 <= p.ring_outer_d <= 40.0):
            raise KeychainImageError("ring_outer", value=p.ring_outer_d)
        if not (1.5 <= p.ring_hole_d <= p.ring_outer_d - 2.0):
            raise KeychainImageError("ring_hole", value=p.ring_hole_d)


def _load_rgba(path: str) -> np.ndarray:
    """The image as RGBA. Error to the user: the file name only; the technical detail goes to the log."""
    try:
        return np.array(Image.open(path).convert("RGBA"))
    except FileNotFoundError as e:
        log.warning("Porte-clés : image introuvable : %s (%s)", path, e)
        raise KeychainImageError("image_missing", name=os.path.basename(path)) from e
    except Exception as e:                                   # illisible, format inconnu
        log.warning("Porte-clés : image illisible : %s (%s)", path, e)
        raise KeychainImageError("image_unreadable", name=os.path.basename(path)) from e


def ai_mask(rgba: np.ndarray) -> np.ndarray:
    """Mask of the subject (255 = subject) by the common AI cut out (plugin_api.subject_mask, onnxruntime optional).
    For a photo or an illustration with a busy background, where contrast alone separates nothing.

    Args:
        rgba: RGBA image as an array.

    Returns:
        The uint8 mask, 255 on the subject.

    Raises:
        KeychainImageError: ai_unavailable or ai_failed.
    """
    alpha = rgba[:, :, 3:4].astype(np.float32) / 255.0
    rgb = (rgba[:, :, :3] * alpha + 255.0 * (1.0 - alpha)).astype(np.uint8)   # aplati sur fond blanc
    m, missing = subject_mask(rgb)
    if missing:
        raise KeychainImageError("ai_unavailable", reason=missing)
    if m is None:
        raise KeychainImageError("ai_failed")
    return np.where(m > 0, 255, 0).astype(np.uint8)


def background_contrast_mask(rgba: np.ndarray, tolerance: int = 40) -> np.ndarray:
    """Mask (255) of everything which departs from the background colour, estimated on the border of the image
    (median).

    Unlike Otsu on gray, this mask follows thin and coloured strokes (slogan, rules) and does not depend on a
    white background: any plain background works. Transparent pixels count as background.

    Args:
        rgba: RGBA image as an array.
        tolerance: difference from the background colour above which a pixel is kept.

    Returns:
        The uint8 mask.
    """
    alpha = rgba[:, :, 3:4].astype(np.float32) / 255.0
    rgb = (rgba[:, :, :3] * alpha + 255.0 * (1.0 - alpha)).astype(np.float32)      # aplati sur blanc
    border = np.concatenate([rgb[0, :], rgb[-1, :], rgb[:, 0], rgb[:, -1]])
    bg = np.median(border, axis=0)
    dist = np.abs(rgb - bg).max(axis=2)
    mask = np.where(dist > tolerance, 255, 0).astype(np.uint8)
    return cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))      # recolle l'anticrénelage


def thin_feature_mask(rgba: np.ndarray, tolerance: int = 40) -> np.ndarray:
    """Thin strokes (dark on light or light on dark), independently of the background: top hat and "black-hat" on
    the gray. Also works on a gradient background, where the background colour is not a constant.

    Args:
        rgba: RGBA image as an array.
        tolerance: contrast above which a pixel is kept.

    Returns:
        The uint8 mask.
    """
    alpha = rgba[:, :, 3:4].astype(np.float32) / 255.0
    rgb = (rgba[:, :, :3] * alpha + 255.0 * (1.0 - alpha)).astype(np.uint8)
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    k = max(5, int(max(gray.shape) * 0.02) | 1)                       # plus large que le trait, plus fin que le fond
    se = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    hat = cv2.max(cv2.morphologyEx(gray, cv2.MORPH_BLACKHAT, se), cv2.morphologyEx(gray, cv2.MORPH_TOPHAT, se))
    mask = np.where(hat > tolerance, 255, 0).astype(np.uint8)
    return _drop_background_blobs(mask)


def _drop_background_blobs(mask: np.ndarray) -> np.ndarray:
    """Remove from the contrast mask the very large areas (gradient, frame, non plain background): they are neither
    text nor a motif. An area is discarded if it covers more than 35 % of the image or if it takes almost the
    whole width AND the whole height (frame). Text and motifs remain modest components.

    Args:
        mask: uint8 mask.

    Returns:
        The mask without the very large areas.
    """
    h, w = mask.shape
    n, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    out = np.zeros_like(mask)
    for i in range(1, n):
        area = stats[i, cv2.CC_STAT_AREA]
        bw, bh = stats[i, cv2.CC_STAT_WIDTH], stats[i, cv2.CC_STAT_HEIGHT]
        if area > 0.35 * h * w or (bw >= 0.95 * w and bh >= 0.95 * h):
            continue
        out[labels == i] = 255
    return out


def _subject_mask(rgba: np.ndarray, p: ImageKeychainParams, cache: dict | None = None) -> np.ndarray:
    """Mask of the object (255 = object), at the resolution of the image: AI, or alpha / contrast (adjustable
    threshold). `cache` (entry of _MASK_CACHE) keeps the AI cut out, the longest, for the other thresholds.

    Args:
        rgba: RGBA image as an array.
        p: `ImageKeychainParams`.
        cache: entry of `_MASK_CACHE` that keeps the AI cut out, or None.

    Returns:
        The uint8 mask, 255 on the object.

    Raises:
        KeychainImageError: the AI cut out fails.
    """
    if p.mask_source in ("ai", "ai_text"):
        ai = cache.get("ai") if cache is not None else None
        if ai is None:
            ai = ai_mask(rgba)
            if cache is not None:
                cache["ai"] = ai
    if p.mask_source == "ai":
        return ai
    if p.mask_source == "ai_text":
        # L'IA (U2-Net à 320 px) perd les traits fins : on lui ajoute ce qui tranche sur le fond. Si le fond est
        # chargé (photo), le contraste couvrirait tout : on ne l'ajoute alors que s'il reste raisonnable.
        extra = background_contrast_mask(rgba, 40 if p.threshold <= 0 else int(p.threshold))
        if p.invert:
            extra = cv2.bitwise_not(extra)
        extra = cv2.bitwise_or(_drop_background_blobs(extra),
                               thin_feature_mask(rgba, 40 if p.threshold <= 0 else int(p.threshold)))
        return cv2.bitwise_or(ai, extra)
    binary_fn = None
    if p.vectorize is not None and p.engrave == "vector":    # même seuillage que la vectorisation de la gravure
        from laser_studio.plugin_api import vectorize
        _binary_mask = vectorize._binary_mask
        settings = p.vectorize
        binary_fn = lambda gray: _binary_mask(gray, settings)           # noqa: E731
    return object_mask(rgba, p.invert if binary_fn is None else False, binary_fn, p.threshold)


def _file_key(path: str):
    try:
        st = os.stat(path)
    except OSError:
        return None
    return os.path.abspath(path), st.st_mtime_ns, st.st_size


def _image_and_mask(p: ImageKeychainParams, need_mask: bool) -> tuple[np.ndarray, np.ndarray | None]:
    """Read image (RGBA) and, if `need_mask`, mask of the object at the resolution of the image: taken from
    _MASK_CACHE when the file and the settings of the mask have not changed.

    Args:
        p: `ImageKeychainParams`.
        need_mask: False when the mask is not needed.

    Returns:
        The pair (RGBA array, mask or None).

    Raises:
        KeychainImageError: unreadable image, or failed AI cut out.
    """
    fkey = _file_key(p.image_path)
    if fkey is None:                                         # fichier absent : _load_rgba donne l'erreur claire
        rgba = _load_rgba(p.image_path)
        return rgba, _subject_mask(rgba, p) if need_mask else None
    binary = repr(p.vectorize) if p.vectorize is not None and p.engrave == "vector" else None
    key = (fkey, p.mask_source, int(p.threshold), bool(p.invert), binary)
    with _MASK_LOCK:
        entry = _MASK_CACHE.get(key)
        if entry is not None:
            _MASK_CACHE.move_to_end(key)
        else:
            sibling = next((e for k, e in reversed(_MASK_CACHE.items()) if k[0] == fkey), {})
            entry = {"rgba": sibling.get("rgba"), "ai": sibling.get("ai"), "mask": None}
    if entry["rgba"] is None:
        entry["rgba"] = _load_rgba(p.image_path)
    if need_mask and entry["mask"] is None:
        entry["mask"] = _subject_mask(entry["rgba"], p, entry)
    with _MASK_LOCK:
        _MASK_CACHE[key] = entry
        _MASK_CACHE.move_to_end(key)
        while len(_MASK_CACHE) > MASK_CACHE_MAX:
            _MASK_CACHE.popitem(last=False)
    return entry["rgba"], entry["mask"]


def _smooth(mask: np.ndarray, radius_mm: float) -> np.ndarray:
    """Smooth the contour of a mask (Gaussian blur then threshold): rounds the tips, fills the small hollows."""
    sigma = max(0.5, radius_mm * PX_PER_MM / 2.0)
    k = int(sigma * 6) | 1
    blurred = cv2.GaussianBlur(mask, (k, k), sigma)
    return np.where(blurred >= 128, 255, 0).astype(np.uint8)


def _rounded_rect(mask: np.ndarray, x0: int, y0: int, x1: int, y1: int, r: int) -> None:
    r = max(0, min(r, (x1 - x0) // 2, (y1 - y0) // 2))
    cv2.rectangle(mask, (x0 + r, y0), (x1 - r, y1), 255, -1)
    cv2.rectangle(mask, (x0, y0 + r), (x1, y1 - r), 255, -1)
    if r > 0:
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
            cv2.circle(mask, (cx, cy), r, 255, -1)


def _frame_shape(mask: np.ndarray, p: ImageKeychainParams, ox: int, oy: int, iw_px: int, ih_px: int) -> None:
    """Contour drawn from the box of the image (rectangle, rounded rectangle, ellipse) + the border: for a photo or
    a full page image, where there is no silhouette to follow.

    Args:
        mask: mask drawn in place.
        p: `ImageKeychainParams`: `shape`, border and corner.
        ox: left of the image in pixels.
        oy: top of the image in pixels.
        iw_px: image width in pixels.
        ih_px: image height in pixels.
    """
    m = int(round(p.margin_mm * PX_PER_MM))
    x0, y0, x1, y1 = ox - m, oy - m, ox + iw_px + m - 1, oy + ih_px + m - 1
    if p.shape == "rectangle":
        cv2.rectangle(mask, (x0, y0), (x1, y1), 255, -1)
    elif p.shape == "rounded":
        _rounded_rect(mask, x0, y0, x1, y1, int(round(p.corner_mm * PX_PER_MM)))
    else:                                                    # ellipse qui contient le cadre de l'image
        axes = (int(round(iw_px / 2.0 * math.sqrt(2.0))) + m, int(round(ih_px / 2.0 * math.sqrt(2.0))) + m)
        cv2.ellipse(mask, (ox + iw_px // 2, oy + ih_px // 2), axes, 0, 0, 360, 255, -1)


def _drop_specks(mask: np.ndarray) -> np.ndarray:
    n, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    keep = np.zeros_like(mask)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] / (PX_PER_MM ** 2) >= MIN_ISLAND_MM2:
            keep[labels == i] = 255
    return keep


def fill_voids(mask: np.ndarray) -> np.ndarray:
    """Fill the inner voids (between two letters, in an "o"): the full envelope is kept.

    Args:
        mask: uint8 mask.

    Returns:
        The filled copy.
    """
    inv = cv2.bitwise_not(mask)
    flood = inv.copy()
    h, w = mask.shape
    ff = np.zeros((h + 2, w + 2), np.uint8)
    cv2.floodFill(flood, ff, (0, 0), 0)                      # le fond relié au bord disparaît, restent les vides
    return cv2.bitwise_or(mask, flood)


def grow(mask: np.ndarray, radius_px: float) -> np.ndarray:
    """Border: every pixel at most `radius_px` from the object. The distance transform takes the same time whatever
    the radius (4 ms instead of 160 ms for a dilation by a disc of 3 mm).

    Args:
        mask: uint8 mask of the object.
        radius_px: border width in pixels.

    Returns:
        The grown mask.
    """
    dist = cv2.distanceTransform(cv2.bitwise_not(mask), cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
    return np.where(dist <= radius_px, 255, 0).astype(np.uint8)


def bridge_islands(mask: np.ndarray, width_px: int) -> np.ndarray:
    """Link each island to the largest one by the shortest stroke, from the point of the island closest to the part
    to the closest point of the part (a free island would fall at cutting): the dot of an "i" goes down onto its
    letter, a letter or a word too far apart joins its neighbour, without a stroke across the part.

    Args:
        mask: uint8 mask.
        width_px: bridge width in pixels, at least 1 is drawn.

    Returns:
        The mask with the bridges, or `mask` itself if it has a single part.
    """
    n, labels, stats, cents = cv2.connectedComponentsWithStats(mask, connectivity=8)
    if n <= 2:
        return mask
    main = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    piece = np.where(labels == main, 255, 0).astype(np.uint8)
    dist = cv2.distanceTransform(cv2.bitwise_not(piece), cv2.DIST_L2, cv2.DIST_MASK_3)   # distance à la pièce
    edge = np.vstack([c.reshape(-1, 2) for c in cv2.findContours(piece, cv2.RETR_EXTERNAL,
                                                                  cv2.CHAIN_APPROX_NONE)[0]])
    out = mask.copy()
    for i in range(1, n):
        if i == main:
            continue
        x, y, w, h = stats[i, :4]
        ys, xs = np.nonzero(labels[y:y + h, x:x + w] == i)
        ys, xs = ys + y, xs + x
        d = dist[ys, xs]
        # Parmi les points les plus proches (à un pixel près), celui du milieu de l'îlot : pas de pont en bosse sur
        # un bord quand deux mots se font face sur toute leur hauteur.
        near = np.flatnonzero(d <= d.min() + 1.0)
        k = near[int(np.argmin((xs[near] - cents[i][0]) ** 2 + (ys[near] - cents[i][1]) ** 2))]
        start = np.array([xs[k], ys[k]])
        end = edge[int(np.argmin(((edge - start) ** 2).sum(axis=1)))]
        cv2.line(out, (int(start[0]), int(start[1])), (int(end[0]), int(end[1])), 255, max(1, width_px))
    return out


def weld_ring(base: np.ndarray, position: str, r_out: float, r_in: float, overlap: float) -> None:
    """Weld the ring to the part (in place, pixels, Y down) and drill its hole. The ring is centred on the middle of
    the box, then brought closer until it bites `overlap` into the part itself, not its box: an island or a
    slanted letter widening the box left it floating beside, and it fell at cutting.

    Args:
        base: mask of the part, modified in place.
        position: "Gauche", "Droite" or "Haut".
        r_out: outer radius of the ring in pixels.
        r_in: radius of its hole in pixels.
        overlap: depth the ring bites into the part, in pixels.
    """
    m = base.T if position == "Haut" else base               # « Haut » : en haut de l'image, colonnes <-> lignes
    if position == "Droite":
        m = m[:, ::-1]                                       # « Droite » : même calcul, image retournée
    rows = np.flatnonzero(m.any(axis=1))
    c = (rows[0] + rows[-1]) / 2.0
    band = np.arange(max(0, math.ceil(c - r_out)), min(m.shape[0], math.floor(c + r_out) + 1))
    sub = m[band]
    hit = sub.any(axis=1)
    if hit.any():                                            # premier contact de l'anneau qui avance vers la pièce
        dy = band[hit] - c
        u = float(np.min(sub[hit].argmax(axis=1) - np.sqrt(np.maximum(r_out * r_out - dy * dy, 0.0)))) + overlap
    else:                                                    # rien en face (ne devrait pas arriver) : contre le cadre
        u = float(np.flatnonzero(m.any(axis=0))[0]) - r_out + overlap
    if position == "Droite":
        u = m.shape[1] - 1 - u
    cx, cy = (c, u) if position == "Haut" else (u, c)
    center = (int(round(cx)), int(round(cy)))
    cv2.circle(base, center, int(round(r_out)), 255, -1)
    base[:] = fill_voids(base)                               # vide éventuel entre l'anneau et la pièce
    cv2.circle(base, center, int(round(r_in)), 0, -1)


def contours_mm(mask: np.ndarray, canvas_h_mm: float, ppm: float = PX_PER_MM) -> list[Polygon]:
    """Closed contours of the mask (outer and holes), in mm, Y up, from the largest to the smallest.

    Args:
        mask: uint8 mask.
        canvas_h_mm: height of the mask in mm.
        ppm: pixels per mm.

    Returns:
        The list of contours, lists of (x, y) points.
    """
    cs, _ = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    eps = SIMPLIFY_MM * ppm
    out: list[Polygon] = []
    for c in cs:
        c = cv2.approxPolyDP(c, eps, True)
        if len(c) >= 3:
            out.append([(float(x) / ppm, canvas_h_mm - float(y) / ppm) for x, y in c.reshape(-1, 2)])
    out.sort(key=lambda poly: -abs(_area(poly)))
    return out


def _area(poly: Polygon) -> float:
    return 0.5 * sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
                     for i in range(len(poly)))


# --------------------------------------------------------------------------------------------------------------
def image_keychain_geometry(p: ImageKeychainParams) -> ImageKeychainGeometry:
    """Cutting silhouette (+ ring) and vector engraving if any, from the image of `p`.

    Args:
        p: `ImageKeychainParams`.

    Returns:
        The `ImageKeychainGeometry`, in mm.

    Raises:
        KeychainImageError: invalid settings, or unreadable, too large or empty image.
    """
    _validate(p)
    rgba, subject = _image_and_mask(p, p.shape in ("silhouette", "envelope"))
    ih, iw = rgba.shape[:2]
    if ih < 2 or iw < 2:
        log.warning("Porte-clés : image trop petite : %s (%d × %d px)", p.image_path, iw, ih)
        raise KeychainImageError("image_unreadable", name=os.path.basename(p.image_path))
    width_mm = p.height_mm * iw / ih

    ring = p.ring_position != "Aucun"
    pad_mm = p.margin_mm + (p.ring_outer_d if ring else 0.0) + 2.0   # place pour la bordure et l'anneau
    if p.shape == "ellipse":                                         # l'ellipse déborde du cadre de l'image
        pad_mm += (math.sqrt(2.0) - 1.0) * max(width_mm, p.height_mm) / 2.0
    canvas_w_mm, canvas_h_mm = width_mm + 2 * pad_mm, p.height_mm + 2 * pad_mm
    cw, ch = int(round(canvas_w_mm * PX_PER_MM)), int(round(canvas_h_mm * PX_PER_MM))
    if max(cw, ch) > MAX_CANVAS_PX:
        raise KeychainImageError("image_too_large")

    iw_px, ih_px = int(round(width_mm * PX_PER_MM)), int(round(p.height_mm * PX_PER_MM))
    ox = oy = int(round(pad_mm * PX_PER_MM))
    base = np.zeros((ch, cw), np.uint8)
    if p.shape in ("silhouette", "envelope"):
        # Masque de l'objet à la taille voulue, posé au centre du canevas
        mask_small = cv2.resize(subject, (iw_px, ih_px), interpolation=cv2.INTER_AREA)
        # « ai_text » : seuil bas, sinon un trait fin réduit par INTER_AREA tombe sous 128 et disparaît
        mask_small = np.where(mask_small >= (24 if p.mask_source == "ai_text" else 128), 255, 0).astype(np.uint8)
        obj = np.zeros((ch, cw), np.uint8)
        obj[oy:oy + ih_px, ox:ox + iw_px] = mask_small
        obj = _drop_specks(obj)
        if not obj.any():
            raise KeychainImageError("image_empty")

        # Bordure -> vides comblés -> (enveloppe) -> îlots reliés -> lissage
        base = grow(obj, p.margin_mm * PX_PER_MM)
        base = fill_voids(base)
        if p.shape == "envelope":
            pts = cv2.findNonZero(base)
            hull = cv2.convexHull(pts)
            base = np.zeros_like(base)
            cv2.fillPoly(base, [hull], 255)
        else:
            if p.bridge_isolated:
                base = bridge_islands(base, int(round(max(2.0, p.margin_mm * 1.2) * PX_PER_MM)))
                base = fill_voids(base)
            if p.smooth_mm > 0:
                base = _smooth(base, p.smooth_mm)
    else:
        _frame_shape(base, p, ox, oy, iw_px, ih_px)

    if ring:
        weld_ring(base, p.ring_position, p.ring_outer_d / 2.0 * PX_PER_MM, p.ring_hole_d / 2.0 * PX_PER_MM,
                  min(p.ring_overlap_mm, p.ring_outer_d / 2.0 * 0.9) * PX_PER_MM)

    base_contours = contours_mm(base, canvas_h_mm)
    if not base_contours:
        raise KeychainImageError("image_empty")
    xs = [x for poly in base_contours for x, _ in poly]
    ys = [y for poly in base_contours for _, y in poly]
    min_x, min_y = min(xs), min(ys)

    def shift(polys):
        return [[(x - min_x, y - min_y) for x, y in poly] for poly in polys]

    # Gravure vectorielle : même vectorisation que l'onglet PNG -> SVG, recalée dans le repère de la pièce.
    # Cache : bouger l'anneau / le décalage ne revectorise pas (seuls fichier, hauteur, tons, réglages vectorize).
    art: list[Polygon] = []
    warnings: list[str] = []
    if p.engrave == "vector":
        from laser_studio.plugin_api import dithering
        apply_tone_array = dithering.apply_tone_array
        from laser_studio.plugin_api import vectorize
        ConversionSettings, convert_image_to_svg = vectorize.ConversionSettings, vectorize.convert_image_to_svg
        s = p.vectorize if isinstance(p.vectorize, ConversionSettings) else ConversionSettings()
        if s.centerline:                                     # les lignes ouvertes ne se gravent pas en remplissage
            warnings.append("centerline_ignored")
        s = ConversionSettings(**{**s.__dict__, "mode": "bw", "render_mode": "fill", "centerline": False,
                                  "output_height_mm": p.height_mm, "output_width_mm": None,
                                  "keep_aspect_ratio": True})
        bright, contrast = int(p.brightness or 0), int(p.contrast or 0)
        try:
            st = os.stat(p.image_path)
            cache_key = (os.path.abspath(p.image_path), st.st_mtime_ns, st.st_size,
                         p.height_mm, bright, contrast, repr(s))
        except OSError:
            cache_key = None
        cached = _VECTOR_CACHE.get(cache_key) if cache_key else None
        if cached is not None:
            _VECTOR_CACHE.move_to_end(cache_key)
            raw, out_w, out_h = cached
        else:
            # tons de gravure (luminosité / contraste) avant vectorisation ; le masque de découpe reste inchangé
            art_src = apply_tone_array(rgba, bright, contrast)
            svg = convert_image_to_svg(art_src, s)
            raw = svg_closed_polygons(svg.svg_text)
            out_w, out_h = float(svg.output_width_mm), float(svg.output_height_mm)
            if cache_key is not None:
                _VECTOR_CACHE[cache_key] = (raw, out_w, out_h)
                while len(_VECTOR_CACHE) > VECTOR_CACHE_MAX:
                    _VECTOR_CACHE.popitem(last=False)
        art = [[(x + pad_mm + p.offset_x_mm, canvas_h_mm - (y + pad_mm) + p.offset_y_mm) for x, y in poly]
               for poly in raw]
        art = shift(art)

    # Zone raster = la pièce entière, en pixels de l'image source (k pixels par mm). Elle déborde de l'image (bordure,
    # anneau) : le contrôleur complète de blanc. Le cadre est recalculé d'après les pixels entiers retenus.
    k = iw / width_mm
    max_x, max_y = max(xs), max(ys)
    dx, dy = p.offset_x_mm, p.offset_y_mm                    # l'image glisse de (dx, dy) dans la découpe
    crop = (int(round((min_x - pad_mm - dx) * k)), int(round((canvas_h_mm - max_y - pad_mm + dy) * k)),
            int(round((max_x - pad_mm - dx) * k)), int(round((canvas_h_mm - min_y - pad_mm + dy) * k)))
    box_x = crop[0] / k + pad_mm + dx - min_x
    box_y = canvas_h_mm - (crop[3] / k + pad_mm) + dy - min_y
    box_w, box_h = (crop[2] - crop[0]) / k, (crop[3] - crop[1]) / k
    return ImageKeychainGeometry(
        base_contours=shift(base_contours),
        art_contours=art,
        width=max(xs) - min_x,
        height=max(ys) - min_y,
        image_box=(box_x, box_y, box_w, box_h),
        crop_px=crop,
        image_path=p.image_path,
        engrave=p.engrave,
        warnings=warnings,
    )


def build_image_keychain(p: ImageKeychainParams):
    """`KeychainResult` (the same type as the name keychain): `base_contours` as Cut, `text_contours` = vector
    engraving of the image as Engrave. Extra attributes: `image_box`, `image_path`, `engrave`.

    Args:
        p: `ImageKeychainParams`.

    Returns:
        The `KeychainResult`.

    Raises:
        KeychainError: invalid settings or image.
    """
    from .generator import KeychainError, KeychainResult

    try:
        g = image_keychain_geometry(p)
    except KeychainImageError as e:                          # même type d'erreur que le porte-clés prénom
        raise KeychainError(e.code, **e.info) from e
    result = KeychainResult(base_contours=g.base_contours, text_contours=g.art_contours,
                            width=g.width, height=g.height)
    result.image_box = g.image_box
    result.crop_px = g.crop_px
    result.image_path = g.image_path
    result.engrave = g.engrave
    result.warnings = g.warnings
    result.brightness = int(p.brightness)
    result.contrast = int(p.contrast)
    return result
