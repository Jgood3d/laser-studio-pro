"""Lit 10 × 15 photo frame: backlit box assembled with tenons, for an LED strip.

Generator of the library (see builders.py), without Qt.
"""

from .assembly import DEFAULT_CLEARANCE, clearance
from .bloc_note import _TEXT_STYLE

# --- Cadre photo 10x15 éclairé (boîte rétroéclairée, tenons, LED) -----------------------------------------------

PHOTO_W = 100.0
PHOTO_H = 150.0
BORDER = 22.5
OUTER_W = PHOTO_W + 2 * BORDER   # 145
OUTER_H = PHOTO_H + 2 * BORDER   # 195
# La fenêtre de l'Avant est PLUS PETITE que la photo : le rebord retient la photo (94 x 145 mm).
WINDOW_W = PHOTO_W - 6.0
WINDOW_H = PHOTO_H - 5.0

# profondeur = hauteur totale d'un côté, tenons compris (25,8 mm par défaut).
CADRE_DEFAULTS = {"thickness": 3.0, "clearance": 0.1, "depth": 25.8}

_CADRE_STROKE = "fill:none;stroke:#ff0000;stroke-width:0.15"
# Pont de matière minimal (mm) entre une mortaise et le bord du corps : fixe la profondeur minimale
# (2 x épaisseur + 7 mm).
CADRE_MIN_BRIDGE_MM = 1.0

_TAB_W = 5.0            # largeur d'un tenon / d'une mortaise
_SIDE_PITCH = 28.0      # pas des tenons sur les grands côtés : centres à ±14, ±42, ±70
_EDGE_PITCH = 30.0      # pas des tenons haut / bas : centres à ±15, ±45
_PASSAGE_OPEN = 52.1    # demi-largeur de l'ouverture « vitre / litho » (= échancrure du Dessus)
_SUPPORT_TAB_C = (-5.0, 30.36, 65.36)   # centres des 3 tenons du support = des 3 fentes du fond
_SUPPORT_COL_X = 27.9                   # les 2 colonnes de fentes du fond : x = ±27,9 mm


def _cadre_poly(pts, closed=True):
    if not pts:
        return ""
    d = f"M {pts[0][0]:.3f} {pts[0][1]:.3f}"
    for x, y in pts[1:]:
        d += f" L {x:.3f} {y:.3f}"
    if closed:
        d += " Z"
    return d


def _cadre_text(ident, label, x, y, size, content):
    return (
        f'    <text xml:space="preserve" style="{_TEXT_STYLE.format(size=size)}"\n'
        f'          x="{x:.3f}" y="{y:.3f}" id="{ident}" inkscape:label="{label}">\n'
        f'      <tspan sodipodi:role="line" id="{ident}_ligne" style="fill:#000000" '
        f'x="{x:.3f}" y="{y:.3f}">{content}</tspan>\n'
        f'    </text>\n'
    )


def _plate(t, notch_top, notch_bottom, clear=DEFAULT_CLEARANCE):
    """Plate OUTER_W x OUTER_H (y up, centred) with mortises of depth t+clearance on the 4 edges. The top / bottom
    edges only receive mortises if asked (like the reference model).

    Args:
        t: wood thickness in mm.
        notch_top: True for mortises on the top edge.
        notch_bottom: True for mortises on the bottom edge.
        clear: clearance in mm.

    Returns:
        The contour, a list of (x, y) points, Y up, centred on (0, 0).
    """
    hw, hh, e, h = OUTER_W / 2, OUTER_H / 2, t + clear, _TAB_W / 2
    top = [-1.5 * _EDGE_PITCH, -0.5 * _EDGE_PITCH, 0.5 * _EDGE_PITCH, 1.5 * _EDGE_PITCH]
    side = [-70.0, -42.0, -14.0, 14.0, 42.0, 70.0]
    pts = []
    # haut, gauche -> droite
    pts.append((-hw, hh))
    if notch_top:
        for c in top:
            pts += [(c - h, hh), (c - h, hh - e), (c + h, hh - e), (c + h, hh)]
    # droite, haut -> bas
    pts.append((hw, hh))
    for c in reversed(side):
        pts += [(hw, c + h), (hw - e, c + h), (hw - e, c - h), (hw, c - h)]
    # bas, droite -> gauche
    pts.append((hw, -hh))
    if notch_bottom:
        for c in reversed(top):
            pts += [(c + h, -hh), (c + h, -hh + e), (c - h, -hh + e), (c - h, -hh)]
    # gauche, bas -> haut
    pts.append((-hw, -hh))
    for c in side:
        pts += [(-hw, c - h), (-hw + e, c - h), (-hw + e, c + h), (-hw, c + h)]
    return pts


def _side_piece(depth, t, clear=DEFAULT_CLEARANCE):
    """Side (to be cut twice): length OUTER_H, 6 tenons on each long edge, mortise at each end."""
    hl, h, e = OUTER_H / 2, _TAB_W / 2, t + clear
    body = depth - 2 * t
    y_lo, y_hi = t, t + body            # bords de corps ; les pointes des tenons sont en 0 et depth
    mid = depth / 2
    cs = (-70.0, -42.0, -14.0, 14.0, 42.0, 70.0)
    pts = []
    for c in cs:                        # bord bas, gauche -> droite
        pts += [(c - h, y_lo), (c - h, 0.0), (c + h, 0.0), (c + h, y_lo)]
    pts += [(hl, y_lo), (hl, mid - h), (hl - e, mid - h), (hl - e, mid + h), (hl, mid + h), (hl, y_hi)]
    for c in reversed(cs):              # bord haut, droite -> gauche
        pts += [(c + h, y_hi), (c + h, depth), (c - h, depth), (c - h, y_hi)]
    pts += [(-hl, y_hi), (-hl, mid + h), (-hl + e, mid + h), (-hl + e, mid - h), (-hl, mid - h), (-hl, y_lo)]
    return pts


def _top_bottom(depth, t, with_recess, clear=DEFAULT_CLEARANCE):
    """Bottom (tenons on both edges) or Top (passage slot towards the Front + tenons on the back side)."""
    hw, h, e = OUTER_W / 2, _TAB_W / 2, t + clear
    bw = hw - e                         # demi-largeur du corps
    y_lo, y_hi = t, depth - t
    mid = depth / 2
    cs = (-1.5 * _EDGE_PITCH, -0.5 * _EDGE_PITCH, 0.5 * _EDGE_PITCH, 1.5 * _EDGE_PITCH)
    pts = []
    if with_recess:
        # côté Avant : fente de passage de la vitre (derrière l'Avant), pas de tenons
        pts += [(-_PASSAGE_OPEN, y_lo), (-_PASSAGE_OPEN, y_lo + t), (_PASSAGE_OPEN, y_lo + t), (_PASSAGE_OPEN, y_lo)]
    else:
        for c in cs:
            pts += [(c - h, y_lo), (c - h, 0.0), (c + h, 0.0), (c + h, y_lo)]
    pts += [(bw, y_lo), (bw, mid - h), (hw, mid - h), (hw, mid + h), (bw, mid + h), (bw, y_hi)]
    for c in reversed(cs):              # côté fond : tenons
        pts += [(c + h, y_hi), (c + h, depth), (c - h, depth), (c - h, y_hi)]
    pts += [(-bw, y_hi), (-bw, mid + h), (-hw, mid + h), (-hw, mid - h), (-bw, mid - h), (-bw, y_lo)]
    return pts


def _support(t):
    """Easel support: long triangle, 3 tenons on the long side, triangular lightening opening."""
    h = _TAB_W / 2
    pts = [(-33.63, -5.78), (-32.5, 0.0)]
    for c in _SUPPORT_TAB_C:
        pts += [(c - h, 0.0), (c - h, t), (c + h, t), (c + h, 0.0)]
    pts += [(92.15, 0.0), (94.88, -4.23), (75.58, -47.12), (71.72, -48.66)]
    hole = [(-6.96, -8.0), (85.13, -8.0), (70.87, -39.68)]
    return pts, hole


def _passage(t, half_open, top_margin):
    """U frame (spacer): the photo / glass / lithophane slides into the opening."""
    hw = (OUTER_W - 2 * t - 0.6) / 2
    hh = (OUTER_H - 2 * t - 1.0) / 2
    return [(-hw, -hh), (-half_open, -hh), (-half_open, hh - top_margin), (half_open, hh - top_margin),
            (half_open, -hh), (hw, -hh), (hw, hh), (-hw, hh)]


def _norm(pts, holes=()):
    """Switch to SVG coordinates (y down) and bring the whole back to (0, 0)."""
    flip = [(x, -y) for x, y in pts]
    hl = [[(x, -y) for x, y in hole] for hole in holes]
    minx = min(p[0] for p in flip)
    miny = min(p[1] for p in flip)

    def shift(p):
        return (p[0] - minx, p[1] - miny)

    shifted = [shift(p) for p in flip]
    holes_shifted = [[shift(p) for p in hole] for hole in hl]
    width = max(p[0] for p in shifted)
    height = max(p[1] for p in shifted)
    return shifted, holes_shifted, width, height, minx, miny


def cadre_photo_10x15_eclaire_svg(values):
    """Backlit box frame 10x15 (after the reference model): Front with retaining window, 2 backs (with / without
    support), 2 sides, Top with cut out, Bottom, 2 easel supports with 3 tenons, 2 U passage frames (large glass
    / lithophane opening, small back opening). Tenons and mortises follow the wood thickness.

    Args:
        values: settings `thickness`, `depth` in mm and `clearance`; the depth is raised if too small.

    Returns:
        The SVG document.
    """
    t = float(values["thickness"])
    clear = clearance(values)
    # Le corps d'un côté (profondeur - 2 épaisseurs) doit laisser un pont de matière de chaque côté de la mortaise.
    depth = max(float(values["depth"]), 2 * t + _TAB_W + 2 * CADRE_MIN_BRIDGE_MM)
    GAP, M = 8.0, 6.0

    pieces = {}  # nom -> (liste d'éléments, w, h)

    def add(name, outline, holes=(), circles=()):
        s, hs, w, h, mx, my = _norm(outline, holes)
        items = [("path", "outer", _cadre_poly(s))]
        for i, hole in enumerate(hs):
            items.append(("path", f"trou{i+1}", _cadre_poly(hole)))
        for i, c in enumerate(circles):
            cx, cy, r = c[:3]
            cid = c[3] if len(c) > 3 else ("cable" if i == 0 else f"cercle{i+1}")
            items.append(("circle", cid, cx - mx, -cy - my, r))
        pieces[name] = (items, w, h)

    # Avant : mortaises bas + côtés (le haut est plein, la vitre entre par la fente du Dessus), fenêtre 94 x 145
    win = [(-WINDOW_W / 2, -WINDOW_H / 2), (-WINDOW_W / 2, WINDOW_H / 2),
           (WINDOW_W / 2, WINDOW_H / 2), (WINDOW_W / 2, -WINDOW_H / 2)]
    add("Avant", _plate(t, False, True, clear), holes=[win])

    # Fonds : mortaises sur les 4 bords, trou LED (rayon 6, décalé) ; avec support = 6 fentes
    cable = [(-42.5, 67.5, 6.0)]
    slots = []
    h2 = _TAB_W / 2
    for sx in (-_SUPPORT_COL_X, _SUPPORT_COL_X):
        for c in _SUPPORT_TAB_C:
            w2 = (t + clear) / 2
            slots.append([(sx - w2, c - h2), (sx + w2, c - h2), (sx + w2, c + h2), (sx - w2, c + h2)])
    add("Fond_avec_support", _plate(t, True, True, clear), holes=slots, circles=cable)
    add("Fond_sans_support", _plate(t, True, True, clear), circles=cable)

    # Côtés (x2), Dessous, Dessus
    side_pts = _side_piece(depth, t, clear)
    add("Cote_1", side_pts)
    add("Cote_2", side_pts)
    add("Dessous", _top_bottom(depth, t, False, clear))
    add("Dessus", _top_bottom(depth, t, True, clear))

    # Supports (x2)
    sup, hole = _support(t)
    add("Support_arriere_1", sup, holes=[hole])
    add("Support_arriere_2", sup, holes=[hole])

    # Cadres de passage
    add("Passage_vitre_litho", _passage(t, _PASSAGE_OPEN, 16.6))
    add("Passage_arriere", _passage(t, 48.2, 20.47))

    rows = [
        ["Avant", "Fond_avec_support", "Fond_sans_support"],
        ["Cote_1", "Cote_2", "Dessous", "Dessus"],
        ["Support_arriere_1", "Support_arriere_2", "Passage_vitre_litho", "Passage_arriere"],
    ]
    positions = {}
    cur_y = M
    max_x = 0.0
    for row in rows:
        cur_x = M
        row_h = 0.0
        for name in row:
            _, w, h = pieces[name]
            positions[name] = (cur_x, cur_y)
            cur_x += w + GAP
            row_h = max(row_h, h)
        max_x = max(max_x, cur_x - GAP)
        cur_y += row_h + GAP
    sheet_w = max_x + M
    sheet_h = cur_y - GAP + M

    svg = [
        '<?xml version="1.0" encoding="UTF-8" standalone="no"?>',
        (f'<svg version="1.1" width="{sheet_w:.2f}mm" height="{sheet_h:.2f}mm" '
         f'viewBox="0 0 {sheet_w:.2f} {sheet_h:.2f}"'),
        '     xmlns="http://www.w3.org/2000/svg"',
        '     xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape"',
        '     xmlns:sodipodi="http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd">',
        '<title>Cadre photo 10x15 éclairé</title>',
        '<g inkscape:groupmode="layer" id="cut" inkscape:label="Cut" fill="none" stroke="#ff0000" stroke-width="0.15">',
    ]
    for name, (ox, oy) in positions.items():
        items, _, _ = pieces[name]
        sid = name.lower()
        svg.append(f'  <g id="{sid}" inkscape:label="{name}">')
        for item in items:
            if item[0] == "circle":
                _, cid, cx, cy, r = item
                svg.append(f'    <circle id="{sid}_{cid}" cx="{cx+ox:.3f}" cy="{cy+oy:.3f}" r="{r:.3f}"/>')
            else:
                _, pid, d = item
                svg.append(f'    <path id="{sid}_{pid}" transform="translate({ox:.3f},{oy:.3f})" d="{d}"/>')
        svg.append('  </g>')
    svg.append('</g>')

    ax, ay = positions["Avant"]
    _, fw, fh = pieces["Avant"]
    text_cx = ax + fw / 2
    svg.append('<g inkscape:groupmode="layer" id="engrave" inkscape:label="Engrave" style="display:inline">')
    svg.append(_cadre_text("text_nom", "Nom", text_cx, ay + fh - 13.0, 9.0, "Nom"))
    svg.append(_cadre_text("text_date", "Date", text_cx, ay + fh - 5.0, 6.0, "2026"))
    svg.append('</g>')
    svg.append('</svg>')
    return "\n".join(svg)


# Alias attendu par BUILDERS
def cadre_photo_10x15_eclaire(values):
    """Builder of the lit 10 × 15 photo frame.

    Args:
        values: settings of the frame.

    Returns:
        The SVG document.
    """
    return cadre_photo_10x15_eclaire_svg(values)
