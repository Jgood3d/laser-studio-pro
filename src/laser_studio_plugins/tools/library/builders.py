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
import os
import sys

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

NOTEPAD_DEFAULTS = {"bloc_w": 78.0, "bloc_h": 78.0, "pen_w": 12.5, "pen_l": 140.0}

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


def _rectangle(x, y, w, h):
    return f"M {x:.4f} {y:.4f} L {x + w:.4f} {y:.4f} L {x + w:.4f} {y + h:.4f} L {x:.4f} {y + h:.4f} Z"


def _text(ident, label, x, y, size, content):
    return (f'    <text xml:space="preserve" style="{_TEXT_STYLE.format(size=size)}"\n'
            f'          x="{x:.4f}" y="{y:.4f}" id="{ident}" inkscape:label="{label}">\n'
            f'      <tspan sodipodi:role="line" id="{ident}_ligne" style="fill:#000000" x="{x:.4f}" y="{y:.4f}">'
            f'{content}</tspan>\n    </text>\n')


def notepad_holder_svg(values):
    """Support bloc-note et stylo : le dessus (plaque avec une ouverture pour le bloc-note et une fente pour le
    stylo, prénom et date gravés dans les bandes libres, au-dessus et en dessous du bloc-note) à gauche, le fond
    (plaque pleine, collée dessous) à droite. L'ouverture du bloc-note est centrée dans la plaque, la fente du
    stylo est à droite du bloc-note, centrée en hauteur."""
    width, height = notepad_holder_plate(values)
    bloc_w, bloc_h, pen_w, pen_l = values["bloc_w"], values["bloc_h"], values["pen_w"], values["pen_l"]
    bloc_x, bloc_y = NOTEPAD_EDGE_MARGIN_MM, (height - bloc_h) / 2
    pen_x, pen_y = bloc_x + bloc_w + NOTEPAD_PEN_GAP_MM, (height - pen_l) / 2
    back_x = width + NOTEPAD_PIECE_GAP_MM
    sheet_w = back_x + width
    zone = (height - bloc_h) / 2                    # hauteur de chaque bande libre
    centre_x = bloc_x + bloc_w / 2
    paths = (("dessus_contour", _rectangle(0, 0, width, height)),
             ("dessus_bloc_note", _rectangle(bloc_x, bloc_y, bloc_w, bloc_h)),
             ("dessus_stylo", _rectangle(pen_x, pen_y, pen_w, pen_l)),
             ("fond_contour", _rectangle(back_x, 0, width, height)))
    cut = "".join(f'    <path id="{ident}" style="{_STROKE}" d="{d}"/>\n' for ident, d in paths)
    texts = (_text("text_prenom", "Prénom", centre_x, zone / 2 + 0.3 * _NAME_SIZE_MM, _NAME_SIZE_MM, "Prénom")
             + _text("text_date", "Date", centre_x, height - zone / 2 + 0.33 * _DATE_SIZE_MM, _DATE_SIZE_MM, "2026"))
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape"\n'
            '     xmlns:sodipodi="http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd"\n'
            f'     version="1.1" width="{sheet_w:.2f}mm" height="{height:.2f}mm" '
            f'viewBox="0 0 {sheet_w:.2f} {height:.2f}">\n'
            '  <title>Support bloc-note et stylo</title>\n'
            '  <g inkscape:groupmode="layer" inkscape:label="Cut" id="cut" style="display:inline">\n'
            f'{cut}  </g>\n'
            '  <g inkscape:groupmode="layer" inkscape:label="Engrave" id="engrave" style="display:inline">\n'
            f'{texts}  </g>\n'
            '</svg>\n')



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
    depth = float(values["depth"])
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

_LAMPE_TV_GEOM = json.loads(r"""{"Boutons_rect_x2":{"outer":[[-96.956,36.873],[-88.956,36.873],[-88.956,42.873],[-96.956,42.873]],"holes":[],"circles":[]},"Boutons_ronds_x2":{"outer":[],"holes":[],"circles":[[-92.621,-35.031,6.0]]},"Calle_dessous_int":{"outer":[[75.9,51.5],[68.0,51.5],[68.0,55.2],[63.0,55.2],[63.0,51.5],[35.5,51.5],[35.5,55.2],[30.5,55.2],[30.5,51.5],[3.0,51.5],[3.0,55.2],[-2.0,55.2],[-2.0,51.5],[-29.5,51.5],[-29.5,55.2],[-34.5,55.2],[-34.5,51.5],[-62.0,51.5],[-62.0,55.2],[-67.0,55.2],[-67.0,51.5],[-76.1,51.5],[-76.1,48.5],[75.9,48.5]],"holes":[],"circles":[]},"Calle_dessus_int":{"outer":[[-77.0,-51.5],[75.0,-51.5],[75.0,-48.5],[-77.0,-48.5]],"holes":[],"circles":[]},"Calle_droit_int":{"outer":[[77.0,-47.5],[77.0,47.5],[74.0,47.5],[74.0,-47.5]],"holes":[],"circles":[]},"Calle_gauche_int":{"outer":[[-74.0,-47.5],[-74.0,47.5],[-77.0,47.5],[-77.0,-47.5]],"holes":[],"circles":[]},"Cote_Gauche":{"outer":[[23.55,3.0],[39.6,3.0],[39.6,-0.6],[44.6,-0.6],[44.6,3.0],[51.5,3.0],[51.5,19.0],[55.2,19.0],[55.2,24.0],[51.5,24.0],[51.5,40.0],[44.6,40.0],[44.6,43.6],[39.6,43.6],[39.6,40.0],[23.55,40.0],[23.55,43.6],[18.55,43.6],[18.55,40.0],[2.5,40.0],[2.5,43.6],[-2.5,43.6],[-2.5,40.0],[-18.55,40.0],[-18.55,43.6],[-23.55,43.6],[-23.55,40.0],[-39.6,40.0],[-39.6,43.6],[-44.6,43.6],[-44.6,40.0],[-51.5,40.0],[-51.5,24.0],[-55.2,24.0],[-55.2,19.0],[-51.5,19.0],[-51.5,3.0],[-44.6,3.0],[-44.6,-0.6],[-39.6,-0.6],[-39.6,3.0],[-23.55,3.0],[-23.55,-0.6],[-18.55,-0.6],[-18.55,3.0],[-2.5,3.0],[-2.5,-0.6],[2.5,-0.6],[2.5,3.0],[18.55,3.0],[18.55,-0.6],[23.55,-0.6]],"holes":[],"circles":[]},"Cote_droit":{"outer":[[39.6,40.0],[23.55,40.0],[23.55,43.6],[18.55,43.6],[18.55,40.0],[2.5,40.0],[2.5,43.6],[-2.5,43.6],[-2.5,40.0],[-18.55,40.0],[-18.55,43.6],[-23.55,43.6],[-23.55,40.0],[-39.6,40.0],[-39.6,43.6],[-44.6,43.6],[-44.6,40.0],[-51.5,40.0],[-51.5,24.0],[-55.2,24.0],[-55.2,19.0],[-51.5,19.0],[-51.5,3.0],[-44.6,3.0],[-44.6,-0.6],[-39.6,-0.6],[-39.6,3.0],[-23.55,3.0],[-23.55,-0.6],[-18.55,-0.6],[-18.55,3.0],[-2.5,3.0],[-2.5,-0.6],[2.5,-0.6],[2.5,3.0],[18.55,3.0],[18.55,-0.6],[23.55,-0.6],[23.55,3.0],[39.6,3.0],[39.6,-0.6],[44.6,-0.6],[44.6,3.0],[51.5,3.0],[51.5,19.0],[55.2,19.0],[55.2,24.0],[51.5,24.0],[51.5,40.0],[44.6,40.0],[44.6,43.6],[39.6,43.6]],"holes":[],"circles":[]},"Cote_interieur":{"outer":[[-18.55,3.0],[-2.5,3.0],[-2.5,-0.6],[2.5,-0.6],[2.5,3.0],[18.55,3.0],[18.55,-0.6],[23.55,-0.6],[23.55,3.0],[39.6,3.0],[39.6,-0.6],[44.6,-0.6],[44.6,3.0],[51.5,3.0],[51.5,40.0],[44.6,40.0],[44.6,43.6],[39.6,43.6],[39.6,40.0],[23.55,40.0],[23.55,43.6],[18.55,43.6],[18.55,40.0],[2.5,40.0],[2.5,43.6],[-2.5,43.6],[-2.5,40.0],[-18.55,40.0],[-18.55,43.6],[-23.55,43.6],[-23.55,40.0],[-39.6,40.0],[-39.6,43.6],[-44.6,43.6],[-44.6,40.0],[-51.5,40.0],[-51.5,3.0],[-44.6,3.0],[-44.6,-0.6],[-39.6,-0.6],[-39.6,3.0],[-23.55,3.0],[-23.55,-0.6],[-18.55,-0.6]],"holes":[],"circles":[]},"Dessous":{"outer":[[-80.7,24.0],[-77.0,24.0],[-77.0,19.0],[-80.7,19.0],[-80.7,3.0],[-70.1,3.0],[-70.1,-0.6],[-65.1,-0.6],[-65.1,3.0],[-42.567,3.0],[-42.567,-0.6],[-37.567,-0.6],[-37.567,3.0],[-15.033,3.0],[-15.033,-0.6],[-10.033,-0.6],[-10.033,3.0],[12.5,3.0],[12.5,-0.6],[17.5,-0.6],[17.5,3.0],[40.033,3.0],[40.033,-0.6],[45.033,-0.6],[45.033,3.0],[67.567,3.0],[67.567,-0.6],[72.567,-0.6],[72.567,3.0],[95.1,3.0],[95.1,-0.6],[100.1,-0.6],[100.1,3.0],[110.7,3.0],[110.7,19.0],[107.0,19.0],[107.0,24.0],[110.7,24.0],[110.7,40.0],[100.1,40.0],[100.1,43.6],[95.1,43.6],[95.1,40.0],[72.567,40.0],[72.567,43.6],[67.567,43.6],[67.567,40.0],[45.033,40.0],[45.033,43.6],[40.033,43.6],[40.033,40.0],[17.5,40.0],[17.5,43.6],[12.5,43.6],[12.5,40.0],[-10.033,40.0],[-10.033,43.6],[-15.033,43.6],[-15.033,40.0],[-37.567,40.0],[-37.567,43.6],[-42.567,43.6],[-42.567,40.0],[-65.1,40.0],[-65.1,43.6],[-70.1,43.6],[-70.1,40.0],[-80.7,40.0]],"holes":[[[87.771,35.279],[90.316,32.734],[83.245,25.663],[80.7,28.208]],[[90.316,10.266],[87.771,7.721],[80.7,14.792],[83.245,17.337]],[[-50.7,28.208],[-53.245,25.663],[-60.316,32.734],[-57.771,35.279]],[[-57.771,7.721],[-60.316,10.266],[-53.245,17.337],[-50.7,14.792]],[[-2.0,33.5],[-2.0,37.2],[3.0,37.2],[3.0,33.5]],[[-34.5,33.5],[-34.5,37.2],[-29.5,37.2],[-29.5,33.5]],[[30.5,33.5],[30.5,37.2],[35.5,37.2],[35.5,33.5]],[[63.0,33.5],[63.0,37.2],[68.0,37.2],[68.0,33.5]],[[-67.0,33.5],[-67.0,37.2],[-62.0,37.2],[-62.0,33.5]]],"circles":[]},"Dessus":{"outer":[[77.0,24.0],[80.7,24.0],[80.7,43.6],[77.0,43.6],[77.0,37.2],[-77.0,37.2],[-77.0,40.0],[-95.1,40.0],[-95.1,43.6],[-100.1,43.6],[-100.1,40.0],[-110.7,40.0],[-110.7,24.0],[-107.0,24.0],[-107.0,19.0],[-110.7,19.0],[-110.7,3.0],[-100.1,3.0],[-100.1,-0.6],[-95.1,-0.6],[-95.1,3.0],[-72.567,3.0],[-72.567,-0.6],[-67.567,-0.6],[-67.567,3.0],[-45.033,3.0],[-45.033,-0.6],[-40.033,-0.6],[-40.033,3.0],[-17.5,3.0],[-17.5,-0.6],[-12.5,-0.6],[-12.5,3.0],[10.033,3.0],[10.033,-0.6],[15.033,-0.6],[15.033,3.0],[37.567,3.0],[37.567,-0.6],[42.567,-0.6],[42.567,3.0],[65.1,3.0],[65.1,-0.6],[70.1,-0.6],[70.1,3.0],[80.7,3.0],[80.7,19.0],[77.0,19.0]],"holes":[],"circles":[]},"Facade":{"outer":[[-77.0,-51.5],[-77.0,-55.2],[95.1,-55.2],[95.1,-51.5],[100.1,-51.5],[100.1,-55.2],[110.7,-55.2],[110.7,-44.6],[107.0,-44.6],[107.0,-39.6],[110.7,-39.6],[110.7,-23.55],[107.0,-23.55],[107.0,-18.55],[110.7,-18.55],[110.7,-2.5],[107.0,-2.5],[107.0,2.5],[110.7,2.5],[110.7,18.55],[107.0,18.55],[107.0,23.55],[110.7,23.55],[110.7,39.6],[107.0,39.6],[107.0,44.6],[110.7,44.6],[110.7,55.2],[100.1,55.2],[100.1,51.5],[95.1,51.5],[95.1,55.2],[72.567,55.2],[72.567,51.5],[67.567,51.5],[67.567,55.2],[45.033,55.2],[45.033,51.5],[40.033,51.5],[40.033,55.2],[17.5,55.2],[17.5,51.5],[12.5,51.5],[12.5,55.2],[-10.033,55.2],[-10.033,51.5],[-15.033,51.5],[-15.033,55.2],[-37.567,55.2],[-37.567,51.5],[-42.567,51.5],[-42.567,55.2],[-65.1,55.2],[-65.1,51.5],[-70.1,51.5],[-70.1,55.2],[-80.7,55.2],[-80.7,44.6],[-77.0,44.6],[-77.0,39.6],[-80.7,39.6],[-80.7,23.55],[-77.0,23.55],[-77.0,18.55],[-80.7,18.55],[-80.7,2.5],[-77.0,2.5],[-77.0,-2.5],[-80.7,-2.5],[-80.7,-18.55],[-77.0,-18.55],[-77.0,-23.55],[-80.7,-23.55],[-80.7,-39.6],[-77.0,-39.6],[-77.0,-44.6],[-80.7,-44.6],[-80.7,-51.5]],"holes":[[[-74.0,-48.5],[-74.0,48.5],[74.0,48.5],[74.0,-48.5]],[[80.7,18.55],[77.0,18.55],[77.0,23.55],[80.7,23.55]],[[80.7,-23.55],[77.0,-23.55],[77.0,-18.55],[80.7,-18.55]],[[80.7,-44.6],[77.0,-44.6],[77.0,-39.6],[80.7,-39.6]],[[80.7,-2.5],[77.0,-2.5],[77.0,2.5],[80.7,2.5]],[[80.7,39.6],[77.0,39.6],[77.0,44.6],[80.7,44.6]]],"circles":[]},"Fond":{"outer":[[72.567,55.2],[72.567,51.5],[67.567,51.5],[67.567,55.2],[45.033,55.2],[45.033,51.5],[40.033,51.5],[40.033,55.2],[17.5,55.2],[17.5,51.5],[12.5,51.5],[12.5,55.2],[-10.033,55.2],[-10.033,51.5],[-15.033,51.5],[-15.033,55.2],[-37.567,55.2],[-37.567,51.5],[-42.567,51.5],[-42.567,55.2],[-65.1,55.2],[-65.1,51.5],[-70.1,51.5],[-70.1,55.2],[-80.7,55.2],[-80.7,44.6],[-77.0,44.6],[-77.0,39.6],[-80.7,39.6],[-80.7,23.55],[-77.0,23.55],[-77.0,18.55],[-80.7,18.55],[-80.7,2.5],[-77.0,2.5],[-77.0,-2.5],[-80.7,-2.5],[-80.7,-18.55],[-77.0,-18.55],[-77.0,-23.55],[-80.7,-23.55],[-80.7,-39.6],[-77.0,-39.6],[-77.0,-44.6],[-80.7,-44.6],[-80.7,-55.2],[-70.1,-55.2],[-70.1,-51.5],[-65.1,-51.5],[-65.1,-55.2],[-42.567,-55.2],[-42.567,-51.5],[-37.567,-51.5],[-37.567,-55.2],[-15.033,-55.2],[-15.033,-51.5],[-10.033,-51.5],[-10.033,-55.2],[12.5,-55.2],[12.5,-51.5],[17.5,-51.5],[17.5,-55.2],[40.033,-55.2],[40.033,-51.5],[45.033,-51.5],[45.033,-55.2],[67.567,-55.2],[67.567,-51.5],[72.567,-51.5],[72.567,-55.2],[95.1,-55.2],[95.1,-51.5],[100.1,-51.5],[100.1,-55.2],[110.7,-55.2],[110.7,-44.6],[107.0,-44.6],[107.0,-39.6],[110.7,-39.6],[110.7,-23.55],[107.0,-23.55],[107.0,-18.55],[110.7,-18.55],[110.7,-2.5],[107.0,-2.5],[107.0,2.5],[110.7,2.5],[110.7,18.55],[107.0,18.55],[107.0,23.55],[110.7,23.55],[110.7,39.6],[107.0,39.6],[107.0,44.6],[110.7,44.6],[110.7,55.2],[100.1,55.2],[100.1,51.5],[95.1,51.5],[95.1,55.2]],"holes":[[[77.0,2.5],[80.7,2.5],[80.7,-2.5],[77.0,-2.5]],[[77.0,44.6],[80.7,44.6],[80.7,39.6],[77.0,39.6]],[[77.0,-18.55],[80.7,-18.55],[80.7,-23.55],[77.0,-23.55]],[[77.0,23.55],[80.7,23.55],[80.7,18.55],[77.0,18.55]],[[77.0,-39.6],[80.7,-39.6],[80.7,-44.6],[77.0,-44.6]]],"circles":[[60.0,35.0,5.5]]},"Pieds_x4":{"outer":[[29.3,-118.208],[29.3,-121.002],[-38.0,-147.708],[-38.0,-155.208],[29.3,-130.93],[29.3,-132.208],[31.3,-132.208],[31.3,-130.208],[35.0,-130.208],[35.0,-120.208],[31.3,-120.208],[31.3,-118.208]],"holes":[],"circles":[]}}""")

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
        f'<svg version="1.1" width="{sheet_w:.2f}mm" height="{sheet_h:.2f}mm" '
        f'viewBox="0 0 {sheet_w:.2f} {sheet_h:.2f}"',
        '     xmlns="http://www.w3.org/2000/svg"',
        '     xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape"',
        '     xmlns:sodipodi="http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd">',
        f'<title>Lampe télé rétro {T}mm</title>',
        '<g inkscape:groupmode="layer" id="cut" inkscape:label="Cut" '
        'fill="none" stroke="#ff0000" stroke-width="0.15">',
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
        fw = placed["Facade"]["w"]
        tx = ax + fw / 2
        ty = ay + 12.0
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


# Générateurs par nom (`parametric.builder` d'un info.json) et SVG par défaut qu'ils rendent.
BUILDERS = {
    "support-bloc-note-stylo": notepad_holder_svg,
    "cadre-photo-10x15-eclaire": cadre_photo_10x15_eclaire,
    "lampe-tele-retro": lampe_tele_retro,
}
DEFAULTS = {
    "support-bloc-note-stylo": NOTEPAD_DEFAULTS,
    "cadre-photo-10x15-eclaire": CADRE_DEFAULTS,
    "lampe-tele-retro": LAMPE_TELE_DEFAULTS,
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
