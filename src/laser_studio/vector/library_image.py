"""Images à graver d'un modèle de la bibliothèque.

Un modèle peut réserver une zone pour une image : une forme portant l'attribut `data-image="Nom"` (voir
svg_import.find_image_slots). La fiche demande un fichier pour chaque zone ; à l'import, l'image est recadrée pour
remplir la zone (comme un fond « cover »), en niveaux de gris, et limitée à la forme de la zone : hors de la
forme, rien n'est gravé. Elle arrive dans l'éditeur comme une image gravée ordinaire (RasterObject), dont on
règle ensuite le tramage et les tons.
"""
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


def slot_raster(slot_path, image_path, layer_id, algo=""):
    """Image `image_path` dans la zone `slot_path` (QPainterPath en mm, repère de l'éditeur, Y vers le haut) :
    RasterObject sur le calque `layer_id`, tramage `algo` (« » : le dernier choisi). SvgImportError si l'image
    est illisible."""
    from laser_studio.image.size import open_grayscale_image   # PIL et numpy : au premier import d'une image

    box = slot_path.boundingRect()
    if box.width() <= 0 or box.height() <= 0:
        raise SvgImportError("zone image vide")
    try:
        source, _dpi = open_grayscale_image(image_path)
    except Exception as e:
        raise SvgImportError(f"{image_path} : {e}") from e
    scale = min(IMAGE_PX_PER_MM, MAX_IMAGE_PX / max(box.width(), box.height()))
    size = (max(1, round(box.width() * scale)), max(1, round(box.height() * scale)))
    gray = np.array(ImageOps.fit(source.convert("L"), size, Image.Resampling.LANCZOS))
    contours = [[(p.x(), p.y()) for p in polygon] for polygon in slot_path.toSubpathPolygons(QTransform())]
    mask = piece_mask(contours, (box.left(), box.top(), box.width(), box.height()), size)
    gray[mask == 0] = 255
    raster = RasterObject(width_mm=box.width(), height_mm=box.height(), x_mm=box.left(), y_mm=box.top(),
                          layer_id=layer_id, algo=algo, name=image_path.replace("\\", "/").rsplit("/", 1)[-1])
    raster.set_image(gray, mask)
    # Calé sur la zone, comme l'éditeur place une image : par la boîte du résultat (le repère local d'une image
    # a son origine dans un coin).
    placed = raster.world_path().boundingRect()
    raster.x_mm += box.left() - placed.left()
    raster.y_mm += box.top() - placed.top()
    return raster


def slot_rasters(path, variants, images, layer_id, bed_h_mm, algo=""):
    """Images de `images` ({zone: fichier}) dans les zones image du modèle `path` : [RasterObject]. Une zone sans
    fichier reste vide ; un fichier pour une zone qui n'existe pas (option changée) est ignoré."""
    flip = QTransform(1, 0, 0, -1, 0, bed_h_mm)            # repère du document (Y vers le bas) -> éditeur
    result = []
    for slot in find_image_slots(path, variants):
        file = (images or {}).get(slot.key)
        if file:
            result.append(slot_raster(flip.map(slot.path), file, layer_id, algo))
    return result
