"""Coaster from an image: fixed shape + border, image engraved inside.

Reuses the vectorization of the PNG → SVG tab and `image_masks.piece_mask` for the engraving, but the cut remains
that of coaster_generator (circle / rounded square + border + hole).

Two ways to engrave the image (`ImageCoasterParams.engrave`):
  - "vector": the image is vectorized (fill); the paths are clipped by the cut, like the raster;
  - "raster": `image_box` + `image_path` are used to place the image on the canvas (build.py);
  - "none": shape and text only.
"""
from __future__ import annotations

import math
import os
from collections import OrderedDict
from dataclasses import dataclass, field

from .generator import (
    NEAR_CUT_MM,
    CoasterError,
    CoasterParams,
    CoasterResult,
    _edge_distance,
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
IMAGE_HEIGHT_MIN_MM = 5.0        # bornes du champ et de la validation
IMAGE_HEIGHT_MAX_MM = 140.0
OFFSET_MAX_MM = 80.0

_VECTOR_CACHE: OrderedDict[tuple, tuple] = OrderedDict()


@dataclass
class ImageCoasterParams:
    """Parameters of the image of a coaster."""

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
    """Geometry of the engraved image: vector paths, raster box and crop."""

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
    if not (IMAGE_HEIGHT_MIN_MM <= p.height_mm <= IMAGE_HEIGHT_MAX_MM):
        raise CoasterError("image_height", value=p.height_mm, min=IMAGE_HEIGHT_MIN_MM, max=IMAGE_HEIGHT_MAX_MM)
    if not (-OFFSET_MAX_MM <= p.offset_x_mm <= OFFSET_MAX_MM and -OFFSET_MAX_MM <= p.offset_y_mm <= OFFSET_MAX_MM):
        raise CoasterError("offset", value=max(abs(p.offset_x_mm), abs(p.offset_y_mm)), max=OFFSET_MAX_MM)
    if not (-100 <= int(p.brightness) <= 100):
        raise CoasterError("brightness", value=p.brightness, min=-100, max=100)
    if not (-100 <= int(p.contrast) <= 100):
        raise CoasterError("contrast", value=p.contrast, min=-100, max=100)


# ----------------------------------------------------------------------------------------------------------------
# Zone utile (« tout garder dedans »)
# ----------------------------------------------------------------------------------------------------------------
def _inside_shape(shape: str, half: float, radius: float, x: float, y: float) -> bool:
    """(x, y), measured from the centre, is in the shape: circle of radius `half`, or square of half side `half`
    whose corners have the radius `radius`.

    Args:
        shape: "circle" or "rounded_square".
        half: radius or half side in mm.
        radius: corner radius in mm.
        x: X from the centre in mm.
        y: Y from the centre in mm.

    Returns:
        True if the point is inside, edge included.
    """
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
    """Largest factor (<= 1) which keeps the four corners of the w × h box, offset by (off_x, off_y), in the shape.
    The shapes are convex: the corners are enough.

    Args:
        shape: "circle" or "rounded_square".
        half: radius or half side in mm.
        radius: corner radius in mm.
        w: box width in mm.
        h: box height in mm.
        off_x: X of the box centre from the shape centre in mm.
        off_y: Y of the box centre from the shape centre in mm.

    Returns:
        The factor, between 0 and 1.
    """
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
    """(half side or radius, corner radius) of the zone where the image can fit: the shape, minus the border and a
    margin. With a decorative border, its deepest hollow is taken (tightest case).

    Args:
        params: `CoasterParams`.

    Returns:
        The pair (radius or half side, corner radius) in mm.
    """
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
    """Closed paths of the vectorized image, in mm (Y down), at the height VECTOR_REF_HEIGHT_MM, with the size
    (width, height) of the image in this reference. Result cached: moving or zooming the image does not vectorize
    again. Returns None on failure (the warning is in `warnings`).

    Args:
        path: image file.
        settings: `ConversionSettings`; anything else takes the defaults.
        warnings: list the warning codes are appended to.
        brightness: brightness correction.
        contrast: contrast correction.

    Returns:
        The tuple (closed polygons, width in mm, height in mm), or None on failure.
    """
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
    """Clip the vector engraving to NEAR_CUT_MM inside the cut (outer contour minus the hole): nothing is engraved
    outside the part, nor up to the edge. Returns (paths, warnings).

    Args:
        art: vector engraving contours in mm.
        outer: outer contour of the part.
        hole: hole contour, or None.
        hole_r: hole radius in mm.

    Returns:
        The pair (contours, warning codes).
    """
    if not art:
        return art, []
    points = [p for poly in art for p in poly]
    inside = bool(_points_in_polygon(points, outer).all()) and \
        bool((_edge_distance(points[:: max(1, len(points) // 3000)], outer) >= NEAR_CUT_MM).all())
    if inside and hole:
        hx = sum(x for x, _ in hole) / len(hole)
        hy = sum(y for _, y in hole) / len(hole)
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        dx = max(min(xs) - hx, 0.0, hx - max(xs))
        dy = max(min(ys) - hy, 0.0, hy - max(ys))
        inside = math.hypot(dx, dy) > hole_r + NEAR_CUT_MM      # la gravure n'approche pas du trou
    if inside:
        return art, []
    try:
        from laser_studio.plugin_api import boolean_ops
        from PyQt6.QtGui import QPainterPath, QPainterPathStroker

        def region(polys):
            path = QPainterPath()
            for poly in polys:
                path.addPath(_poly_to_path(poly))
            return path

        cuts = [outer] + ([hole] if hole else [])
        stroker = QPainterPathStroker()
        stroker.setWidth(2.0 * (NEAR_CUT_MM + 0.05))      # 0,05 mm : le contour du trait est aplati en segments
        band = stroker.createStroke(region(cuts)).simplified()       # NEAR_CUT_MM de part et d'autre des découpes
        inner = boolean_ops.combine([region(cuts), band], boolean_ops.DIFFERENCE, curves=False)
        clipped = boolean_ops.combine([inner, region(art)], boolean_ops.INTERSECTION)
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
    """Vector engraving and raster box of the image, centred in the coaster (reference not offset)."""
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
    # raster : image_box + image_path servent à poser l'image sur le canevas ; none : pas de gravure d'image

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
    """Shape + border + hole + text + image engraving.

    Args:
        params: `CoasterParams` whose `image` is set.
        family: font family.
        bold: bold text.
        italic: italic text.

    Returns:
        The `CoasterResult`, bottom left corner at (0, 0).

    Raises:
        CoasterError: invalid parameters, or no image.
    """
    _validate(params)
    img = params.image
    if img is None:
        raise CoasterError("no_image")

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

    text_raw, text_height = _text_contours(params, family, bold, italic, outer)
    warnings = _layout_warnings(params, outer, hole, text_raw, text_height, family, bold, italic)

    geo = _image_art(params, img, outer, hole)
    warnings.extend(w for w in geo.warnings if w not in warnings)

    return CoasterResult(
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
        brightness=int(img.brightness),
        contrast=int(img.contrast),
    )


# ----------------------------------------------------------------------------------------------------------------
# Raster d'une pièce
# ----------------------------------------------------------------------------------------------------------------
def piece_origin(result) -> tuple[float, float]:
    """Bottom left corner of the cut of a part: (0, 0) for a single coaster, the position in the grid for a part of
    a batch.

    Args:
        result: `CoasterResult` of a part.

    Returns:
        The pair (x, y) in mm, (0, 0) without contour.
    """
    base = getattr(result, "base_contours", None) or []
    xs = [x for poly in base for x, _ in poly]
    ys = [y for poly in base for _, y in poly]
    return (min(xs), min(ys)) if xs else (0.0, 0.0)


def compose_piece_raster(result, ppm: float = 0.0):
    """Grayscale image, part size: logo in image_box, white outside the cut. Same logic as the raster placement →
    preview = engraving. Also works for a part of a batch (away from the origin): everything is brought to the
    corner of the part, see `piece_origin`.

    Resolution: that of the image in its box, bounded like the board (MIN_PPM..MAX_PPM, MAX_PIXELS). Returns
    (PIL.Image mode L, width_mm, height_mm) or None.

    Args:
        result: `CoasterResult` with `image_path` and `image_box`.
        ppm: pixels per mm, 0 for that of the image.

    Returns:
        The tuple (`PIL.Image`, width in mm, height in mm), or None without image or if it cannot be
        composed.
    """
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
    """Coaster engraved as raster: the whole part, like the engraving (`compose_piece_raster`).

    Args:
        piece: `CoasterResult` of a part.

    Returns:
        The tuple (image, x, y, width, height), position and size in mm, or None if it is not engraved
        as raster.
    """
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
