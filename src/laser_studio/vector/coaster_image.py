"""Dessous de verre à partir d'une image : forme + bordure fixes, image gravée à l'intérieur.

Réutilise les masques / vectorisation de keychain_image pour la gravure, mais la découpe
reste celle de coaster_generator (cercle / carré arrondi + bordure + trou).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from laser_studio.vector.coaster_generator import (
    BORDERS,
    HOLE_POSITIONS,
    SHAPES,
    SIZE_MAX_MM,
    SIZE_MIN_MM,
    CoasterError,
    CoasterParams,
    CoasterResult,
    _outer_polygon,
    _hole_polygon,
    _text_contours,
    _validate,
)

Point = Tuple[float, float]
Polygon = List[Point]

ENGRAVE_MODES = ("vector", "raster", "none")
MASK_SOURCES = ("auto", "ai", "ai_text")
PX_PER_MM = 20.0


@dataclass
class ImageCoasterParams:
    image_path: str = ""
    # hauteur de l'image dans la pièce (mm) — zoom : plus grand = plus zoomé / plus gros
    height_mm: float = 40.0
    fill: float = 0.0  # legacy ; si > 0, converti en hauteur relative
    engrave: str = "vector"  # vector | raster | none
    invert: bool = False
    mask_source: str = "auto"
    threshold: int = 0
    smooth_mm: float = 0.0
    offset_x_mm: float = 0.0
    offset_y_mm: float = 0.0
    # False (défaut) : taille libre, la découpe rogne le surplus. True : réduit pour tout garder dedans.
    fit_inside: bool = False
    vectorize: Optional[object] = None


@dataclass
class ImageCoasterGeometry:
    art_contours: List[Polygon]
    image_box: Tuple[float, float, float, float]
    crop_px: Tuple[int, int, int, int]
    image_path: str
    engrave: str
    warnings: List[str] = field(default_factory=list)


def _validate_image(p: ImageCoasterParams) -> None:
    if not p.image_path:
        raise CoasterError("no_image")
    if p.engrave not in ENGRAVE_MODES:
        raise CoasterError("image_engrave", value=p.engrave)
    if p.mask_source not in MASK_SOURCES:
        raise CoasterError("mask_source", value=p.mask_source)
    if p.fill > 0 and not (0.15 <= p.fill <= 0.98):
        raise CoasterError("fill", value=p.fill)
    if p.height_mm > 0 and not (5.0 <= p.height_mm <= 140.0):
        raise CoasterError("image_height", value=p.height_mm)
    if not (0 <= p.threshold <= 254):
        raise CoasterError("threshold", value=p.threshold)
    if not (0.0 <= p.smooth_mm <= 10.0):
        raise CoasterError("smooth", value=p.smooth_mm)
    if not (-80.0 <= p.offset_x_mm <= 80.0 and -80.0 <= p.offset_y_mm <= 80.0):
        raise CoasterError("offset", value=max(abs(p.offset_x_mm), abs(p.offset_y_mm)))


def _image_art(params: CoasterParams, img: ImageCoasterParams) -> ImageCoasterGeometry:
    """Gravure vectorielle et cadre raster de l'image, centrés dans le dessous de verre."""
    _validate_image(img)
    warnings: List[str] = []

    try:
        from PIL import Image
        import numpy as np
    except ImportError as e:
        raise CoasterError("image_unreadable", error=str(e)) from e

    try:
        rgba = np.array(Image.open(img.image_path).convert("RGBA"))
    except Exception as e:
        raise CoasterError("image_unreadable", error=str(e)) from e

    ih, iw = rgba.shape[:2]
    if ih < 2 or iw < 2:
        raise CoasterError("image_unreadable", error="image trop petite")

    # Taille libre (zoom). La découpe rogne ce qui dépasse — l'aperçu doit faire pareil.
    border = float(params.border_depth_mm) if params.border != "smooth" else 0.0
    margin = 1.5
    usable = max(params.size_mm - 2.0 * (border + margin), params.size_mm * 0.35)

    if img.height_mm > 0:
        box_h = float(img.height_mm)
        box_w = box_h * (iw / float(ih))
    else:
        target = usable * (img.fill if img.fill > 0 else 0.75)
        if iw >= ih:
            box_w, box_h = target, target * ih / float(iw)
        else:
            box_h, box_w = target, target * iw / float(ih)

    # Option : forcer l'image entièrement dans la zone utile
    if getattr(img, "fit_inside", False):
        if box_w > usable:
            box_h *= usable / box_w
            box_w = usable
        if box_h > usable:
            box_w *= usable / box_h
            box_h = usable

    cx = cy = params.size_mm / 2.0
    x0 = cx - box_w / 2.0 + img.offset_x_mm
    y0 = cy - box_h / 2.0 + img.offset_y_mm

    if getattr(img, "fit_inside", False):
        half = params.size_mm / 2.0
        lim = usable / 2.0
        u0, u1 = half - lim, half + lim
        x0 = min(max(x0, u0), u1 - box_w)
        y0 = min(max(y0, u0), u1 - box_h)

    image_box = (x0, y0, box_w, box_h)
    crop_px = (0, 0, iw, ih)

    art: List[Polygon] = []
    if img.engrave == "vector":
        try:
            from laser_studio.image.vectorize import ConversionSettings, convert_image_to_svg
            from laser_studio.vector.keychain_image import svg_closed_polygons
        except Exception as e:
            warnings.append(f"vectorize_unavailable:{e}")
        else:
            s = img.vectorize if isinstance(img.vectorize, ConversionSettings) else ConversionSettings()
            if getattr(s, "centerline", False):
                warnings.append("centerline_ignored")
                s = ConversionSettings(
                    **{k: getattr(s, k) for k in dir(s) if not k.startswith("_") and k != "centerline"},
                ) if False else s
            try:
                svg = convert_image_to_svg(img.image_path, s)
                polys = svg_closed_polygons(svg)
            except Exception as e:
                warnings.append(f"vectorize_failed:{e}")
                polys = []
            # SVG from vectorize is Y-down in image pixel space scaled to mm of image
            # Map to image_box (Y-up)
            if polys:
                all_x = [x for poly in polys for x, _ in poly]
                all_y = [y for poly in polys for _, y in poly]
                minx, maxx = min(all_x), max(all_x)
                miny, maxy = min(all_y), max(all_y)
                bw = max(maxx - minx, 1e-6)
                bh = max(maxy - miny, 1e-6)
                sx, sy = box_w / bw, box_h / bh
                for poly in polys:
                    mapped = []
                    for x, y in poly:
                        mx = x0 + (x - minx) * sx
                        # flip Y: SVG y down → world y up
                        my = y0 + box_h - (y - miny) * sy
                        mapped.append((mx, my))
                    if len(mapped) >= 3:
                        art.append(mapped)
    elif img.engrave == "raster":
        pass  # image_box + path used by controller to place « Graver une image »
    # engrave none: no art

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
            height_mm=float(getattr(img, "height_mm", 0.0) or 0.0),
            fill=float(getattr(img, "fill", 0.0) or 0.0),
            engrave=getattr(img, "engrave", "vector"),
            invert=bool(getattr(img, "invert", False)),
            mask_source=getattr(img, "mask_source", "auto"),
            threshold=int(getattr(img, "threshold", 0)),
            smooth_mm=float(getattr(img, "smooth_mm", 0.0)),
            offset_x_mm=float(getattr(img, "offset_x_mm", 0.0)),
            offset_y_mm=float(getattr(img, "offset_y_mm", 0.0)),
            fit_inside=bool(getattr(img, "fit_inside", False)),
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
        text=params.text,
        text_height_mm=params.text_height_mm,
        letter_spacing=params.letter_spacing,
        text_offset_x_mm=getattr(params, "text_offset_x_mm", 0.0),
        text_offset_y_mm=getattr(params, "text_offset_y_mm", 0.0),
        text_rotation_deg=getattr(params, "text_rotation_deg", 0.0),
    )
    text = [shift(p) for p in _text_contours(text_params, family, bold, italic)]

    geo = _image_art(params, img)
    art = [shift(p) for p in geo.art_contours]
    image_box = shift_box(geo.image_box)

    return CoasterResult(
        base_contours=base,
        text_contours=text,
        width=max_x - min_x,
        height=max_y - min_y,
        art_contours=art,
        image_box=image_box,
        crop_px=geo.crop_px,
        image_path=geo.image_path,
        engrave=geo.engrave,
        warnings=geo.warnings,
    )


def compose_piece_raster(result, ppm: float = 20.0):
    """Image grayscale taille pièce : logo dans image_box, hors découpe blanc.
    Même logique que le placement raster → aperçu = gravure.
    Renvoie (PIL.Image mode L, width_mm, height_mm) ou None.
    """
    import math
    from typing import Any

    import numpy as np
    from PIL import Image

    path = getattr(result, "image_path", "") or ""
    box = getattr(result, "image_box", None)
    if not path or not box:
        return None
    try:
        from laser_studio.vector.keychain_image import piece_mask
    except Exception:
        return None

    box_x, box_y, box_w, box_h = box
    w_mm = float(getattr(result, "width", 0) or 0)
    h_mm = float(getattr(result, "height", 0) or 0)
    if w_mm < 1e-3 or h_mm < 1e-3:
        return None
    try:
        src = Image.open(path).convert("L")
    except Exception:
        return None

    # ppm : viser la densité crop si dispo
    try:
        left, top, right, bottom = getattr(result, "crop_px", (0, 0, 0, 0))
        if right - left > 1 and box_w > 1e-6:
            ppm = max(ppm, (right - left) / box_w)
    except Exception:
        pass

    W = max(1, int(round(w_mm * ppm)))
    H = max(1, int(round(h_mm * ppm)))
    sheet = np.full((H, W), 255, dtype=np.uint8)

    dest_w = max(1, int(round(box_w * ppm)))
    dest_h = max(1, int(round(box_h * ppm)))
    logo = src.resize((dest_w, dest_h), Image.Resampling.LANCZOS)
    logo_arr = np.array(logo)
    # Y-up monde → Y-down pixels (bas-gauche box)
    px = int(round(box_x * ppm))
    py = int(round((h_mm - box_y - box_h) * ppm))
    x0, y0 = max(px, 0), max(py, 0)
    x1, y1 = min(px + dest_w, W), min(py + dest_h, H)
    if x1 > x0 and y1 > y0:
        sx0, sy0 = x0 - px, y0 - py
        sheet[y0:y1, x0:x1] = logo_arr[sy0:sy0 + (y1 - y0), sx0:sx0 + (x1 - x0)]

    full_box = (0.0, 0.0, w_mm, h_mm)
    mask = piece_mask(list(getattr(result, "base_contours", None) or []), full_box, (W, H))
    sheet[mask == 0] = 255
    return Image.fromarray(sheet, "L"), w_mm, h_mm
