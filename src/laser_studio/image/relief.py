"""Gravure en relief : de l'image à la carte des couches — sans Qt.

Un laser diode GRBL n'a pas d'axe Z motorisé : il ne règle pas la profondeur d'un point, il retire à chaque
passage à peu près la même épaisseur de matière (qui dépend de la vitesse, de la puissance et de la matière).
Le relief se fabrique donc comme une impression 3D à l'envers, par couches : l'image en niveaux de gris devient
une carte de profondeur découpée en `levels` couches ; la passe numéro k grave tous les points dont la
profondeur atteint au moins k couches. Un point de profondeur L est ainsi gravé L fois.

Ce module contient la partie « pure » (testable sans interface) :

* `resample` : image mise à la taille de gravure (une valeur par ligne et par colonne de gravure) ;
* `to_levels` : image en niveaux de gris -> carte des couches (0 = surface intacte) ;
* `pass_mask` : tableau d'une passe, au format de gcode.raster.raster_image_gcode (0 = gravé, 255 = intact) ;
* `staircase_levels` : escalier de test (matrice de test en relief).
"""
import numpy as np
from PIL import Image, ImageFilter

# Nombre de couches permis (profondeur maximale = nombre de couches x passes par couche).
LEVELS_RANGE = (2, 64)
# Bornes de la courbe de profondeur (gamma) : en dessous de 1 les creux s'adoucissent, au-dessus ils se creusent.
GAMMA_RANGE = (0.2, 5.0)
# Au-delà de ce nombre de pixels, l'image est refusée : un tel relief produirait un G-Code démesuré.
MAX_PIXELS = 16_000_000


def grid_size(w_mm, h_mm, lines_mm):
    """(colonnes, lignes) de la grille de gravure d'une image de w_mm x h_mm à `lines_mm` lignes/mm : au moins
    1 x 1. Lève ValueError si une dimension ou la résolution est nulle ou négative, ou si la grille dépasse
    MAX_PIXELS."""
    if w_mm <= 0 or h_mm <= 0 or lines_mm <= 0:
        raise ValueError("dimensions ou résolution invalides")
    cols, rows = max(1, int(round(w_mm * lines_mm))), max(1, int(round(h_mm * lines_mm)))
    if cols * rows > MAX_PIXELS:
        raise ValueError("image trop grande pour cette résolution")
    return cols, rows


def resample(image, w_mm, h_mm, lines_mm):
    """`image` (PIL, niveaux de gris) mise à la grille de gravure (grid_size) : une valeur par point gravé. La
    réduction se fait avec un filtre de Lanczos, qui garde les détails sans créer de marches."""
    cols, rows = grid_size(w_mm, h_mm, lines_mm)
    gray = image.convert("L")
    if gray.size == (cols, rows):
        return gray
    return gray.resize((cols, rows), Image.Resampling.LANCZOS)


def to_levels(gray, levels, *, invert=False, gamma=1.0, smoothing_px=0.0):
    """Carte des couches d'une image en niveaux de gris : tableau uint8 de 0 à `levels`.

    Par défaut le noir est le plus profond (comme dans « Graver une image », où le laser brûle le noir) et le
    blanc reste à la surface ; `invert` renverse (le blanc est le plus profond : carte de hauteur d'un creux,
    d'un moule). `gamma` : courbe de profondeur (profondeur ** gamma) ; `smoothing_px` : flou gaussien (en
    pixels de la grille de gravure) qui adoucit les marches entre couches."""
    levels = int(min(max(levels, LEVELS_RANGE[0]), LEVELS_RANGE[1]))
    image = gray if isinstance(gray, Image.Image) else Image.fromarray(np.asarray(gray, dtype=np.uint8), "L")
    image = image.convert("L")
    if smoothing_px > 0:
        image = image.filter(ImageFilter.GaussianBlur(smoothing_px))
    brightness = np.asarray(image, dtype=np.float64) / 255.0
    depth = brightness if invert else 1.0 - brightness
    depth = np.power(depth, min(max(float(gamma), GAMMA_RANGE[0]), GAMMA_RANGE[1]))
    return np.rint(depth * levels).astype(np.uint8)


def max_level(level_map):
    """Couche la plus profonde de `level_map` (0 : rien à graver). C'est le nombre de passes distinctes : les
    couches plus profondes que cela n'ont aucun point."""
    return int(level_map.max()) if level_map.size else 0


def pass_mask(level_map, number):
    """Tableau de la passe `number` (1 = la plus large) au format de la gravure d'image : 0 pour les points
    gravés (profondeur >= number), 255 pour les points laissés intacts."""
    return np.where(level_map >= number, 0, 255).astype(np.uint8)


def staircase_levels(cols, rows, steps):
    """Escalier de test : `rows` x `cols` points, découpés en `steps` bandes verticales de même largeur dont la
    couche vaut 1, 2, ... steps de gauche à droite. Gravé passe après passe (pass_mask), la bande k est gravée k
    fois : on lit sur la matière la profondeur obtenue après 1, 2, ... steps passages."""
    steps = max(1, int(steps))
    cols, rows = max(1, int(cols)), max(1, int(rows))
    band = np.minimum(steps, (np.arange(cols) * steps) // cols + 1).astype(np.uint8)
    return np.tile(band, (rows, 1))


def depth_preview(level_map, levels):
    """Image en niveaux de gris (PIL) de la carte des couches, pour l'aperçu : clair = surface, sombre =
    profond, avec toute la plage de gris utilisée pour que chaque couche se distingue."""
    levels = max(1, int(levels))
    shade = 255 - np.rint(level_map.astype(np.float64) * 255.0 / levels)
    return Image.fromarray(shade.astype(np.uint8), "L")
