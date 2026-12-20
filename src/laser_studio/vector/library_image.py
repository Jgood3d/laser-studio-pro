"""Images à graver d'un modèle de la bibliothèque.

Un modèle peut réserver une zone pour une image : une forme portant l'attribut `data-image="Nom"` (voir
svg_import.find_image_slots). La fiche demande un fichier pour chaque zone et laisse cadrer l'image (la faire
glisser, zoomer) ; à l'import, la partie cadrée est mise à la taille de la zone, en niveaux de gris, et limitée à
la forme de la zone : hors de la forme, rien n'est gravé. Elle arrive dans l'éditeur comme une image gravée
ordinaire (RasterObject), dont on règle ensuite le tramage et les tons.
"""
import math
from typing import NamedTuple

import numpy as np
from PIL import Image, ImageOps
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
    """Image choisie pour une zone, et son cadrage : `zoom` (voir MIN_ZOOM), `cx` et `cy` le point de l'image
    (0 à 1, de gauche à droite et de haut en bas) placé au centre de la zone."""
    path: str
    zoom: float = 1.0
    cx: float = 0.5
    cy: float = 0.5


def open_image(path):
    """Image du fichier `path` en niveaux de gris (PIL, « L »), tournée comme l'indique le fichier ; une image
    transparente est posée sur du blanc. SvgImportError si elle est illisible."""
    from laser_studio.image.size import open_grayscale_image   # PIL et numpy : au premier import d'une image

    try:
        picture, _dpi = open_grayscale_image(path)
    except Exception as e:
        raise SvgImportError(f"{path} : {e}") from e
    return picture.convert("L")


def as_choice(value):
    """ImageChoice d'une valeur de `images` : un nom de fichier seul (cadrage par défaut) ou déjà un ImageChoice."""
    return value if isinstance(value, ImageChoice) else ImageChoice(str(value))


def crop_window(width, height, aspect, zoom=1.0, cx=0.5, cy=0.5):
    """Partie d'une image de `width` x `height` pixels que montre une zone de proportions `aspect` (largeur /
    hauteur) : (gauche, haut, largeur, hauteur) en pixels de l'image, réels. Au zoom 1, la zone est couverte par
    l'image, centrée sur (cx, cy) sans sortir de l'image. Plus on zoome, plus la fenêtre est petite. Moins de 1,
    elle dépasse l'image (marges blanches). Le centre reste dans l'image."""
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
    """Partie cadrée de `source` (PIL, niveaux de gris), mise à `size` pixels ; blanc là où le cadrage dépasse
    l'image."""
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
    """Image `choice` (ImageChoice, ou un nom de fichier) dans la zone `slot_path` (QPainterPath en mm, repère de
    l'éditeur, Y vers le haut) : RasterObject sur le calque `layer_id`, tramage `algo` (« » : le dernier choisi).
    SvgImportError si l'image est illisible."""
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
    """Images de `images` ({zone: fichier ou ImageChoice}) dans les zones image du modèle `path` : [RasterObject].
    Une zone sans fichier reste vide ; un fichier pour une zone qui n'existe pas (option changée) est ignoré."""
    flip = QTransform(1, 0, 0, -1, 0, bed_h_mm)            # repère du document (Y vers le bas) -> éditeur
    result = []
    for slot in find_image_slots(path, variants):
        choice = (images or {}).get(slot.key)
        if choice:
            result.append(slot_raster(flip.map(slot.path), choice, layer_id, algo))
    return result
