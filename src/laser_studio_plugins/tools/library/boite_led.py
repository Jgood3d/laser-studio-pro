"""Boîte lumineuse à ruban LED : assemblage à doigts, texte découpé dans le dessus.

Générateur de la bibliothèque (voir builders.py), sans Qt."""

from .cadre_eclaire import _cadre_poly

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
