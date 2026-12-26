"""Retro TV lamp: tenon assembly, adjustable thickness and slot clearance.

Generator of the library (see builders.py), without Qt.
"""
import json

from .assembly import DEFAULT_CLEARANCE, clearance
from .bloc_note import _TEXT_STYLE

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
_LAMPE_SIDE_Y_LO, _LAMPE_SIDE_Y_HI = 3.0, 40.0
_LAMPE_SIDE_X_LO, _LAMPE_SIDE_X_HI = -51.5, 51.5
_LAMPE_FAC_X_LO, _LAMPE_FAC_X_HI = -77.0, 107.0
_LAMPE_FAC_Y_LO, _LAMPE_FAC_Y_HI = -51.5, 51.5

LAMPE_TELE_DEFAULTS = {"thickness": 3.6, "clearance": 0.1}


def _lampe_poly(pts, closed=True):
    if not pts:
        return ""
    d = f"M {pts[0][0]:.3f} {pts[0][1]:.3f}"
    for x, y in pts[1:]:
        d += f" L {x:.3f} {y:.3f}"
    if closed:
        d += " Z"
    return d


def _lampe_slot_hole(pts, T, clear=DEFAULT_CLEARANCE):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    cx = (min(xs) + max(xs)) / 2
    cy = (min(ys) + max(ys)) / 2
    old_w = max(xs) - min(xs)
    old_h = max(ys) - min(ys)
    if old_w < old_h + 1:
        new_w = T + clear
        new_h = old_h
    else:
        new_h = T + clear
        new_w = old_w
    return [
        (cx - new_w / 2, cy - new_h / 2),
        (cx + new_w / 2, cy - new_h / 2),
        (cx + new_w / 2, cy + new_h / 2),
        (cx - new_w / 2, cy + new_h / 2),
    ]


def _lampe_morph_part(name, data, T, clear=DEFAULT_CLEARANCE):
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
                new_holes.append(_lampe_slot_hole(h, T, clear))
        holes = new_holes
    elif name in ("Dessous", "Dessus"):
        outer = morph_cote_int(outer)
        new_holes = []
        for h in holes:
            xs = [p[0] for p in h]
            ys = [p[1] for p in h]
            w, hgt = max(xs) - min(xs), max(ys) - min(ys)
            if w < 15 and hgt < 15:
                new_holes.append(_lampe_slot_hole(h, T, clear))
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


def _lampe_name_anchor(facade, thickness, size, clear=DEFAULT_CLEARANCE):
    """(x, y) of the baseline of the "Name" text, in the reference of the placed front: in the centre of the band
    between the window slots and the edge (minus the mortise), in the middle of the zone between the knobs.

    Args:
        facade: placed front part, with its `holes` and width `w`.
        thickness: wood thickness in mm.
        size: text size in mm.
        clear: clearance in mm.

    Returns:
        The pair (x, y) in mm.
    """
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
    right = facade["w"] - (thickness + clear)
    top = wy0 + _LAMPE_NAME_ZONE[0] * (wy1 - wy0)
    bottom = wy0 + _LAMPE_NAME_ZONE[1] * (wy1 - wy0)
    return (left + right) / 2.0, (top + bottom) / 2.0 + 0.25 * size


def lampe_tele_retro(values):
    """Retro television lamp: tenons and slots adapted to the wood thickness (3–5 mm). Parts from the original DXF
    files (designed for 3.6 mm); the thickness parameter recomputes the depth of the tenons and the width of the
    slots.

    Args:
        values: settings `thickness` in mm and `clearance`.

    Returns:
        The SVG document.
    """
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
    parts = {name: _lampe_morph_part(name, data, T, clearance(values)) for name, data in _LAMPE_TV_GEOM.items()}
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
        lx, ly = _lampe_name_anchor(placed["Facade"], T, 8.0, clearance(values))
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
