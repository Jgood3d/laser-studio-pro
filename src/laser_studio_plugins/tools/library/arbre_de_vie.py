"""Family tree of names of the library: the SVG according to the number of names, the mode and the shape, without
Qt.

The tree is a cutting drawing (a disc of 190 mm, pierced by 93 openings: the voids between leaves and branches).
Each name is engraved in a tag (ellipse or heart) and is set in the sheet (content, font, size). Three settings
of the sheet:
  - `count`: number of names (1 to `MAX_NAMES`);
  - `mode`: 0 = tags built into the tree (the tag becomes material: the opening it covers is redrawn around it,
    the name is engraved on it), 1 = tags to glue (the tree stays intact, the tags are cut apart, under the tree,
    without a precise spot);
  - `shape`: 0 = ellipse, 1 = heart.

The spots of the built-in tags and the openings they modify are computed once and for all (data in
`arbre_de_vie_data.py`, without dependency): an opening is only touched by a single tag, so each spot is added
without disturbing the others. builders.py registers `arbre_de_vie_personnalisable` in BUILDERS; the SVG of the
model folder is that of the default values (`python -m laser_studio_plugins.tools.library.builders` rewrites it).
"""
import math

from .arbre_de_vie_data import SLOTS, VOIDS

ARBRE_DEFAULTS = {"count": 5.0, "mode": 0.0, "shape": 0.0}
MAX_NAMES = min(len(SLOTS[0]), len(SLOTS[1]))

TREE_SIZE_MM = 190.0                    # le disque de l'arbre : diamètre, et largeur de la planche
CENTER_MM = 95.0
ELLIPSE_MM = (38.0, 15.0)               # largeur, hauteur du cartouche
HEART_MM = (30.0, 27.0)
NAME_SIZE_MM = {0: 7.5, 1: 6.0}         # taille du prénom (ellipse, coeur)
LOOSE_GAP_MM = 3.0                      # écart entre cartouches à coller
LOOSE_TOP_MM = 12.0                     # écart entre l'arbre et la première rangée de cartouches

_STROKE = "fill:none;stroke:#ff0000;stroke-width:0.2"
_TEXT_STYLE = ("font-weight:bold;font-size:{size:.1f}px;line-height:1.25;font-family:'Dancing Script';"
               "-inkscape-font-specification:'Dancing Script Bold';text-anchor:middle;text-align:center;"
               "fill:#000000")


def _ellipse_pts(cx, cy, w, h, n=96):
    return [(cx + w / 2 * math.cos(2 * math.pi * k / n), cy + h / 2 * math.sin(2 * math.pi * k / n))
            for k in range(n)]


def _heart_pts(cx, cy, w, h, n=96):
    raw = []
    for k in range(n):
        t = 2 * math.pi * k / n
        raw.append((16 * math.sin(t) ** 3,
                    -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))))
    xs, ys = [p[0] for p in raw], [p[1] for p in raw]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    return [(cx + (x - (x0 + x1) / 2) / (x1 - x0) * w, cy + (y - (y0 + y1) / 2) / (y1 - y0) * h) for x, y in raw]


def tag_points(shape, cx, cy):
    """Contour (mm) of the tag of shape `shape` (0 ellipse, 1 heart) centred at (cx, cy).

    Args:
        shape: 0 for an ellipse, 1 for a heart.
        cx: X of the centre in mm.
        cy: Y of the centre in mm.

    Returns:
        The list of (x, y) points of the contour.
    """
    if shape == 1:
        return _heart_pts(cx, cy, *HEART_MM)
    return _ellipse_pts(cx, cy, *ELLIPSE_MM)


def _d_flat(flat):
    pts = [(flat[i] / 100.0, flat[i + 1] / 100.0) for i in range(0, len(flat), 2)]
    return _d(pts)


def _d(pts):
    return "M " + " L ".join(f"{x:.2f},{y:.2f}" for x, y in pts) + " Z"


def _name(k, cx, cy, shape):
    size = NAME_SIZE_MM[shape]
    y = cy + 0.32 * size - (1.5 if shape == 1 else 0.0)
    return (f'    <text xml:space="preserve" style="{_TEXT_STYLE.format(size=size)}" x="{cx:.2f}" y="{y:.2f}" '
            f'id="prenom_{k}" inkscape:label="Prénom {k}"><tspan sodipodi:role="line" x="{cx:.2f}" '
            f'y="{y:.2f}">Prénom {k}</tspan></text>')


def arbre_de_vie_personnalisable(values):
    """SVG of the family tree for the settings `values` (count, mode, shape).

    Args:
        values: settings `count` (names), `mode` (0.5 or more: loose tags) and `shape` (0.5 or more:
            hearts).

    Returns:
        The SVG document.
    """
    shape = 1 if float(values.get("shape", 0)) >= 0.5 else 0
    loose = float(values.get("mode", 0)) >= 0.5
    count = max(1, min(MAX_NAMES, int(round(float(values.get("count", 5))))))
    slots = SLOTS[shape][:count]

    replaced = {}
    if not loose:
        for slot in slots:
            replaced.update(slot["voids"])
    cut = [f'    <circle cx="{CENTER_MM:.2f}" cy="{CENTER_MM:.2f}" r="{TREE_SIZE_MM / 2:.2f}" id="contour"/>']
    for i, flat in enumerate(VOIDS):
        if i not in replaced:
            cut.append(f'    <path id="ajour{i + 1}" d="{_d_flat(flat)}"/>')
            continue
        for j, piece in enumerate(replaced[i]):
            cut.append(f'    <path id="ajour{i + 1}_{j + 1}" d="{_d_flat(piece)}"/>')

    names = []
    height = TREE_SIZE_MM
    if loose:
        w, h = HEART_MM if shape else ELLIPSE_MM
        columns = max(1, int((TREE_SIZE_MM + LOOSE_GAP_MM) // (w + LOOSE_GAP_MM)))
        rows = -(-count // columns)
        top = TREE_SIZE_MM + LOOSE_TOP_MM
        height = top + rows * h + (rows - 1) * LOOSE_GAP_MM
        for k in range(count):
            row, col = divmod(k, columns)
            in_row = min(columns, count - row * columns)
            left = (TREE_SIZE_MM - (in_row * w + (in_row - 1) * LOOSE_GAP_MM)) / 2.0
            cx = left + w / 2 + col * (w + LOOSE_GAP_MM)
            cy = top + h / 2 + row * (h + LOOSE_GAP_MM)
            cut.append(f'    <path id="cartouche{k + 1}" d="{_d(tag_points(shape, cx, cy))}"/>')
            names.append(_name(k + 1, cx, cy, shape))
    else:
        for k, slot in enumerate(slots):
            names.append(_name(k + 1, slot["c"][0] / 100.0, slot["c"][1] / 100.0, shape))

    svg = [
        "<?xml version='1.0' encoding='UTF-8'?>",
        ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" '
         'xmlns:sodipodi="http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd" '
         f'width="{TREE_SIZE_MM:.0f}mm" height="{height:.2f}mm" viewBox="0 0 {TREE_SIZE_MM:.0f} {height:.2f}" '
         'version="1.1">'),
        "  <title>Arbre de vie</title>",
        f'  <g inkscape:groupmode="layer" inkscape:label="Cut" id="cut" style="{_STROKE}">',
        *cut,
        "  </g>",
        '  <g inkscape:groupmode="layer" inkscape:label="Engrave" id="engrave" style="display:inline">',
        *names,
        "  </g>",
        "</svg>",
    ]
    return chr(10).join(svg) + chr(10)
