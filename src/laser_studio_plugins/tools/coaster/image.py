"""Dessous de verre à partir d'une image : forme + bordure fixes, image gravée à l'intérieur.

Réutilise la vectorisation de l'onglet PNG → SVG et `image_masks.piece_mask` pour la gravure, mais la découpe
reste celle de coaster_generator (cercle / carré arrondi + bordure + trou).

Deux façons de graver l'image (`ImageCoasterParams.engrave`) :
  - « vector » : l'image est vectorisée (remplissage) ; les tracés sont rognés par la découpe, comme le raster ;
  - « raster » : `image_box` + `image_path` servent au contrôleur pour « Graver une image » ;
  - « none »   : forme et texte seulement.
"""
from __future__ import annotations

import math
import os
from collections import OrderedDict
from dataclasses import dataclass, field

from .generator import (
    CoasterError,
    CoasterParams,
    CoasterResult,
    _hole_polygon,
    _layout_warnings,
    _outer_polygon,
    _path_to_polygons_qt,
    _points_in_polygon,
    _poly_to_path,
    _text_contours,
    _validate,
)

Point = tuple[float, float]
Polygon = list[Point]

ENGRAVE_MODES = ("vector", "raster", "none")
IMAGE_MARGIN_MM = 1.5            # marge entre l'image « tout garder dedans » et le bord de la découpe
VECTOR_REF_HEIGHT_MM = 100.0     # hauteur de référence de la vectorisation : le zoom ne la refait pas
VECTOR_CACHE_MAX = 8

_VECTOR_CACHE: OrderedDict[tuple, tuple] = OrderedDict()


@dataclass
class ImageCoasterParams:
    image_path: str = ""
    # hauteur de l'image dans la pièce (mm) — zoom : plus grand = plus zoomé / plus gros
    height_mm: float = 40.0
    engrave: str = "raster"  # vector | raster | none
    offset_x_mm: float = 0.0
    offset_y_mm: float = 0.0
    # False (défaut) : taille libre, la découpe rogne le surplus. True : réduit pour tout garder dedans.
    fit_inside: bool = False
    brightness: int = 0               # luminosité de la gravure (−100…+100), comme ImageSettings
    contrast: int = 0                 # contraste de la gravure (−100…+100)
    vectorize: object | None = None


@dataclass
class ImageCoasterGeometry:
    art_contours: list[Polygon]
    image_box: tuple[float, float, float, float]
    crop_px: tuple[int, int, int, int]
    image_path: str
    engrave: str
    warnings: list[str] = field(default_factory=list)


def _validate_image(p: ImageCoasterParams) -> None:
    if not p.image_path:
        raise CoasterError("no_image")
    if p.engrave not in ENGRAVE_MODES:
        raise CoasterError("image_engrave", value=p.engrave)
    if not (5.0 <= p.height_mm <= 140.0):
        raise CoasterError("image_height", value=p.height_mm)
    if not (-80.0 <= p.offset_x_mm <= 80.0 and -80.0 <= p.offset_y_mm <= 80.0):
        raise CoasterError("offset", value=max(abs(p.offset_x_mm), abs(p.offset_y_mm)))
    if not (-100 <= int(p.brightness) <= 100):
        raise CoasterError("brightness", value=p.brightness)
    if not (-100 <= int(p.contrast) <= 100):
        raise CoasterError("contrast", value=p.contrast)


# ----------------------------------------------------------------------------------------------------------------
# Zone utile (« tout garder dedans »)
# ----------------------------------------------------------------------------------------------------------------
def _inside_shape(shape: str, half: float, radius: float, x: float, y: float) -> bool:
    """(x, y), mesuré depuis le centre, est dans la forme : cercle de rayon `half`, ou carré de demi-côté `half`
    dont les coins ont le rayon `radius`."""
    if shape == "circle":
        return math.hypot(x, y) <= half
    ax, ay = abs(x), abs(y)
    if ax > half or ay > half:
        return False
    inner = half - radius
    if ax <= inner or ay <= inner:
        return True
    return math.hypot(ax - inner, ay - inner) <= radius


def _fit_scale(shape: str, half: float, radius: float, w: float, h: float, off_x: float, off_y: float) -> float:
    """Plus grand facteur (<= 1) qui garde les quatre coins de la boîte w × h, décalée de (off_x, off_y), dans la
    forme. Les formes sont convexes : les coins suffisent."""
    def fits(scale: float) -> bool:
        hw, hh = scale * w / 2.0, scale * h / 2.0
        return all(
            _inside_shape(shape, half, radius, off_x + sx * hw, off_y + sy * hh)
            for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)
        )

    if fits(1.0):
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(40):
        mid = (lo + hi) / 2.0
        if fits(mid):
            lo = mid
        else:
            hi = mid
    return lo


def _usable_shape(params: CoasterParams) -> tuple[float, float]:
    """(demi-côté ou rayon, rayon d'angle) de la zone où l'image peut tenir : la forme, moins la bordure et une
    marge. Avec une bordure décorative, on prend son creux le plus profond (cas le plus serré)."""
    border = float(params.border_depth_mm) if params.border != "smooth" else 0.0
    half_full = params.size_mm / 2.0
    half = max(half_full - border - IMAGE_MARGIN_MM, params.size_mm * 0.175)
    radius = 0.0
    if params.shape == "rounded_square":
        radius = max(min(params.corner_mm, half_full - border) - IMAGE_MARGIN_MM, 0.0)
        radius = min(radius, half)
    return half, radius


# ----------------------------------------------------------------------------------------------------------------
# Vectorisation
# ----------------------------------------------------------------------------------------------------------------
def _vector_polygons(path: str, settings, warnings: list[str], brightness: int = 0, contrast: int = 0):
    """Tracés fermés de l'image vectorisée, en mm (Y vers le bas), à la hauteur VECTOR_REF_HEIGHT_MM, avec la taille
    (largeur, hauteur) de l'image dans ce repère. Résultat gardé en cache : bouger ou zoomer l'image ne vectorise pas
    de nouveau. Renvoie None en cas d'échec (l'avertissement est dans `warnings`)."""
    try:
        from PIL import Image
        import numpy as np
        from laser_studio.plugin_api import dithering
        apply_tone = dithering.apply_tone
        from laser_studio.plugin_api import vectorize
        ConversionSettings, convert_image_to_svg = vectorize.ConversionSettings, vectorize.convert_image_to_svg
        from laser_studio.plugin_api import image_masks
        svg_closed_polygons = image_masks.svg_closed_polygons
    except Exception as e:
        warnings.append(f"vectorize_unavailable:{e}")
        return None

    base = settings if isinstance(settings, ConversionSettings) else ConversionSettings()
    if getattr(base, "centerline", False):       # les lignes ouvertes ne se gravent pas en remplissage
        warnings.append("centerline_ignored")
    s = ConversionSettings(**{**base.__dict__, "mode": "bw", "render_mode": "fill", "centerline": False,
                              "output_height_mm": VECTOR_REF_HEIGHT_MM, "output_width_mm": None,
                              "keep_aspect_ratio": True})
    brightness, contrast = int(brightness or 0), int(contrast or 0)
    try:
        stat = os.stat(path)
        key = (os.path.abspath(path), stat.st_mtime_ns, stat.st_size, repr(s), brightness, contrast)
    except OSError as e:
        warnings.append(f"vectorize_failed:{e}")
        return None
    cached = _VECTOR_CACHE.get(key)
    if cached is not None:
        _VECTOR_CACHE.move_to_end(key)
        return cached

    try:
        image = Image.open(path).convert("RGBA")
        # Comme le raster : le transparent est du blanc (il ne brûle pas), pas du noir
        flat = Image.alpha_composite(Image.new("RGBA", image.size, (255, 255, 255, 255)), image)
        flat = apply_tone(flat, brightness, contrast)
        result = convert_image_to_svg(np.array(flat), s)
        polygons = svg_closed_polygons(result.svg_text)
        value = (polygons, float(result.output_width_mm), float(result.output_height_mm))
    except Exception as e:
        warnings.append(f"vectorize_failed:{e}")
        return None
    _VECTOR_CACHE[key] = value
    while len(_VECTOR_CACHE) > VECTOR_CACHE_MAX:
        _VECTOR_CACHE.popitem(last=False)
    return value


def _clip_art(art: list[Polygon], outer: Polygon, hole: Polygon | None, hole_r: float):
    """Rogne la gravure vectorielle par la découpe (contour extérieur moins le trou) : ce qui dépasse ne doit pas
    être gravé hors de la pièce. Renvoie (tracés, avertissements)."""
    if not art:
        return art, []
    points = [p for poly in art for p in poly]
    inside = bool(_points_in_polygon(points, outer).all())
    if inside and hole:
        hx = sum(x for x, _ in hole) / len(hole)
        hy = sum(y for _, y in hole) / len(hole)
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        dx = max(min(xs) - hx, 0.0, hx - max(xs))
        dy = max(min(ys) - hy, 0.0, hy - max(ys))
        inside = math.hypot(dx, dy) > hole_r      # la gravure n'approche pas du trou
    if inside:
        return art, []
    try:
        from laser_studio.plugin_api import boolean_ops
        INTERSECTION, combine = boolean_ops.INTERSECTION, boolean_ops.combine
        from PyQt6.QtGui import QPainterPath

        def region(polys):
            path = QPainterPath()
            for poly in polys:
                path.addPath(_poly_to_path(poly))
            return path

        clipped = combine([region([outer] + ([hole] if hole else [])), region(art)], INTERSECTION)
        return _path_to_polygons_qt(clipped), []
    except Exception:  # découpage Qt impossible : dessin gardé entier, signalé à l'utilisateur
        return art, ["art_outside"]


# ----------------------------------------------------------------------------------------------------------------
# Géométrie de l'image
# ----------------------------------------------------------------------------------------------------------------
def _image_art(
    params: CoasterParams,
    img: ImageCoasterParams,
    outer: Polygon | None = None,
    hole: Polygon | None = None,
) -> ImageCoasterGeometry:
    """Gravure vectorielle et cadre raster de l'image, centrés dans le dessous de verre (repère non décalé)."""
    _validate_image(img)
    warnings: list[str] = []

    try:
        from PIL import Image
        with Image.open(img.image_path) as probe:
            iw, ih = probe.size
    except Exception as e:
        raise CoasterError("image_unreadable", error=str(e)) from e
    if ih < 2 or iw < 2:
        raise CoasterError("image_unreadable", error="image trop petite")

    # Taille libre (zoom). La découpe rogne ce qui dépasse — l'aperçu fait pareil.
    box_h = float(img.height_mm)
    box_w = box_h * (iw / float(ih))

    # Option : garder l'image entière dans la forme (cercle compris), décalage inclus
    if img.fit_inside:
        half, radius = _usable_shape(params)
        scale = _fit_scale(params.shape, half, radius, box_w, box_h, img.offset_x_mm, img.offset_y_mm)
        if scale < 0.05 or not _inside_shape(params.shape, half, radius, img.offset_x_mm, img.offset_y_mm):
            warnings.append("fit_inside_offset")
            scale = max(scale, 0.05)
        box_w *= scale
        box_h *= scale

    cx = cy = params.size_mm / 2.0
    x0 = cx - box_w / 2.0 + img.offset_x_mm
    y0 = cy - box_h / 2.0 + img.offset_y_mm
    image_box = (x0, y0, box_w, box_h)
    crop_px = (0, 0, iw, ih)

    art: list[Polygon] = []
    if img.engrave == "vector":
        vec = _vector_polygons(img.image_path, img.vectorize, warnings,
                              brightness=img.brightness, contrast=img.contrast)
        if vec is not None:
            polygons, out_w, out_h = vec
            # Échelle uniforme (l'image garde ses proportions), repère de l'image → boîte ; Y vers le haut
            sx = box_w / max(out_w, 1e-9)
            sy = box_h / max(out_h, 1e-9)
            for poly in polygons:
                mapped = [(x0 + x * sx, y0 + box_h - y * sy) for x, y in poly]
                if len(mapped) >= 3:
                    art.append(mapped)
            if outer is not None:
                art, clip_warnings = _clip_art(art, outer, hole, params.hole_d / 2.0)
                warnings.extend(clip_warnings)
    # raster : image_box + image_path servent au contrôleur pour « Graver une image » ; none : pas de gravure d'image

    return ImageCoasterGeometry(
        art_contours=art,
        image_box=image_box,
        crop_px=crop_px,
        image_path=img.image_path,
        engrave=img.engrave,
        warnings=warnings,
    )


def build_image_coaster(
    params: CoasterParams,
    family: str = "Sans Serif",
    bold: bool = True,
    italic: bool = False,
) -> CoasterResult:
    """Forme + bordure + trou + texte + gravure image."""
    _validate(params)
    img = params.image
    if img is None:
        raise CoasterError("no_image")
    if not isinstance(img, ImageCoasterParams):
        # duck-typing from dialog
        img = ImageCoasterParams(
            image_path=getattr(img, "image_path", ""),
            height_mm=float(getattr(img, "height_mm", 40.0) or 40.0),
            engrave=getattr(img, "engrave", "raster"),
            offset_x_mm=float(getattr(img, "offset_x_mm", 0.0)),
            offset_y_mm=float(getattr(img, "offset_y_mm", 0.0)),
            fit_inside=bool(getattr(img, "fit_inside", False)),
            brightness=int(getattr(img, "brightness", 0) or 0),
            contrast=int(getattr(img, "contrast", 0) or 0),
            vectorize=getattr(img, "vectorize", None),
        )

    outer = _outer_polygon(params)
    hole = _hole_polygon(params)
    xs = [p[0] for p in outer]
    ys = [p[1] for p in outer]
    min_x, min_y = min(xs), min(ys)
    max_x, max_y = max(xs), max(ys)

    def shift(poly: Polygon) -> Polygon:
        return [(x - min_x, y - min_y) for x, y in poly]

    def shift_box(box):
        x, y, w, h = box
        return (x - min_x, y - min_y, w, h)

    base = [shift(outer)]
    if hole:
        base.append(shift(hole))

    text_params = CoasterParams(
        shape=params.shape,
        size_mm=params.size_mm,
        corner_mm=params.corner_mm,
        border="smooth",
        hole=params.hole,
        hole_d=params.hole_d,
        text=params.text,
        text_height_mm=params.text_height_mm,
        letter_spacing=params.letter_spacing,
        text_offset_x_mm=params.text_offset_x_mm,
        text_offset_y_mm=params.text_offset_y_mm,
        text_rotation_deg=params.text_rotation_deg,
    )
    text_raw = _text_contours(text_params, family, bold, italic)
    warnings = _layout_warnings(params, outer, hole, text_raw)

    geo = _image_art(params, img, outer, hole)
    warnings.extend(w for w in geo.warnings if w not in warnings)

    result = CoasterResult(
        base_contours=base,
        text_contours=[shift(p) for p in text_raw],
        width=max_x - min_x,
        height=max_y - min_y,
        art_contours=[shift(p) for p in geo.art_contours],
        image_box=shift_box(geo.image_box),
        crop_px=geo.crop_px,
        image_path=geo.image_path,
        engrave=geo.engrave,
        warnings=warnings,
    )
    result.brightness = int(img.brightness)
    result.contrast = int(img.contrast)
    return result


# ----------------------------------------------------------------------------------------------------------------
# Raster d'une pièce
# ----------------------------------------------------------------------------------------------------------------
def piece_origin(result) -> tuple[float, float]:
    """Coin bas-gauche de la découpe d'une pièce : (0, 0) pour un dessous seul, la position dans la grille pour
    une pièce d'un lot."""
    base = getattr(result, "base_contours", None) or []
    xs = [x for poly in base for x, _ in poly]
    ys = [y for poly in base for _, y in poly]
    return (min(xs), min(ys)) if xs else (0.0, 0.0)


def compose_piece_raster(result, ppm: float = 0.0):
    """Image en niveaux de gris, taille pièce : logo dans image_box, hors découpe blanc.
    Même logique que le placement raster → aperçu = gravure. Marche aussi pour une pièce d'un lot (hors de
    l'origine) : tout est ramené au coin de la pièce, voir `piece_origin`.

    Résolution : celle de l'image dans sa boîte, bornée comme la planche (MIN_PPM..MAX_PPM, MAX_PIXELS).
    Renvoie (PIL.Image mode L, width_mm, height_mm) ou None."""
    import numpy as np
    from PIL import Image

    from . import sheet

    path = getattr(result, "image_path", "") or ""
    box = getattr(result, "image_box", None)
    if not path or not box:
        return None
    try:
        from laser_studio.plugin_api import image_masks
        piece_mask = image_masks.piece_mask
    except Exception:  # module de silhouette indisponible : pas de masque, image en rectangle
        return None

    w_mm = float(getattr(result, "width", 0) or 0)
    h_mm = float(getattr(result, "height", 0) or 0)
    if w_mm < 1e-3 or h_mm < 1e-3:
        return None
    try:
        src = sheet.flatten_gray(path)           # transparent = blanc, comme la planche
    except Exception:  # image illisible : pas de composition raster
        return None
    bright = int(getattr(result, "brightness", 0) or 0)
    contrast = int(getattr(result, "contrast", 0) or 0)
    if bright or contrast:
        from laser_studio.plugin_api import dithering
        apply_tone = dithering.apply_tone
        src = apply_tone(src, bright, contrast)

    mx, my = piece_origin(result)
    box_x, box_y, box_w, box_h = box
    box_x, box_y = box_x - mx, box_y - my
    contours = [[(x - mx, y - my) for x, y in poly] for poly in (getattr(result, "base_contours", None) or [])]

    # ppm : viser la densité de l'image dans sa boîte, dans les limites de la planche
    density = 0.0
    try:
        left, _top, right, _bottom = getattr(result, "crop_px", (0, 0, 0, 0))
        if right - left > 1 and box_w > 1e-6:
            density = (right - left) / box_w
    except Exception:  # recadrage absent ou invalide : densité par défaut
        pass
    target = ppm if ppm > 0 else (density or sheet.MAX_PPM)
    ppm = max(sheet.MIN_PPM, min(sheet.MAX_PPM, target))
    ppm = min(ppm, math.sqrt(sheet.MAX_PIXELS / (w_mm * h_mm)))

    W = max(1, int(round(w_mm * ppm)))
    H = max(1, int(round(h_mm * ppm)))
    canvas = np.full((H, W), 255, dtype=np.uint8)

    dest_w = max(1, int(round(box_w * ppm)))
    dest_h = max(1, int(round(box_h * ppm)))
    logo_arr = np.array(src.resize((dest_w, dest_h), Image.Resampling.LANCZOS))
    # Y-up monde → Y-down pixels (bas-gauche box)
    px = int(round(box_x * ppm))
    py = int(round((h_mm - box_y - box_h) * ppm))
    x0, y0 = max(px, 0), max(py, 0)
    x1, y1 = min(px + dest_w, W), min(py + dest_h, H)
    if x1 > x0 and y1 > y0:
        sx0, sy0 = x0 - px, y0 - py
        canvas[y0:y1, x0:x1] = logo_arr[sy0:sy0 + (y1 - y0), sx0:sx0 + (x1 - x0)]

    mask = piece_mask(contours, (0.0, 0.0, w_mm, h_mm), (W, H))
    canvas[mask == 0] = 255
    return Image.fromarray(canvas, "L"), w_mm, h_mm


def coaster_texture(piece):
    """Dessous de verre gravé en raster : la pièce entière, comme la gravure (`compose_piece_raster`)."""
    if getattr(piece, "engrave", "") != "raster":
        return None
    from laser_studio.plugin_api import plate_texture   # PIL : au premier aperçu 3D
    try:
        composed = compose_piece_raster(piece)
    except Exception:  # noqa: BLE001
        return None
    if composed is None:
        return None
    image, width, height = composed
    x0, y0 = piece_origin(piece)
    return plate_texture.limit_size(image), x0, y0, float(width), float(height)
