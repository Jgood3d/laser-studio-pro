"""Porte-clés à partir d'une image : silhouette de découpe + gravure de l'image (sans Qt).

Même repère que `keychain_generator` : mm, Y vers le haut, coin bas-gauche de la pièce en (0, 0). Tout le calcul se
fait sur un masque (OpenCV) : image -> masque de l'objet -> bordure (dilatation) -> vides comblés -> îlots reliés ->
anneau -> contours. Pas de QPainterPath, donc testable sans interface.

Deux façons de graver l'image dans la silhouette (`ImageKeychainParams.engrave`) :
  - "vector" : l'image est vectorisée avec `image.vectorize` (mêmes réglages que l'onglet PNG -> SVG) ; les
    tracés fermés sont dans `art_contours` (calque Gravure, remplissage pair-impair) ;
  - "raster" : rien n'est vectorisé ; l'image à graver couvre TOUTE la pièce (bordure et anneau compris) : `crop_px`
    est cette zone dans l'image source (elle déborde de l'image : le blanc, qui ne brûle pas, complète) et
    `image_box` son rectangle dans la pièce (x, y, largeur, hauteur en mm, soit la pièce à une fraction de pixel
    près). Comme l'image est ancrée dans le repère du job, poser la pièce entière sur son cadre la place comme
    n'importe quel import : aucune coordonnée négative, aucun décalage du job.
  - "none"   : silhouette seule.

Le résultat est un `ImageKeychainGeometry` ; `build_image_keychain()` en fait un `KeychainResult` (importé à la
demande : `keychain_generator` charge Qt).
"""
from __future__ import annotations

import math
import re
from collections import OrderedDict
from dataclasses import dataclass, field

import cv2
import numpy as np
from PIL import Image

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


class KeychainImageError(ValueError):
    """Paramètres ou image invalides (le code sert de clé de traduction `keychain.err.<code>`)."""

    def __init__(self, code: str, **info):
        super().__init__(code)
        self.code = code
        self.info = info


@dataclass
class ImageKeychainParams:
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
    try:
        return np.array(Image.open(path).convert("RGBA"))
    except Exception as e:                                   # fichier absent, illisible, format inconnu
        raise KeychainImageError("image_unreadable", error=str(e)) from e


def object_mask(rgba: np.ndarray, invert: bool = False, binary_fn=None, threshold: int = 0) -> np.ndarray:
    """Masque de l'objet (255 = objet) : canal alpha s'il y a de la transparence, sinon contraste avec le fond.

    Sans alpha, `binary_fn(gris)` (le seuillage de l'onglet PNG -> SVG) donne le masque si elle est fournie ;
    sinon Otsu (ou `threshold`, 1-254, s'il est donné), et le fond est le côté majoritaire sur le bord de l'image
    (un logo clair sur fond sombre marche donc aussi). `invert` retourne le résultat."""
    alpha = rgba[:, :, 3]
    if (alpha < 250).mean() > 0.01:
        mask = np.where(alpha >= 128, 255, 0).astype(np.uint8)
    else:
        gray = cv2.cvtColor(rgba[:, :, :3], cv2.COLOR_RGB2GRAY)
        if binary_fn is not None:
            mask = binary_fn(gray).astype(np.uint8)
        else:
            if threshold > 0:
                _, bw = cv2.threshold(gray, int(threshold), 255, cv2.THRESH_BINARY)
            else:
                _, bw = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            border = np.concatenate([bw[0, :], bw[-1, :], bw[:, 0], bw[:, -1]])
            background = 255 if (border == 255).mean() >= 0.5 else 0
            mask = np.where(bw != background, 255, 0).astype(np.uint8)
    return cv2.bitwise_not(mask) if invert else mask


def ai_mask(rgba: np.ndarray) -> np.ndarray:
    """Masque du sujet (255 = sujet) par le détourage IA de Stencil Studio (onnxruntime, facultatif). Pour une photo
    ou une illustration au fond chargé, où le contraste seul ne sépare rien."""
    try:
        from stencil_studio import subject_ai
    except Exception as e:                                   # paquet absent
        raise KeychainImageError("ai_unavailable", reason=str(e)) from e
    if not subject_ai.has_runtime():
        raise KeychainImageError("ai_unavailable", reason="onnxruntime")
    alpha = rgba[:, :, 3:4].astype(np.float32) / 255.0
    rgb = (rgba[:, :, :3] * alpha + 255.0 * (1.0 - alpha)).astype(np.uint8)   # aplati sur fond blanc
    m = subject_ai.mask(rgb)
    if m is None:
        raise KeychainImageError("ai_failed")
    return np.where(m > 0, 255, 0).astype(np.uint8)


def background_contrast_mask(rgba: np.ndarray, tolerance: int = 40) -> np.ndarray:
    """Masque (255) de tout ce qui s'écarte de la couleur de fond, estimée sur le bord de l'image (médiane).

    Contrairement à Otsu sur le gris, ce masque suit les traits fins et colorés (slogan, filets) et ne dépend pas
    d'un fond blanc : un fond uni quelconque marche. Les pixels transparents comptent comme du fond."""
    alpha = rgba[:, :, 3:4].astype(np.float32) / 255.0
    rgb = (rgba[:, :, :3] * alpha + 255.0 * (1.0 - alpha)).astype(np.float32)      # aplati sur blanc
    border = np.concatenate([rgb[0, :], rgb[-1, :], rgb[:, 0], rgb[:, -1]])
    bg = np.median(border, axis=0)
    dist = np.abs(rgb - bg).max(axis=2)
    mask = np.where(dist > tolerance, 255, 0).astype(np.uint8)
    return cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))      # recolle l'anticrénelage


def thin_feature_mask(rgba: np.ndarray, tolerance: int = 40) -> np.ndarray:
    """Traits fins (sombres sur clair ou clairs sur sombre), indépendamment du fond : chapeau haut-de-forme et
    « black-hat » sur le gris. Marche aussi sur un fond en dégradé, où la couleur de fond n'est pas une constante."""
    alpha = rgba[:, :, 3:4].astype(np.float32) / 255.0
    rgb = (rgba[:, :, :3] * alpha + 255.0 * (1.0 - alpha)).astype(np.uint8)
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    k = max(5, int(max(gray.shape) * 0.02) | 1)                       # plus large que le trait, plus fin que le fond
    se = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    hat = cv2.max(cv2.morphologyEx(gray, cv2.MORPH_BLACKHAT, se), cv2.morphologyEx(gray, cv2.MORPH_TOPHAT, se))
    mask = np.where(hat > tolerance, 255, 0).astype(np.uint8)
    return _drop_background_blobs(mask)


def _drop_background_blobs(mask: np.ndarray) -> np.ndarray:
    """Retire du masque de contraste les très grandes plages (dégradé, cadre, fond non uni) : elles ne sont pas du
    texte ni un motif. Une plage est écartée si elle couvre plus de 35 % de l'image ou si elle en occupe presque
    toute la largeur ET toute la hauteur (cadre). Le texte et les motifs, eux, restent des composantes modestes."""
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


def _subject_mask(rgba: np.ndarray, p: ImageKeychainParams) -> np.ndarray:
    """Masque de l'objet (255 = objet), à la résolution de l'image : IA, ou alpha / contraste (seuil réglable)."""
    if p.mask_source == "ai":
        return ai_mask(rgba)
    if p.mask_source == "ai_text":
        # L'IA (U2-Net à 320 px) perd les traits fins : on lui ajoute ce qui tranche sur le fond. Si le fond est
        # chargé (photo), le contraste couvrirait tout : on ne l'ajoute alors que s'il reste raisonnable.
        ai = ai_mask(rgba)
        extra = background_contrast_mask(rgba, 40 if p.threshold <= 0 else int(p.threshold))
        if p.invert:
            extra = cv2.bitwise_not(extra)
        extra = cv2.bitwise_or(_drop_background_blobs(extra),
                               thin_feature_mask(rgba, 40 if p.threshold <= 0 else int(p.threshold)))
        return cv2.bitwise_or(ai, extra)
    binary_fn = None
    if p.vectorize is not None and p.engrave == "vector":    # même seuillage que la vectorisation de la gravure
        from laser_studio.image.vectorize import _binary_mask
        settings = p.vectorize
        binary_fn = lambda gray: _binary_mask(gray, settings)           # noqa: E731
    return object_mask(rgba, p.invert if binary_fn is None else False, binary_fn, p.threshold)


def _smooth(mask: np.ndarray, radius_mm: float) -> np.ndarray:
    """Lisse le contour d'un masque (flou gaussien puis seuil) : arrondit les pointes, comble les petits creux."""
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
    """Contour tiré du cadre de l'image (rectangle, rectangle arrondi, ellipse) + la bordure : pour une photo ou
    une image pleine page, où il n'y a pas de silhouette à suivre."""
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


def _fill_voids(mask: np.ndarray) -> np.ndarray:
    """Comble les vides intérieurs (comme `_remove_interior_voids` du prénom) : on garde l'enveloppe pleine."""
    inv = cv2.bitwise_not(mask)
    flood = inv.copy()
    h, w = mask.shape
    ff = np.zeros((h + 2, w + 2), np.uint8)
    cv2.floodFill(flood, ff, (0, 0), 0)                      # le fond relié au bord disparaît, restent les vides
    return cv2.bitwise_or(mask, flood)


def _disc(radius_px: int) -> np.ndarray:
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * radius_px + 1, 2 * radius_px + 1))


def _bridge_islands(mask: np.ndarray, width_px: int) -> np.ndarray:
    """Relie chaque îlot au plus gros par un trait entre leurs centres (un îlot libre tomberait à la découpe)."""
    n, labels, stats, cents = cv2.connectedComponentsWithStats(mask, connectivity=8)
    if n <= 2:
        return mask
    main = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    out = mask.copy()
    mx, my = cents[main]
    for i in range(1, n):
        if i != main:
            cv2.line(out, (int(cents[i][0]), int(cents[i][1])), (int(mx), int(my)), 255, max(1, width_px))
    return out


def _ring_center(box: tuple[int, int, int, int], position: str, r_out: float, overlap: float) -> Point:
    x, y, w, h = box                                         # image : Y vers le bas
    if position == "Gauche":
        return x - r_out + overlap, y + h / 2.0
    if position == "Droite":
        return x + w + r_out - overlap, y + h / 2.0
    return x + w / 2.0, y - r_out + overlap                  # « Haut » : au-dessus de la pièce à l'écran


def _contours_mm(mask: np.ndarray, canvas_h_mm: float) -> list[Polygon]:
    """Contours fermés du masque (extérieurs et trous), en mm, Y vers le haut, du plus grand au plus petit."""
    cs, _ = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    eps = SIMPLIFY_MM * PX_PER_MM
    out: list[Polygon] = []
    for c in cs:
        c = cv2.approxPolyDP(c, eps, True)
        if len(c) >= 3:
            out.append([(float(x) / PX_PER_MM, canvas_h_mm - float(y) / PX_PER_MM) for x, y in c.reshape(-1, 2)])
    out.sort(key=lambda poly: -abs(_area(poly)))
    return out


def _area(poly: Polygon) -> float:
    return 0.5 * sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
                     for i in range(len(poly)))


_NUM = re.compile(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?")


def svg_closed_polygons(svg_text: str) -> list[Polygon]:
    """Polygones fermés (M x y L x y … Z) d'un SVG produit par `image.vectorize` (coordonnées en mm, Y vers le bas).
    Les tracés ouverts (ligne centrale) sont ignorés : une gravure en remplissage ne les remplirait pas."""
    polys: list[Polygon] = []
    for d in re.findall(r'\sd="([^"]+)"', svg_text):
        for sub in re.split(r"(?=M)", d):
            if "Z" not in sub and "z" not in sub:
                continue
            nums = [float(v) for v in _NUM.findall(sub)]
            pts = list(zip(nums[0::2], nums[1::2]))
            if len(pts) >= 3:
                polys.append(pts)
    return polys


# --------------------------------------------------------------------------------------------------------------
def image_keychain_geometry(p: ImageKeychainParams) -> ImageKeychainGeometry:
    """Silhouette de découpe (+ anneau) et gravure vectorielle éventuelle, d'après l'image de `p`."""
    _validate(p)
    rgba = _load_rgba(p.image_path)
    ih, iw = rgba.shape[:2]
    if ih < 2 or iw < 2:
        raise KeychainImageError("image_unreadable", error="image trop petite")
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
        mask_small = cv2.resize(_subject_mask(rgba, p), (iw_px, ih_px), interpolation=cv2.INTER_AREA)
        # « ai_text » : seuil bas, sinon un trait fin réduit par INTER_AREA tombe sous 128 et disparaît
        mask_small = np.where(mask_small >= (24 if p.mask_source == "ai_text" else 128), 255, 0).astype(np.uint8)
        obj = np.zeros((ch, cw), np.uint8)
        obj[oy:oy + ih_px, ox:ox + iw_px] = mask_small
        obj = _drop_specks(obj)
        if not obj.any():
            raise KeychainImageError("image_empty")

        # Bordure -> vides comblés -> (enveloppe) -> îlots reliés -> lissage
        base = cv2.dilate(obj, _disc(int(round(p.margin_mm * PX_PER_MM))))
        base = _fill_voids(base)
        if p.shape == "envelope":
            pts = cv2.findNonZero(base)
            hull = cv2.convexHull(pts)
            base = np.zeros_like(base)
            cv2.fillPoly(base, [hull], 255)
        else:
            if p.bridge_isolated:
                base = _bridge_islands(base, int(round(max(2.0, p.margin_mm * 1.2) * PX_PER_MM)))
                base = _fill_voids(base)
            if p.smooth_mm > 0:
                base = _smooth(base, p.smooth_mm)
    else:
        _frame_shape(base, p, ox, oy, iw_px, ih_px)

    # Anneau soudé, puis trou percé
    if ring:
        x, y, w, h = cv2.boundingRect(cv2.findNonZero(base))
        r_out, r_in = p.ring_outer_d / 2.0 * PX_PER_MM, p.ring_hole_d / 2.0 * PX_PER_MM
        cx, cy = _ring_center((x, y, w, h), p.ring_position, r_out,
                              min(p.ring_overlap_mm, p.ring_outer_d / 2.0 * 0.9) * PX_PER_MM)
        cv2.circle(base, (int(round(cx)), int(round(cy))), int(round(r_out)), 255, -1)
        cv2.circle(base, (int(round(cx)), int(round(cy))), int(round(r_in)), 0, -1)

    base_contours = _contours_mm(base, canvas_h_mm)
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
        from laser_studio.image.dithering import apply_tone_array
        from laser_studio.image.vectorize import ConversionSettings, convert_image_to_svg
        s = p.vectorize if isinstance(p.vectorize, ConversionSettings) else ConversionSettings()
        if s.centerline:                                     # les lignes ouvertes ne se gravent pas en remplissage
            warnings.append("centerline_ignored")
        s = ConversionSettings(**{**s.__dict__, "mode": "bw", "render_mode": "fill", "centerline": False,
                                  "output_height_mm": p.height_mm, "output_width_mm": None,
                                  "keep_aspect_ratio": True})
        bright, contrast = int(p.brightness or 0), int(p.contrast or 0)
        try:
            import os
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


def piece_mask(contours: list[Polygon], box: tuple[float, float, float, float], size: tuple[int, int]) -> np.ndarray:
    """Masque de la matière (255 = dans la pièce, 0 = dehors ou dans le trou d'anneau), aux dimensions `size`
    (largeur, hauteur en pixels) de l'image à graver. `contours` : la découpe, en mm, Y vers le haut (remplissage
    pair-impair : un contour dans un autre est un trou) ; `box` : x, y, largeur, hauteur (mm) de l'image dans la
    même pièce. Sert à ne pas graver l'image en dehors de la découpe."""
    w_px, h_px = size
    bx, by, bw, bh = box
    kx, ky = w_px / max(bw, 1e-9), h_px / max(bh, 1e-9)
    mask = np.zeros((h_px, w_px), np.uint8)
    for poly in contours:
        pts = np.array([[(x - bx) * kx, (by + bh - y) * ky] for x, y in poly], np.float64)
        layer = np.zeros_like(mask)
        cv2.fillPoly(layer, [np.round(pts).astype(np.int32)], 1)
        mask ^= layer
    return np.where(mask > 0, 255, 0).astype(np.uint8)


def build_image_keychain(p: ImageKeychainParams):
    """`KeychainResult` (le même type que le porte-clés prénom) : `base_contours` en Découpe, `text_contours` =
    gravure vectorielle de l'image en Gravure. Attributs en plus : `image_box`, `image_path`, `engrave`."""
    from laser_studio.vector.keychain_generator import KeychainError, KeychainResult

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
