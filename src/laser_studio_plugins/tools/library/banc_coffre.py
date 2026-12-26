"""Chest bench: parametric thickness, tenons, text on the backrest.

Generator of the library (see builders.py), without Qt.
"""
import json
import math

from .assembly import DEFAULT_CLEARANCE, clearance

# --- Banc coffre (épaisseur paramétrique, tenons, texte sur dossier) ----------------------------------------

BANC_GEOM = json.loads(
    '{"T_base":3.0,"parts":{"arriere":{"pts":[[70.5189,-54.6576],[72.3761,-53.3978],[73.7879,-51.7068],[7'
    '4.6855,-49.6951],[75.0,-47.4731],[75.0,71.0],[-75.0,71.0],[-75.0,-47.4731],[-74.6855,-49.6951],[-73.'
    '7879,-51.7068],[-72.3761,-53.3978],[-70.5189,-54.6576],[-62.0924,-58.4879],[-53.5105,-61.8074],[-44.'
    '7955,-64.6163],[-35.9696,-66.9144],[-27.0548,-68.7019],[-18.0736,-69.9786],[-9.0479,-70.7447],[-0.0,'
    '-71.0],[9.0479,-70.7447],[18.0736,-69.9786],[27.0548,-68.7019],[35.9696,-66.9144],[44.7955,-64.6163]'
    ',[53.5105,-61.8074],[62.0924,-58.4879],[70.5189,-54.6576]],"closed":true},"cote":{"pts":[[78.0,0.0],'
    '[77.9418,0.588],[77.7716,1.1481],[77.496,1.6644],[77.1213,2.1213],[76.6644,2.496],[76.1481,2.7716],['
    '75.588,2.9418],[75.0,3.0],[-21.4375,3.0],[-22.6052,2.7642],[-23.5588,2.1213],[-24.2017,1.1677],[-24.'
    '4375,0.0],[-24.4375,-38.41],[-24.4182,-38.966],[-24.3603,-39.5187],[-24.2642,-40.066],[-24.1302,-40.'
    '606],[-22.2822,-46.2828],[-20.033,-51.7872],[-17.3957,-57.0992],[-14.3829,-62.1987],[-11.0075,-67.06'
    '58],[-7.2823,-71.6805],[-3.2201,-76.0228],[1.1663,-80.0727],[2.3232,-80.8985],[3.5976,-81.5027],[4.9'
    '584,-81.8737],[6.3742,-82.0],[75.0,-82.0],[76.1677,-81.7642],[77.1213,-81.1213],[77.7642,-80.1677],['
    '78.0,-79.0],[78.0,-64.0],[75.7031,-58.0596],[74.0625,-51.9609],[73.0781,-45.7568],[72.75,-39.5],[73.'
    '0781,-33.2432],[74.0625,-27.0391],[75.7031,-20.9404],[78.0,-15.0],[78.0,0.0]],"closed":true,"circles'
    '":[[5.0,-4.0,2.95]]},"dessous":{"pts":[[-75.0,0.0],[-75.0,-82.0],[75.0,-82.0],[75.0,0.0],[-75.0,0.0]'
    '],"closed":true},"avant":{"pts":[[75.0,6.5],[75.0,68.0],[-75.0,68.0],[-75.0,6.5],[75.0,6.5]],"closed'
    '":true},"dessus":{"pts":[[-75.0,-83.0],[-74.8428,-83.7785],[-74.4142,-84.4142],[-73.7785,-84.8428],['
    '-73.0,-85.0],[73.0,-85.0],[73.7785,-84.8428],[74.4142,-84.4142],[74.8428,-83.7785],[75.0,-83.0],[75.'
    '0,-6.5],[78.0,-6.5],[78.0,-1.5],[-78.0,-1.5],[-78.0,-6.5],[-75.0,-6.5],[-75.0,-83.0]],"closed":true}'
    '}}'
)

BANC_DEFAULTS = {"thickness": 3.0, "clearance": 0.1}
# Face basse du dessous, dans le repère du côté (sx) : fixe, le dessous grandit vers le haut avec l'épaisseur.
BANC_BOTTOM_FACE_SX = 71.05
# Trou de pivot : rayon d'origine (3 mm), agrandi pour laisser passer la diagonale de la patte (BANC_TAB_H x T).
BANC_PIVOT_R = 2.95
BANC_PIVOT_PLAY = 0.03
# Pivot du couvercle : dans les DXF d'origine, trou des côtés et pattes du couvercle sont à y = -4 (pattes au ras du
# bord arrière du couvercle). Les deux sont décalés ensemble de BANC_PIVOT_SHIFT vers l'avant ; le couvercle garde son
# bord arrière d'origine et dépasse donc d'autant derrière l'axe du pivot.
BANC_PIVOT_SHIFT = 10.0


def _banc_poly(pts, closed=True):
    d = f"M {pts[0][0]:.3f} {pts[0][1]:.3f}"
    for x, y in pts[1:]:
        d += f" L {x:.3f} {y:.3f}"
    return d + (" Z" if closed else "")


def _banc_circle(cx, cy, r):
    return (
        f"M {cx - r:.3f} {cy:.3f} "
        f"A {r:.3f} {r:.3f} 0 1 0 {cx + r:.3f} {cy:.3f} "
        f"A {r:.3f} {r:.3f} 0 1 0 {cx - r:.3f} {cy:.3f} Z"
    )


def _banc_shift(pts, dx, dy):
    return [(x + dx, y + dy) for x, y in pts]


def _banc_bbox(pts):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)



# Centres issus de l'assemblage 3D (partagés tenons / mortaises)
# Mapping côté : Y = -sx+78, Z = sy+39.5
BANC_TAB_H = 5.0             # hauteur des pattes couvercle
BANC_HOLE_Y = -4.0 - BANC_PIVOT_SHIFT      # centre du trou de pivot (sy) = des pattes du couvercle (DXF : -4)


def _banc_tabbed_edge(x_outer, y_from, y_to, T, centers, tab_len):
    """Points of a vertical edge x = x_outer, from y_from (excluded) to y_to (included), tenons of length `tab_len`
    centred on `centers` and of depth T (outwards: sign of x_outer). The path may go up or down: the drawing is
    the same, in the other direction.

    Args:
        x_outer: X of the edge in mm, its sign giving the outward side.
        y_from: Y where the path starts.
        y_to: Y where the path ends.
        T: depth of the tenons in mm.
        centers: Y of the tenon centres.
        tab_len: length of a tenon in mm.

    Returns:
        The list of (x, y) points, `y_from` excluded.
    """
    sign = 1.0 if x_outer >= 0 else -1.0
    x_tip = x_outer + sign * T
    lo, hi = min(y_from, y_to), max(y_from, y_to)
    pts = [(x_outer, lo)]
    for c in sorted(centers):
        a, b = max(c - tab_len / 2, lo), min(c + tab_len / 2, hi)
        if a >= b:
            continue
        pts += [(x_outer, a), (x_tip, a), (x_tip, b), (x_outer, b)]
    pts.append((x_outer, hi))
    pts = _banc_dedupe(pts)
    if y_from > y_to:
        pts.reverse()
    return pts[1:]


def _banc_dedupe(pts):
    out = []
    for p in pts:
        if not out or abs(out[-1][0] - p[0]) > 1e-9 or abs(out[-1][1] - p[1]) > 1e-9:
            out.append(p)
    return out


def _banc_tabbed_rect(x0, y0, x1, y1, T, centers, tab_len):
    """Rectangle with tenons on both sides (x0 and x1), aligned on the mortise centres."""
    pts = [(x0, y0), (x1, y0)]
    pts += _banc_tabbed_edge(x1, y0, y1, T, centers, tab_len)
    pts.append((x0, y1))
    pts += _banc_tabbed_edge(x0, y1, y0, T, centers, tab_len)
    return _banc_dedupe(pts[:-1])


def _banc_arriere_tabs(pts, T, centers, tab_len):
    """Backrest, curved edge AT THE TOP (real assembly): the DXF (curve at the bottom) is flipped vertically, the
    flat edge then rests on the floor. Tenons on both uprights, centred on `centers` (heights above the flat
    edge, like the mortises of the sides above the floor).

    Args:
        pts: backrest contour of the DXF.
        T: wood thickness in mm.
        centers: heights of the tenons above the flat edge in mm.
        tab_len: length of a tenon in mm.

    Returns:
        The contour with its tenons.
    """
    flipped = [(x, -y) for x, y in pts]
    y_flat = min(y for _, y in flipped)                         # bord plat (bas)
    y_top = min(y for x, y in flipped if abs(abs(x) - 75.0) < 1e-6 and y > y_flat + 1.0)  # haut des montants
    curve = sorted((p for p in flipped if p[1] > y_top + 1e-6), key=lambda p: -p[0])
    ctr = [y_flat + c for c in centers]
    out = [(-75.0, y_flat), (75.0, y_flat)]
    out += _banc_tabbed_edge(75.0, y_flat, y_top, T, ctr, tab_len)
    out += curve
    out.append((-75.0, y_top))
    out += _banc_tabbed_edge(-75.0, y_top, y_flat, T, ctr, tab_len)
    return _banc_dedupe(out[:-1])


def _banc_morph_dessus(pts, T):
    """Lid after the DXF (rounded front corners, original back edge): the two pivot lugs, of depth T, are offset by
    BANC_PIVOT_SHIFT forwards, hence set back from the back edge.

    Args:
        pts: lid contour of the DXF, first point repeated at the end.
        T: depth of the pivot lugs in mm.

    Returns:
        The new contour.
    """
    front = [p for p in pts[:-1] if p[1] <= -83.0 + 1e-6 and abs(p[0]) <= 75.0 + 1e-6]
    tab_ys = [y for x, y in pts if abs(x) > 75.0 + 1e-6]
    back = max(tab_ys)                                   # bord arrière du couvercle (-1,5 dans le DXF)
    y_base, y_tip = min(tab_ys) - BANC_PIVOT_SHIFT, back - BANC_PIVOT_SHIFT
    out = list(front)                                    # (-75, -83) ... (75, -83) en passant par l'avant arrondi
    out += [(75.0, y_base), (75.0 + T, y_base), (75.0 + T, y_tip), (75.0, y_tip), (75.0, back),
            (-75.0, back), (-75.0, y_tip), (-75.0 - T, y_tip), (-75.0 - T, y_base), (-75.0, y_base)]
    return out


def _banc_assembly_centers(T, n=3):
    """Centres of the tenons/mortises derived from the 3D assembly (in world then side coordinates)."""
    # Bas (dessous) : le long de Z, Y=8.5 → sx=69.5
    z0, z1 = -30.0, 28.0
    pitch_z = (z1 - z0) / (2 * n + 1)
    bottom_z = [z0 + (2 * i + 1.5) * pitch_z for i in range(n)]  # centres
    # sy = Z - 39.5
    bottom_sy = [z - 39.5 for z in bottom_z]

    # Avant : le long de Y, Z=-41 → sy=-80.5
    y0, y1 = 14.0, 66.0
    pitch_y = (y1 - y0) / (2 * n + 1)
    front_y = [y0 + (2 * i + 1.5) * pitch_y for i in range(n)]
    # sx = 78 - Y
    front_sx = [78.0 - y for y in front_y]

    # Arrière : le long de Y, Z≈42 → sy≈2.5
    y0b, y1b = 18.0, 88.0
    pitch_yb = (y1b - y0b) / (2 * n + 1)
    back_y = [y0b + (2 * i + 1.5) * pitch_yb for i in range(n)]
    back_sx = [78.0 - y for y in back_y]

    return {
        "bottom_sy": bottom_sy,
        "bottom_z": bottom_z,
        "front_y": front_y,
        "front_sx": front_sx,
        "back_y": back_y,
        "back_sx": back_sx,
        "tab_len_z": pitch_z * 0.9,
        "tab_len_y": pitch_y * 0.9,
        "tab_len_yb": pitch_yb * 0.9,
    }


def _banc_side_slots(T, n=3, clear=DEFAULT_CLEARANCE):
    """Closed mortises of the bottom, aligned on the assembly centres, width = T + clearance."""
    slot_w = T + clear
    c = _banc_assembly_centers(T, n)
    # la face basse du dessous est fixe : la mortaise grandit vers l'intérieur, le pont avec le bord concave du côté
    # (sx = 72,75 au plus étroit) ne dépend donc pas de l'épaisseur
    sx_hi = BANC_BOTTOM_FACE_SX
    sx_lo = sx_hi - slot_w
    half = c["tab_len_z"] / 2
    return [[(sx_lo, sy_c - half), (sx_hi, sy_c - half), (sx_hi, sy_c + half), (sx_lo, sy_c + half)]
            for sy_c in c["bottom_sy"]]


def _banc_side_notches(T, n=3, clear=DEFAULT_CLEARANCE):
    """Open notches of the front and of the backrest: the plate comes flush with the edge of the side. Each is the
    rectangle (sx_a, sx_b, sy_edge, sy_bottom); they merge into the contour (no doubled line).

    Args:
        T: wood thickness in mm.
        n: number of tenons per assembly.
        clear: clearance in mm.

    Returns:
        The pair (front notches, back notches), lists of (sx_a, sx_b, sy_edge, sy_bottom).
    """
    slot_w = T + clear
    c = _banc_assembly_centers(T, n)
    half = c["tab_len_y"] / 2
    front = [(sx - half, sx + half, -82.0, -82.0 + slot_w) for sx in sorted(c["front_sx"])]
    half = c["tab_len_yb"] / 2
    back = []
    for sx in sorted(c["back_sx"], reverse=True):
        sx_a, sx_b = max(sx - half, -20.0), min(sx + half, 70.0)
        if sx_b - sx_a >= 2:
            back.append((sx_a, sx_b, 3.0, 3.0 - slot_w))
    return front, back


def _banc_side_outline(pts, T, clear=DEFAULT_CLEARANCE):
    """Contour of the side with the notches of the front (edge y = -82, increasing sx) and of the backrest (edge y =
    3, decreasing sx) built into the path.

    Args:
        pts: side contour of the DXF.
        T: wood thickness in mm.
        clear: clearance in mm.

    Returns:
        The contour with its notches.
    """
    front, back = _banc_side_notches(T, clear=clear)
    out = []
    for p in pts:
        out.append(p)
        if abs(p[0] - 6.3742) < 1e-3 and abs(p[1] + 82.0) < 1e-3:
            for sx_a, sx_b, edge, bottom in front:
                out += [(sx_a, edge), (sx_a, bottom), (sx_b, bottom), (sx_b, edge)]
        elif abs(p[0] - 75.0) < 1e-3 and abs(p[1] - 3.0) < 1e-3:
            for sx_a, sx_b, edge, bottom in back:
                out += [(sx_b, edge), (sx_b, bottom), (sx_a, bottom), (sx_a, edge)]
    if len(out) > 1 and abs(out[0][0] - out[-1][0]) < 1e-9 and abs(out[0][1] - out[-1][1]) < 1e-9:
        out.pop()                                        # le tracé d'origine répète son point de départ
    return out


def banc_coffre(values):
    """Child chest bench: 2 sides, bottom, front, backrest (curve + text), lid. Parametric thickness (tenons /
    mortises aligned, flush). "Name" engraving zone.

    Args:
        values: settings `thickness` in mm and `clearance`.

    Returns:
        The SVG document.
    """
    T = float(values["thickness"])
    clear = clearance(values)
    margin, gap = 8.0, 12.0
    parts_out = []
    ctr = _banc_assembly_centers(T)

    cote = BANC_GEOM["parts"]["cote"]
    holes = _banc_side_slots(T, clear=clear)
    pivot_r = max(BANC_PIVOT_R, math.hypot(BANC_TAB_H, T) / 2.0 + BANC_PIVOT_PLAY)
    circles = [(c[0], c[1] - BANC_PIVOT_SHIFT, pivot_r) for c in cote.get("circles", [])]
    outline = _banc_side_outline(cote["pts"], T, clear)
    parts_out.append(("cote_1", outline, holes, circles))
    parts_out.append(("cote_2", outline, holes, circles))

    # Le dessous va de la face intérieure de l'avant (sy = -82 + largeur de mortaise) à celle du dossier
    # (sy = 3 - largeur) : sa profondeur (85 - 2 x (T + jeu), 78,8 mm à 3 mm de bois) suit l'épaisseur. Les centres des
    # tenons ne bougent pas.
    slot_w = T + clear
    parts_out.append((
        "dessous",
        _banc_tabbed_rect(-75, -82.0 + slot_w, 75, 3.0 - slot_w, T, ctr["bottom_sy"], ctr["tab_len_z"]),
        [], [],
    ))
    a = BANC_GEOM["parts"]["avant"]["pts"]
    # avant DXF y = hauteur monde Y ; centres = front_y
    parts_out.append((
        "avant",
        _banc_tabbed_rect(-75, min(p[1] for p in a), 75, max(p[1] for p in a),
                          T, ctr["front_y"], ctr["tab_len_y"]),
        [], [],
    ))
    arr = BANC_GEOM["parts"]["arriere"]["pts"]
    parts_out.append((
        "arriere",
        _banc_arriere_tabs(arr, T, ctr["back_y"], ctr["tab_len_yb"]),
        [], [],
    ))
    parts_out.append((
        "dessus",
        _banc_morph_dessus(BANC_GEOM["parts"]["dessus"]["pts"], T),
        [], [],
    ))


    placed = []
    cx, cy, row_h, max_x = margin, margin, 0, 0
    limit = 450.0
    for name, pts, holes, circles in parts_out:
        minx, miny, maxx, maxy = _banc_bbox(pts)
        for h in holes:
            a0, b0, c0, d0 = _banc_bbox(h)
            minx, miny = min(minx, a0), min(miny, b0)
            maxx, maxy = max(maxx, c0), max(maxy, d0)
        for c in circles:
            minx = min(minx, c[0] - c[2])
            maxx = max(maxx, c[0] + c[2])
            miny = min(miny, c[1] - c[2])
            maxy = max(maxy, c[1] + c[2])
        pw, ph = maxx - minx, maxy - miny
        if cx + pw + margin > limit and cx > margin:
            cx = margin
            cy += row_h + gap
            row_h = 0
        dx, dy = cx - minx, cy - miny
        placed.append({
            "name": name,
            "pts": _banc_shift(pts, dx, dy),
            "holes": [_banc_shift(h, dx, dy) for h in holes],
            "circles": [(c[0] + dx, c[1] + dy, c[2]) for c in circles],
            "raw_bbox": (minx + dx, miny + dy, maxx + dx, maxy + dy),
        })
        cx += pw + gap
        row_h = max(row_h, ph)
        max_x = max(max_x, cx)

    sheet_w = max_x + margin
    sheet_h = cy + row_h + margin

    def gflip(pts, H=sheet_h):
        return [(x, H - y) for x, y in pts]

    arr_p = next(p for p in placed if p["name"] == "arriere")
    ax0, ay0, ax1, ay1 = arr_p["raw_bbox"]
    text_x = (ax0 + ax1) / 2
    text_y = ay0 + (ay1 - ay0) * 0.70   # zone haute (bord courbe en haut)

    svg = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        ('<svg xmlns="http://www.w3.org/2000/svg" '
         'xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape"'),
        '     xmlns:sodipodi="http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd"',
        f'     version="1.1" width="{sheet_w:.2f}mm" height="{sheet_h:.2f}mm"',
        f'     viewBox="0 0 {sheet_w:.2f} {sheet_h:.2f}">',
        f'  <title>Banc coffre {T:g}mm</title>',
        '  <g inkscape:groupmode="layer" inkscape:label="Cut" id="cut"',
        '     fill="none" stroke="#ff0000" stroke-width="0.15">',
    ]
    for p in placed:
        svg.append(f'    <g id="{p["name"]}" inkscape:label="{p["name"]}">')
        svg.append(
            f'      <path id="{p["name"]}_outer" d="{_banc_poly(gflip(p["pts"]))}"/>'
        )
        for i, h in enumerate(p["holes"]):
            svg.append(
                f'      <path id="{p["name"]}_slot{i + 1}" d="{_banc_poly(gflip(h))}"/>'
            )
        for i, c in enumerate(p["circles"]):
            svg.append(
                f'      <path id="{p["name"]}_hole{i + 1}" '
                f'd="{_banc_circle(c[0], sheet_h - c[1], c[2])}"/>'
            )
        svg.append("    </g>")
    svg.append("  </g>")
    ty = sheet_h - text_y
    svg.append(
        '  <g inkscape:groupmode="layer" inkscape:label="Engrave" id="engrave" '
        'style="display:inline">'
    )
    svg.append(
        f'    <text xml:space="preserve" style="font-weight:bold;font-size:14.0px;'
        f"line-height:1.25;font-family:'Dancing Script';"
        f"-inkscape-font-specification:'Dancing Script Bold';"
        f'text-anchor:middle;text-align:center;fill:#000000" '
        f'x="{text_x:.3f}" y="{ty:.3f}" id="text_nom" inkscape:label="Nom">'
        f'<tspan sodipodi:role="line" x="{text_x:.3f}" y="{ty:.3f}">Nom</tspan></text>'
    )
    svg.append("  </g>")
    svg.append("</svg>")
    return chr(10).join(svg)
