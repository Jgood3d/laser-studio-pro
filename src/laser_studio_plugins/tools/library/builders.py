"""Modèles paramétriques de la bibliothèque : le SVG d'un modèle calculé d'après des dimensions, sans Qt.

Un modèle ordinaire est un fichier SVG fixe. Un modèle paramétrique est aussi un dossier de la bibliothèque (son
`info.json`, son readme, son SVG aux dimensions par défaut pour la vignette), mais son `info.json` porte en plus
un bloc `parametric` : le nom d'un générateur de ce module et les dimensions à proposer dans la fiche (libellé,
valeur par défaut, minimum, maximum). Le générateur rend le SVG, qui suit la convention habituelle (calques Cut /
Engrave, textes remplaçables) : tout le reste (aperçu, textes, import) est celui des autres modèles.

Un générateur reçoit {clé: valeur en mm} (toutes les clés, déjà bornées par `parametric.resolve_values`) et rend
le texte du SVG. Les SVG fournis dans les dossiers sont ceux des valeurs par défaut (vérifié par
`tests/test_library_parametric.py`) : après un changement ici, les régénérer avec `python -m
laser_studio_plugins.tools.library.builders`.
"""
import json
import math
import os
import sys

from .arbre_de_vie import ARBRE_DEFAULTS, arbre_de_vie_personnalisable
from .horloge import HORLOGE_DEFAULTS, horloge_personnalisable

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
    """(largeur, hauteur) en mm d'une plaque du support bloc-note et stylo."""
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
    """Rectangle à coins arrondis (rayon r, borné à la demi-côté)."""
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
    """Plaque extérieure : coins arrondis + courbes concaves optionnelles.
    belly_side : enfoncement des grands côtés (gauche/droite), mm.
    belly_tb   : enfoncement du haut et du bas, mm (0 = droit).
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
    """Capsule (extrémités semi-circulaires) : fente stylo plus élégante."""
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
    """Nombre de motifs de ce type qui tiennent dans une bande de `span` mm (au plus le nombre voulu ; 0 si un seul
    ne tient pas)."""
    wanted, height = _NOTEPAD_MOTIF_SIZE[kind]
    if height > span:
        return 0
    gap = NOTEPAD_MOTIF_MIN_GAP_MM
    # Les tirets gardent aussi un espace à chaque bout de la bande ; les autres motifs sont centrés dans leur part.
    room = span - gap if kind == NOTEPAD_MOTIF_TIRETS else span
    return max(1, min(wanted, int(room // (height + gap))))


def _notepad_motifs(kind, gap_cx, gap_top, gap_bot):
    """Liste de paths SVG pour le motif décoratif (bande entre bloc et stylo)."""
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
    """Support bloc-note et stylo : dessus (ouverture + fente + motif optionnel) et fond plein.
    Coins arrondis, côtés légèrement concaves, fente stylo en capsule. Motif 0–8."""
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
CADRE_DEFAULTS = {"thickness": 3.0, "depth": 25.8}

_CADRE_STROKE = "fill:none;stroke:#ff0000;stroke-width:0.15"
# Pont de matière minimal (mm) entre une mortaise et le bord du corps : fixe la profondeur minimale
# (2 x épaisseur + 7 mm).
CADRE_MIN_BRIDGE_MM = 1.0

_TAB_W = 5.0            # largeur d'un tenon / d'une mortaise
_SIDE_PITCH = 28.0      # pas des tenons sur les grands côtés : centres à ±14, ±42, ±70
_EDGE_PITCH = 30.0      # pas des tenons haut / bas : centres à ±15, ±45
_CLEAR = 0.1            # jeu entre tenon et mortaise (mortaise = épaisseur + jeu)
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


def _plate(t, notch_top, notch_bottom):
    """Plaque OUTER_W x OUTER_H (y vers le haut, centrée) avec mortaises de profondeur t+jeu sur les 4 bords.
    Les bords haut / bas ne reçoivent des mortaises que si demandé (comme le modèle de référence)."""
    hw, hh, e, h = OUTER_W / 2, OUTER_H / 2, t + _CLEAR, _TAB_W / 2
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


def _side_piece(depth, t):
    """Côté (à découper 2 fois) : longueur OUTER_H, 6 tenons sur chaque bord long, mortaise à chaque bout."""
    hl, h, e = OUTER_H / 2, _TAB_W / 2, t + _CLEAR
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


def _top_bottom(depth, t, with_recess):
    """Dessous (tenons sur les deux bords) ou Dessus (fente de passage vers l'Avant + tenons côté fond)."""
    hw, h, e = OUTER_W / 2, _TAB_W / 2, t + _CLEAR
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
    """Support chevalet : triangle long, 3 tenons sur le grand côté, ouverture triangulaire d'allègement."""
    h = _TAB_W / 2
    pts = [(-33.63, -5.78), (-32.5, 0.0)]
    for c in _SUPPORT_TAB_C:
        pts += [(c - h, 0.0), (c - h, t), (c + h, t), (c + h, 0.0)]
    pts += [(92.15, 0.0), (94.88, -4.23), (75.58, -47.12), (71.72, -48.66)]
    hole = [(-6.96, -8.0), (85.13, -8.0), (70.87, -39.68)]
    return pts, hole


def _passage(t, half_open, top_margin):
    """Cadre en U (entretoise) : la photo / vitre / litho glisse dans l'ouverture."""
    hw = (OUTER_W - 2 * t - 0.6) / 2
    hh = (OUTER_H - 2 * t - 1.0) / 2
    return [(-hw, -hh), (-half_open, -hh), (-half_open, hh - top_margin), (half_open, hh - top_margin),
            (half_open, -hh), (hw, -hh), (hw, hh), (-hw, hh)]


def _norm(pts, holes=()):
    """Passe en coordonnées SVG (y vers le bas) et recale l'ensemble en (0, 0)."""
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
    """Cadre boîte rétroéclairé 10x15 (d'après le modèle de référence) : Avant avec fenêtre de retenue, 2 fonds
    (avec / sans support), 2 côtés, Dessus à échancrure, Dessous, 2 supports chevalet à 3 tenons, 2 cadres de
    passage en U (grande ouverture vitre / litho, petite ouverture arrière). Tenons et mortaises suivent
    l'épaisseur du bois."""
    t = float(values["thickness"])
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
    add("Avant", _plate(t, False, True), holes=[win])

    # Fonds : mortaises sur les 4 bords, trou LED (rayon 6, décalé) ; avec support = 6 fentes
    cable = [(-42.5, 67.5, 6.0)]
    slots = []
    h2 = _TAB_W / 2
    for sx in (-_SUPPORT_COL_X, _SUPPORT_COL_X):
        for c in _SUPPORT_TAB_C:
            slots.append([(sx - t / 2, c - h2), (sx + t / 2, c - h2), (sx + t / 2, c + h2), (sx - t / 2, c + h2)])
    add("Fond_avec_support", _plate(t, True, True), holes=slots, circles=cable)
    add("Fond_sans_support", _plate(t, True, True), circles=cable)

    # Côtés (x2), Dessous, Dessus
    side_pts = _side_piece(depth, t)
    add("Cote_1", side_pts)
    add("Cote_2", side_pts)
    add("Dessous", _top_bottom(depth, t, False))
    add("Dessus", _top_bottom(depth, t, True))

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
    return cadre_photo_10x15_eclaire_svg(values)




# --- Lampe télé rétro (assemblage tenons, épaisseur paramétrique) ---------------------------------------------

_LAMPE_TV_GEOM = json.loads(
    '{"Boutons_rect_x2":{"outer":[[-96.956,36.873],[-88.956,36.873],[-88.956,42.873],[-96.956,42.873]],"h'
    'oles":[],"circles":[]},"Boutons_ronds_x2":{"outer":[],"holes":[],"circles":[[-92.621,-35.031,6.0]]},'
    '"Calle_dessous_int":{"outer":[[75.9,51.5],[68.0,51.5],[68.0,55.2],[63.0,55.2],[63.0,51.5],[35.5,51.5'
    '],[35.5,55.2],[30.5,55.2],[30.5,51.5],[3.0,51.5],[3.0,55.2],[-2.0,55.2],[-2.0,51.5],[-29.5,51.5],[-2'
    '9.5,55.2],[-34.5,55.2],[-34.5,51.5],[-62.0,51.5],[-62.0,55.2],[-67.0,55.2],[-67.0,51.5],[-76.1,51.5]'
    ',[-76.1,48.5],[75.9,48.5]],"holes":[],"circles":[]},"Calle_dessus_int":{"outer":[[-77.0,-51.5],[75.0'
    ',-51.5],[75.0,-48.5],[-77.0,-48.5]],"holes":[],"circles":[]},"Calle_droit_int":{"outer":[[77.0,-47.5'
    '],[77.0,47.5],[74.0,47.5],[74.0,-47.5]],"holes":[],"circles":[]},"Calle_gauche_int":{"outer":[[-74.0'
    ',-47.5],[-74.0,47.5],[-77.0,47.5],[-77.0,-47.5]],"holes":[],"circles":[]},"Cote_Gauche":{"outer":[[2'
    '3.55,3.0],[39.6,3.0],[39.6,-0.6],[44.6,-0.6],[44.6,3.0],[51.5,3.0],[51.5,19.0],[55.2,19.0],[55.2,24.'
    '0],[51.5,24.0],[51.5,40.0],[44.6,40.0],[44.6,43.6],[39.6,43.6],[39.6,40.0],[23.55,40.0],[23.55,43.6]'
    ',[18.55,43.6],[18.55,40.0],[2.5,40.0],[2.5,43.6],[-2.5,43.6],[-2.5,40.0],[-18.55,40.0],[-18.55,43.6]'
    ',[-23.55,43.6],[-23.55,40.0],[-39.6,40.0],[-39.6,43.6],[-44.6,43.6],[-44.6,40.0],[-51.5,40.0],[-51.5'
    ',24.0],[-55.2,24.0],[-55.2,19.0],[-51.5,19.0],[-51.5,3.0],[-44.6,3.0],[-44.6,-0.6],[-39.6,-0.6],[-39'
    '.6,3.0],[-23.55,3.0],[-23.55,-0.6],[-18.55,-0.6],[-18.55,3.0],[-2.5,3.0],[-2.5,-0.6],[2.5,-0.6],[2.5'
    ',3.0],[18.55,3.0],[18.55,-0.6],[23.55,-0.6]],"holes":[],"circles":[]},"Cote_droit":{"outer":[[39.6,4'
    '0.0],[23.55,40.0],[23.55,43.6],[18.55,43.6],[18.55,40.0],[2.5,40.0],[2.5,43.6],[-2.5,43.6],[-2.5,40.'
    '0],[-18.55,40.0],[-18.55,43.6],[-23.55,43.6],[-23.55,40.0],[-39.6,40.0],[-39.6,43.6],[-44.6,43.6],[-'
    '44.6,40.0],[-51.5,40.0],[-51.5,24.0],[-55.2,24.0],[-55.2,19.0],[-51.5,19.0],[-51.5,3.0],[-44.6,3.0],'
    '[-44.6,-0.6],[-39.6,-0.6],[-39.6,3.0],[-23.55,3.0],[-23.55,-0.6],[-18.55,-0.6],[-18.55,3.0],[-2.5,3.'
    '0],[-2.5,-0.6],[2.5,-0.6],[2.5,3.0],[18.55,3.0],[18.55,-0.6],[23.55,-0.6],[23.55,3.0],[39.6,3.0],[39'
    '.6,-0.6],[44.6,-0.6],[44.6,3.0],[51.5,3.0],[51.5,19.0],[55.2,19.0],[55.2,24.0],[51.5,24.0],[51.5,40.'
    '0],[44.6,40.0],[44.6,43.6],[39.6,43.6]],"holes":[],"circles":[]},"Cote_interieur":{"outer":[[-18.55,'
    '3.0],[-2.5,3.0],[-2.5,-0.6],[2.5,-0.6],[2.5,3.0],[18.55,3.0],[18.55,-0.6],[23.55,-0.6],[23.55,3.0],['
    '39.6,3.0],[39.6,-0.6],[44.6,-0.6],[44.6,3.0],[51.5,3.0],[51.5,40.0],[44.6,40.0],[44.6,43.6],[39.6,43'
    '.6],[39.6,40.0],[23.55,40.0],[23.55,43.6],[18.55,43.6],[18.55,40.0],[2.5,40.0],[2.5,43.6],[-2.5,43.6'
    '],[-2.5,40.0],[-18.55,40.0],[-18.55,43.6],[-23.55,43.6],[-23.55,40.0],[-39.6,40.0],[-39.6,43.6],[-44'
    '.6,43.6],[-44.6,40.0],[-51.5,40.0],[-51.5,3.0],[-44.6,3.0],[-44.6,-0.6],[-39.6,-0.6],[-39.6,3.0],[-2'
    '3.55,3.0],[-23.55,-0.6],[-18.55,-0.6]],"holes":[],"circles":[]},"Dessous":{"outer":[[-80.7,24.0],[-7'
    '7.0,24.0],[-77.0,19.0],[-80.7,19.0],[-80.7,3.0],[-70.1,3.0],[-70.1,-0.6],[-65.1,-0.6],[-65.1,3.0],[-'
    '42.567,3.0],[-42.567,-0.6],[-37.567,-0.6],[-37.567,3.0],[-15.033,3.0],[-15.033,-0.6],[-10.033,-0.6],'
    '[-10.033,3.0],[12.5,3.0],[12.5,-0.6],[17.5,-0.6],[17.5,3.0],[40.033,3.0],[40.033,-0.6],[45.033,-0.6]'
    ',[45.033,3.0],[67.567,3.0],[67.567,-0.6],[72.567,-0.6],[72.567,3.0],[95.1,3.0],[95.1,-0.6],[100.1,-0'
    '.6],[100.1,3.0],[110.7,3.0],[110.7,19.0],[107.0,19.0],[107.0,24.0],[110.7,24.0],[110.7,40.0],[100.1,'
    '40.0],[100.1,43.6],[95.1,43.6],[95.1,40.0],[72.567,40.0],[72.567,43.6],[67.567,43.6],[67.567,40.0],['
    '45.033,40.0],[45.033,43.6],[40.033,43.6],[40.033,40.0],[17.5,40.0],[17.5,43.6],[12.5,43.6],[12.5,40.'
    '0],[-10.033,40.0],[-10.033,43.6],[-15.033,43.6],[-15.033,40.0],[-37.567,40.0],[-37.567,43.6],[-42.56'
    '7,43.6],[-42.567,40.0],[-65.1,40.0],[-65.1,43.6],[-70.1,43.6],[-70.1,40.0],[-80.7,40.0]],"holes":[[['
    '87.771,35.279],[90.316,32.734],[83.245,25.663],[80.7,28.208]],[[90.316,10.266],[87.771,7.721],[80.7,'
    '14.792],[83.245,17.337]],[[-50.7,28.208],[-53.245,25.663],[-60.316,32.734],[-57.771,35.279]],[[-57.7'
    '71,7.721],[-60.316,10.266],[-53.245,17.337],[-50.7,14.792]],[[-2.0,33.5],[-2.0,37.2],[3.0,37.2],[3.0'
    ',33.5]],[[-34.5,33.5],[-34.5,37.2],[-29.5,37.2],[-29.5,33.5]],[[30.5,33.5],[30.5,37.2],[35.5,37.2],['
    '35.5,33.5]],[[63.0,33.5],[63.0,37.2],[68.0,37.2],[68.0,33.5]],[[-67.0,33.5],[-67.0,37.2],[-62.0,37.2'
    '],[-62.0,33.5]]],"circles":[]},"Dessus":{"outer":[[77.0,24.0],[80.7,24.0],[80.7,43.6],[77.0,43.6],[7'
    '7.0,37.2],[-77.0,37.2],[-77.0,40.0],[-95.1,40.0],[-95.1,43.6],[-100.1,43.6],[-100.1,40.0],[-110.7,40'
    '.0],[-110.7,24.0],[-107.0,24.0],[-107.0,19.0],[-110.7,19.0],[-110.7,3.0],[-100.1,3.0],[-100.1,-0.6],'
    '[-95.1,-0.6],[-95.1,3.0],[-72.567,3.0],[-72.567,-0.6],[-67.567,-0.6],[-67.567,3.0],[-45.033,3.0],[-4'
    '5.033,-0.6],[-40.033,-0.6],[-40.033,3.0],[-17.5,3.0],[-17.5,-0.6],[-12.5,-0.6],[-12.5,3.0],[10.033,3'
    '.0],[10.033,-0.6],[15.033,-0.6],[15.033,3.0],[37.567,3.0],[37.567,-0.6],[42.567,-0.6],[42.567,3.0],['
    '65.1,3.0],[65.1,-0.6],[70.1,-0.6],[70.1,3.0],[80.7,3.0],[80.7,19.0],[77.0,19.0]],"holes":[],"circles'
    '":[]},"Facade":{"outer":[[-77.0,-51.5],[-77.0,-55.2],[95.1,-55.2],[95.1,-51.5],[100.1,-51.5],[100.1,'
    '-55.2],[110.7,-55.2],[110.7,-44.6],[107.0,-44.6],[107.0,-39.6],[110.7,-39.6],[110.7,-23.55],[107.0,-'
    '23.55],[107.0,-18.55],[110.7,-18.55],[110.7,-2.5],[107.0,-2.5],[107.0,2.5],[110.7,2.5],[110.7,18.55]'
    ',[107.0,18.55],[107.0,23.55],[110.7,23.55],[110.7,39.6],[107.0,39.6],[107.0,44.6],[110.7,44.6],[110.'
    '7,55.2],[100.1,55.2],[100.1,51.5],[95.1,51.5],[95.1,55.2],[72.567,55.2],[72.567,51.5],[67.567,51.5],'
    '[67.567,55.2],[45.033,55.2],[45.033,51.5],[40.033,51.5],[40.033,55.2],[17.5,55.2],[17.5,51.5],[12.5,'
    '51.5],[12.5,55.2],[-10.033,55.2],[-10.033,51.5],[-15.033,51.5],[-15.033,55.2],[-37.567,55.2],[-37.56'
    '7,51.5],[-42.567,51.5],[-42.567,55.2],[-65.1,55.2],[-65.1,51.5],[-70.1,51.5],[-70.1,55.2],[-80.7,55.'
    '2],[-80.7,44.6],[-77.0,44.6],[-77.0,39.6],[-80.7,39.6],[-80.7,23.55],[-77.0,23.55],[-77.0,18.55],[-8'
    '0.7,18.55],[-80.7,2.5],[-77.0,2.5],[-77.0,-2.5],[-80.7,-2.5],[-80.7,-18.55],[-77.0,-18.55],[-77.0,-2'
    '3.55],[-80.7,-23.55],[-80.7,-39.6],[-77.0,-39.6],[-77.0,-44.6],[-80.7,-44.6],[-80.7,-51.5]],"holes":'
    '[[[-74.0,-48.5],[-74.0,48.5],[74.0,48.5],[74.0,-48.5]],[[80.7,18.55],[77.0,18.55],[77.0,23.55],[80.7'
    ',23.55]],[[80.7,-23.55],[77.0,-23.55],[77.0,-18.55],[80.7,-18.55]],[[80.7,-44.6],[77.0,-44.6],[77.0,'
    '-39.6],[80.7,-39.6]],[[80.7,-2.5],[77.0,-2.5],[77.0,2.5],[80.7,2.5]],[[80.7,39.6],[77.0,39.6],[77.0,'
    '44.6],[80.7,44.6]]],"circles":[]},"Fond":{"outer":[[72.567,55.2],[72.567,51.5],[67.567,51.5],[67.567'
    ',55.2],[45.033,55.2],[45.033,51.5],[40.033,51.5],[40.033,55.2],[17.5,55.2],[17.5,51.5],[12.5,51.5],['
    '12.5,55.2],[-10.033,55.2],[-10.033,51.5],[-15.033,51.5],[-15.033,55.2],[-37.567,55.2],[-37.567,51.5]'
    ',[-42.567,51.5],[-42.567,55.2],[-65.1,55.2],[-65.1,51.5],[-70.1,51.5],[-70.1,55.2],[-80.7,55.2],[-80'
    '.7,44.6],[-77.0,44.6],[-77.0,39.6],[-80.7,39.6],[-80.7,23.55],[-77.0,23.55],[-77.0,18.55],[-80.7,18.'
    '55],[-80.7,2.5],[-77.0,2.5],[-77.0,-2.5],[-80.7,-2.5],[-80.7,-18.55],[-77.0,-18.55],[-77.0,-23.55],['
    '-80.7,-23.55],[-80.7,-39.6],[-77.0,-39.6],[-77.0,-44.6],[-80.7,-44.6],[-80.7,-55.2],[-70.1,-55.2],[-'
    '70.1,-51.5],[-65.1,-51.5],[-65.1,-55.2],[-42.567,-55.2],[-42.567,-51.5],[-37.567,-51.5],[-37.567,-55'
    '.2],[-15.033,-55.2],[-15.033,-51.5],[-10.033,-51.5],[-10.033,-55.2],[12.5,-55.2],[12.5,-51.5],[17.5,'
    '-51.5],[17.5,-55.2],[40.033,-55.2],[40.033,-51.5],[45.033,-51.5],[45.033,-55.2],[67.567,-55.2],[67.5'
    '67,-51.5],[72.567,-51.5],[72.567,-55.2],[95.1,-55.2],[95.1,-51.5],[100.1,-51.5],[100.1,-55.2],[110.7'
    ',-55.2],[110.7,-44.6],[107.0,-44.6],[107.0,-39.6],[110.7,-39.6],[110.7,-23.55],[107.0,-23.55],[107.0'
    ',-18.55],[110.7,-18.55],[110.7,-2.5],[107.0,-2.5],[107.0,2.5],[110.7,2.5],[110.7,18.55],[107.0,18.55'
    '],[107.0,23.55],[110.7,23.55],[110.7,39.6],[107.0,39.6],[107.0,44.6],[110.7,44.6],[110.7,55.2],[100.'
    '1,55.2],[100.1,51.5],[95.1,51.5],[95.1,55.2]],"holes":[[[77.0,2.5],[80.7,2.5],[80.7,-2.5],[77.0,-2.5'
    ']],[[77.0,44.6],[80.7,44.6],[80.7,39.6],[77.0,39.6]],[[77.0,-18.55],[80.7,-18.55],[80.7,-23.55],[77.'
    '0,-23.55]],[[77.0,23.55],[80.7,23.55],[80.7,18.55],[77.0,18.55]],[[77.0,-39.6],[80.7,-39.6],[80.7,-4'
    '4.6],[77.0,-44.6]]],"circles":[[60.0,35.0,5.5]]},"Pieds_x4":{"outer":[[29.3,-118.208],[29.3,-121.002'
    '],[-38.0,-147.708],[-38.0,-155.208],[29.3,-130.93],[29.3,-132.208],[31.3,-132.208],[31.3,-130.208],['
    '35.0,-130.208],[35.0,-120.208],[31.3,-120.208],[31.3,-118.208]],"holes":[],"circles":[]}}'
)


_LAMPE_T_BASE = 3.6
_LAMPE_CLEARANCE = 0.1
_LAMPE_SIDE_Y_LO, _LAMPE_SIDE_Y_HI = 3.0, 40.0
_LAMPE_SIDE_X_LO, _LAMPE_SIDE_X_HI = -51.5, 51.5
_LAMPE_FAC_X_LO, _LAMPE_FAC_X_HI = -77.0, 107.0
_LAMPE_FAC_Y_LO, _LAMPE_FAC_Y_HI = -51.5, 51.5

LAMPE_TELE_DEFAULTS = {"thickness": 3.6}


def _lampe_poly(pts, closed=True):
    if not pts:
        return ""
    d = f"M {pts[0][0]:.3f} {pts[0][1]:.3f}"
    for x, y in pts[1:]:
        d += f" L {x:.3f} {y:.3f}"
    if closed:
        d += " Z"
    return d


def _lampe_slot_hole(pts, T):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    cx = (min(xs) + max(xs)) / 2
    cy = (min(ys) + max(ys)) / 2
    old_w = max(xs) - min(xs)
    old_h = max(ys) - min(ys)
    if old_w < old_h + 1:
        new_w = T + _LAMPE_CLEARANCE
        new_h = old_h
    else:
        new_h = T + _LAMPE_CLEARANCE
        new_w = old_w
    return [
        (cx - new_w / 2, cy - new_h / 2),
        (cx + new_w / 2, cy - new_h / 2),
        (cx + new_w / 2, cy + new_h / 2),
        (cx - new_w / 2, cy + new_h / 2),
    ]


def _lampe_morph_part(name, data, T):
    outer = [tuple(p) for p in data["outer"]]
    holes = [[tuple(p) for p in h] for h in data["holes"]]
    circles = [tuple(c) for c in data["circles"]]

    def morph_side(pts):
        out = []
        for x, y in pts:
            nx, ny = x, y
            if y < _LAMPE_SIDE_Y_LO - 0.05:
                ny = _LAMPE_SIDE_Y_LO - T
            elif y > _LAMPE_SIDE_Y_HI + 0.05:
                ny = _LAMPE_SIDE_Y_HI + T
            if x < _LAMPE_SIDE_X_LO - 0.05:
                nx = _LAMPE_SIDE_X_LO - T
            elif x > _LAMPE_SIDE_X_HI + 0.05:
                nx = _LAMPE_SIDE_X_HI + T
            out.append((nx, ny))
        return out

    def morph_cote_int(pts):
        out = []
        for x, y in pts:
            ny = y
            if y < _LAMPE_SIDE_Y_LO - 0.05:
                ny = _LAMPE_SIDE_Y_LO - T
            elif y > _LAMPE_SIDE_Y_HI + 0.05:
                ny = _LAMPE_SIDE_Y_HI + T
            out.append((x, ny))
        return out

    def morph_facade(pts):
        out = []
        for x, y in pts:
            nx, ny = x, y
            if y < _LAMPE_FAC_Y_LO - 0.5:
                ny = _LAMPE_FAC_Y_LO - T
            elif y > _LAMPE_FAC_Y_HI + 0.5:
                ny = _LAMPE_FAC_Y_HI + T
            if x < _LAMPE_FAC_X_LO - 0.5:
                nx = _LAMPE_FAC_X_LO - T
            if x > _LAMPE_FAC_X_HI + 0.5:
                over = x - _LAMPE_FAC_X_HI
                nx = _LAMPE_FAC_X_HI + over * (T / _LAMPE_T_BASE)
            out.append((nx, ny))
        return out

    if name in ("Cote_Gauche", "Cote_droit"):
        outer = morph_side(outer)
    elif name == "Cote_interieur":
        outer = morph_cote_int(outer)
    elif name in ("Facade", "Fond"):
        outer = morph_facade(outer)
        new_holes = []
        for h in holes:
            xs = [p[0] for p in h]
            ys = [p[1] for p in h]
            w, hgt = max(xs) - min(xs), max(ys) - min(ys)
            if w > 50 and hgt > 50:
                new_holes.append(h)
            else:
                new_holes.append(_lampe_slot_hole(h, T))
        holes = new_holes
    elif name in ("Dessous", "Dessus"):
        outer = morph_cote_int(outer)
        new_holes = []
        for h in holes:
            xs = [p[0] for p in h]
            ys = [p[1] for p in h]
            w, hgt = max(xs) - min(xs), max(ys) - min(ys)
            if w < 15 and hgt < 15:
                new_holes.append(_lampe_slot_hole(h, T))
            else:
                new_holes.append(h)
        holes = new_holes
    elif name.startswith("Calle"):
        if len(outer) == 4:
            xs = [p[0] for p in outer]
            ys = [p[1] for p in outer]
            minx, maxx = min(xs), max(xs)
            miny, maxy = min(ys), max(ys)
            w, h = maxx - minx, maxy - miny
            cx, cy = (minx + maxx) / 2, (miny + maxy) / 2
            if w < h:
                nw = T * (3.0 / _LAMPE_T_BASE) if abs(w - 3.0) < 0.5 else w
                outer = [(cx - nw / 2, miny), (cx + nw / 2, miny),
                         (cx + nw / 2, maxy), (cx - nw / 2, maxy)]
            else:
                nh = T * (3.0 / _LAMPE_T_BASE) if abs(h - 3.0) < 0.5 else h
                outer = [(minx, cy - nh / 2), (maxx, cy - nh / 2),
                         (maxx, cy + nh / 2), (minx, cy + nh / 2)]
        else:
            out = []
            for x, y in outer:
                ny = y
                if y > 51.5 + 0.5:
                    over = y - 51.5
                    ny = 51.5 + over * (T / _LAMPE_T_BASE)
                out.append((x, ny))
            outer = out

    return {"outer": outer, "holes": holes, "circles": circles}


# « Nom » (façade) : gravé dans la bande de droite de la façade, à côté de la fenêtre de l'écran, entre les boutons
# ronds (en haut) et les boutons rectangulaires (en bas) collés dessus : la plus grande zone libre. Bornes de la zone
# en fraction de la hauteur de la fenêtre, d'après les photos du modèle monté.
_LAMPE_NAME_ZONE = (0.52, 0.89)


def _lampe_name_anchor(facade, thickness, size):
    """(x, y) de la ligne de base du texte « Nom », dans le repère de la façade placée : au centre de la bande comprise
    entre les fentes de la fenêtre et le bord (moins la mortaise), au milieu de la zone entre les boutons."""
    window, slots = None, []
    for hole in facade["holes"]:
        xs, ys = [p[0] for p in hole], [p[1] for p in hole]
        box = (min(xs), min(ys), max(xs), max(ys))
        if box[2] - box[0] > 50 and box[3] - box[1] > 50:
            window = box
        else:
            slots.append(box)
    wx0, wy0, wx1, wy1 = window
    left = max([box[2] for box in slots if box[0] >= wx1] or [wx1])
    right = facade["w"] - (thickness + _LAMPE_CLEARANCE)
    top = wy0 + _LAMPE_NAME_ZONE[0] * (wy1 - wy0)
    bottom = wy0 + _LAMPE_NAME_ZONE[1] * (wy1 - wy0)
    return (left + right) / 2.0, (top + bottom) / 2.0 + 0.25 * size


def lampe_tele_retro(values):
    """Lampe télévision rétro : tenons et fentes adaptés à l'épaisseur du bois (3–5 mm).
    Pièces issues des DXF d'origine (conçus pour 3,6 mm) ; le paramètre thickness
    recalcule la profondeur des tenons et la largeur des fentes."""
    T = float(values["thickness"])
    GAP, M = 10.0, 8.0
    order = [
        ["Facade", "Fond"],
        ["Cote_Gauche", "Cote_droit", "Cote_interieur"],
        ["Dessous", "Dessus"],
        ["Calle_dessous_int", "Calle_dessus_int", "Calle_droit_int", "Calle_gauche_int"],
        # Pieds x4 et boutons x2 : placés en plusieurs exemplaires plus bas
        ["Pied_1", "Pied_2", "Pied_3", "Pied_4", "Bouton_rect_1", "Bouton_rect_2", "Bouton_rond_1", "Bouton_rond_2"],
    ]
    parts = {name: _lampe_morph_part(name, data, T) for name, data in _LAMPE_TV_GEOM.items()}
    # Dupliquer pieds (x4) et boutons (x2 chacun) pour la planche
    parts["Pied_1"] = parts["Pied_2"] = parts["Pied_3"] = parts["Pied_4"] = parts["Pieds_x4"]
    parts["Bouton_rect_1"] = parts["Bouton_rect_2"] = parts["Boutons_rect_x2"]
    parts["Bouton_rond_1"] = parts["Bouton_rond_2"] = parts["Boutons_ronds_x2"]

    placed = {}
    for name, data in parts.items():
        all_pts = list(data["outer"])
        for h in data["holes"]:
            all_pts.extend(h)
        for c in data["circles"]:
            all_pts.append((c[0] - c[2], c[1] - c[2]))
            all_pts.append((c[0] + c[2], c[1] + c[2]))
        if not all_pts:
            c = data["circles"][0]
            minx, miny = c[0] - c[2], c[1] - c[2]
            maxx, maxy = c[0] + c[2], c[1] + c[2]
        else:
            minx = min(p[0] for p in all_pts)
            miny = min(p[1] for p in all_pts)
            maxx = max(p[0] for p in all_pts)
            maxy = max(p[1] for p in all_pts)
        w, h = maxx - minx, maxy - miny

        def shift(pts, mx=minx, my=miny):
            return [(x - mx, y - my) for x, y in pts]

        placed[name] = {
            "outer": shift(data["outer"]) if data["outer"] else [],
            "holes": [shift(h) for h in data["holes"]],
            "circles": [(c[0] - minx, c[1] - miny, c[2]) for c in data["circles"]],
            "w": w, "h": h,
        }

    positions = {}
    cur_y = M
    max_x = 0.0
    for row in order:
        cur_x = M
        row_h = 0.0
        for name in row:
            p = placed[name]
            positions[name] = (cur_x, cur_y)
            cur_x += p["w"] + GAP
            row_h = max(row_h, p["h"])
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
        f'<title>Lampe télé rétro {T}mm</title>',
        ('<g inkscape:groupmode="layer" id="cut" inkscape:label="Cut" '
         'fill="none" stroke="#ff0000" stroke-width="0.15">'),
    ]
    for name, (ox, oy) in positions.items():
        p = placed[name]
        sid = name.lower()
        svg.append(f'  <g id="{sid}" inkscape:label="{name}">')
        if p["outer"]:
            d = _lampe_poly([(x + ox, y + oy) for x, y in p["outer"]])
            svg.append(f'    <path id="{sid}_outer" d="{d}"/>')
        for i, h in enumerate(p["holes"]):
            d = _lampe_poly([(x + ox, y + oy) for x, y in h])
            svg.append(f'    <path id="{sid}_hole{i}" d="{d}"/>')
        for i, (cx, cy, r) in enumerate(p["circles"]):
            svg.append(
                f'    <circle id="{sid}_c{i}" cx="{cx + ox:.3f}" cy="{cy + oy:.3f}" r="{r:.3f}"/>'
            )
        svg.append("  </g>")
    svg.append("</g>")
    svg.append(
        '<g inkscape:groupmode="layer" id="engrave" inkscape:label="Engrave" style="display:inline">'
    )
    if "Facade" in positions:
        ax, ay = positions["Facade"]
        lx, ly = _lampe_name_anchor(placed["Facade"], T, 8.0)
        tx, ty = ax + lx, ay + ly
        style = _TEXT_STYLE.format(size=8.0)
        svg.append(
            f'    <text xml:space="preserve" style="{style}"'
            f' x="{tx:.3f}" y="{ty:.3f}" id="text_nom" inkscape:label="Nom">'
            f'<tspan sodipodi:role="line" id="text_nom_ligne" style="fill:#000000"'
            f' x="{tx:.3f}" y="{ty:.3f}">Nom</tspan></text>'
        )
    svg.append("</g>")
    svg.append("</svg>")
    return chr(10).join(svg)






# --- Chevalet photo (2 jambes + 2 contreventes, fente = épaisseur) -------------------------------------------

_CHEVALET_GEOM = json.loads(
    '{"T_base":3.0,"parts":[{"pts":[[27.7673,61.6988],[21.5316,61.6988],[21.3948,61.6941],[21.2588,61.680'
    '1],[21.124,61.6568],[20.9911,61.6244],[16.4224,59.3592],[13.0854,55.7137],[11.2535,51.1235],[11.2001'
    ',46.0244],[12.0934,40.3033],[12.6977,34.5483],[13.0122,28.7701],[13.036,22.9798],[12.5627,13.3703],['
    '11.5501,3.8102],[10.0012,-5.6778],[7.9191,-15.0709],[7.5092,-16.7231],[7.1097,-18.3778],[6.7205,-20.'
    '035],[6.3418,-21.6947],[3.4794,-30.1116],[-1.0409,-37.6544],[-7.0395,-44.0843],[-14.3366,-49.1627],['
    '-23.2924,-51.8166],[-32.5063,-52.7459],[-41.7325,-51.9486],[-50.7254,-49.423],[-51.0653,-49.2796],[-'
    '51.3953,-49.1154],[-51.7144,-48.9309],[-52.0216,-48.7266],[-54.3591,-46.8285],[-56.4271,-44.6569],[-'
    '58.2022,-42.2398],[-59.6606,-39.6056],[-60.2881,-38.6525],[-61.1377,-37.9226],[-62.1541,-37.4517],[-'
    '63.2815,-37.2756],[-64.4136,-37.4191],[-65.4431,-37.8605],[-66.3135,-38.5656],[-66.9681,-39.5003],[-'
    '66.9918,-39.5502],[-67.0127,-39.6014],[-67.0307,-39.6536],[-67.0458,-39.7068],[-67.6446,-43.4462],[-'
    '67.5646,-47.1411],[-66.8445,-50.7134],[-65.5232,-54.0849],[-63.6393,-57.1774],[-61.2316,-59.9129],[-'
    '58.339,-62.2132],[-55.0,-64.0],[-44.0,-64.0],[-42.9622,-62.6738],[-41.6712,-61.6244],[-40.1804,-60.8'
    '862],[-38.5428,-60.4933],[-5.5428,-60.4933],[-3.8197,-60.74],[-2.2633,-61.4436],[-0.961,-62.5486],[0'
    '.0,-64.0],[35.6246,-64.0],[36.1118,-61.6822],[37.4012,-59.7929],[39.3022,-58.5209],[41.6244,-58.0549'
    '],[43.9465,-58.5209],[45.8476,-59.7929],[47.1369,-61.6822],[47.6241,-64.0],[58.5,-64.0],[58.1042,-60'
    '.4204],[56.9742,-57.0425],[55.1605,-53.9769],[52.7138,-51.3343],[49.7622,-49.2708],[46.4778,-47.8922'
    '],[42.9773,-47.2334],[39.3773,-47.3295],[39.3773,61.6988],[30.7773,61.6988],[30.7773,-3.6012],[27.76'
    '73,-3.6012],[27.7673,1.6988],[27.7673,61.6988]],"closed":true},{"pts":[[128.5428,-60.4933],[126.8197'
    ',-60.74],[125.2633,-61.4436],[123.961,-62.5486],[123.0,-64.0],[95.2327,-64.0],[95.2327,-3.5],[92.222'
    '7,-3.5],[92.2227,-64.0],[87.3754,-64.0],[86.8882,-61.6822],[85.5988,-59.7929],[83.6978,-58.5209],[81'
    '.3756,-58.0549],[79.0535,-58.5209],[77.1524,-59.7929],[75.8631,-61.6822],[75.3759,-64.0],[64.5,-64.0'
    '],[64.8958,-60.4204],[66.0258,-57.0425],[67.8395,-53.9769],[70.2862,-51.3343],[73.2378,-49.2708],[76'
    '.5222,-47.8922],[80.0227,-47.2334],[83.6227,-47.3295],[83.6227,61.6988],[91.6227,61.6988],[95.2327,6'
    '1.6988],[101.4684,61.6988],[101.6052,61.6941],[101.7412,61.6801],[101.876,61.6568],[102.0089,61.6244'
    '],[106.5776,59.3592],[109.9146,55.7137],[111.7465,51.1235],[111.7999,46.0244],[110.9066,40.3033],[11'
    '0.3023,34.5483],[109.9878,28.7701],[109.964,22.9798],[110.4373,13.3703],[111.4499,3.8102],[112.9988,'
    '-5.6778],[115.0809,-15.0709],[115.4908,-16.7231],[115.8903,-18.3778],[116.2795,-20.035],[116.6582,-2'
    '1.6947],[119.5206,-30.1116],[124.0409,-37.6544],[130.0395,-44.0843],[137.3366,-49.1627],[146.2924,-5'
    '1.8166],[155.5063,-52.7459],[164.7325,-51.9486],[173.7254,-49.423],[174.0653,-49.2796],[174.3953,-49'
    '.1154],[174.7144,-48.9309],[175.0216,-48.7266],[177.3591,-46.8285],[179.4271,-44.6569],[181.2022,-42'
    '.2398],[182.6606,-39.6056],[183.2881,-38.6525],[184.1377,-37.9226],[185.1541,-37.4517],[186.2815,-37'
    '.2756],[187.4136,-37.4191],[188.4431,-37.8605],[189.3135,-38.5656],[189.9681,-39.5003],[189.9918,-39'
    '.5502],[190.0127,-39.6014],[190.0307,-39.6536],[190.0458,-39.7068],[190.6446,-43.4462],[190.5646,-47'
    '.1411],[189.8445,-50.7134],[188.5232,-54.0849],[186.6393,-57.1774],[184.2316,-59.9129],[181.339,-62.'
    '2132],[178.0,-64.0],[167.0,-64.0],[165.9622,-62.6738],[164.6712,-61.6244],[163.1804,-60.8862],[161.5'
    '428,-60.4933],[128.5428,-60.4933]],"closed":true},{"pts":[[20.4784,-55.7028],[20.4784,-13.0],[20.420'
    '3,-12.7123],[20.2619,-12.4773],[20.0269,-12.3189],[19.7392,-12.2608],[19.4515,-12.3189],[19.2165,-12'
    '.4773],[19.0581,-12.7123],[19.0,-13.0],[16.246,-23.472],[12.4873,-33.5991],[7.7546,-43.3093],[2.0787'
    ',-52.5306],[5.9436,-55.7028],[20.4784,-55.7028]],"closed":true},{"pts":[[104.0,-13.0],[106.754,-23.4'
    '72],[110.5127,-33.5991],[115.2454,-43.3093],[120.9213,-52.5306],[117.0564,-55.7028],[102.5216,-55.70'
    '28],[102.5216,-13.0],[102.5797,-12.7123],[102.7381,-12.4773],[102.9731,-12.3189],[103.2608,-12.2608]'
    ',[103.5485,-12.3189],[103.7835,-12.4773],[103.9419,-12.7123],[104.0,-13.0]],"closed":true}]}'
)

_CHEVALET_CLEAR = 0.01
_CHEVALET_LEFT_FIXED = 27.7673
_CHEVALET_LEFT_MOVE = 30.7773
_CHEVALET_RIGHT_FIXED = 92.2227
_CHEVALET_RIGHT_MOVE = 95.2327

CHEVALET_DEFAULTS = {"thickness": 3.0}


def _chevalet_poly(pts):
    d = f"M {pts[0][0]:.3f} {pts[0][1]:.3f}"
    for x, y in pts[1:]:
        d += f" L {x:.3f} {y:.3f}"
    return d + " Z"


def _chevalet_morph(pts, T, side):
    """Élargit la fente d'assemblage à thickness + jeu, silhouette inchangée."""
    target = T + _CHEVALET_CLEAR
    out = []
    for x, y in pts:
        nx = x
        if side == "left" and abs(x - _CHEVALET_LEFT_MOVE) < 0.08:
            nx = _CHEVALET_LEFT_FIXED + target
        elif side == "right" and abs(x - _CHEVALET_RIGHT_MOVE) < 0.08:
            nx = _CHEVALET_RIGHT_FIXED + target
        out.append((nx, y))
    return out


def chevalet_photo(values):
    """Chevalet pour cadre / photo : 2 jambes à fente croisée et 2 contreventes.
    Courbes issues du DXF (arcs / bulges aplatis). La largeur de fente suit
    l'épaisseur du bois (conçu pour 3 mm, adapté 2,5–6 mm)."""
    T = float(values["thickness"])
    parts_raw = _CHEVALET_GEOM["parts"]
    left = _chevalet_morph(parts_raw[0]["pts"], T, "left")
    right = _chevalet_morph(parts_raw[1]["pts"], T, "right")
    brace_l = [tuple(p) for p in parts_raw[2]["pts"]]
    brace_r = [tuple(p) for p in parts_raw[3]["pts"]]

    all_pts = left + right + brace_l + brace_r
    minx = min(p[0] for p in all_pts)
    miny = min(p[1] for p in all_pts)
    maxx = max(p[0] for p in all_pts)
    maxy = max(p[1] for p in all_pts)
    M = 5.0

    def sh(pts):
        return [(x - minx + M, maxy - y + M) for x, y in pts]

    pieces = [
        ("jambe_gauche", sh(left)),
        ("jambe_droite", sh(right)),
        ("contrevente_gauche", sh(brace_l)),
        ("contrevente_droite", sh(brace_r)),
    ]
    W = maxx - minx + 2 * M
    H = maxy - miny + 2 * M

    svg = [
        '<?xml version="1.0" encoding="UTF-8" standalone="no"?>',
        (f'<svg version="1.1" width="{W:.2f}mm" height="{H:.2f}mm" '
         f'viewBox="0 0 {W:.2f} {H:.2f}"'),
        '     xmlns="http://www.w3.org/2000/svg"',
        '     xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape"',
        '     xmlns:sodipodi="http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd">',
        f'<title>Chevalet photo {T}mm</title>',
        ('<g inkscape:groupmode="layer" id="cut" inkscape:label="Cut" '
         'fill="none" stroke="#ff0000" stroke-width="0.15">'),
    ]
    for name, pts in pieces:
        svg.append(f'  <g id="{name}" inkscape:label="{name}">')
        svg.append(f'    <path id="{name}_outer" d="{_chevalet_poly(pts)}"/>')
        svg.append("  </g>")
    svg.append("</g>")
    svg.append("</svg>")
    return chr(10).join(svg)


# --- Boîte lumineuse à ruban LED (assemblage à doigts, texte découpé dans le dessus) ---------------------------

BOITE_LED_DEFAULTS = {"thickness": 3.0, "length": 150.0, "width": 50.0, "height": 30.0, "cable": 6.0}
# Largeur visée d'un doigt : 2,5 épaisseurs de bois, au moins 6 mm.
BOITE_LED_FINGER_FACTOR = 2.5
BOITE_LED_MIN_FINGER_MM = 6.0
# Écart entre deux pièces sur la planche et marge de la planche (mm).
_LED_GAP, _LED_MARGIN = 8.0, 6.0
# Marge laissée de chaque côté du trou de câble, jusqu'aux doigts (mm).
_LED_CABLE_MARGIN = 4.0
# Texte rouge dans le calque Cut : l'import en fait un texte de découpe (contour des lettres), toujours modifiable.
# Les lettres fermées (a, e, o, p, d, b, g, q, 0, 4, 6, 8, 9) perdraient leur centre : l'import y laisse des ponts de
# pochoir (`data-stencil-bridge` : largeur en fraction de la taille du texte, `-min` : minimum en mm).
BOITE_LED_BRIDGE_RATIO = 0.06
BOITE_LED_BRIDGE_MIN_MM = 1.2
_LED_TEXT_STYLE = ("font-weight:bold;font-size:{size:.1f}px;line-height:1.25;font-family:'Rubik';"
                   "-inkscape-font-specification:'Rubik Bold';text-anchor:middle;text-align:center;"
                   "fill:none;stroke:#ff0000;stroke-width:0.15")


def _led_bounds(length, thickness, target):
    """Bornes des cellules d'un bord (nombre impair, au moins 3) : elles découpent la partie utile du bord, entre les
    deux coins de `thickness`, en doigts de largeur voisine de `target`."""
    span = length - 2 * thickness
    count = max(3, round(span / target))
    if count % 2 == 0:
        below, above = count - 1, count + 1
        count = above if below < 3 or abs(span / above - target) <= abs(span / below - target) else below
    return [thickness + span * i / count for i in range(count + 1)]


def _led_profile(bounds, owns_even, thickness, length=None):
    """Profil d'un bord : [(abscisse le long du bord, retrait vers l'intérieur)]. Une cellule de la plaque garde le bord
    (retrait 0), celle du voisin le recule d'une épaisseur. `length` : le bord entier, coins compris (plaque) ; sinon la
    partie utile seule, les coins étant ceux de l'autre pièce (paroi)."""
    cells = []
    if length is not None:
        cells.append((0.0, bounds[0], 0.0))
    for i in range(len(bounds) - 1):
        keeps = (i % 2 == 0) == owns_even
        cells.append((bounds[i], bounds[i + 1], 0.0 if keeps else thickness))
    if length is not None:
        cells.append((bounds[-1], length, 0.0))
    points = []
    for start, end, depth in cells:
        points += [(start, depth), (end, depth)]
    return points


def _led_clean(points):
    """Contour sans point double ni point au milieu d'une droite."""
    unique = []
    for point in points:
        if not unique or abs(point[0] - unique[-1][0]) > 1e-9 or abs(point[1] - unique[-1][1]) > 1e-9:
            unique.append(point)
    if len(unique) > 1 and abs(unique[0][0] - unique[-1][0]) < 1e-9 and abs(unique[0][1] - unique[-1][1]) < 1e-9:
        unique.pop()
    cleaned = []
    for i, point in enumerate(unique):
        before, after = unique[i - 1], unique[(i + 1) % len(unique)]
        same_x = abs(before[0] - point[0]) < 1e-9 and abs(after[0] - point[0]) < 1e-9
        same_y = abs(before[1] - point[1]) < 1e-9 and abs(after[1] - point[1]) < 1e-9
        if not (same_x or same_y):
            cleaned.append(point)
    return cleaned


def _led_panel(w, h, thickness, top, right, bottom, left, corners):
    """Contour d'une pièce de w x h, du bord haut vers la droite, dans le sens des aiguilles d'une montre. Chaque bord
    est un profil (voir `_led_profile`). `corners` : la pièce garde ses quatre coins (plaque) ; sinon un carré d'une
    épaisseur est retiré à chaque coin (paroi : le coin est celui de la plaque)."""
    t = thickness
    points = list(top)
    if not corners:
        points.append((w - t, t))
    points += [(w - d, s) for s, d in right]
    if not corners:
        points.append((w - t, h - t))
    points += [(w - s, h - d) for s, d in bottom]
    if not corners:
        points.append((t, h - t))
    points += [(d, h - s) for s, d in left]
    if not corners:
        points.append((t, t))
    return _led_clean(points)


def boite_led_pieces(values):
    """Pièces de la boîte : {nom: (contour [(u, v)] en mm, largeur, hauteur)}. Le dessus et le dessous sont des plaques
    de longueur x largeur ; les deux faces, de longueur x hauteur ; les deux côtés, de largeur x hauteur. Les plaques
    gardent les huit coins. Sur chaque arête, les doigts alternent entre les deux pièces, qui ont le même nombre
    (impair) de cellules : l'assemblage est complet, sans recouvrement. Le long de la longueur, la plaque garde les
    cellules des bouts (un coin tient à elle par un côté plein) ; le long de la largeur, ce sont celles des côtés."""
    t = float(values["thickness"])
    length, width, height = (float(values[key]) for key in ("length", "width", "height"))
    target = max(BOITE_LED_MIN_FINGER_MM, BOITE_LED_FINGER_FACTOR * t)
    bl, bw, bh = (_led_bounds(size, t, target) for size in (length, width, height))

    def plate():
        along_u = _led_profile(bl, True, t, length)
        along_v = _led_profile(bw, False, t, width)
        return _led_panel(length, width, t, along_u, along_v, along_u, along_v, True)

    def wall(size, bounds_along, along_even, bounds_edge, edge_even):
        along = _led_profile(bounds_along, along_even, t)
        edge = _led_profile(bounds_edge, edge_even, t)
        return _led_panel(size, height, t, along, edge, along, edge, False)

    front = wall(length, bl, False, bh, True)
    end = wall(width, bw, True, bh, False)
    return {
        "Dessus": (plate(), length, width),
        "Dessous": (plate(), length, width),
        "Face_avant": (front, length, height),
        "Face_arriere": (front, length, height),
        "Cote_gauche": (end, width, height),
        "Cote_droit": (end, width, height),
    }


def boite_led_placement(name, values):
    """Fonction (u, v, f) -> (x, y, z) qui replace la pièce `name` dans la boîte montée : u, v sont les coordonnées du
    contour de `boite_led_pieces` (v vers le bas), f va de 0 à 1 dans l'épaisseur. X est la longueur, Y la largeur
    (Y = 0 sur la face avant), Z la hauteur ; le dessus se lit de haut en bas du dessin vers l'arrière de la boîte."""
    t = float(values["thickness"])
    length, width, height = (float(values[key]) for key in ("length", "width", "height"))
    mapping = {
        "Dessus": lambda u, v, f: (u, width - v, height - t + f * t),
        "Dessous": lambda u, v, f: (u, width - v, f * t),
        "Face_avant": lambda u, v, f: (u, f * t, height - v),
        "Face_arriere": lambda u, v, f: (u, width - t + f * t, height - v),
        "Cote_gauche": lambda u, v, f: (f * t, u, height - v),
        "Cote_droit": lambda u, v, f: (length - t + f * t, u, height - v),
    }
    return mapping[name]


def boite_led_cable_diameter(values):
    """Diamètre du trou de câble, ramené à ce que la face arrière peut recevoir en hauteur (0 : pas de trou)."""
    t = float(values["thickness"])
    room = float(values["height"]) - 2 * t - 2 * _LED_CABLE_MARGIN
    return max(0.0, min(float(values["cable"]), room))


def boite_led_svg(values):
    """Boîte lumineuse pour ruban LED : dessus, dessous, deux faces et deux côtés assemblés par des doigts, d'épaisseur
    réglable. Le texte est découpé dans le dessus (la lumière passe par les lettres) : c'est un texte de découpe, donc
    remplaçable (texte, police, taille) dans la fiche, avec des ponts de pochoir pour les lettres fermées. Un trou
    de câble, centré, perce la face arrière."""
    pieces = boite_led_pieces(values)
    length, width = float(values["length"]), float(values["width"])
    rows = [["Dessus", "Dessous"], ["Face_avant", "Face_arriere"], ["Cote_gauche", "Cote_droit"]]
    positions = {}
    cur_y = _LED_MARGIN
    max_x = 0.0
    for row in rows:
        cur_x = _LED_MARGIN
        row_h = 0.0
        for name in row:
            _, w, h = pieces[name]
            positions[name] = (cur_x, cur_y)
            cur_x += w + _LED_GAP
            row_h = max(row_h, h)
        max_x = max(max_x, cur_x - _LED_GAP)
        cur_y += row_h + _LED_GAP
    sheet_w = max_x + _LED_MARGIN
    sheet_h = cur_y - _LED_GAP + _LED_MARGIN

    size = round(width * 0.5, 1)
    text_x = positions["Dessus"][0] + length / 2
    text_y = positions["Dessus"][1] + width / 2 + 0.36 * size
    svg = [
        '<?xml version="1.0" encoding="UTF-8" standalone="no"?>',
        (f'<svg version="1.1" width="{sheet_w:.2f}mm" height="{sheet_h:.2f}mm" '
         f'viewBox="0 0 {sheet_w:.2f} {sheet_h:.2f}"'),
        '     xmlns="http://www.w3.org/2000/svg"',
        '     xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape"',
        '     xmlns:sodipodi="http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd">',
        '<title>Boîte lumineuse LED</title>',
        '<g inkscape:groupmode="layer" id="cut" inkscape:label="Cut" fill="none" stroke="#ff0000" stroke-width="0.15">',
        (f'  <text xml:space="preserve" style="{_LED_TEXT_STYLE.format(size=size)}" x="{text_x:.3f}" '
         f'y="{text_y:.3f}" id="texte" inkscape:label="Texte lumineux" '
         f'data-stencil-bridge="{BOITE_LED_BRIDGE_RATIO}" '
         f'data-stencil-bridge-min="{BOITE_LED_BRIDGE_MIN_MM}">Emy</text>'),
    ]
    for name, (ox, oy) in positions.items():
        outline, _, h = pieces[name]
        sid = name.lower()
        shifted = [(x + ox, y + oy) for x, y in outline]
        svg.append(f'  <g id="{sid}" inkscape:label="{name}">')
        svg.append(f'    <path id="{sid}_outer" d="{_cadre_poly(shifted)}"/>')
        diameter = boite_led_cable_diameter(values)
        if name == "Face_arriere" and diameter > 0:
            svg.append(f'    <circle id="{sid}_cable" cx="{ox + pieces[name][1] / 2:.3f}" cy="{oy + h / 2:.3f}" '
                       f'r="{diameter / 2:.3f}"/>')
        svg.append('  </g>')
    svg += ['</g>', '</svg>']
    return "\n".join(svg)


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

BANC_CLEAR = 0.1
BANC_DEFAULTS = {"thickness": 3.0}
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
    """Points d'un bord vertical x = x_outer, de y_from (exclu) à y_to (inclus), tenons de longueur `tab_len` centrés
    sur `centers` et de profondeur T (vers l'extérieur : signe de x_outer). Le parcours peut être montant ou
    descendant : le dessin est le même, dans l'autre sens."""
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
    """Rectangle avec tenons sur les deux côtés (x0 et x1), alignés sur les centres de mortaises."""
    pts = [(x0, y0), (x1, y0)]
    pts += _banc_tabbed_edge(x1, y0, y1, T, centers, tab_len)
    pts.append((x0, y1))
    pts += _banc_tabbed_edge(x0, y1, y0, T, centers, tab_len)
    return _banc_dedupe(pts[:-1])


def _banc_arriere_tabs(pts, T, centers, tab_len):
    """Dossier, bord courbe EN HAUT (montage réel) : le DXF (courbe en bas) est retourné verticalement, le bord plat
    repose alors sur le sol. Tenons sur les deux montants, centrés à `centers` (hauteurs au-dessus du bord plat,
    comme les mortaises des côtés au-dessus du sol)."""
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
    """Couvercle d'après le DXF (coins avant arrondis, bord arrière d'origine) : les deux pattes de pivot, de profondeur
    T, sont décalées de BANC_PIVOT_SHIFT vers l'avant, donc en retrait du bord arrière."""
    front = [p for p in pts[:-1] if p[1] <= -83.0 + 1e-6 and abs(p[0]) <= 75.0 + 1e-6]
    tab_ys = [y for x, y in pts if abs(x) > 75.0 + 1e-6]
    back = max(tab_ys)                                   # bord arrière du couvercle (-1,5 dans le DXF)
    y_base, y_tip = min(tab_ys) - BANC_PIVOT_SHIFT, back - BANC_PIVOT_SHIFT
    out = list(front)                                    # (-75, -83) ... (75, -83) en passant par l'avant arrondi
    out += [(75.0, y_base), (75.0 + T, y_base), (75.0 + T, y_tip), (75.0, y_tip), (75.0, back),
            (-75.0, back), (-75.0, y_tip), (-75.0 - T, y_tip), (-75.0 - T, y_base), (-75.0, y_base)]
    return out


def _banc_assembly_centers(T, n=3):
    """Centres des tenons/mortaises dérivés de l'assemblage 3D (en coords monde puis côté)."""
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


def _banc_side_slots(T, n=3):
    """Mortaises fermées du dessous, alignées sur les centres d'assemblage, largeur = T + jeu."""
    slot_w = T + BANC_CLEAR
    c = _banc_assembly_centers(T, n)
    # la face basse du dessous est fixe : la mortaise grandit vers l'intérieur, le pont avec le bord concave du côté
    # (sx = 72,75 au plus étroit) ne dépend donc pas de l'épaisseur
    sx_hi = BANC_BOTTOM_FACE_SX
    sx_lo = sx_hi - slot_w
    half = c["tab_len_z"] / 2
    return [[(sx_lo, sy_c - half), (sx_hi, sy_c - half), (sx_hi, sy_c + half), (sx_lo, sy_c + half)]
            for sy_c in c["bottom_sy"]]


def _banc_side_notches(T, n=3):
    """Encoches ouvertes de l'avant et du dossier : la plaque arrive au ras du bord du côté. Chacune est le rectangle
    (sx_a, sx_b, sy_bord, sy_fond) ; elles se fondent dans le contour (pas de trait en double)."""
    slot_w = T + BANC_CLEAR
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


def _banc_side_outline(pts, T):
    """Contour du côté avec les encoches de l'avant (bord y = -82, sx croissant) et du dossier (bord y = 3, sx
    décroissant) intégrées au tracé."""
    front, back = _banc_side_notches(T)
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
    """Banc coffre enfant : 2 côtés, dessous, avant, dossier (courbe + texte), dessus.
    Épaisseur paramétrique (tenons / mortaises alignés, à ras). Zone gravure « Nom »."""
    T = float(values["thickness"])
    margin, gap = 8.0, 12.0
    parts_out = []
    ctr = _banc_assembly_centers(T)

    cote = BANC_GEOM["parts"]["cote"]
    holes = _banc_side_slots(T)
    pivot_r = max(BANC_PIVOT_R, math.hypot(BANC_TAB_H, T) / 2.0 + BANC_PIVOT_PLAY)
    circles = [(c[0], c[1] - BANC_PIVOT_SHIFT, pivot_r) for c in cote.get("circles", [])]
    outline = _banc_side_outline(cote["pts"], T)
    parts_out.append(("cote_1", outline, holes, circles))
    parts_out.append(("cote_2", outline, holes, circles))

    # Le dessous va de la face intérieure de l'avant (sy = -82 + largeur de mortaise) à celle du dossier
    # (sy = 3 - largeur) : sa profondeur (85 - 2 x (T + jeu), 78,8 mm à 3 mm de bois) suit l'épaisseur. Les centres des
    # tenons ne bougent pas.
    slot_w = T + BANC_CLEAR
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


# Générateurs par nom (`parametric.builder` d'un info.json) et SVG par défaut qu'ils rendent.
BUILDERS = {
    "support-bloc-note-stylo": notepad_holder_svg,
    "cadre-photo-10x15-eclaire": cadre_photo_10x15_eclaire,
    "lampe-tele-retro": lampe_tele_retro,
    "chevalet-photo": chevalet_photo,
    "boite-lumineuse-led": boite_led_svg,
    "banc-coffre": banc_coffre,
    "horloge-personnalisable": horloge_personnalisable,
    "arbre-de-vie-prenoms": arbre_de_vie_personnalisable,
}
DEFAULTS = {
    "support-bloc-note-stylo": NOTEPAD_DEFAULTS,
    "cadre-photo-10x15-eclaire": CADRE_DEFAULTS,
    "lampe-tele-retro": LAMPE_TELE_DEFAULTS,
    "chevalet-photo": CHEVALET_DEFAULTS,
    "boite-lumineuse-led": BOITE_LED_DEFAULTS,
    "banc-coffre": BANC_DEFAULTS,
    "horloge-personnalisable": HORLOGE_DEFAULTS,
    "arbre-de-vie-prenoms": ARBRE_DEFAULTS,
}


def regenerate_default_svgs(library_root):
    """Réécrit le SVG par défaut de chaque modèle paramétrique fourni (dossiers `library_root/*/<nom>/`)."""
    written = []
    for name, build in BUILDERS.items():
        for category in sorted(os.listdir(library_root)):
            path = os.path.join(library_root, category, name, name + ".svg")
            if os.path.isdir(os.path.dirname(path)):
                with open(path, "w", encoding="utf-8", newline="\n") as f:
                    f.write(build(DEFAULTS[name]))
                written.append(path)
    return written


if __name__ == "__main__":
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(__file__), "..", "..", "..", "laser_studio", "resources", "library")
    for written in regenerate_default_svgs(os.path.abspath(root)):
        print(written)
