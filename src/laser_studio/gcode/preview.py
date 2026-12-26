"""2D preview of the G-Code, without Qt: reading of the G-Code (burnt strokes, moves, overscan, layers), choice of an
image or stroke rendering, cutting contours, rebuilt image of the engraving and live tracking of the engraving. The
2D view tab (ui/tabs/preview_2d) draws the result.

    preview = parse_preview(gcode, layer_colors={"Découpe": "#ff3b30"})
    for group in preview.groups:
        if is_raster_group(group, matrix_engrave=False):
            ...
"""
import math
import re
from array import array
from dataclasses import dataclass, field

import cv2
import numpy as np

from laser_common.cancel import checked
from laser_common.grbl.streaming import _GRBL_LINE_RE
from laser_studio.gcode.scan_frame import ScanFrame
from laser_studio.models.layer_modes import MODE_CUT, MODE_FILL, MODE_MARK, MODE_PERF, normalize_mode

# Presets matière : fond + couleur de la zone gravée.
# lightens=False : plus de puissance = plus sombre (bois, papier).
# lightens=True  : plus de puissance = plus clair (ardoise, acrylique noir).
PREVIEW_MATERIALS = {
    "light": {"material_rgb": (225, 225, 225), "burn_rgb": (25, 25, 25), "lightens": False},
    "wood": {"material_rgb": (194, 155, 105), "burn_rgb": (55, 35, 20), "lightens": False},
    "bamboo": {"material_rgb": (210, 180, 130), "burn_rgb": (70, 45, 25), "lightens": False},
    "slate": {"material_rgb": (40, 40, 45), "burn_rgb": (230, 220, 200), "lightens": True},
    "acrylic_black": {"material_rgb": (25, 25, 28), "burn_rgb": (245, 245, 245), "lightens": True},
    # Carrelage blanc peint en noir : le laser enlève la peinture et laisse voir l'émail blanc.
    "tile_black_paint": {"material_rgb": (22, 22, 24), "burn_rgb": (238, 238, 232), "lightens": True},
    # Carrelage blanc + blanc de titane : le laser noircit le pigment (TiO2 réduit), trait sombre sur fond blanc.
    "tile_titanium_white": {"material_rgb": (240, 240, 237), "burn_rgb": (45, 45, 50), "lightens": False},
    # Les autres matières des images du canevas (même clé que dans models/image_materials.BUILTIN) :
    # c'est aussi l'aspect des profils matériaux fournis (controllers/materials.PROFILE_PREVIEW).
    "leather": {"material_rgb": (150, 98, 60), "burn_rgb": (45, 28, 18), "lightens": False},
    "cork": {"material_rgb": (200, 160, 112), "burn_rgb": (80, 55, 35), "lightens": False},
    "aluminium_anodized": {"material_rgb": (32, 32, 37), "burn_rgb": (205, 207, 212), "lightens": True},
    "stainless": {"material_rgb": (188, 190, 195), "burn_rgb": (30, 30, 33), "lightens": False},
    "acrylic_clear": {"material_rgb": (46, 52, 60), "burn_rgb": (235, 240, 246), "lightens": True},
    "glass": {"material_rgb": (40, 48, 52), "burn_rgb": (225, 235, 238), "lightens": True},
    "glass_painted_black": {"material_rgb": (18, 18, 20), "burn_rgb": (212, 226, 232), "lightens": True},
}
DEFAULT_PREVIEW_MATERIAL = "light"

# Nature d'un groupe de traits gravés, d'après les commentaires du G-Code généré.
KIND_RASTER = "raster"        # « PHASE 1 : GRAVURE IMAGE »
KIND_SVG_CUT = "svg_cut"      # « PHASE 2 : DÉCOUPE VECTORIELLE SVG »
KIND_MATRIX = "matrix"        # « MATRICE DE TEST LASER »
KIND_RELIEF = "relief"        # « GRAVURE EN RELIEF » ou « MATRICE DE TEST LASER (RELIEF) » : passes superposées
KIND_LAYER = "layer"          # « CALQUE 'nom' [mode] »
KIND_UNKNOWN = "unknown"      # G-Code sans repère (importé d'un autre logiciel)
KIND_LABEL = "label"          # étiquettes de texte d'une matrice de test (vitesse, puissance) : toujours des traits

RASTER_COLOR = "#ffaa00"
SVG_CUT_COLOR = "#ff00ff"
DEFAULT_LAYER_COLOR = "#00ff88"
MATRIX_MODE = "matrix"
# Première ligne de la matrice de test en relief (gcode.test_matrix : « MATRICE DE TEST LASER (RELIEF) »).
RELIEF_MATRIX_HEADER = '; --- MATRICE DE TEST LASER (RELIEF)'
# Commentaire qui précède chaque étiquette de texte (vector.font.VectorFont.generate_text_gcode).
LABEL_MARKER = "; --- Étiquette Texte"
LABEL_COLOR = "#ff3355"

# Marge du fond de matière autour du job, en mm.
MATERIAL_BACKGROUND_MARGIN_MM = 3.0

_TOKEN_RE = re.compile(r'([A-Za-z])\s*(-?\d*\.?\d+)')
_LAYER_RE = re.compile(r"; --- CALQUE '(.+)' \[(.+)\] ---")
_NAN = float('nan')


def _numbers():
    """Series of numbers read from the G-Code. An `array` and not a list: a photo gives millions of strokes, and
    converting a list into a NumPy array froze the interface for more than a second (parse_preview returns it as
    is).

    Returns:
        An empty array of doubles.
    """
    return array("d")


def _pair():
    return _numbers(), _numbers()


@dataclass
class TraceGroup:
    """Burnt strokes (G1 with non zero power) of one same section of the G-Code.

    xs, ys: start, end, NaN for each stroke; strokes: (n, 5) array, x1, y1, x2, y2, S.
    """
    kind: str
    name: str
    color: str
    mode: object
    xs: np.ndarray = field(default_factory=_numbers)
    ys: np.ndarray = field(default_factory=_numbers)
    strokes: np.ndarray = field(default_factory=_numbers)

    @property
    def key(self):
        """What identifies the group: kind of stroke, name and color."""
        return (self.kind, self.name, self.color)


@dataclass
class PreviewData:
    """Content of the G-Code for the preview, as NumPy arrays. Each xs / ys series: start, end, NaN for each stroke."""
    rapid: tuple = field(default_factory=_pair)                 # G0
    overscan: tuple = field(default_factory=_pair)              # lignes marquées OVERSCAN_
    travel: tuple = field(default_factory=_pair)                # G1 à puissance nulle
    groups: list = field(default_factory=list)                  # TraceGroup, dans l'ordre d'apparition
    burn_line_idx: np.ndarray = field(default_factory=lambda: array("q"))     # ligne d'envoi de chaque trait gravé
    burn_segments: np.ndarray = field(default_factory=_numbers)  # (n, 4), x1, y1, x2, y2 de chaque trait gravé


# Dernière lecture de parse_preview_cached : (texte, couleurs, résultat). Un tuple remplacé d'un bloc, donc lisible
# depuis l'interface pendant que le thread de génération le remplace.
_last_parse = (None, None, None)


def parse_preview_cached(gcode_text, layer_colors=None):
    """parse_preview, kept for the last G-Code read: redrawing the preview (display option changed) does not reread
    the whole text, and the generation thread reads it in advance. The result is not modified by drawing.
    `layer_colors` None: colors do not matter (framing: only the burnt strokes count).

    Args:
        gcode_text: the whole program.
        layer_colors: color of each vector layer by name, None if colors do not matter.

    Returns:
        The `PreviewData`, shared between calls.
    """
    global _last_parse
    colors = tuple(sorted((layer_colors or {}).items()))
    text, cached_colors, preview = _last_parse
    if (layer_colors is None or cached_colors == colors) and text == gcode_text:
        return preview
    preview = parse_preview(gcode_text, layer_colors)
    _last_parse = (gcode_text, colors, preview)
    return preview


def parse_preview(gcode_text, layer_colors=None):
    """Read the G-Code for the preview. `layer_colors`: color of each vector layer, by name. A malformed line is
    ignored.

    The burnt strokes are numbered the way GCodeStreamerThread sends them (non empty lines, comments excluded) for
    engraving tracking.

    Args:
        gcode_text: the whole program.
        layer_colors: color of each vector layer by name, or None.

    Returns:
        A new `PreviewData`.
    """
    layer_colors = layer_colors or {}
    data = PreviewData()
    groups = {}
    kind, name, color, mode = KIND_UNKNOWN, None, DEFAULT_LAYER_COLOR, None
    cx, cy = 0.0, 0.0
    last_modal_g = None
    last_modal_s = None
    stream_count = 0
    # Section à retrouver après une étiquette de texte (matrice de test) : le texte reste en traits, jamais dans
    # l'image tramée des cases (les traits de lettres, non horizontaux, y seraient écrasés).
    section_before_label = None
    rapid, overscan, travel = _numbers(), _numbers(), _numbers()

    for line in checked(gcode_text.split('\n')):
        raw_line = line.strip()
        if not raw_line:
            continue
        line_idx = None
        if raw_line[0] != ';' and _GRBL_LINE_RE.match(raw_line) is not None:      # is_sent_line, sans l'appel
            line_idx = stream_count
            stream_count += 1

        try:
            if raw_line[0] == ';':
                if section_before_label is not None and not raw_line.startswith(LABEL_MARKER):
                    kind, name, color, mode = section_before_label
                    section_before_label = None
                if raw_line.startswith(LABEL_MARKER):
                    if kind in (KIND_MATRIX, KIND_RELIEF):
                        section_before_label = (kind, name, color, mode)
                        kind, name, color, mode = KIND_LABEL, None, LABEL_COLOR, MATRIX_MODE
                elif 'PHASE 1' in raw_line and 'GRAVURE IMAGE' in raw_line:
                    kind, name, color, mode = KIND_RASTER, None, RASTER_COLOR, MODE_FILL
                elif 'PHASE 2' in raw_line and 'DÉCOUPE VECTORIELLE SVG' in raw_line:
                    kind, name, color, mode = KIND_SVG_CUT, None, SVG_CUT_COLOR, MODE_CUT
                elif raw_line.startswith(('; --- GRAVURE EN RELIEF', RELIEF_MATRIX_HEADER)):
                    # Les passes d'un relief se superposent : l'aperçu les additionne (raster_image, stacked).
                    kind, name, color, mode = KIND_RELIEF, None, RASTER_COLOR, MODE_FILL
                elif raw_line.startswith('; --- MATRICE DE TEST LASER'):
                    kind, name, color, mode = KIND_MATRIX, None, DEFAULT_LAYER_COLOR, MATRIX_MODE
                elif raw_line.startswith('; --- CALQUE'):
                    m = _LAYER_RE.match(raw_line)
                    if m:
                        # Code du mode ; ancien libellé français dans un G-Code d'avant 2.6.
                        kind, name = KIND_LAYER, m.group(1)
                        color = layer_colors.get(name, DEFAULT_LAYER_COLOR)
                        mode = normalize_mode(m.group(2))
                continue

            # Une photo donne des millions de lignes « X12.3 S500 » : rien de plus que nécessaire par ligne.
            is_overscan = '_' in raw_line and 'OVERSCAN_' in raw_line.upper()
            code_part = raw_line.split(';', 1)[0].strip() if ';' in raw_line else raw_line
            if not code_part:
                continue
            tokens = _TOKEN_RE.findall(code_part)
            if not tokens:
                continue

            nx, ny, g_word, s_word, m_word = cx, cy, None, None, None
            for letter, value in tokens:
                if letter == 'X' or letter == 'x':
                    nx = float(value)
                elif letter == 'S' or letter == 's':
                    s_word = float(value)
                elif letter == 'Y' or letter == 'y':
                    ny = float(value)
                elif letter == 'G' or letter == 'g':
                    g_word = int(float(value))
                elif letter == 'M' or letter == 'm':
                    m_word = int(float(value))

            if g_word is not None:
                last_modal_g = g_word
            cmd_g = g_word if g_word is not None else last_modal_g

            if s_word is not None:
                last_modal_s = s_word
            elif m_word == 5:
                last_modal_s = 0.0

            if is_overscan:
                overscan.extend((cx, cy, nx, ny))
            elif cmd_g == 0:
                rapid.extend((cx, cy, nx, ny))
            elif cmd_g == 1:
                if last_modal_s is not None and last_modal_s > 0:
                    # Gravure réelle, dans la couleur de sa section.
                    key = (kind, name, color)
                    group = groups.get(key)
                    if group is None:
                        group = groups[key] = TraceGroup(kind, name, color, mode)
                        data.groups.append(group)
                    group.strokes.extend((cx, cy, nx, ny, last_modal_s))
                    if line_idx is not None:
                        data.burn_line_idx.append(line_idx)
                        data.burn_segments.extend((cx, cy, nx, ny))
                else:
                    # G1 à puissance nulle (laser éteint / M5) : un vrai déplacement, jamais de la
                    # gravure ; affiché comme un G0 pour ne pas se confondre avec un tracé gravé.
                    travel.extend((cx, cy, nx, ny))

            cx, cy = nx, ny
        except Exception:
            # Une ligne isolée mal formée ne doit jamais faire échouer tout l'aperçu.
            continue
    # Un trait par appel pendant la lecture (moins d'appels : une photo en donne des millions), puis les suites
    # « départ, arrivée, NaN » d'un bloc avec NumPy.
    data.rapid, data.overscan, data.travel = (
        _xs_ys(np.asarray(seg).reshape(-1, 4)) for seg in (rapid, overscan, travel))
    for group in data.groups:
        group.strokes = np.asarray(group.strokes).reshape(-1, 5)
        group.xs, group.ys = _xs_ys(group.strokes)
    data.burn_line_idx = np.asarray(data.burn_line_idx)
    data.burn_segments = np.asarray(data.burn_segments).reshape(-1, 4)
    return data


def _xs_ys(segments):
    """"start, end, NaN" x and y series of each stroke of an (n, ≥4) array: x1, y1, x2, y2…"""
    nan = np.full(len(segments), _NAN)
    return (np.column_stack((segments[:, 0], segments[:, 2], nan)).ravel(),
            np.column_stack((segments[:, 1], segments[:, 3], nan)).ravel())


def is_raster_group(group, matrix_engrave):
    """True if the strokes of the group are displayed as an image (scanned engraving), False if they remain strokes
    (contours).

    - image of the application, relief (superimposed passes), layer in filled engraving: image;
    - test matrix: image in engraving mode (`matrix_engrave`), otherwise strokes; its text labels: strokes;
    - SVG cutting, layers in cutting, marking or perforation: strokes;
    - imported G-Code without marker: image if it looks like a scan.

    Args:
        group: group of strokes of the preview.
        matrix_engrave: the test matrix is in engraving mode.

    Returns:
        True if drawn as an image.
    """
    if group.kind in (KIND_RASTER, KIND_RELIEF):
        return True
    if group.kind == KIND_LABEL:
        return False
    if group.kind == KIND_MATRIX:
        return bool(matrix_engrave)
    if group.kind == KIND_SVG_CUT:
        return False
    if group.mode in (MODE_CUT, MODE_MARK, MODE_PERF):
        return False
    if group.mode == MODE_FILL:
        return True
    if group.kind == KIND_UNKNOWN:
        strokes = np.asarray(group.strokes, dtype=np.float64).reshape(-1, 5)
        n_rows = len(np.unique(np.round((strokes[:, 1] + strokes[:, 3]) / 4.0, 4)))
        avg_segs_per_row = len(strokes) / n_rows if n_rows else 0
        return n_rows >= 2 and len(strokes) >= 40 and avg_segs_per_row >= 4.0
    # Groupe identifié mais non reconnu : traits, pour éviter une fausse image.
    return False


def is_cut_group(group):
    """True for cutting strokes (layer in cutting or SVG cutting).

    Args:
        group: group of strokes of the preview.

    Returns:
        True for cutting.
    """
    return group.mode == MODE_CUT or group.kind == KIND_SVG_CUT


# Écart maximal (mm) entre deux tronçons de découpe qu'un pont de maintien sépare (largeur maximale d'un
# pont : models.layers.TAB_WIDTH_MAX_MM). Au-delà, les tronçons ne forment pas un même contour.
TAB_BRIDGE_MAX_MM = 10.0


def _gap(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def cut_contours(segment_lists):
    """Closed contours of the cuts, from their G1 segments (x / y lists, a NaN between two segments): segments that
    follow one another are chained end to end. A repeated contour (cut in several passes) is only kept once.

    A contour with holding tabs is split into several sections separated by a small gap: consecutive sections, each
    one open, whose gap does not exceed TAB_BRIDGE_MAX_MM are joined into a single contour (closed by the last
    gap), so that the material of the part stays drawn.

    Args:
        segment_lists: (xs, ys) pairs of lists, a NaN between two segments.

    Returns:
        Contours, each a list of (x, y) points.
    """
    contours, seen = [], set()
    for xs, ys in segment_lists:
        xs, ys = list(map(float, xs)), list(map(float, ys))       # un nombre à la fois : plus rapide sans NumPy
        chain = []
        for i in range(0, len(xs) - 1, 3):          # (départ, arrivée, NaN)
            start, end = (xs[i], ys[i]), (xs[i + 1], ys[i + 1])
            if chain and abs(chain[-1][0] - start[0]) < 1e-3 and abs(chain[-1][1] - start[1]) < 1e-3:
                chain.append(end)
            else:
                if len(chain) > 2:
                    contours.append(chain)
                chain = [start, end]
        if len(chain) > 2:
            contours.append(chain)

    def is_closed(chain, tolerance=0.05):
        return _gap(chain[0], chain[-1]) < tolerance

    def without_leads(chain):
        """A contour with lead in and lead out arcs goes twice through its starting point (at the end of the lead in
        arc, then at the start of the lead out arc): the closed contour is what separates them.

        Args:
            chain: points of a contour.

        Returns:
            The closed part, or `chain` itself.
        """
        seen = {}
        for index, (x, y) in enumerate(chain):
            key = (round(x, 2), round(y, 2))
            if key in seen and index - seen[key] >= 3:
                return chain[seen[key]:index + 1]
            seen.setdefault(key, index)
        return chain

    contours = [chain if is_closed(chain) else without_leads(chain) for chain in contours]

    # Rejoint les tronçons qu'un pont sépare : [contour, nombre de tronçons, départ de chaque tronçon].
    # Un tronçon qui repart d'un départ déjà vu est la passe suivante du même contour : il en commence un
    # nouveau (sinon les passes s'enchaîneraient en un seul tracé qui fait deux fois le tour).
    merged = []
    for chain in contours:
        if merged:
            current, n_runs, starts = merged[-1]
            gap = _gap(current[-1], chain[0])
            if (not is_closed(current) and not is_closed(chain) and 1e-3 < gap <= TAB_BRIDGE_MAX_MM
                    and not any(_gap(chain[0], start) < 1e-3 for start in starts)):
                merged[-1] = [current + chain, n_runs + 1, starts + [chain[0]]]
                continue
        merged.append([chain, 1, [chain[0]]])

    result = []
    for chain, n_runs, _starts in merged:
        # Un contour rejoint se ferme par le dernier vide (celui du dernier pont).
        closed = is_closed(chain) or (n_runs >= 2 and _gap(chain[0], chain[-1]) <= TAB_BRIDGE_MAX_MM)
        key = (round(min(x for x, _ in chain), 2), round(min(y for _, y in chain), 2),
               round(max(x for x, _ in chain), 2), round(max(y for _, y in chain), 2))
        if closed and key not in seen:
            seen.add(key)
            result.append(chain)
    return result


def material_background_rect(raster_stroke_lists, segment_lists, margin=MATERIAL_BACKGROUND_MARGIN_MM):
    """Rectangle (x, y, width, height) covering the whole job (burnt strokes and vector paths) plus a margin, or None
    if there is nothing. The margin does not go below 0: a job placed at the origin has no material at negative X
    or Y (the bed starts there).

    Args:
        raster_stroke_lists: lists of strokes (x1, y1, x2, y2, S).
        segment_lists: (xs, ys) pairs of the vector paths.
        margin: margin around the job in mm.

    Returns:
        (x, y, width, height) in mm, or None.
    """
    strokes = [np.asarray(lst, dtype=np.float64).reshape(-1, 5) for lst in raster_stroke_lists]
    xs = np.concatenate([a[:, [0, 2]].ravel() for a in strokes]
                        + [np.asarray(seg_xs, dtype=np.float64) for seg_xs, _ in segment_lists] + [np.empty(0)])
    ys = np.concatenate([a[:, [1, 3]].ravel() for a in strokes]
                        + [np.asarray(seg_ys, dtype=np.float64) for _, seg_ys in segment_lists] + [np.empty(0)])
    xs, ys = xs[~np.isnan(xs)], ys[~np.isnan(ys)]           # NaN : séparateur de tracés
    if not xs.size or not ys.size:
        return None
    min_x, min_y, max_x, max_y = float(xs.min()), float(ys.min()), float(xs.max()), float(ys.max())
    x0 = min_x - margin if min_x < 0 else max(0.0, min_x - margin)
    y0 = min_y - margin if min_y < 0 else max(0.0, min_y - margin)
    return x0, y0, max_x + margin - x0, max_y + margin - y0


def _power_grid(data, stacked=False):
    """Power grid (0-1) of HORIZONTAL strokes `data` (n, 5: x1, y1, x2, y2, S), row 0 = smallest Y. Return (grid, (x,
    y, width, height) in mm, pixels per mm in X, in Y), or None if there are fewer than two scan lines. `stacked`:
    the passes superimpose (relief): their powers add up, brought back to 1 for the most engraved point, instead of
    keeping the strongest.

    Each scan line is placed at its REAL Y position: otherwise, the empty spaces between patterns (e.g. the cells
    of a test matrix) would be squeezed like the tight lines of a pattern.

    Args:
        data: horizontal strokes (n, 5: x1, y1, x2, y2, S).
        stacked: add up the passes.

    Returns:
        (grid, (x, y, width, height), px per mm in X, in Y), or None.
    """
    # Une ligne de balayage par Y (milieu du trait, arrondi au 1/10 000 de mm).
    row_ys, row_of = np.unique(np.round((data[:, 1] + data[:, 3]) / 2.0, 4), return_inverse=True)
    if len(row_ys) < 2:
        return None

    xa, xb = np.minimum(data[:, 0], data[:, 2]), np.maximum(data[:, 0], data[:, 2])
    min_x, max_x = float(xa.min()), float(xb.max())
    bbox_w = max(max_x - min_x, 0.01)

    min_y_data, max_y_data = float(row_ys[0]), float(row_ys[-1])
    bbox_h = max(max_y_data - min_y_data, 0.01)

    # Densité verticale calée sur l'écart RÉEL entre deux lignes de balayage
    # consécutives, pas sur la largeur : sinon certaines lignes de l'image ne
    # reçoivent aucune ligne source (bandes horizontales).
    row_gaps = np.diff(row_ys)
    row_gaps = row_gaps[row_gaps > 0.001]
    min_row_spacing = float(row_gaps.min()) if row_gaps.size else bbox_h
    px_per_mm_y_needed = 1.0 / min_row_spacing

    # En X, au moins la finesse des lignes (points d'un tramage carrés) : avec des pixels plus larges qu'un point,
    # chaque point noircit tout son pixel et un tramage à 50 % paraît presque entièrement gravé.
    img_w = max(1, min(6000, int(round(max(1200.0, bbox_w * px_per_mm_y_needed)))))
    px_per_mm_x = img_w / bbox_w
    img_h = max(1, min(6000, int(round(bbox_h * px_per_mm_y_needed))))
    px_per_mm_y = img_h / bbox_h

    s_vals = data[:, 4]
    s_nonzero = s_vals[s_vals != 0]
    max_s = float(s_nonzero.max()) if s_nonzero.size else 1.0
    if max_s <= 0:
        max_s = 1.0

    # power[ligne, colonne] : puissance normalisée (0-1), ligne 0 = Y le plus
    # petit. Les chevauchements gardent la puissance la plus forte (ou s'additionnent : `stacked`). Calcul en
    # tableaux : chaque trait devient la suite des pixels qu'il couvre.
    burned = s_vals > 0
    row_idx = np.clip(np.round((row_ys - min_y_data) * px_per_mm_y).astype(np.int64), 0, img_h - 1)[row_of]
    col_a = np.clip(np.round((xa - min_x) * px_per_mm_x).astype(np.int64), 0, img_w - 1)
    # Fin exclue : un point de tramage ne déborde pas sur le pixel du point suivant.
    col_b = np.maximum(col_a + 1, np.minimum(img_w, np.round((xb - min_x) * px_per_mm_x).astype(np.int64)))
    lengths = (col_b - col_a)[burned]
    starts = (row_idx * img_w + col_a)[burned]
    powers = np.clip(s_vals[burned] / max_s, 0.0, 1.0).astype(np.float32)
    first = np.repeat(np.cumsum(lengths) - lengths, lengths)
    pixels = np.repeat(starts, lengths) + (np.arange(int(lengths.sum())) - first)
    power_arr = np.zeros(img_h * img_w, dtype=np.float32)
    if stacked:
        np.add.at(power_arr, pixels, np.repeat(powers, lengths))
        deepest = float(power_arr.max())
        if deepest > 0:
            power_arr /= deepest
    else:
        np.maximum.at(power_arr, pixels, np.repeat(powers, lengths))
    return power_arr.reshape(img_h, img_w), (min_x, min_y_data, bbox_w, bbox_h), px_per_mm_x, px_per_mm_y


def _scan_direction(data):
    """Angle (degrees, [0, 180[) of the scan lines of `data` (n, 5), or None if the strokes are (mostly) horizontal:
    only the inclined scan of a layer or of the image gives an angle.

    Args:
        data: strokes (n, 5).

    Returns:
        The angle in degrees, or None.
    """
    if not len(data) or np.mean(np.abs(data[:, 3] - data[:, 1]) > 0.01) <= 0.5:
        return None
    dx, dy = data[:, 2] - data[:, 0], data[:, 3] - data[:, 1]
    long_enough = np.hypot(dx, dy) > 0.05
    if not long_enough.any():
        return None
    # Une ligne est parcourue dans un sens puis dans l'autre : l'angle est pris modulo 180°.
    return float(np.median(np.degrees(np.arctan2(dy[long_enough], dx[long_enough])) % 180.0))


def _snap_rows(values, tolerance=0.008):
    """`values` (Y of a scan line, with the rounding noise of the G-Code) grouped: the values less than `tolerance` mm
    from their neighbour of the same line receive their average.

    Args:
        values: array of Y values in mm.
        tolerance: largest gap in mm inside one line.

    Returns:
        A new array of the same shape.
    """
    order = np.argsort(values, kind="stable")
    sorted_values = values[order]
    cluster = np.concatenate(([0], np.cumsum(np.diff(sorted_values) > tolerance)))
    means = np.bincount(cluster, weights=sorted_values) / np.bincount(cluster)
    out = np.empty_like(values)
    out[order] = means[cluster]
    return out


def _power_grid_inclined(data, angle, stacked=False):
    """Like _power_grid for strokes inclined by `angle` degrees: the grid is built in the scan coordinates (horizontal
    lines), then resampled on a grid aligned with the machine axes. Return (grid, rectangle) or None.

    Args:
        data: strokes (n, 5).
        angle: inclination in degrees.
        stacked: add up the passes.

    Returns:
        (grid, (x, y, width, height)), or None.
    """
    box = (float(min(data[:, 0].min(), data[:, 2].min())), float(min(data[:, 1].min(), data[:, 3].min())),
           float(max(data[:, 0].max(), data[:, 2].max())), float(max(data[:, 1].max(), data[:, 3].max())))
    frame = ScanFrame(angle, (box[0] + box[2]) / 2.0, (box[1] + box[3]) / 2.0)
    u1, v1 = frame.to_scan(data[:, 0], data[:, 1])
    u2, v2 = frame.to_scan(data[:, 2], data[:, 3])
    rows = _snap_rows((v1 + v2) / 2.0)
    # Lignes régulièrement espacées (le cas d'un remplissage) : remises sur leur réseau exact. Sans cela le
    # bruit d'arrondi du G-Code rend l'écart minimal un peu trop petit, la grille compte une ligne de trop
    # par rapport aux traits et une rangée reste vide (trait blanc dans l'aperçu).
    distinct = np.unique(rows)
    if len(distinct) > 2:
        gap = float(np.median(np.diff(distinct)))
        if gap > 0.001:
            lattice = distinct[0] + np.round((distinct - distinct[0]) / gap) * gap
            if float(np.abs(lattice - distinct).max()) < 0.02:
                rows = lattice[np.searchsorted(distinct, rows)]
    scan_data = np.column_stack([u1, rows, u2, rows, data[:, 4]])
    grid = _power_grid(scan_data, stacked)
    if grid is None:
        return None
    scan_arr, (min_u, min_v, _w, _h), ppm_u, ppm_v = grid
    width, height = max(box[2] - box[0], 0.01), max(box[3] - box[1], 0.01)
    ppm = min(ppm_u, 6000.0 / width, 6000.0 / height)
    out_w, out_h = max(1, int(math.ceil(width * ppm))), max(1, int(math.ceil(height * ppm)))
    # pixel de sortie (i, j) -> (x, y) machine (ligne 0 = Y le plus petit) -> (u, v) de balayage -> pixel source.
    d = np.array([[1.0 / ppm, 0.0, box[0] + 0.5 / ppm], [0.0, 1.0 / ppm, box[1] + 0.5 / ppm], [0.0, 0.0, 1.0]])
    a = math.radians(angle)
    c, s = math.cos(a), math.sin(a)
    cx, cy = frame.cx, frame.cy
    r_inv = np.array([[c, s, cx - c * cx - s * cy], [-s, c, cy + s * cx - c * cy], [0.0, 0.0, 1.0]])
    sc = np.array([[ppm_u, 0.0, -min_u * ppm_u - 0.5], [0.0, ppm_v, -min_v * ppm_v], [0.0, 0.0, 1.0]])
    m = (sc @ r_inv @ d)[:2]
    power = cv2.warpAffine(scan_arr, m, (out_w, out_h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                           borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    return power, (box[0], box[1], out_w / ppm, out_h / ppm)


def raster_image(raster_strokes, material_rgb, burn_rgb, gamma=1.0, negative=False,
                 transparent_unburned=False, flip=False, stacked=False):
    """Image of the engraving rebuilt from the strokes (position + S power), LaserGRBL style: (array ready for
    pyqtgraph, rectangle (x, y, width, height) in mm), or None if there are fewer than two lines.

    To be called with the strokes of ONE group only: each layer has its own extent and scan density.

    Inclined scan (non horizontal strokes): the image is rebuilt in the scan coordinates, then put back on the
    machine axes (_power_grid_inclined).

    `gamma` < 1 raises low powers (preview only); `negative` swaps engraved and non engraved areas;
    `transparent_unburned`: only the burn is painted (the material is drawn underneath), its opacity following the
    power; `flip` flips the image vertically; `stacked`: the superimposed passes of a relief add up (the deepest is
    the darkest) instead of keeping the strongest power.

    Args:
        raster_strokes: strokes (x1, y1, x2, y2, S) of one group.
        material_rgb: color of the material.
        burn_rgb: color of a burn.
        gamma: below 1 raises low powers.
        negative: swap engraved and intact areas.
        transparent_unburned: paint only the burn.
        flip: flip vertically.
        stacked: add up the passes.

    Returns:
        (image array, (x, y, width, height) in mm), or None.
    """
    data = np.asarray(raster_strokes, dtype=np.float64).reshape(-1, 5)
    angle = _scan_direction(data)
    if angle is None:
        grid = _power_grid(data, stacked)
        if grid is None:
            return None
        power_arr, rect = grid[0], grid[1]
    else:
        grid = _power_grid_inclined(data, angle, stacked)
        if grid is None:
            return None
        power_arr, rect = grid

    if gamma != 1.0:
        power_arr = np.power(power_arr, gamma, dtype=np.float32)
    if negative:
        power_arr = 1.0 - power_arr

    material = np.array(material_rgb, dtype=np.float32)
    burn = np.array(burn_rgb, dtype=np.float32)
    if transparent_unburned and not negative:
        rgba = np.empty(power_arr.shape + (4,), dtype=np.float32)
        rgba[..., :3] = burn
        rgba[..., 3] = power_arr * 255.0
        arr = np.clip(rgba, 0, 255).astype(np.uint8)
    else:
        rgb = material + power_arr[..., None] * (burn - material)
        arr = np.clip(rgb, 0, 255).astype(np.uint8)
    pg_array = arr.transpose(1, 0, 2)
    if flip:
        pg_array = pg_array[:, ::-1]
    return pg_array, rect


class BurnTracker:
    """Live tracking of the engraving: which burnt strokes of the displayed G-Code are already done, according to the
    head position (GRBL status reports) and the lines accepted by GRBL ("ok").

        tracker = BurnTracker(preview.burn_line_idx, preview.burn_segments)
        tracker.lines_acked = 120
        tracker.update(x, y)
        xs, ys = tracker.points()      # strokes already engraved, to draw in red
    """

    WINDOW = 200          # traits examinés au plus autour de la position de la tête
    ON_PATH_MM = 0.5      # distance tête / trait en dessous de laquelle la tête est « sur » le trait
    PLANNER_LEAD = 15     # mouvements que GRBL peut avoir acceptés (« ok ») sans les avoir faits

    def __init__(self, burn_line_idx=(), burn_segments=()):
        self.line_idx = np.asarray(burn_line_idx, dtype=np.int64)
        self.segments = np.asarray(burn_segments, dtype=float).reshape(-1, 4)
        n = len(self.segments)
        # Données prêtes à tracer : x1, x2, NaN pour chaque trait.
        self._xs = np.column_stack([self.segments[:, 0], self.segments[:, 2], np.full(n, np.nan)]).ravel()
        self._ys = np.column_stack([self.segments[:, 1], self.segments[:, 3], np.full(n, np.nan)]).ravel()
        self.done = 0
        self.lines_acked = 0
        self._partial = None

    def reset(self):
        """New job on the same G-Code: nothing is engraved any more."""
        self.done = 0
        self.lines_acked = 0
        self._partial = None

    def update(self, x, y):
        """Advance according to the (x, y) position of the head.

        The "ok" say up to which line GRBL may have gone: the head is on one of the strokes accepted and not yet
        marked as engraved. The closest one is taken (the first in case of a tie, for superimposed passes): the
        previous strokes are engraved, and this one is up to the head. If the head is on no stroke (idle move,
        overscan, position shifted by G92), advance at least up to the strokes GRBL has necessarily finished (the
        "ok" minus the moves it can keep in memory). Return False if there is no stroke.

        Args:
            x: head X in mm.
            y: head Y in mm.

        Returns:
            False if there is no stroke.
        """
        segs = self.segments
        if not len(segs):
            return False
        done = self.done
        accepted = int(np.searchsorted(self.line_idx, self.lines_acked))
        partial = None
        done = max(done, accepted - self.PLANNER_LEAD)
        hi = min(accepted, done + self.WINDOW)
        if hi > done:
            window = segs[done:hi]
            ax, ay, bx, by = window[:, 0], window[:, 1], window[:, 2], window[:, 3]
            dx, dy = bx - ax, by - ay
            length2 = dx * dx + dy * dy
            t = np.where(length2 > 0, ((x - ax) * dx + (y - ay) * dy) / np.where(length2 > 0, length2, 1), 0.0)
            t = np.clip(t, 0.0, 1.0)
            px, py = ax + t * dx, ay + t * dy
            dist = np.hypot(x - px, y - py)
            best = float(dist.min())
            if best <= self.ON_PATH_MM:
                k = int(np.flatnonzero(dist <= best + 0.05)[0])
                done += k
                partial = (ax[k], ay[k], px[k], py[k])
        self.done = done
        self._partial = partial
        return True

    def finish(self, clean_finish):
        """End of the job: everything is engraved if the job ended normally, otherwise the tracking stays as is (it
        shows how far the engraving went). Return True if the tracking changed.

        Args:
            clean_finish: the job ended normally.

        Returns:
            True if the tracking changed.
        """
        if clean_finish:
            self.done = len(self.segments)
            self._partial = None
            return True
        return False

    def points(self):
        """(xs, ys) of the strokes already engraved, including the part of the current stroke up to the head; NaN
        between two strokes.

        Returns:
            (xs, ys) arrays in mm.
        """
        n = 3 * self.done
        xs, ys = self._xs[:n], self._ys[:n]
        if self._partial is not None:
            ax, ay, px, py = self._partial
            xs = np.concatenate([xs, [ax, px, np.nan]])
            ys = np.concatenate([ys, [ay, py, np.nan]])
        return xs, ys
