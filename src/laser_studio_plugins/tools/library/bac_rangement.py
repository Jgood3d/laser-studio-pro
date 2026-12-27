"""Desk tray with a low front: bottom, back, front and two sides whose top slopes down to the front, assembled by
short tenons.

Generator of the library (see builders.py), without Qt.
"""
from .assembly import clearance
from .cadre_eclaire import _cadre_poly

# Defaults: the dimensions of the original DXF files (outer dimensions).
BAC_DEFAULTS = {"thickness": 3.0, "clearance": 0.1, "length": 200.0, "width": 86.0, "height_back": 100.0,
                "height_front": 70.0, "slope": 80.0, "finger": 5.0}
# Distance from the end of an edge to its first tenon (mm): more than the thickest wood.
_BAC_END = 10.0
# Wanted distance between two tenons (mm), and wanted number of gaps on a short edge.
_BAC_PITCH, _BAC_MIN_GAPS = 21.0, 3
# Room kept behind the slope, so that the back panel meets the full height (mm).
_BAC_FLAT = 10.0
# Gap between two parts on the sheet and sheet margin (mm): the default model fits a 300 x 300 mm bed.
_BAC_GAP, _BAC_MARGIN = 4.0, 2.0


def bac_tenons(start, end, finger):
    """Tenons of an edge, spread evenly between `start` and `end`; both parts of a joint use the same ones.

    Args:
        start: beginning of the edge in mm.
        end: end of the edge in mm.
        finger: tenon length in mm.

    Returns:
        A list of (from, to) in mm, at least one.
    """
    first, last = start + _BAC_END + finger / 2, end - _BAC_END - finger / 2
    span = last - first
    gaps = min(max(_BAC_MIN_GAPS, round(span / _BAC_PITCH)), int(span // (2 * finger)))
    if gaps < 1:
        middle = (start + end) / 2
        return [(middle - finger / 2, middle + finger / 2)]
    centres = [first + span * i / gaps for i in range(gaps + 1)]
    return [(c - finger / 2, c + finger / 2) for c in centres]


def _bac_steps(cells, level, tip, backwards=False):
    """Points (abscissa, setback) of an edge at `level`, whose `cells` are at `tip`."""
    points = [p for a, b in cells for p in ((a, level), (a, tip), (b, tip), (b, level))]
    return points[::-1] if backwards else points


def bac_sizes(values):
    """Dimensions used, made consistent: the front never higher than the back, the slope never up to the back panel.

    Args:
        values: settings of the model in mm.

    Returns:
        The tuple (thickness, length, width, back height, front height, slope length, tenon length).
    """
    t, length, width = (float(values[key]) for key in ("thickness", "length", "width"))
    back = float(values["height_back"])
    front = min(float(values["height_front"]), back)
    slope = min(float(values["slope"]), length - t - _BAC_FLAT)
    return t, length, width, back, front, slope, float(values["finger"])


def bac_pieces(values):
    """Parts of the tray: {name: (contour [(u, v)] in mm, width, height)}, v downwards. The bottom, the back and the
    front carry the tenons, which come flush in the notches of the sides; the bottom receives those of the back and
    of the front. The clearance widens the notches only.

    Args:
        values: settings of the model in mm.

    Returns:
        A dictionary {part name: (contour, width, height)}.
    """
    t, length, width, back, front, slope, finger = bac_sizes(values)
    play = clearance(values) / 2

    def notches(cells):
        return [(a - play, b + play) for a, b in cells]

    along = bac_tenons(0.0, length, finger)                       # bottom / sides
    across = bac_tenons(t, width - t, finger)                     # bottom / back and front
    up_back = bac_tenons(0.0, back, finger)                       # heights from the table
    up_front = bac_tenons(0.0, front, finger)

    # Bottom: front on the left. Tenons along the two long edges, notches at both ends.
    bottom = [(0.0, t)] + _bac_steps(along, t, 0.0) + [(length, t)]
    bottom += [(length - d, s) for s, d in _bac_steps(notches(across), 0.0, t)] + [(length, width - t)]
    bottom += _bac_steps(along, width - t, width, backwards=True) + [(0.0, width - t)]
    bottom += [(d, s) for s, d in _bac_steps(notches(across), 0.0, t, backwards=True)]

    def panel(height, up):
        right = [(width - t + d, height - s) for s, d in _bac_steps(up, 0.0, t, backwards=True)]
        left = [(t - d, height - s) for s, d in _bac_steps(up, 0.0, t)]
        under = [(s, height - t + d) for s, d in _bac_steps(across, 0.0, t, backwards=True)]
        return ([(t, 0.0), (width - t, 0.0)] + right + [(width - t, height - t)] + under
                + [(t, height - t)] + left)

    # Side: front on the left, the slope then the flat part at the top.
    side = [(0.0, back - front), (slope, 0.0), (length, 0.0)]
    side += [(length - d, back - s) for s, d in _bac_steps(notches(up_back), 0.0, t, backwards=True)]
    side += [(length, back)] + [(s, back - d) for s, d in _bac_steps(notches(along), 0.0, t, backwards=True)]
    side += [(0.0, back)] + [(d, back - s) for s, d in _bac_steps(notches(up_front), 0.0, t)]
    return {
        "Cote_gauche": (side, length, back),
        "Cote_droit": ([(length - u, v) for u, v in side], length, back),       # mirrored: good face outside
        "Dessous": (bottom, length, width),
        "Arriere": (panel(back, up_back), width, back),
        "Avant": (panel(front, up_front), width, front),
    }


def bac_placement(name, values):
    """Function (u, v, f) -> (x, y, z) which puts the part `name` back into the assembled tray: u, v are the
    coordinates of the contour of `bac_pieces`, f goes from 0 to 1 through the thickness. X goes from the front to
    the back, Y from the right side to the left one (seen from the front), Z upwards.

    Args:
        name: part name, a key of `bac_pieces`.
        values: settings of the model.

    Returns:
        A function (u, v, f) giving (x, y, z) in mm.

    Raises:
        KeyError: unknown part name.
    """
    t, length, width, back, front, _slope, _finger = bac_sizes(values)
    mapping = {
        "Cote_gauche": lambda u, v, f: (u, width - t + f * t, back - v),
        "Cote_droit": lambda u, v, f: (length - u, f * t, back - v),
        "Dessous": lambda u, v, f: (u, v, f * t),
        "Arriere": lambda u, v, f: (length - t + f * t, u, back - v),
        "Avant": lambda u, v, f: (f * t, u, front - v),
    }
    return mapping[name]


def bac_rangement(values):
    """Desk tray with a low front, in five parts; dimensions, wood thickness and tenons adjustable.

    Args:
        values: settings of the model in mm.

    Returns:
        The SVG document.
    """
    pieces = bac_pieces(values)
    positions, top, sheet_w = {}, _BAC_MARGIN, 0.0
    for row in (("Cote_gauche", "Arriere"), ("Cote_droit", "Avant"), ("Dessous",)):
        left = _BAC_MARGIN
        for name in row:
            positions[name] = (left, top)
            left += pieces[name][1] + _BAC_GAP
        sheet_w = max(sheet_w, left - _BAC_GAP + _BAC_MARGIN)
        top += max(pieces[name][2] for name in row) + _BAC_GAP
    sheet_h = top - _BAC_GAP + _BAC_MARGIN
    svg = [
        '<?xml version="1.0" encoding="UTF-8" standalone="no"?>',
        (f'<svg version="1.1" width="{sheet_w:.2f}mm" height="{sheet_h:.2f}mm" '
         f'viewBox="0 0 {sheet_w:.2f} {sheet_h:.2f}"'),
        '     xmlns="http://www.w3.org/2000/svg"',
        '     xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape">',
        '<title>Bac de rangement à façade basse</title>',
        '<g inkscape:groupmode="layer" id="cut" inkscape:label="Cut" fill="none" stroke="#ff0000" stroke-width="0.15">',
    ]
    for name, (ox, oy) in positions.items():
        shifted = [(u + ox, v + oy) for u, v in pieces[name][0]]
        svg.append(f'  <path id="{name.lower()}" inkscape:label="{name}" d="{_cadre_poly(shifted)}"/>')
    svg += ['</g>', '</svg>']
    return "\n".join(svg)
