"""Images raster à poser sur le dessus d'une plaque dans l'aperçu 3D (porte-clés, dessous de verre) : sans Qt.

Chaque fonction rend (image « L » en niveaux de gris, x, y, largeur, hauteur) : le coin bas-gauche de l'image est en
(x, y) dans le repère des contours de la pièce, et elle mesure largeur x hauteur mm. Blanc = pas de gravure."""
from typing import Optional, Tuple

from PIL import Image

MAX_SIDE_PX = 1600                    # assez net pour l'aperçu, léger à dessiner

Texture = Tuple[Image.Image, float, float, float, float]


def _flatten_gray(path: str) -> Image.Image:
    img = Image.open(path)
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        img = img.convert("RGBA")
        img = Image.alpha_composite(Image.new("RGBA", img.size, (255, 255, 255, 255)), img)
    return img.convert("L")


def _limited(image: Image.Image) -> Image.Image:
    longest = max(image.size)
    if longest <= MAX_SIDE_PX:
        return image
    k = MAX_SIDE_PX / longest
    return image.resize((max(1, round(image.width * k)), max(1, round(image.height * k))), Image.Resampling.LANCZOS)


def keychain_texture(result) -> Optional[Texture]:
    """Porte-clés gravé en raster : l'image recadrée sur `crop_px` (zone qui déborde : complétée de blanc),
    dans son cadre `image_box`. None si le porte-clés n'est pas en raster."""
    box = getattr(result, "image_box", None)
    path = getattr(result, "image_path", "")
    if getattr(result, "engrave", "") != "raster" or not box or not path:
        return None
    try:
        image = _flatten_gray(path)
    except Exception:  # noqa: BLE001  image illisible : pas de texture, l'erreur sortira à l'import
        return None
    left, top, right, bottom = getattr(result, "crop_px", (0, 0, 0, 0))
    if right - left >= 1 and bottom - top >= 1:
        sheet = Image.new("L", (right - left, bottom - top), 255)
        sheet.paste(image, (-left, -top))
        image = sheet
    return _limited(image), float(box[0]), float(box[1]), float(box[2]), float(box[3])


def coaster_texture(piece) -> Optional[Texture]:
    """Dessous de verre gravé en raster : la pièce entière, comme la gravure (`compose_piece_raster`)."""
    if getattr(piece, "engrave", "") != "raster":
        return None
    from laser_studio.vector.coaster_image import compose_piece_raster, piece_origin
    try:
        composed = compose_piece_raster(piece)
    except Exception:  # noqa: BLE001
        return None
    if composed is None:
        return None
    image, width, height = composed
    x0, y0 = piece_origin(piece)
    return _limited(image), x0, y0, float(width), float(height)
