"""Images des modèles de la bibliothèque.

- render_artwork : aperçu de la pièce telle qu'elle sortira de la machine,
  dessiné à partir de ce qui sera importé (vector.svg_tree_import) : la matière
  (bois clair) à l'intérieur des découpes, les trous transparents, la
  gravure en brun foncé (brûlure), les textes dans leur police ;
- render_svg : le fichier SVG lui-même (onglet « Dessin à graver ») ;
- thumbnail / stored_thumbnail : vignette de la grille, gardée en mémoire et sur disque (préchargée au
  démarrage).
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

# Taille maxi (px) des vignettes calculées : au-delà, inutile pour la grille.
THUMBNAIL_MAX = 480

# Vignettes calculées : (fichier, date de modification) -> QImage.
_THUMBNAILS = {}
_THUMBNAILS_LOCK = threading.Lock()

# Vignettes gardées sur disque, d'un lancement à l'autre : un fichier PNG par modèle, nommé d'après son chemin, sa date
# et sa taille. À changer quand le dessin des vignettes change, pour les recalculer.
THUMBNAIL_CACHE_VERSION = 1
THUMBNAIL_CACHE_DIRNAME = "library-thumbnails"

# Couleurs de l'aperçu : contreplaqué clair, gravure brûlée, chant de la découpe.
MATERIAL_COLOR = QColor("#dcb88a")
BURN_COLOR = QColor("#4a2c18")
EDGE_COLOR = QColor("#8a5a32")
# Marquage (contour gravé) : largeur du trait, en mm.
MARK_WIDTH_MM = 0.3


def render_svg(svg_data, max_px):
    """Image du SVG (chemin ou octets), dans un carré de `max_px` pixels au
    plus, proportions gardées, sur fond blanc. Image nulle si illisible."""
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
    """Ce que brûle une image (RasterObject) : la couleur de la gravure, d'autant plus opaque que le gris est
    sombre, et rien hors de la zone (masque). Aperçu sans les réglages de tramage."""
    import numpy as np

    gray, alpha = raster.cropped_arrays()
    height, width = gray.shape
    data = np.empty((height, width, 4), np.uint8)
    data[..., 0], data[..., 1], data[..., 2] = BURN_COLOR.blue(), BURN_COLOR.green(), BURN_COLOR.red()
    data[..., 3] = ((255 - gray.astype(np.uint16)) * alpha.astype(np.uint16) // 255).astype(np.uint8)
    return QImage(data.tobytes(), width, height, width * 4, QImage.Format.Format_ARGB32).copy()


def render_artwork(objects, max_px, margin_px=4):
    """Aperçu de la pièce sur fond transparent, dans un carré de `max_px` pixels au plus. `objects` : import
    de import_library_svg dont le calque de chaque objet est son rôle (le reste n'est pas dessiné). Sans
    découpe, la matière est le rectangle qui englobe le dessin. Image nulle si le dessin est vide."""
    paths = {ROLE_CUT: [], ROLE_ENGRAVE: [], ROLE_MARK: []}
    rasters = []
    bounds = None
    for obj in _leaves(objects):
        if obj.layer_id not in paths:
            continue
        path = obj.world_path()
        if obj.kind == "raster":
            rasters.append((obj, path.boundingRect()))     # image : dessinée à part, pas comme un tracé
        else:
            paths[obj.layer_id].append(path)
        rect = path.boundingRect()
        bounds = rect if bounds is None else bounds.united(rect)
    if bounds is None or bounds.width() <= 0 or bounds.height() <= 0:
        return QImage()
    scale = (max_px - 2 * margin_px) / max(bounds.width(), bounds.height())
    width = round(bounds.width() * scale) + 2 * margin_px
    height = round(bounds.height() * scale) + 2 * margin_px
    # Repère éditeur (mm, Y vers le haut) -> pixels (Y vers le bas).
    view = QTransform(scale, 0, 0, -scale, margin_px - bounds.left() * scale,
                      margin_px + bounds.bottom() * scale)
    image = QImage(width, height, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    material = QPainterPath()
    material.setFillRule(Qt.FillRule.OddEvenFill)       # contour plein, trous transparents
    for path in paths[ROLE_CUT]:
        material.addPath(path)
    if material.isEmpty():
        material.addRect(bounds)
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


def _memory_key(item):
    try:
        return (item.svg_path, os.path.getmtime(item.svg_path))
    except OSError:
        return (item.svg_path, None)


def _cache_dir():
    """Dossier des vignettes gardées sur disque, ou None s'il n'est pas utilisable."""
    try:
        path = os.path.join(user_data_dir(), THUMBNAIL_CACHE_DIRNAME)
        os.makedirs(path, exist_ok=True)
        return path
    except OSError:
        return None


def _cache_file(item):
    """Fichier PNG de la vignette de `item` (propre à la version du SVG), ou None."""
    folder = _cache_dir()
    if folder is None:
        return None
    try:
        stat = os.stat(item.svg_path)
    except OSError:
        return None
    key = (
        f"{os.path.abspath(item.svg_path)}|{stat.st_mtime_ns}|{stat.st_size}|"
        f"{THUMBNAIL_MAX}|{THUMBNAIL_CACHE_VERSION}"
    )
    return os.path.join(folder, hashlib.sha1(key.encode("utf-8")).hexdigest() + ".png")


def stored_thumbnail(item):
    """Vignette déjà connue (mémoire, puis disque), ou None : rien à calculer."""
    with _THUMBNAILS_LOCK:
        return _stored(item)


def _stored(item):
    image = _THUMBNAILS.get(_memory_key(item))
    if image is None:
        path = _cache_file(item)
        if path and os.path.isfile(path):
            loaded = QImage(path)
            if not loaded.isNull():
                image = _THUMBNAILS[_memory_key(item)] = loaded
    return image


def thumbnail(item):
    """Vignette de la grille (item_image), calculée si besoin, puis gardée en mémoire et sur disque. Appelée
    aussi par le préchargement, dans un autre fil d'exécution : le verrou évite de calculer deux fois la même
    vignette (la fenêtre attend celle en cours au lieu de la refaire)."""
    with _THUMBNAILS_LOCK:
        image = _stored(item)
        if image is None:
            image = _THUMBNAILS[_memory_key(item)] = item_image(item)
            path = _cache_file(item)
            if path and not image.isNull():
                image.save(path, "PNG")     # sans importance si l'écriture échoue
    return image


def item_image(item, max_px=THUMBNAIL_MAX, variants=None, texts=None, svg_path=None, images=None):
    """Aperçu d'un modèle (LibraryItem), avec ses options, textes (ceux du fichier par défaut) et images ({zone
    image: fichier}). Le SVG dessiné tel quel si l'import échoue. `svg_path` : le dessin à utiliser à la
    place de celui du modèle (modèle paramétrique, d'après ses dimensions : parametric.svg_path)."""
    svg_path = svg_path or item.svg_path
    try:
        image = render_artwork(import_library_svg(svg_path, lambda role: role, 0.0, variants, texts, images), max_px)
    except SvgImportError:
        image = QImage()
    return image if not image.isNull() else render_svg(svg_path, max_px)


def photo_image(item, max_px=2000):
    """Photo fournie avec le modèle (voir LibraryItem.preview_path), ou image nulle."""
    if not item.preview_path:
        return QImage()
    image = QImage(item.preview_path)
    if not image.isNull() and max(image.width(), image.height()) > max_px:
        image = image.scaled(max_px, max_px, Qt.AspectRatioMode.KeepAspectRatio,
                             Qt.TransformationMode.SmoothTransformation)
    return image
