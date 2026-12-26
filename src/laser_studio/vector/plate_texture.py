"""Raster images to lay on top of a plate in the 3D preview, without Qt: keychain here, coaster through
`image.coaster_texture` of its plugin (which reuses `limit_size`).

Each function returns (grayscale "L" image, x, y, width, height): the bottom left corner of the image is at (x,
y) in the coordinates of the part contours, and it measures width x height mm. White = no engraving.
"""

from PIL import Image

MAX_SIDE_PX = 1600                    # sharp enough for the preview, light to draw

Texture = tuple[Image.Image, float, float, float, float]


def _flatten_gray(path: str) -> Image.Image:
    img = Image.open(path)
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        img = img.convert("RGBA")
        img = Image.alpha_composite(Image.new("RGBA", img.size, (255, 255, 255, 255)), img)
    return img.convert("L")


def limit_size(image: Image.Image) -> Image.Image:
    """Image reduced if its long side exceeds MAX_SIDE_PX.

    Args:
        image: PIL image.

    Returns:
        The image, reduced if needed.
    """
    longest = max(image.size)
    if longest <= MAX_SIDE_PX:
        return image
    k = MAX_SIDE_PX / longest
    return image.resize((max(1, round(image.width * k)), max(1, round(image.height * k))), Image.Resampling.LANCZOS)


def keychain_texture(result) -> Texture | None:
    """Keychain engraved in raster: the image cropped to `crop_px` (area going beyond: filled with white), in its
    `image_box` frame. None if the keychain is not in raster.

    Args:
        result: `KeychainResult`.

    Returns:
        (image, x, y, width, height), or None.
    """
    box = getattr(result, "image_box", None)
    path = getattr(result, "image_path", "")
    if getattr(result, "engrave", "") != "raster" or not box or not path:
        return None
    try:
        image = _flatten_gray(path)
    except Exception:  # noqa: BLE001  unreadable image: no texture, the error will show at import
        return None
    left, top, right, bottom = getattr(result, "crop_px", (0, 0, 0, 0))
    if right - left >= 1 and bottom - top >= 1:
        sheet = Image.new("L", (right - left, bottom - top), 255)
        sheet.paste(image, (-left, -top))
        image = sheet
    return limit_size(image), float(box[0]), float(box[1]), float(box[2]), float(box[3])
