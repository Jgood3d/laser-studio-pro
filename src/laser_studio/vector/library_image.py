"""Images to engrave of a library model.

A model may reserve an area for an image: a shape carrying the `data-image="Name"` attribute (see
svg_import.find_image_slots). The sheet asks for a file for each area and lets the image be framed (drag it,
zoom); on import, the framed part is scaled to the size of the area, in grayscale, and limited to the shape of
the area: outside the shape, nothing is engraved. It arrives in the editor as an ordinary engraved image
(RasterObject), whose dithering and tones are then set.
"""
import math
from typing import NamedTuple

import numpy as np
from PIL import Image
from PyQt6.QtGui import QTransform

from laser_studio.models.vector_objects import RasterObject
from laser_studio.vector.image_masks import piece_mask
from laser_studio.vector.svg_import import SvgImportError, find_image_slots

# Résolution de l'image gravée (pixels par mm) : 0,1 mm, celle d'un laser à diode ordinaire. Plafonnée par la taille
# de la zone pour qu'une grande zone ne produise pas une image démesurée.
IMAGE_PX_PER_MM = 10.0
MAX_IMAGE_PX = 2400
# Zoom du cadrage : 1 remplit la zone (l'image la couvre juste) ; moins de 1, l'image entière tient dans la zone
# avec des marges blanches (non gravées) ; plus de 1, on voit une partie de l'image, agrandie.
MIN_ZOOM = 0.5
MAX_ZOOM = 8.0


class ImageChoice(NamedTuple):
    """Image chosen for an area, and its framing: `zoom` (see MIN_ZOOM), `cx` and `cy` the point of the image (0 to
    1, left to right and top to bottom) placed at the centre of the area.
    """
    path: str
    zoom: float = 1.0
    cx: float = 0.5
    cy: float = 0.5


def open_image(path):
    """Image of the file `path` in grayscale (PIL, "L"), rotated as the file indicates; a transparent image is laid
    on white. SvgImportError if it is unreadable.

    Args:
        path: image file.

    Returns:
        The "L" image.

    Raises:
        SvgImportError: unreadable file.
    """
    from laser_studio.image.size import open_grayscale_image   # PIL et numpy : au premier import d'une image

    try:
        picture, _dpi = open_grayscale_image(path)
    except Exception as e:
        raise SvgImportError(f"{path} : {e}") from e
    return picture.convert("L")


def as_choice(value):
    """ImageChoice of a value of `images`: a file name alone (default framing) or already an ImageChoice.

    Args:
        value: `ImageChoice` or file name.

    Returns:
        An `ImageChoice`.
    """
    return value if isinstance(value, ImageChoice) else ImageChoice(str(value))


def crop_window(width, height, aspect, zoom=1.0, cx=0.5, cy=0.5):
    """Part of a `width` x `height` pixel image shown by an area of proportions `aspect` (width / height): (left,
    top, width, height) in image pixels, real numbers. At zoom 1, the area is covered by the image, centred on
    (cx, cy) without leaving the image. The more you zoom, the smaller the window. Below 1, it goes beyond the
    image (white margins). The centre stays inside the image.

    Args:
        width: image width in pixels.
        height: image height.
        aspect: width / height of the area.
        zoom: zoom factor.
        cx: horizontal centre, 0 to 1.
        cy: vertical centre, 0 to 1.

    Returns:
        (left, top, width, height) in pixels.
    """
    zoom = min(MAX_ZOOM, max(MIN_ZOOM, float(zoom)))
    if width / height > aspect:
        win_h = float(height)
        win_w = win_h * aspect
    else:
        win_w = float(width)
        win_h = win_w / aspect
    win_w, win_h = win_w / zoom, win_h / zoom

    def place(center, size, total):
        center = min(1.0, max(0.0, float(center))) * total
        start = center - size / 2
        if size <= total:                       # la fenêtre tient dans l'image : elle n'en sort pas
            start = min(max(start, 0.0), total - size)
        return start

    return place(cx, win_w, width), place(cy, win_h, height), win_w, win_h


def _framed(source, size, zoom, cx, cy):
    """Framed part of `source` (PIL, grayscale), scaled to `size` pixels; white where the framing goes beyond the
    image.

    Args:
        source: grayscale image.
        size: (width, height) in pixels.
        zoom: zoom factor.
        cx: horizontal centre.
        cy: vertical centre.

    Returns:
        The framed image.
    """
    width, height = source.size
    left, top, win_w, win_h = crop_window(width, height, size[0] / size[1], zoom, cx, cy)
    canvas = Image.new("L", size, 255)
    sx, sy = size[0] / win_w, size[1] / win_h
    x0, y0 = max(0, math.floor(left)), max(0, math.floor(top))
    x1, y1 = min(width, math.ceil(left + win_w)), min(height, math.ceil(top + win_h))
    if x1 <= x0 or y1 <= y0:
        return canvas
    part = source.crop((x0, y0, x1, y1)).resize(
        (max(1, round((x1 - x0) * sx)), max(1, round((y1 - y0) * sy))), Image.Resampling.LANCZOS)
    canvas.paste(part, (round((x0 - left) * sx), round((y0 - top) * sy)))
    return canvas


def slot_raster(slot_path, choice, layer_id, algo=""):
    """Image `choice` (ImageChoice, or a file name) in the area `slot_path` (QPainterPath in mm, editor coordinates,
    Y upwards): RasterObject on layer `layer_id`, dithering `algo` ("": the last one chosen). SvgImportError if
    the image is unreadable.

    Args:
        slot_path: area in mm.
        choice: `ImageChoice` or file name.
        layer_id: layer of the image.
        algo: dithering, "" for the last one chosen.

    Returns:
        The `RasterObject`.

    Raises:
        SvgImportError: empty area or unreadable image.
    """
    choice = as_choice(choice)
    box = slot_path.boundingRect()
    if box.width() <= 0 or box.height() <= 0:
        raise SvgImportError("zone image vide")
    source = open_image(choice.path)
    scale = min(IMAGE_PX_PER_MM, MAX_IMAGE_PX / max(box.width(), box.height()))
    size = (max(1, round(box.width() * scale)), max(1, round(box.height() * scale)))
    gray = np.array(_framed(source, size, choice.zoom, choice.cx, choice.cy))
    contours = [[(p.x(), p.y()) for p in polygon] for polygon in slot_path.toSubpathPolygons(QTransform())]
    mask = piece_mask(contours, (box.left(), box.top(), box.width(), box.height()), size)
    gray[mask == 0] = 255
    raster = RasterObject(width_mm=box.width(), height_mm=box.height(), x_mm=box.left(), y_mm=box.top(),
                          layer_id=layer_id, algo=algo, name=choice.path.replace("\\", "/").rsplit("/", 1)[-1])
    raster.set_image(gray, mask)
    # Calé sur la zone, comme l'éditeur place une image : par la boîte du résultat (le repère local d'une image
    # a son origine dans un coin).
    placed = raster.world_path().boundingRect()
    raster.x_mm += box.left() - placed.left()
    raster.y_mm += box.top() - placed.top()
    return raster


def slot_rasters(path, variants, images, layer_id, bed_h_mm, algo=""):
    """Images of `images` ({area: file or ImageChoice}) in the image areas of model `path`: [RasterObject]. An area
    without file stays empty; a file for an area that does not exist (option changed) is ignored.

    Args:
        path: model file.
        variants: chosen options of the model.
        images: {area key: file or `ImageChoice`}.
        layer_id: layer of the images.
        bed_h_mm: bed height in mm.
        algo: dithering.

    Returns:
        The `RasterObject` list.
    """
    flip = QTransform(1, 0, 0, -1, 0, bed_h_mm)            # repère du document (Y vers le bas) -> éditeur
    result = []
    for slot in find_image_slots(path, variants):
        choice = (images or {}).get(slot.key)
        if choice:
            result.append(slot_raster(flip.map(slot.path), choice, layer_id, algo))
    return result
