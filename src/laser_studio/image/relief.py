"""Gravure en relief : de l'image à la carte des couches — sans Qt.

Un laser diode GRBL n'a pas d'axe Z motorisé : il ne règle pas la profondeur d'un point, il retire à chaque
passage à peu près la même épaisseur de matière (qui dépend de la vitesse, de la puissance et de la matière).
Le relief se fabrique donc comme une impression 3D à l'envers, par couches : l'image en niveaux de gris devient
une carte de profondeur découpée en `levels` couches ; la passe numéro k grave tous les points dont la
profondeur atteint au moins k couches. Un point de profondeur L est ainsi gravé L fois.

Ce module contient la partie « pure » (testable sans interface) :

* `resample` : image mise à la taille de gravure (une valeur par ligne et par colonne de gravure) ;
* `to_levels` : image en niveaux de gris -> carte des couches (0 = surface intacte) ;
* `parse_depths`, `to_levels_measured` : carte des couches d'après les profondeurs mesurées sur la matrice ;
* `subject_mask`, `fit_mask`, `silhouette_outline` : le sujet d'une image sur un fond lisse (ignorer le fond ; découpe
  autour du relief) ;
* `auto_points`, `stretch_levels` : point noir et point blanc (étirer le contraste de l'image) ;
* `pass_mask` : tableau d'une passe, au format de gcode.raster.raster_image_gcode (0 = gravé, 255 = intact) ;
* `staircase_levels` : escalier de test (matrice de test en relief).
"""
import math
import re

import cv2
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


def parse_depths(text):
    """Profondeurs mesurées (mm) sur la matrice de test en relief : la bande de 1 passe, de 2 passes, etc. `text` :
    nombres séparés par des espaces, des points-virgules ou des retours à la ligne (la virgule est une virgule
    décimale : « 0,05 0,11 0,16 »). Renvoie la liste croissante, ou None si le texte est vide, illisible, décroissant,
    de moins de LEVELS_RANGE[0] valeurs ou de plus de LEVELS_RANGE[1]."""
    parts = [part for part in re.split(r"[;\s]+", str(text or "").strip()) if part]
    try:
        depths = [float(part.replace(",", ".")) for part in parts]
    except ValueError:
        return None
    low, high = LEVELS_RANGE
    if not low <= len(depths) <= high or depths[0] <= 0 or any(b < a for a, b in zip(depths, depths[1:])):
        return None
    return depths


def to_levels_measured(gray, depths, *, invert=False, smoothing_px=0.0):
    """Comme to_levels, mais la profondeur voulue (de 0 à la dernière mesure, noir = le plus profond) est
    convertie en nombre de passes d'après les profondeurs réellement mesurées (parse_depths) : un relief linéaire
    en millimètres, quelle que soit la façon dont le laser enlève la matière. Tableau uint8 de 0 à len(depths)."""
    image = gray if isinstance(gray, Image.Image) else Image.fromarray(np.asarray(gray, dtype=np.uint8), "L")
    image = image.convert("L")
    if smoothing_px > 0:
        image = image.filter(ImageFilter.GaussianBlur(smoothing_px))
    brightness = np.asarray(image, dtype=np.float64) / 255.0
    wanted = (brightness if invert else 1.0 - brightness) * depths[-1]
    passes = np.interp(wanted, [0.0] + list(depths), np.arange(len(depths) + 1))
    return np.rint(passes).astype(np.uint8)


# Taille maximale (pixels du plus grand côté) à laquelle le sujet d'une image est cherché : assez fin pour un contour
# net, assez petit pour rester instantané.
SUBJECT_MAX_SIDE = 1000
# Écart type local (niveaux de gris, sur 255) au-delà duquel un point appartient au sujet.
SUBJECT_TEXTURE = 3.0


def subject_mask(gray, tolerance=12):
    """Masque (bool, True = le sujet) d'une image en niveaux de gris sur un fond lisse : le sujet est ce qui a du
    détail (écart type local au-dessus de SUBJECT_TEXTURE) ou des bords, ce qui marche aussi quand le fond n'est pas
    uni (noir dans les coins, dégradé gris ailleurs, comme sur une carte de profondeur). Le plus grand objet est
    retenu, ses trous sont remplis. Un sujet sans bord net, plus de 98 % de l'image, ou une image sans détail se
    départagent par l'écart (> `tolerance`) à la valeur médiane du pourtour. Même taille que `gray`."""
    arr = np.asarray(gray.convert("L") if isinstance(gray, Image.Image) else gray, dtype=np.uint8)
    height, width = arr.shape
    scale = min(1.0, SUBJECT_MAX_SIDE / max(height, width))
    small = cv2.resize(arr, (max(1, round(width * scale)), max(1, round(height * scale))),
                       interpolation=cv2.INTER_AREA) if scale < 1.0 else arr
    values = small.astype(np.float32)
    mean = cv2.blur(values, (9, 9))
    std = np.sqrt(np.maximum(cv2.blur(values * values, (9, 9)) - mean * mean, 0.0))
    detail = (std > SUBJECT_TEXTURE).astype(np.uint8)
    side = max(small.shape)
    close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * max(2, side // 80) + 1,) * 2)
    mask = _largest_filled(cv2.morphologyEx(detail, cv2.MORPH_CLOSE, close))
    # La fenêtre de 9 points déborde de 4 points autour du bord réel : on la rogne pour retrouver le contour.
    mask = cv2.erode(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    if mask.mean() < 0.02:                                     # pas de détail : écart au fond du pourtour
        border = np.concatenate([small[0, :], small[-1, :], small[:, 0], small[:, -1]])
        apart = (np.abs(small.astype(np.float64) - float(np.median(border))) > tolerance).astype(np.uint8)
        close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        mask = _largest_filled(cv2.morphologyEx(apart, cv2.MORPH_CLOSE, close))
    if mask.shape != arr.shape:
        mask = cv2.resize(mask, (width, height), interpolation=cv2.INTER_NEAREST)
    return mask.astype(bool)


def _largest_filled(mask):
    """Plus grand objet de `mask` (uint8, 0 ou 1), trous remplis ; tableau de zéros s'il n'y a rien."""
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    filled = np.zeros_like(mask)
    if contours:
        cv2.drawContours(filled, [max(contours, key=cv2.contourArea)], -1, 1, thickness=cv2.FILLED)
    return filled


def fit_mask(mask, size, margin_px=0):
    """`mask` (bool) mis à la `size` (largeur, hauteur) de la carte de gravure, puis agrandi (ou réduit si négatif) de
    `margin_px` points : le sujet et sa marge, True là où le relief doit être gravé."""
    width, height = size
    fitted = cv2.resize(mask.astype(np.uint8), (width, height), interpolation=cv2.INTER_NEAREST)
    radius = int(round(abs(margin_px)))
    if radius:
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * radius + 1, 2 * radius + 1))
        fitted = cv2.dilate(fitted, kernel) if margin_px > 0 else cv2.erode(fitted, kernel)
    return fitted.astype(bool)


def auto_points(gray, mask=None, low=1.0, high=99.0):
    """(point noir, point blanc) automatiques : les valeurs sous lesquelles se trouvent `low` % et `high` % des points
    (de ceux de `mask` s'il est donné, sinon de toute l'image). Un écart d'au moins 8 niveaux est garanti."""
    arr = np.asarray(gray.convert("L") if isinstance(gray, Image.Image) else gray, dtype=np.uint8)
    values = arr[mask] if mask is not None and mask.any() else arr.ravel()
    black = int(np.floor(np.percentile(values, low)))
    white = int(np.ceil(np.percentile(values, high)))
    if white - black < 8:
        black, white = max(0, min(black, 247)), max(black + 8, white)
    return black, min(white, 255)


def stretch_levels(gray, black, white):
    """Image en niveaux de gris dont les valeurs ≤ `black` deviennent 0 (le plus profond), celles ≥ `white` 255 (la
    surface), le reste étant étalé entre les deux. Image PIL « L »."""
    image = gray.convert("L")
    if black <= 0 and white >= 255:
        return image
    arr = np.asarray(image, dtype=np.float64)
    stretched = np.clip((arr - black) / max(white - black, 1) * 255.0, 0.0, 255.0)
    return Image.fromarray(np.rint(stretched).astype(np.uint8), "L")


def silhouette_outline(gray, width_mm, height_mm, margin_mm=0.0, tolerance=12, max_side_px=1600):
    """Contour fermé (points en mm, origine bas-gauche du relief, Y vers le haut) du sujet de `gray` étiré sur
    `width_mm` x `height_mm`, agrandi de `margin_mm`. Le plus grand objet est retenu ; le contour est simplifié
    (écart de 0,05 mm au plus). None si l'image est unie (rien à entourer)."""
    image = gray.convert("L")
    scale = min(1.0, max_side_px / max(image.size))
    if scale < 1.0:
        image = image.resize((max(1, round(image.width * scale)), max(1, round(image.height * scale))),
                             Image.Resampling.LANCZOS)
    mask = subject_mask(image, tolerance).astype(np.uint8)
    if not mask.any():
        return None
    px_per_mm_x, px_per_mm_y = image.width / width_mm, image.height / height_mm
    pad = int(math.ceil(max(margin_mm, 0.0) * max(px_per_mm_x, px_per_mm_y))) + 2
    mask = cv2.copyMakeBorder(mask, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=0)
    if margin_mm > 0:
        radius = max(1, int(round(margin_mm * (px_per_mm_x + px_per_mm_y) / 2.0)))
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * radius + 1, 2 * radius + 1))
        mask = cv2.dilate(mask, kernel)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    biggest = max(contours, key=cv2.contourArea)
    epsilon = 0.05 * (px_per_mm_x + px_per_mm_y) / 2.0
    biggest = cv2.approxPolyDP(biggest, epsilon, True)[:, 0, :].astype(np.float64)
    xs = (biggest[:, 0] - pad + 0.5) / px_per_mm_x
    ys = height_mm - (biggest[:, 1] - pad + 0.5) / px_per_mm_y          # l'image a Y vers le bas
    points = list(zip(xs.tolist(), ys.tolist()))
    return points + [points[0]]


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
