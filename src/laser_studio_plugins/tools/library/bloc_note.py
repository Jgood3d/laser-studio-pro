"""Notepad and pen holder: two glued plates, a solid bottom and a hollowed top.

Generator of the library (see builders.py), without Qt.
"""
import math

# --- Support bloc-note et stylo (deux plaques collées : un fond plein et un dessus évidé) -------------------------

# Marge de la plaque, à gauche du bloc-note et à droite du stylo (mm).
NOTEPAD_EDGE_MARGIN_MM = 14.875
# Pont de matière entre le bloc-note et le stylo (mm).
NOTEPAD_PEN_GAP_MM = 9.75
# Marge de la plaque au-delà des deux bouts du stylo (mm).
NOTEPAD_PEN_END_MARGIN_MM = 15.0
# Bande de matière libre, au-dessus et en dessous du bloc-note : le prénom et la date s'y gravent (mm).
NOTEPAD_TEXT_ZONE_MM = 46.0
# Écart entre les deux plaques sur la planche (mm).
NOTEPAD_PIECE_GAP_MM = 10.0

_NAME_SIZE_MM = 14.0
_DATE_SIZE_MM = 8.0
_STROKE = "fill:none;stroke:#ff0000;stroke-width:0.2"
_TEXT_STYLE = ("font-weight:bold;font-size:{size:.1f}px;line-height:1.25;font-family:'Dancing Script';"
               "-inkscape-font-specification:'Dancing Script Bold';text-anchor:middle;text-align:center;"
               "fill:#000000")

def notepad_holder_plate(values):
    """(width, height) in mm of a plate of the notepad and pen holder.

    Args:
        values: settings `bloc_w`, `bloc_h`, `pen_w`, `pen_l` in mm.

    Returns:
        The pair (width, height) in mm.
    """
    width = (2 * NOTEPAD_EDGE_MARGIN_MM + values["bloc_w"] + NOTEPAD_PEN_GAP_MM + values["pen_w"])
    height = max(values["pen_l"] + 2 * NOTEPAD_PEN_END_MARGIN_MM, values["bloc_h"] + 2 * NOTEPAD_TEXT_ZONE_MM)
    return width, height


NOTEPAD_DEFAULTS = {
    "bloc_w": 78.0,
    "bloc_h": 78.0,
    "pen_w": 12.5,
    "pen_l": 140.0,
    "motif": 0.0,
    "curve_side": 3.0,
    "curve_tb": 0.0,
}

# Motifs décoratifs dans la bande entre bloc-note et stylo (0 = aucun).
NOTEPAD_MOTIF_NONE = 0
NOTEPAD_MOTIF_POINTS = 1
NOTEPAD_MOTIF_LOSANGES = 2
NOTEPAD_MOTIF_FEUILLES = 3
NOTEPAD_MOTIF_TIRETS = 4
NOTEPAD_MOTIF_CHEVRONS = 5
NOTEPAD_MOTIF_COEURS = 6
NOTEPAD_MOTIF_HEXAGONES = 7
NOTEPAD_MOTIF_GOUTTES = 8


def _rounded_rect(x, y, w, h, r):
    """Rectangle with rounded corners (radius r, bounded to the half side)."""
    r = min(float(r), w / 2.0, h / 2.0)
    if r <= 0:
        return (f"M {x:.4f} {y:.4f} L {x + w:.4f} {y:.4f} L {x + w:.4f} {y + h:.4f} "
                f"L {x:.4f} {y + h:.4f} Z")
    return (
        f"M {x + r:.4f} {y:.4f} "
        f"L {x + w - r:.4f} {y:.4f} "
        f"A {r:.4f} {r:.4f} 0 0 1 {x + w:.4f} {y + r:.4f} "
        f"L {x + w:.4f} {y + h - r:.4f} "
        f"A {r:.4f} {r:.4f} 0 0 1 {x + w - r:.4f} {y + h:.4f} "
        f"L {x + r:.4f} {y + h:.4f} "
        f"A {r:.4f} {r:.4f} 0 0 1 {x:.4f} {y + h - r:.4f} "
        f"L {x:.4f} {y + r:.4f} "
        f"A {r:.4f} {r:.4f} 0 0 1 {x + r:.4f} {y:.4f} Z"
    )


def _organic_outer(x, y, w, h, r, belly_side=3.0, belly_tb=0.0):
    """Outer plate: rounded corners + optional concave curves. belly_side: depth of the long sides (left/right), mm.
    belly_tb: depth of the top and bottom, mm (0 = straight).

    Args:
        x: left in mm.
        y: top in mm.
        w: width in mm.
        h: height in mm.
        r: corner radius in mm.
        belly_side: depth of the hollow of the left and right sides in mm.
        belly_tb: depth of the hollow of the top and bottom in mm.

    Returns:
        The SVG path data.
    """
    r = min(float(r), w / 2.0, h / 2.0)
    bs = max(0.0, min(float(belly_side), w / 6.0, max(0.0, (h / 2.0) - r - 1.0)))
    bt = max(0.0, min(float(belly_tb), h / 6.0, max(0.0, (w / 2.0) - r - 1.0)))
    mid_x = x + w / 2.0
    mid_y = y + h / 2.0

    # Top edge (left to right), optional concave (control points pull down)
    if bt > 0.05:
        top = (
            f"M {x + r:.4f} {y:.4f} "
            f"C {x + r + (mid_x - x - r) * 0.35:.4f} {y + bt:.4f} "
            f"{mid_x + (x + w - r - mid_x) * 0.35:.4f} {y + bt:.4f} "
            f"{x + w - r:.4f} {y:.4f} "
        )
    else:
        top = f"M {x + r:.4f} {y:.4f} L {x + w - r:.4f} {y:.4f} "

    top_right_arc = f"A {r:.4f} {r:.4f} 0 0 1 {x + w:.4f} {y + r:.4f} "

    # Right side (top to bottom), optional concave (control points pull left)
    if bs > 0.05:
        right = (
            f"C {x + w - bs:.4f} {y + r + (mid_y - y - r) * 0.35:.4f} "
            f"{x + w - bs:.4f} {mid_y + (y + h - r - mid_y) * 0.35:.4f} "
            f"{x + w:.4f} {y + h - r:.4f} "
        )
    else:
        right = f"L {x + w:.4f} {y + h - r:.4f} "

    bot_right_arc = f"A {r:.4f} {r:.4f} 0 0 1 {x + w - r:.4f} {y + h:.4f} "

    # Bottom edge (right to left), optional concave (control points pull up)
    if bt > 0.05:
        bot = (
            f"C {mid_x + (x + w - r - mid_x) * 0.35:.4f} {y + h - bt:.4f} "
            f"{x + r + (mid_x - x - r) * 0.35:.4f} {y + h - bt:.4f} "
            f"{x + r:.4f} {y + h:.4f} "
        )
    else:
        bot = f"L {x + r:.4f} {y + h:.4f} "

    bot_left_arc = f"A {r:.4f} {r:.4f} 0 0 1 {x:.4f} {y + h - r:.4f} "

    # Left side (bottom to top), optional concave (control points pull right)
    if bs > 0.05:
        left = (
            f"C {x + bs:.4f} {mid_y + (y + h - r - mid_y) * 0.35:.4f} "
            f"{x + bs:.4f} {y + r + (mid_y - y - r) * 0.35:.4f} "
            f"{x:.4f} {y + r:.4f} "
        )
    else:
        left = f"L {x:.4f} {y + r:.4f} "

    top_left_arc = f"A {r:.4f} {r:.4f} 0 0 1 {x + r:.4f} {y:.4f} Z"

    return top + top_right_arc + right + bot_right_arc + bot + bot_left_arc + left + top_left_arc


def _stadium(x, y, w, h):
    """Capsule (semicircular ends): more elegant pen slot."""
    r = min(w / 2.0, h / 2.0)
    if h >= w:
        return (
            f"M {x:.4f} {y + r:.4f} "
            f"A {r:.4f} {r:.4f} 0 0 1 {x + w:.4f} {y + r:.4f} "
            f"L {x + w:.4f} {y + h - r:.4f} "
            f"A {r:.4f} {r:.4f} 0 0 1 {x:.4f} {y + h - r:.4f} Z"
        )
    return _rounded_rect(x, y, w, h, r)


def _circle(cx, cy, r):
    return (
        f"M {cx - r:.4f} {cy:.4f} "
        f"A {r:.4f} {r:.4f} 0 1 0 {cx + r:.4f} {cy:.4f} "
        f"A {r:.4f} {r:.4f} 0 1 0 {cx - r:.4f} {cy:.4f} Z"
    )


def _diamond(cx, cy, s):
    return (
        f"M {cx:.4f} {cy - s:.4f} L {cx + s:.4f} {cy:.4f} "
        f"L {cx:.4f} {cy + s:.4f} L {cx - s:.4f} {cy:.4f} Z"
    )


def _leaf(cx, cy, w, h):
    return (
        f"M {cx:.4f} {cy - h / 2:.4f} "
        f"Q {cx + w / 2:.4f} {cy:.4f} {cx:.4f} {cy + h / 2:.4f} "
        f"Q {cx - w / 2:.4f} {cy:.4f} {cx:.4f} {cy - h / 2:.4f} Z"
    )


def _chevron(cx, cy, w, h):
    t = 1.2
    return (
        f"M {cx - w / 2:.4f} {cy - h / 2:.4f} L {cx:.4f} {cy + h / 2:.4f} "
        f"L {cx + w / 2:.4f} {cy - h / 2:.4f} L {cx + w / 2 - t:.4f} {cy - h / 2:.4f} "
        f"L {cx:.4f} {cy + h / 2 - t * 1.4:.4f} L {cx - w / 2 + t:.4f} {cy - h / 2:.4f} Z"
    )


def _heart(cx, cy, s):
    return (
        f"M {cx:.4f} {cy + s * 0.7:.4f} "
        f"C {cx - s:.4f} {cy + s * 0.1:.4f} {cx - s:.4f} {cy - s * 0.5:.4f} "
        f"{cx:.4f} {cy - s * 0.15:.4f} "
        f"C {cx + s:.4f} {cy - s * 0.5:.4f} {cx + s:.4f} {cy + s * 0.1:.4f} "
        f"{cx:.4f} {cy + s * 0.7:.4f} Z"
    )


def _hexagon(cx, cy, r):
    pts = []
    for k in range(6):
        a = math.radians(60 * k - 30)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    d = f"M {pts[0][0]:.4f} {pts[0][1]:.4f}"
    for x, y in pts[1:]:
        d += f" L {x:.4f} {y:.4f}"
    return d + " Z"


def _teardrop(cx, cy, w, h):
    return (
        f"M {cx:.4f} {cy - h / 2:.4f} "
        f"C {cx + w:.4f} {cy - h / 4:.4f} {cx + w:.4f} {cy + h / 4:.4f} "
        f"{cx:.4f} {cy + h / 2:.4f} "
        f"C {cx - w:.4f} {cy + h / 4:.4f} {cx - w:.4f} {cy - h / 4:.4f} "
        f"{cx:.4f} {cy - h / 2:.4f} Z"
    )


# Par motif : (nombre voulu, encombrement vertical d'un motif en mm). Un petit bloc-note laisse moins de place :
# le nombre de motifs baisse pour qu'il reste NOTEPAD_MOTIF_MIN_GAP_MM entre deux motifs (un seul s'il tient).
NOTEPAD_MOTIF_MIN_GAP_MM = 2.0
_NOTEPAD_MOTIF_SIZE = {
    NOTEPAD_MOTIF_POINTS: (5, 3.2),
    NOTEPAD_MOTIF_LOSANGES: (4, 4.4),
    NOTEPAD_MOTIF_FEUILLES: (3, 14.0),
    NOTEPAD_MOTIF_TIRETS: (6, 6.0),
    NOTEPAD_MOTIF_CHEVRONS: (4, 7.0),
    NOTEPAD_MOTIF_COEURS: (3, 3.2),
    NOTEPAD_MOTIF_HEXAGONES: (4, 4.6),
    NOTEPAD_MOTIF_GOUTTES: (3, 12.0),
}


def _notepad_motif_count(kind, span):
    """Number of motifs of this type which fit in a band of `span` mm (at most the wanted number; 0 if not even one
    fits).

    Args:
        kind: motif type.
        span: length of the band in mm.

    Returns:
        The number of motifs.
    """
    wanted, height = _NOTEPAD_MOTIF_SIZE[kind]
    if height > span:
        return 0
    gap = NOTEPAD_MOTIF_MIN_GAP_MM
    # Les tirets gardent aussi un espace à chaque bout de la bande ; les autres motifs sont centrés dans leur part.
    room = span - gap if kind == NOTEPAD_MOTIF_TIRETS else span
    return max(1, min(wanted, int(room // (height + gap))))


def _notepad_motifs(kind, gap_cx, gap_top, gap_bot):
    """List of SVG paths for the decorative motif (band between pad and pen)."""
    kind = int(round(float(kind)))
    if kind <= 0 or kind not in _NOTEPAD_MOTIF_SIZE:
        return []
    span = gap_bot - gap_top
    count = _notepad_motif_count(kind, span)
    if count <= 0:
        return []

    def row(n, fn):
        out = []
        for i in range(n):
            t = (i + 0.5) / n
            cy = gap_top + t * span
            out.append(fn(cy))
        return out

    if kind == NOTEPAD_MOTIF_POINTS:
        return row(count, lambda cy: _circle(gap_cx, cy, 1.6))
    if kind == NOTEPAD_MOTIF_LOSANGES:
        return row(count, lambda cy: _diamond(gap_cx, cy, 2.2))
    if kind == NOTEPAD_MOTIF_FEUILLES:
        return row(count, lambda cy: _leaf(gap_cx, cy, 4.5, 14.0))
    if kind == NOTEPAD_MOTIF_TIRETS:
        n, dash_h = count, 6.0
        gap_h = (span - n * dash_h) / (n + 1)
        out = []
        for i in range(n):
            y = gap_top + gap_h + i * (dash_h + gap_h)
            out.append(_stadium(gap_cx - 1.0, y, 2.0, dash_h))
        return out
    if kind == NOTEPAD_MOTIF_CHEVRONS:
        return row(count, lambda cy: _chevron(gap_cx, cy, 5.0, 7.0))
    if kind == NOTEPAD_MOTIF_COEURS:
        return row(count, lambda cy: _heart(gap_cx, cy, 3.2))
    if kind == NOTEPAD_MOTIF_HEXAGONES:
        return row(count, lambda cy: _hexagon(gap_cx, cy, 2.3))
    if kind == NOTEPAD_MOTIF_GOUTTES:
        return row(count, lambda cy: _teardrop(gap_cx, cy, 2.8, 12.0))
    return []


def _text(ident, label, x, y, size, content):
    return (
        f'    <text xml:space="preserve" style="{_TEXT_STYLE.format(size=size)}"\n'
        f'          x="{x:.4f}" y="{y:.4f}" id="{ident}" inkscape:label="{label}">\n'
        f'      <tspan sodipodi:role="line" id="{ident}_ligne" style="fill:#000000" '
        f'x="{x:.4f}" y="{y:.4f}">{content}</tspan>\n    </text>\n'
    )


def notepad_holder_svg(values):
    """Notepad and pen holder: top (opening + slot + optional motif) and solid bottom. Rounded corners, slightly
    concave sides, capsule pen slot. Motif 0–8.

    Args:
        values: settings: notepad and pen dimensions in mm, `motif` (0 to 8), `curve_side`, `curve_tb`.

    Returns:
        The SVG document.
    """
    width, height = notepad_holder_plate(values)
    bloc_w, bloc_h = values["bloc_w"], values["bloc_h"]
    pen_w, pen_l = values["pen_w"], values["pen_l"]
    motif = values.get("motif", 0)
    curve_side = float(values.get("curve_side", 3.0))
    curve_tb = float(values.get("curve_tb", 0.0))
    bloc_x, bloc_y = NOTEPAD_EDGE_MARGIN_MM, (height - bloc_h) / 2
    pen_x, pen_y = bloc_x + bloc_w + NOTEPAD_PEN_GAP_MM, (height - pen_l) / 2
    back_x = width + NOTEPAD_PIECE_GAP_MM
    sheet_w = back_x + width
    zone = (height - bloc_h) / 2
    centre_x = bloc_x + bloc_w / 2
    r_outer = min(12.0, width / 6.0, height / 8.0)
    r_bloc = min(6.0, bloc_w / 6.0, bloc_h / 6.0)
    paths = [
        ("dessus_contour", _organic_outer(0, 0, width, height, r_outer, curve_side, curve_tb)),
        ("dessus_bloc_note", _rounded_rect(bloc_x, bloc_y, bloc_w, bloc_h, r_bloc)),
        ("dessus_stylo", _stadium(pen_x, pen_y, pen_w, pen_l)),
        ("fond_contour", _organic_outer(back_x, 0, width, height, r_outer, curve_side, curve_tb)),
    ]
    gap_cx = bloc_x + bloc_w + NOTEPAD_PEN_GAP_MM / 2
    gap_top, gap_bot = bloc_y + 8.0, bloc_y + bloc_h - 8.0
    for i, d in enumerate(_notepad_motifs(motif, gap_cx, gap_top, gap_bot)):
        paths.append((f"motif_{i + 1}", d))
    cut = "".join(
        f'    <path id="{ident}" style="{_STROKE}" d="{d}"/>\n' for ident, d in paths
    )
    texts = (
        _text("text_prenom", "Prénom", centre_x, zone / 2 + 0.3 * _NAME_SIZE_MM, _NAME_SIZE_MM, "Prénom")
        + _text("text_date", "Date", centre_x, height - zone / 2 + 0.33 * _DATE_SIZE_MM, _DATE_SIZE_MM, "2026")
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<svg xmlns="http://www.w3.org/2000/svg" '
        'xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape"\n'
        '     xmlns:sodipodi="http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd"\n'
        f'     version="1.1" width="{sheet_w:.2f}mm" height="{height:.2f}mm" '
        f'viewBox="0 0 {sheet_w:.2f} {height:.2f}">\n'
        '  <title>Support bloc-note et stylo</title>\n'
        '  <g inkscape:groupmode="layer" inkscape:label="Cut" id="cut" '
        'style="display:inline">\n'
        f'{cut}  </g>\n'
        '  <g inkscape:groupmode="layer" inkscape:label="Engrave" id="engrave" '
        'style="display:inline">\n'
        f'{texts}  </g>\n'
        '</svg>\n'
    )
