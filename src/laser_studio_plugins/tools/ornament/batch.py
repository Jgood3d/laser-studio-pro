"""Boules de Noël en série : logique pure (sans Qt), testable seule.

Une ligne de la liste = une boule. Chaque boule est calculée séparément (`region.cached_parts`), puis les boules
sont rangées en grille sur des feuilles de la taille du matériau : autant de colonnes et de rangées qu'une feuille
en tient, puis la feuille suivante, posée à droite de la précédente. Les décalages sont calculés d'après la boîte
englobante réelle de chaque boule, donc quelle que soit l'origine de ses coordonnées. C'est le seul endroit qui
calcule la grille : la page (ligne d'état) et la pose (build.py) l'appellent toutes les deux.
"""
from laser_studio.plugin_api import parse_names as parse_lines

MAX_BALLS = 100
GAP_MM = 5.0             # écart entre deux boules
SHEET_MARGIN_MM = 10.0   # marge entre le bord du matériau et les boules (les boules démarrent à 10 mm)
SHEET_GAP_MM = 20.0      # écart entre deux feuilles posées côte à côte sur le canevas


def parse_names(text):
    """Une ligne = une boule (règle commune des listes de prénoms), 100 boules au maximum."""
    return parse_lines(text)[:MAX_BALLS]


def contours_bounds(contours):
    """(xmin, ymin, xmax, ymax) d'une liste de contours [(x, y), ...] ; None si elle est vide."""
    points = [pt for contour in contours for pt in contour]
    if not points:
        return None
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return min(xs), min(ys), max(xs), max(ys)


def _fit(room, cell, gap):
    """Cases de `cell` qui tiennent dans `room` avec `gap` entre elles : au moins 1."""
    if cell <= 0:
        return 1
    return max(1, int((room + gap + 1e-9) // (cell + gap)))


def sheet_grid(n, cell_w, cell_h, sheet_w, sheet_h, gap=GAP_MM, margin=SHEET_MARGIN_MM):
    """(colonnes, rangées, feuilles) pour `n` boules de `cell_w` × `cell_h` mm sur des feuilles de `sheet_w` ×
    `sheet_h` mm : une feuille en tient colonnes × rangées. Une boule plus grande que la feuille en prend une à elle
    seule (elle dépasse : `fits` le dit)."""
    if n <= 0:
        return 0, 0, 0
    cols = min(_fit(sheet_w - 2 * margin, cell_w, gap), n)
    rows = min(_fit(sheet_h - 2 * margin, cell_h, gap), (n + cols - 1) // cols)
    per_sheet = cols * rows
    return cols, rows, (n + per_sheet - 1) // per_sheet


def fits(cell_w, cell_h, sheet_w, sheet_h, margin=SHEET_MARGIN_MM):
    """Vrai si une boule tient sur la feuille, marges comprises."""
    return cell_w + 2 * margin <= sheet_w + 1e-9 and cell_h + 2 * margin <= sheet_h + 1e-9


def layout(boxes, sheet_w, sheet_h, gap=GAP_MM, margin=SHEET_MARGIN_MM, sheet_gap=SHEET_GAP_MM):
    """Rangement des boules : (décalages (dx, dy) à appliquer à chaque boule, nombre de feuilles).

    `boxes` : boîtes englobantes (xmin, ymin, xmax, ymax). Toutes les cases ont la taille de la plus grande boule ;
    lecture de gauche à droite, rangées vers le haut, coin bas-gauche de la première feuille en (0, 0) (sans la
    marge, que le générateur ajoute en posant les boules à 10 mm). La feuille k commence à k × (largeur + écart)."""
    if not boxes:
        return [], 0
    cell_w = max(b[2] - b[0] for b in boxes)
    cell_h = max(b[3] - b[1] for b in boxes)
    cols, rows, sheets = sheet_grid(len(boxes), cell_w, cell_h, sheet_w, sheet_h, gap, margin)
    per_sheet = cols * rows
    offsets = []
    for i, b in enumerate(boxes):
        sheet, rest = divmod(i, per_sheet)
        r, c = divmod(rest, cols)
        x = sheet * (sheet_w + sheet_gap) + c * (cell_w + gap)
        y = r * (cell_h + gap)
        offsets.append((x - b[0], y - b[1]))
    return offsets, sheets
