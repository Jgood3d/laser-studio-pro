"""Images of the library models.

- render_artwork: preview of the part as it will come out of the machine, drawn from what will be imported
  (vector.svg_tree_import): the material (light wood) inside the cuts, transparent holes, engraving in dark brown
  (burn), texts in their font;
- on_background: the same, readable on a dark theme when there is no material (simple drawings to engrave);
- render_svg: the SVG file itself ("SVG file" tab);
- details_preview: preview of the sheet, with its size and number of parts (computed in a separate thread);
- thumbnail / stored_thumbnail: thumbnail of the grid (the photo for an assembly which asks for it), kept in
  memory and on disk, preloaded at startup. Computed outside the lock: the lock only protects the dictionary, and
  a thumbnail already in progress in another thread is waited for by this thread only, never by the interface
  (which only reads `stored_thumbnail`).
"""
import hashlib
import os
import threading

from PyQt6.QtCore import QByteArray, QRectF, Qt
from PyQt6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen, QTransform
from PyQt6.QtSvg import QSvgRenderer

from laser_studio.plugin_api import svg_import, svg_tree_import, user_data_dir

ROLE_CUT, ROLE_ENGRAVE, ROLE_MARK, SvgImportError = (svg_import.ROLE_CUT, svg_import.ROLE_ENGRAVE,
                                                     svg_import.ROLE_MARK, svg_import.SvgImportError)
import_library_svg = svg_tree_import.import_library_svg

# Maximum size (px) of computed thumbnails: beyond it, useless for the grid.
THUMBNAIL_MAX = 480

# Computed thumbnails: (file, modification date) -> QImage.
_THUMBNAILS = {}
_THUMBNAILS_LOCK = threading.Lock()
_DONE = threading.Condition(_THUMBNAILS_LOCK)
_IN_PROGRESS = set()            # keys of the thumbnails being computed (in a thread)

# Thumbnails kept on disk, from one launch to the next: one PNG file per model, named after its path, date
# and size. To change when the thumbnail drawing changes, so they are recomputed.
THUMBNAIL_CACHE_VERSION = 3
THUMBNAIL_CACHE_DIRNAME = "library-thumbnails"

# Preview colours: light plywood, burnt engraving, cut edge.
MATERIAL_COLOR = QColor("#dcb88a")
BURN_COLOR = QColor("#4a2c18")
EDGE_COLOR = QColor("#8a5a32")
# Engraving alone (no cut, so no material) on a dark background, where the burn colour would not be seen.
LIGHT_INK_COLOR = QColor("#ece3d6")
# Mark left in the image of an engraving alone (QImage.text, kept by the PNG of the thumbnail).
BARE_KEY = "bare"
# Marking (engraved outline): line width, in mm.
MARK_WIDTH_MM = 0.3


def render_svg(svg_data, max_px):
    """Image of the SVG (path or bytes), in a square of `max_px` pixels at most, proportions kept, on a white
    background. Null image if unreadable.

    Args:
        svg_data: file path, or SVG content as bytes.
        max_px: side of the square in px.

    Returns:
        The `QImage`, null if unreadable.
    """
    renderer = QSvgRenderer(QByteArray(svg_data)) if isinstance(svg_data, (bytes, bytearray)) \
        else QSvgRenderer(svg_data)
    if not renderer.isValid():
        return QImage()
    size = renderer.defaultSize()
    w, h = max(size.width(), 1), max(size.height(), 1)
    scale = max_px / max(w, h)
    image = QImage(max(1, round(w * scale)), max(1, round(h * scale)), QImage.Format.Format_ARGB32)
    image.fill(QColor("white"))
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    renderer.render(painter, QRectF(0, 0, image.width(), image.height()))
    painter.end()
    return image


def _leaves(objects):
    for obj in objects:
        children = getattr(obj, "children", None)
        if children and not obj.is_boolean():
            yield from _leaves(children)
        else:
            yield obj


def _burn_image(raster):
    """What an image burns (RasterObject): the colour of the engraving, the more opaque as the gray is dark, and
    nothing outside the zone (mask). Preview without the dithering settings.

    Args:
        raster: `RasterObject`.

    Returns:
        The ARGB `QImage`.
    """
    import numpy as np

    gray, alpha = raster.cropped_arrays()
    height, width = gray.shape
    data = np.empty((height, width, 4), np.uint8)
    data[..., 0], data[..., 1], data[..., 2] = BURN_COLOR.blue(), BURN_COLOR.green(), BURN_COLOR.red()
    data[..., 3] = ((255 - gray.astype(np.uint16)) * alpha.astype(np.uint16) // 255).astype(np.uint8)
    return QImage(data.tobytes(), width, height, width * 4, QImage.Format.Format_ARGB32).copy()


def render_artwork(objects, max_px, margin_px=4):
    """Preview of the part on a transparent background, in a square of `max_px` pixels at most. `objects`: import of
    import_library_svg in which the layer of each object is its role (the rest is not drawn). Without cut, there
    is no material: the engraving alone, to be shown through `on_background`. Null image if the drawing is empty.

    Args:
        objects: imported objects, their `layer_id` being their role.
        max_px: side of the square in px.
        margin_px: free border in px.

    Returns:
        The `QImage`, null if there is nothing to draw.
    """
    paths = {ROLE_CUT: [], ROLE_ENGRAVE: [], ROLE_MARK: []}
    rasters = []
    bounds = None
    for obj in _leaves(objects):
        if obj.layer_id not in paths:
            continue
        path = obj.world_path()
        if obj.kind == "raster":
            rasters.append((obj, path.boundingRect()))     # image: drawn separately, not as a path
        else:
            paths[obj.layer_id].append(path)
        rect = path.boundingRect()
        bounds = rect if bounds is None else bounds.united(rect)
    if bounds is None or bounds.width() <= 0 or bounds.height() <= 0:
        return QImage()
    scale = (max_px - 2 * margin_px) / max(bounds.width(), bounds.height())
    width = round(bounds.width() * scale) + 2 * margin_px
    height = round(bounds.height() * scale) + 2 * margin_px
    # Editor frame (mm, Y upwards) -> pixels (Y downwards).
    view = QTransform(scale, 0, 0, -scale, margin_px - bounds.left() * scale,
                      margin_px + bounds.bottom() * scale)
    image = QImage(width, height, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    material = QPainterPath()
    material.setFillRule(Qt.FillRule.OddEvenFill)       # solid outline, transparent holes
    for path in paths[ROLE_CUT]:
        material.addPath(path)
    if material.isEmpty():
        image.setText(BARE_KEY, "1")
    else:
        painter.setPen(QPen(EDGE_COLOR, 1.0))
        painter.setBrush(MATERIAL_COLOR)
        painter.drawPath(view.map(material))

    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(BURN_COLOR)
    for path in paths[ROLE_ENGRAVE]:
        mapped = view.map(path)
        mapped.setFillRule(Qt.FillRule.OddEvenFill)
        painter.drawPath(mapped)

    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    for raster, rect in rasters:
        painter.drawImage(view.mapRect(rect), _burn_image(raster))

    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(BURN_COLOR, max(1.0, MARK_WIDTH_MM * scale)))
    for path in paths[ROLE_MARK]:
        painter.drawPath(view.map(path))
    painter.end()
    return image


def on_background(image, background):
    """The image as it must be shown on `background`: an engraving alone (render_artwork without cut) becomes light on
    a dark background; any other image is given back as is.

    Args:
        image: `QImage` of render_artwork, or thumbnail.
        background: `QColor` of the area which shows it.

    Returns:
        The `QImage` to show.
    """
    if not image.text(BARE_KEY) or background.lightness() >= 128:
        return image
    light = image.copy()
    painter = QPainter(light)
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
    painter.fillRect(light.rect(), LIGHT_INK_COLOR)
    painter.end()
    return light


def _source(item):
    """File the thumbnail is taken from: the photo (assembly, "thumbnail": "photo"), otherwise the SVG."""
    return item.preview_path if item.has_photo_thumbnail() else item.svg_path


def _memory_key(item):
    source = _source(item)
    try:
        return (source, os.path.getmtime(source))
    except OSError:
        return (source, None)


def _cache_dir():
    """Folder of the thumbnails kept on disk, or None if it is not usable."""
    try:
        path = os.path.join(user_data_dir(), THUMBNAIL_CACHE_DIRNAME)
        os.makedirs(path, exist_ok=True)
        return path
    except OSError:
        return None


def clear_cache():
    """Forget the thumbnails kept on disk. They are named after the path of their model, and each downloaded library
    has its own folder: those of the previous one would stay forever.
    """
    folder = _cache_dir()
    for name in os.listdir(folder) if folder else ():
        try:
            os.unlink(os.path.join(folder, name))
        except OSError:          # in use: harmless
            continue


def _cache_file(item):
    """PNG file of the thumbnail of `item` (specific to the version of the SVG), or None."""
    folder = _cache_dir()
    if folder is None:
        return None
    try:
        stat = os.stat(_source(item))
    except OSError:
        return None
    key = (
        f"{os.path.abspath(_source(item))}|{stat.st_mtime_ns}|{stat.st_size}|"
        f"{THUMBNAIL_MAX}|{THUMBNAIL_CACHE_VERSION}"
    )
    return os.path.join(folder, hashlib.sha1(key.encode("utf-8")).hexdigest() + ".png")


def stored_thumbnail(item):
    """Thumbnail already known (memory, then disk), or None: nothing to compute. Never makes anyone wait: the lock
    is only held while reading the dictionary.

    Args:
        item: `LibraryItem`.

    Returns:
        The `QImage`, or None.
    """
    key = _memory_key(item)
    with _THUMBNAILS_LOCK:
        image = _THUMBNAILS.get(key)
    if image is None:
        path = _cache_file(item)
        if path and os.path.isfile(path):
            loaded = QImage(path)
            if not loaded.isNull():
                with _THUMBNAILS_LOCK:
                    image = _THUMBNAILS.setdefault(key, loaded)
    return image


def thumbnail(item):
    """Thumbnail of the grid, computed if needed, then kept in memory and on disk. Called by the preloading and by
    the grid, each in its thread: a thumbnail in progress in the other thread is waited for (not redone); the
    computation itself is done outside the lock.

    Args:
        item: `LibraryItem`.

    Returns:
        The `QImage`.
    """
    image = stored_thumbnail(item)
    if image is not None:
        return image
    key = _memory_key(item)
    with _DONE:
        while key in _IN_PROGRESS:
            _DONE.wait()
        image = _THUMBNAILS.get(key)
        if image is not None:
            return image
        _IN_PROGRESS.add(key)
    try:
        image = photo_image(item, THUMBNAIL_MAX) if item.has_photo_thumbnail() else item_image(item)
        path = _cache_file(item)
        if path and not image.isNull():
            # Written aside then renamed: another read never sees a half-written PNG.
            partial = f"{path}.{threading.get_ident()}.part"
            if image.save(partial, "PNG"):
                try:
                    os.replace(partial, path)
                except OSError:          # harmless if writing fails: recomputed next time
                    pass
    finally:
        with _DONE:
            _IN_PROGRESS.discard(key)
            if image is not None:
                _THUMBNAILS[key] = image
            _DONE.notify_all()
    return image


def item_image(item, max_px=THUMBNAIL_MAX, variants=None, texts=None, svg_path=None, images=None):
    """Preview of a model (LibraryItem), with its options, texts (those of the file by default) and images ({image
    zone: file}). The SVG drawn as is if the import fails. `svg_path`: the drawing to use instead of that of the
    model (parametric model, from its dimensions: parametric.svg_path).

    Args:
        item: `LibraryItem`.
        max_px: side of the square in px.
        variants: {group: option}, or None.
        texts: {text: `TextChange`}, or None.
        svg_path: SVG to draw, None for that of the model.
        images: {image zone: `ImageChoice`}, or None.

    Returns:
        The `QImage`.
    """
    svg_path = svg_path or item.svg_path
    try:
        image = render_artwork(import_library_svg(svg_path, lambda role: role, 0.0, variants, texts, images), max_px)
    except SvgImportError:
        image = QImage()
    return image if not image.isNull() else render_svg(svg_path, max_px)


def _cut_pieces(paths):
    """Number of cut parts: cutting contours which are inside no other (openings do not count). Comparison of
    bounding rectangles: fast, and right for parts placed side by side.

    Args:
        paths: `QPainterPath` of the cutting layer.

    Returns:
        The number of parts.
    """
    boxes = [polygon.boundingRect() for path in paths for polygon in path.toSubpathPolygons()]
    boxes = [box for box in boxes if box.width() > 0 or box.height() > 0]
    return sum(1 for i, box in enumerate(boxes)
               if not any(j != i and other.contains(box) and other != box for j, other in enumerate(boxes)))


def details_preview(svg_path, max_px, variants=None, texts=None, images=None):
    """Preview of the sheet (like item_image) and what is said of it under the preview: (image, (width, height) in
    mm of what will be imported, or None, number of cut parts). Without window: to be computed in a separate
    thread.

    Args:
        svg_path: SVG to import.
        max_px: side of the square in px.
        variants: {group: option}, or None.
        texts: {text: `TextChange`}, or None.
        images: {image zone: `ImageChoice`}, or None.

    Returns:
        The tuple (`QImage`, (width, height) in mm or None, number of cut parts).

    Raises:
        SvgImportError: the SVG cannot be imported.
    """
    objects = import_library_svg(svg_path, lambda role: role, 0.0, variants, texts, images)
    bounds, cuts = None, []
    for obj in _leaves(objects):
        if obj.layer_id not in (ROLE_CUT, ROLE_ENGRAVE, ROLE_MARK):
            continue
        path = obj.world_path()
        if obj.layer_id == ROLE_CUT and obj.kind != "raster":
            cuts.append(path)
        rect = path.boundingRect()
        bounds = rect if bounds is None else bounds.united(rect)
    image = render_artwork(objects, max_px)
    size = (bounds.width(), bounds.height()) if bounds is not None else None
    return (image if not image.isNull() else render_svg(svg_path, max_px)), size, _cut_pieces(cuts)


def photo_image(item, max_px=2000):
    """Photo provided with the model (see LibraryItem.preview_path), or null image.

    Args:
        item: `LibraryItem`.
        max_px: largest side allowed in px.

    Returns:
        The `QImage`, null without photo.
    """
    if not item.preview_path:
        return QImage()
    image = QImage(item.preview_path)
    if not image.isNull() and max(image.width(), image.height()) > max_px:
        image = image.scaled(max_px, max_px, Qt.AspectRatioMode.KeepAspectRatio,
                             Qt.TransformationMode.SmoothTransformation)
    return image
