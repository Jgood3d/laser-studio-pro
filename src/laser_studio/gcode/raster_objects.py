"""Images raster liées à leurs pièces : gravure de chaque image à sa place (position, rotation, miroir), sans Qt.

Un objet raster (models/vector_objects.RasterObject) garde une image en niveaux de gris (255 = blanc, intact) et un
masque (la pièce : hors masque, rien n'est gravé). Au moment du job, `RasterItem` en donne la place sur le plateau
sous forme d'une transformation affine ; `render_item` rééchantillonne l'image sur la grille du plateau (à la
résolution de gravure), la tramera, et `raster_objects_gcode` en écrit le G-Code avec le moteur de gravure d'image
(gcode.raster.raster_image_gcode : balayage, surbalayage, aller/retour).

    item = RasterItem(gray, alpha, w_mm, h_mm, affine=(m11, m12, m21, m22, dx, dy))
    arr, x_mm, y_mm, w_mm, h_mm = render_item(item, lines_mm=10.0, algo="Floyd-Steinberg")

Repère : mm, origine en bas à gauche, Y vers le haut. `affine` mène un point du repère LOCAL de l'objet
(x vers la droite, y vers le BAS, l'image occupant x de 0 à w et y de -h à 0, comme une forme du dessin) au repère
du plateau : x' = m11 x + m21 y + dx ; y' = m12 x + m22 y + dy (QTransform).
"""
import base64
import dataclasses
import io
import math
from dataclasses import dataclass
from collections.abc import Sequence

import cv2
import numpy as np
from PIL import Image

from laser_studio.core.constants import ORIGIN_BOTTOM_LEFT
from laser_studio.gcode.raster import GRAYSCALE_ALGO, image_overscan_margin, image_scan_angle, raster_image_gcode
from laser_studio.gcode.scan_frame import rotate_to_scan
from laser_studio.image.dithering import THRESHOLD, apply_error_diffusion, apply_settings

MASK_LEVEL = 128            # alpha au moins égal : dans la pièce
MAX_OUTPUT_PIXELS = 40_000_000
EPSILON = 1e-6


class RasterObjectError(ValueError):
    """Image d'objet raster illisible ou trop grande."""


# -- image <-> texte (enregistrement du projet)

def encode_image(gray: np.ndarray, alpha: np.ndarray | None = None) -> str:
    """PNG (mode « LA ») en base64 de l'image `gray` (uint8) et de son masque `alpha` (255 = dans la pièce)."""
    gray = np.asarray(gray, dtype=np.uint8)
    if gray.ndim != 2 or gray.size == 0:
        raise RasterObjectError("image vide ou non plane")
    if alpha is None:
        alpha = np.full(gray.shape, 255, np.uint8)
    alpha = np.asarray(alpha, dtype=np.uint8)
    if alpha.shape != gray.shape:
        raise RasterObjectError("masque et image de tailles différentes")
    image = Image.fromarray(np.dstack([gray, alpha]), "LA")
    buffer = io.BytesIO()
    # Peu compressé : 5 fois plus rapide, pour un projet à peine plus gros (photo de 12 Mpx : 9,8 Mo au lieu de 8,8).
    image.save(buffer, format="PNG", compress_level=2)
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def decode_image(text: str) -> tuple[np.ndarray, np.ndarray]:
    """(gris, masque) uint8 d'une image enregistrée par encode_image."""
    try:
        image = Image.open(io.BytesIO(base64.b64decode(text))).convert("LA")
    except Exception as e:
        raise RasterObjectError(f"image illisible : {e}") from e
    both = np.asarray(image, dtype=np.uint8)
    return both[:, :, 0].copy(), both[:, :, 1].copy()


# -- un objet raster, à sa place

@dataclass
class RasterItem:
    """Image à graver : pixels, taille (mm) avant placement et transformation vers le plateau."""
    gray: np.ndarray
    alpha: np.ndarray
    w_mm: float
    h_mm: float
    affine: tuple[float, float, float, float, float, float] = (1.0, 0.0, 0.0, -1.0, 0.0, 0.0)
    algo: str = ""                  # tramage propre à l'objet ; "" : le dernier choisi
    name: str = ""
    lines_mm: float = 0.0           # résolution propre à l'objet (lignes/mm) ; 0 : celle du job
    as_is: bool = False             # image déjà tramée : rééchantillonnée sans lissage, pour garder chaque point


def _corners(item: RasterItem):
    m11, m12, m21, m22, dx, dy = item.affine
    pts = []
    for lx, ly in ((0.0, -item.h_mm), (item.w_mm, -item.h_mm), (item.w_mm, 0.0), (0.0, 0.0)):
        pts.append((m11 * lx + m21 * ly + dx, m12 * lx + m22 * ly + dy))
    return pts


def item_bounds(item: RasterItem) -> tuple[float, float, float, float]:
    """(x0, y0, x1, y1) en mm sur le plateau, cadre de l'image (une fois pivotée)."""
    pts = _corners(item)
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def resample(item: RasterItem, pitch_mm: float, smooth: bool = True):
    """Image et masque rééchantillonnés sur une grille alignée sur les axes du plateau, au pas `pitch_mm`.

    Renvoie (gris, masque, x0, y0, largeur mm, hauteur mm) : (x0, y0) est le coin bas-gauche de la grille. Hors de
    l'image : blanc (255) et masque 0."""
    if pitch_mm <= 0:
        raise RasterObjectError("pas de gravure nul")
    h_px, w_px = item.gray.shape
    x_min, y_min, x_max, y_max = item_bounds(item)
    out_w = max(1, int(math.ceil((x_max - x_min) / pitch_mm - EPSILON)))
    out_h = max(1, int(math.ceil((y_max - y_min) / pitch_mm - EPSILON)))
    if out_w * out_h > MAX_OUTPUT_PIXELS:
        raise RasterObjectError(f"image trop grande : {out_w} x {out_h} points")
    m11, m12, m21, m22, dx, dy = item.affine
    sx, sy = item.w_mm / w_px, item.h_mm / h_px
    # pixel (c, r) de l'image (r vers le bas) -> plateau : x = a00 c + a01 r + bx, y = a10 c + a11 r + by
    a00, a01 = m11 * sx, m21 * sy
    a10, a11 = m12 * sx, m22 * sy
    bx, by = m21 * -item.h_mm + dx, m22 * -item.h_mm + dy
    # grille de sortie : coin haut-gauche (x_min, y_top), lignes vers le bas ; on aligne le BAS de la grille sur
    # y_min pour qu'elle contienne tout l'objet.
    y_top = y_min + out_h * pitch_mm
    lin = np.array([[a00, a01], [-a10, -a11]], dtype=np.float64) / pitch_mm
    shift = np.array([(bx - x_min) / pitch_mm, (y_top - by) / pitch_mm], dtype=np.float64)
    # indices de pixels = coordonnées de coin moins 0,5
    t = lin @ np.array([0.5, 0.5]) + shift - 0.5
    matrix = np.hstack([lin, t.reshape(2, 1)])
    interp = cv2.INTER_LINEAR if smooth else cv2.INTER_NEAREST
    src = item.gray
    # Réduction forte : lisser d'abord pour ne pas faire de crénelage (pas de sortie plus grand que le pixel).
    scale_down = min(pitch_mm / max(sx, 1e-9), pitch_mm / max(sy, 1e-9))
    if smooth and scale_down > 1.5:
        factor = 1.0 / scale_down
        small_w, small_h = max(1, int(round(w_px * factor))), max(1, int(round(h_px * factor)))
        src = cv2.resize(src, (small_w, small_h), interpolation=cv2.INTER_AREA)
        alpha_src = cv2.resize(item.alpha, (small_w, small_h), interpolation=cv2.INTER_AREA)
        # la matrice est exprimée en pixels de l'image d'origine : on la recompose avec la mise à l'échelle
        full = np.vstack([matrix, [0.0, 0.0, 1.0]])
        # pixel_centres petits -> grands : x_big = (x_small + 0.5) / s - 0.5
        to_big = np.array([[w_px / small_w, 0.0, 0.5 * w_px / small_w - 0.5],
                           [0.0, h_px / small_h, 0.5 * h_px / small_h - 0.5], [0.0, 0.0, 1.0]])
        matrix = (full @ to_big)[:2]
    else:
        alpha_src = item.alpha
    gray = cv2.warpAffine(src, matrix, (out_w, out_h), flags=interp, borderMode=cv2.BORDER_CONSTANT,
                          borderValue=255)
    alpha = cv2.warpAffine(alpha_src, matrix, (out_w, out_h), flags=cv2.INTER_LINEAR,
                           borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    return gray, alpha, x_min, y_min, out_w * pitch_mm, out_h * pitch_mm


def render_item(item: RasterItem, lines_mm: float, algo: str, scan_angle: float = 0.0):
    """Image prête à graver (0 = brûlé), à la résolution `lines_mm` lignes/mm et au tramage `algo`.

    Renvoie (tableau uint8, x_mm, y_mm, largeur mm, hauteur mm) : (x_mm, y_mm) est le coin bas-gauche.

    `scan_angle` (degrés, balayage incliné) : l'image et son masque sont d'abord mis sur la toile du repère de
    balayage (gcode.scan_frame.rotate_to_scan), PUIS tramés : tramer avant de tourner ferait du moiré. Le
    tableau est alors celui de la toile, et (x_mm, y_mm, largeur, hauteur) son rectangle dans ce repère ;
    render_item_canvas donne en plus le repère qui la ramène à la machine."""
    return render_item_canvas(item, lines_mm, algo, scan_angle)[0]


def render_item_canvas(item: RasterItem, lines_mm: float, algo: str, scan_angle: float = 0.0):
    """Comme render_item, mais renvoie (le même 5-uplet, frame) ; frame est le ScanFrame de la toile
    (None sans balayage incliné), dans le repère des objets."""
    pitch = 1.0 / max(item.lines_mm or lines_mm, 0.1)
    use = item.algo or algo
    gray, alpha, x0, y0, w_mm, h_mm = resample(item, pitch, smooth=not item.as_is)
    frame = None
    if scan_angle:
        ox, oy, ow, oh = x0, y0, w_mm, h_mm
        gray, frame, x0, y0, w_mm, h_mm = rotate_to_scan(gray, scan_angle, ox, oy, ow, oh, nearest=False, fill=255)
        alpha = rotate_to_scan(alpha, scan_angle, ox, oy, ow, oh, nearest=False, fill=0)[0]
    inside = alpha >= MASK_LEVEL
    gray = np.where(inside, gray, 255).astype(np.float32)
    if use == GRAYSCALE_ALGO:
        out = gray.astype(np.uint8)
    elif use == THRESHOLD:
        out = np.where(gray > 128, 255, 0).astype(np.uint8)
    else:
        out = apply_error_diffusion(gray, use or "Floyd-Steinberg")
    out[~inside] = 255                      # la tramée ne déborde pas de la pièce
    return (out, x0, y0, w_mm, h_mm), frame


def swept_row_lengths(arr: np.ndarray, w_mm: float) -> np.ndarray:
    """Longueur (mm) balayée par chaque ligne de `arr` (0 = brûlé) large de `w_mm`, comme à la génération : du
    premier au dernier pixel gravé ; les lignes vides sont sautées (absentes du résultat)."""
    burned = np.asarray(arr) < 255
    swept = burned.any(axis=1)
    first = burned.argmax(axis=1)
    last = burned.shape[1] - 1 - burned[:, ::-1].argmax(axis=1)
    return ((last + 1 - first) * (w_mm / max(burned.shape[1], 1)))[swept]


# -- G-Code

def raster_objects_gcode(items: Sequence[RasterItem], params, progress=None):
    """G-Code de la gravure de chaque image. `params` : JobParams du job (réglages de gravure d'image, origine) ;
    les coordonnées des objets sont relatives à l'origine des calques vectoriels (params.vector_origin()).

    Renvoie (lignes, durée en secondes, puissances % des tracés gravés)."""
    lines: list[str] = []
    seconds = 0.0
    samples: list[float] = []
    base_x, base_y = params.vector_origin()
    lines_mm = float(getattr(params, "lines_mm", 10.0) or 10.0)
    total = max(len(items), 1)
    angle = image_scan_angle(params)
    for index, item in enumerate(items):
        (arr, x0, y0, w_mm, h_mm), frame = render_item_canvas(item, lines_mm, params.algo, angle)
        if not (arr < 255).any():
            continue
        gray_mode = (item.algo or params.algo) == GRAYSCALE_ALGO
        own = dataclasses.replace(
            params, width_mm=w_mm, height_mm=h_mm, origin_pos=ORIGIN_BOTTOM_LEFT, offset_x=0.0, offset_y=0.0,
            algo=GRAYSCALE_ALGO if gray_mode else "")
        # image_origin ajoute la distance de surbalayage à offset_x : on la retire pour que le premier point
        # tombe pile sur x0.
        margin_x, margin_y = image_overscan_margin(own)
        own = dataclasses.replace(own, offset_x=base_x + x0 - margin_x, offset_y=base_y + y0 - margin_y)
        # Balayage incliné : la toile (déjà tramée dans le repère de balayage) et son repère, en coordonnées
        # du plateau ; raster_image_gcode ne tourne pas l'image une seconde fois.
        canvas = None
        if frame is not None:
            canvas = (dataclasses.replace(frame, cx=base_x + frame.cx, cy=base_y + frame.cy),
                      base_x + x0, base_y + y0, w_mm, h_mm)
        lines.append(f"; image liée à sa pièce{(' : ' + item.name) if item.name else ''}")
        if getattr(params, "image_air", False):
            lines.append("M8 ; air assist")
        part, part_seconds, part_samples = raster_image_gcode(
            arr, own, canvas=canvas,
            progress=progress and (lambda pct, _i=index: progress(int((_i + pct / 70) / total * 100))))
        lines.extend(part)
        if getattr(params, "image_air", False):
            lines.append("M9")
        seconds += part_seconds
        samples.extend(part_samples)
    return lines, seconds, samples


def raster_extent(items: Sequence[RasterItem], params):
    """(x_min, y_min, x_max, y_max) sur le plateau de toutes les images, ou None s'il n'y en a pas : sert aux
    contrôles de débordement."""
    if not items:
        return None
    base_x, base_y = params.vector_origin()
    boxes = [item_bounds(i) for i in items]
    return (base_x + min(b[0] for b in boxes), base_y + min(b[1] for b in boxes),
            base_x + max(b[2] for b in boxes), base_y + max(b[3] for b in boxes))


def preview_bgra(gray: np.ndarray, alpha: np.ndarray, color_rgb=(217, 140, 63), max_side: int = 700,
                 settings=None, px_per_mm: float = 10.0, algo: str = "", material=None) -> np.ndarray:
    """Aperçu de l'image sur le canevas : tableau uint8 (hauteur, largeur, 4) en B, G, R, A (QImage ARGB32), où ce
    qui brûle (sombre, dans la pièce) a la couleur `color_rgb` et le reste est transparent, quel que soit le fond.
    Réduit à `max_side` points au plus, puis avec ses réglages photo `settings` (image.dithering.apply_settings ;
    `px_per_mm` : résolution de `gray`) et tramé à cette taille par `algo` ("" : tons seulement).
    `material` (preset de gcode.preview.PREVIEW_MATERIALS : `material_rgb`, `burn_rgb`) : l'image est alors
    dessinée comme la matière gravée (fond de la matière, trait de brûlure par-dessus), opaque là où l'image l'est ;
    sans lui, seul ce qui brûle est dessiné, dans `color_rgb`."""
    h, w = gray.shape
    scale = min(1.0, max_side / float(max(h, w)))
    if scale < 1.0:
        size = (max(1, int(round(w * scale))), max(1, int(round(h * scale))))
        gray = cv2.resize(gray, size, interpolation=cv2.INTER_AREA)
        alpha = cv2.resize(alpha, size, interpolation=cv2.INTER_AREA)
    gray = apply_settings(gray, settings, px_per_mm * scale)
    if (settings or {}).get("as_is"):
        algo = THRESHOLD
    if algo == THRESHOLD:
        gray = np.where(gray > 128, 255, 0).astype(np.uint8)
    elif algo and algo != GRAYSCALE_ALGO:
        gray = apply_error_diffusion(gray.astype(np.float32), algo)
    burn = (255.0 - gray.astype(np.float32)) / 255.0 * (alpha.astype(np.float32) / 255.0)
    out = np.empty(gray.shape + (4,), np.uint8)
    if material is not None:
        base = np.array(material["material_rgb"], np.float32)
        burnt = np.array(material["burn_rgb"], np.float32)
        tone = (255.0 - gray.astype(np.float32)) / 255.0                          # 1 : brûlé à fond
        rgb = base + (burnt - base) * np.clip(tone, 0.0, 1.0)[..., None]          # R, G, B
        out[..., :3] = np.clip(rgb[..., ::-1], 0, 255).astype(np.uint8)       # B, G, R
        out[..., 3] = alpha
        return out
    out[..., 0], out[..., 1], out[..., 2] = color_rgb[2], color_rgb[1], color_rgb[0]
    out[..., 3] = np.clip(burn * 230.0, 0, 255).astype(np.uint8)
    return out
