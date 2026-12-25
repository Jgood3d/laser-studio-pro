"""Guirlande de lettres et prénom à poser : assemblage des pièces avec les opérations booléennes de Qt.

Les réglages, la validation et la géométrie pure (positions des trous, des pieds, des motifs) sont dans
`layout.py` ; ici on fabrique le contour des lettres avec la police, puis on le soude ou on le découpe :

    lettre  = glyphe (± contour épaissi, points et accents reliés)
    guirlande : lettre ∪ (oreille ∪ cou) de chaque trou − trou   (trous « ears »)
                lettre − trous percés dans la matière                 (trous « inside », pour relier les lettres)
    prénom    : (lettres ∪ embase) − encoches (pieds en croix)  ou  ∪ tenons (socle plat)
    dessin    : gravé, ou retranché de la lettre (ajouré), à l'intérieur de la lettre rétrécie de la marge

Repère : Y vers le haut, en mm, coin bas-gauche du résultat à (0, 0). Les opérations de Qt se font en
`U` unités par mm (comme `boolean_ops`) : Qt aplatit les courbes à environ une unité près.
"""
from __future__ import annotations

import dataclasses
import functools
import os
from typing import NamedTuple

from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QFont, QPainterPath, QPainterPathStroker, QTransform

from laser_studio.plugin_api import bridge_islands, polygon_path, tr

from . import layout as gl
from .layout import GarlandError, GarlandParams, GarlandPiece, GarlandResult

__all__ = ["GarlandError", "GarlandParams", "GarlandResult", "build_garland"]

U = 20.0                      # unités Qt par mm
TEXT_REF_PX = 200             # taille de référence du texte (pixels) : grande, pour des courbes précises
SPACE_RATIO = 0.4             # largeur d'un espace, en hauteur de lettre
# Qt soude mal deux contours qui se touchent par un bord ou un sommet exactement au même endroit (un trait fantôme
# reste, ou la soudure rate). L'embase déborde donc des lettres, monte franchement dedans, et on ne rogne les
# jambages qu'au-dessus de son bord bas : jamais deux bords confondus.
PLINTH_OVERLAP_MM = 1.5       # l'embase monte dans les lettres pour les souder, même rondes en bas
PLINTH_OVERHANG_MM = 1.0      # elle déborde de chaque côté du mot (ou de la lettre)
PLINTH_CLIP_MM = 1.0          # les jambages sont rognés à cette hauteur au-dessus du bas de l'embase
BODY_NECK_DEPTH_MM = 1.0      # le cou d'une oreille s'enfonce de ce qu'il faut dans la lettre
THIN_MM = 1.2                 # passage plus fin : « lettres fines », il risque de casser à la découpe


# -- Qt : chemins ----------------------------------------------------------------------------------------------


def _poly_path(points) -> QPainterPath:
    return polygon_path([(x * U, y * U) for x, y in points])


def _union_polys(polys) -> QPainterPath:
    path = QPainterPath()
    path.setFillRule(Qt.FillRule.WindingFill)
    for poly in polys:
        path.addPath(_poly_path(poly))
    return path.simplified()


def _contours(path: QPainterPath) -> list[gl.Polygon]:
    """Contours fermés du chemin, en mm. Les points en double sont retirés."""
    out = []
    for poly in path.toSubpathPolygons(QTransform()):
        pts: gl.Polygon = []
        for p in poly:
            q = (p.x() / U, p.y() / U)
            if not pts or q != pts[-1]:
                pts.append(q)
        if len(pts) > 1 and pts[0] == pts[-1]:
            pts.pop()
        if len(pts) >= 3:
            out.append(pts)
    return out


def _bbox(path: QPainterPath) -> tuple[float, float, float, float]:
    """(x0, y0, x1, y1) en mm, Y vers le haut (y0 le bas)."""
    r = path.boundingRect()
    return r.left() / U, r.top() / U, r.right() / U, r.bottom() / U


def _transformed(path: QPainterPath, transform: QTransform) -> QPainterPath:
    out = transform.map(path)
    out.setFillRule(path.fillRule())
    return out


def _moved(path: QPainterPath, dx_mm: float, dy_mm: float) -> QPainterPath:
    return _transformed(path, QTransform.fromTranslate(dx_mm * U, dy_mm * U))


def _stroke_line(p0, p1, width_mm: float) -> QPainterPath:
    """Trait de largeur `width_mm` (bouts ronds) entre deux points en mm."""
    path = QPainterPath()
    if abs(p0[0] - p1[0]) < 1e-6 and abs(p0[1] - p1[1]) < 1e-6:
        return path
    path.moveTo(p0[0] * U, p0[1] * U)
    path.lineTo(p1[0] * U, p1[1] * U)
    stroker = QPainterPathStroker()
    stroker.setWidth(width_mm * U)
    stroker.setCapStyle(Qt.PenCapStyle.RoundCap)
    stroker.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    return stroker.createStroke(path)


def _halo(path: QPainterPath, margin_mm: float) -> QPainterPath:
    stroker = QPainterPathStroker()
    stroker.setWidth(2.0 * margin_mm * U)
    stroker.setCapStyle(Qt.PenCapStyle.RoundCap)
    stroker.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    return stroker.createStroke(path)


# -- lettres ---------------------------------------------------------------------------------------------------


class _Item:
    """Une lettre (`body` : chemin en unités, ligne de base à y = 0 ; `bridges` : les ponts ajoutés, aperçu) ou un
    espace (`body` None)."""

    def __init__(self, ch: str, body: QPainterPath | None, bridges: QPainterPath | None = None):
        self.ch = ch
        self.body = body
        self.bridges = bridges
        self.box = _bbox(body) if body is not None else None

    @property
    def width(self) -> float:
        return self.box[2] - self.box[0] if self.box else 0.0

    def placed(self, x_left: float, y_base: float) -> QPainterPath:
        """Le chemin de la lettre, bord gauche de sa boîte en `x_left`, ligne de base en `y_base`."""
        return _moved(self.body, x_left - self.box[0], y_base)

    def placed_bridges(self, x_left: float, y_base: float) -> list[gl.Polygon]:
        """Contours des ponts de la lettre (mm), placée comme `placed`."""
        if self.bridges is None:
            return []
        return _contours(_moved(self.bridges, x_left - self.box[0], y_base))


def _font(family: str, bold: bool, italic: bool) -> QFont:
    font = QFont(family)
    font.setPixelSize(TEXT_REF_PX)
    font.setBold(bold)
    font.setItalic(italic)
    return font


def _glyph(ch: str, font: QFont) -> QPainterPath:
    """Contour d'un caractère en pixels de référence, Y vers le haut, ligne de base à y = 0."""
    path = QPainterPath()
    path.addText(0.0, 0.0, font, ch)
    path = _transformed(path, QTransform(1, 0, 0, -1, 0, 0))
    path.setFillRule(Qt.FillRule.WindingFill)
    return path.simplified()


def _bridge_width(height: float) -> float:
    """Largeur des ponts qui relient les morceaux détachés (mm), pour des lettres de `height` : plus large que la
    paroi minimale."""
    return max(gl.MIN_WALL_MM * 1.2, 0.05 * height)


def _letter_items(line: str, font_key: tuple, params: GarlandParams, missing: list[str]) -> list[_Item]:
    """Les lettres d'une ligne, dans l'ordre ; un espace par blanc. Un caractère absent de la police (émoji…) est
    sauté et ajouté à `missing`."""
    items = []
    for ch in line:
        if ch.isspace():
            items.append(_Item(ch, None))
            continue
        body, bridges, _thin = _letter_body(ch, *font_key, params.text_height_mm, params.outline_mm,
                                            params.bridge_parts)
        if body is None:
            if ch not in missing:
                missing.append(ch)
            continue
        items.append(_Item(ch, body, bridges))
    return items


@functools.lru_cache(maxsize=16)
def _cap_height(family: str, bold: bool, italic: bool) -> float:
    """Hauteur du « H » de la police en pixels de référence (0 : police illisible)."""
    return _glyph("H", _font(family, bold, italic)).boundingRect().height()


@functools.lru_cache(maxsize=1024)
def _letter_body(ch: str, family: str, bold: bool, italic: bool, height: float, outline: float, bridge: bool):
    """(contour de la lettre en unités, ponts ajoutés ou None, lettre fine) ; (None, None, False) si la police ne la
    dessine pas. En cache : la frappe et les curseurs ne refont que les lettres changées (Qt addText, contour
    épaissi et ponts coûtent cher). Les chemins rendus ne sont jamais modifiés en place."""
    cap = _cap_height(family, bold, italic)
    scale = height / (cap or float(TEXT_REF_PX) * 0.7) * U          # unités Qt par pixel de référence
    body = _transformed(_glyph(ch, _font(family, bold, italic)), QTransform(scale, 0, 0, scale, 0, 0))
    if body.isEmpty():
        return None, None, False
    if outline > 0:
        body = body.united(_halo(body, outline)).simplified()
    bridges = None
    if bridge:
        bridged = bridge_islands(body, _bridge_width(height) * U)
        if bridged is not body:
            bridges = bridged.subtracted(body).simplified()
            body = bridged
    return body, bridges, _is_thin(body)


def _is_thin(body: QPainterPath) -> bool:
    """Vrai si la lettre a un passage plus fin que THIN_MM (liaisons d'une écriture fine à petite taille) : rongée
    de THIN_MM / 2, elle se coupe en plus de morceaux. Grille de 5 points par mm, 1000 de côté au plus."""
    import cv2
    import numpy as np

    contours = _contours(body)
    x0, y0, x1, y1 = gl.bounds_of(contours)
    ppmm = min(5.0, 1000.0 / max(x1 - x0, y1 - y0, 1.0))
    radius = int(round(THIN_MM / 2.0 * ppmm))
    if radius < 2:
        return False                     # lettre de plus de 300 mm : ses traits sont larges
    mask = np.zeros((int((y1 - y0) * ppmm) + 3, int((x1 - x0) * ppmm) + 3), np.uint8)
    for contour in contours:             # pair-impair, comme la découpe : chaque contour inverse la matière
        layer = np.zeros_like(mask)
        cv2.fillPoly(layer, [np.round((np.asarray(contour) - (x0, y0)) * ppmm).astype(np.int32) + 1], 1)
        mask ^= layer
    min_px = max(2, int(0.5 * ppmm * ppmm))

    def parts(image):
        _n, _labels, stats, _c = cv2.connectedComponentsWithStats(image, connectivity=4)
        return sum(1 for area in stats[1:, cv2.CC_STAT_AREA] if area >= min_px)

    disk = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * radius + 1, 2 * radius + 1))
    return parts(cv2.erode(mask, disk)) > parts(mask)


# -- dessin dans les lettres -----------------------------------------------------------------------------------


class _Motif(NamedTuple):
    """Un dessin de l'utilisateur (SVG ou image), en « unités de dessin » : centré sur (0, 0), moitié de la
    diagonale de son tracé = 1. `frame_*` : la zone que le dessin est censé couvrir (le cadre de l'image, ou son
    tracé pour un SVG), même unité : largeur, hauteur et centre."""
    path: QPainterPath
    frame_w: float
    frame_h: float
    frame_cx: float
    frame_cy: float


def _svg_unit_path(file_path: str) -> _Motif:
    """Le dessin SVG, centré sur (0, 0), mis à l'échelle pour que la moitié de sa diagonale vaille 1."""
    # Importés ici : l'import SVG tire tout l'éditeur vectoriel, inutile sans motif SVG.
    from laser_studio.plugin_api import vector_objects
    IGNORED_LAYER_ID = vector_objects.IGNORED_LAYER_ID
    from laser_studio.plugin_api import svg_import
    SvgImportError = svg_import.SvgImportError
    from laser_studio.plugin_api import svg_tree_import
    import_svg_tree = svg_tree_import.import_svg_tree

    combined = QPainterPath()
    try:
        for obj in import_svg_tree(file_path, lambda _role: "garland", 0.0):
            for layer, part in obj.engraving_parts():
                if layer != IGNORED_LAYER_ID:
                    combined.addPath(part)
    except (SvgImportError, OSError) as e:
        raise GarlandError("svg_unreadable", file=file_path, reason=str(e)) from e
    path = _normalised_unit(combined, file_path)
    rect = path.boundingRect()
    return _Motif(path, rect.width(), rect.height(), 0.0, 0.0)


IMAGE_MAX_PX = 700            # l'image est réduite à cette taille avant le tracé


def _image_unit_path(file_path: str, invert: bool) -> _Motif:
    """Le dessin d'une image (photo, logo, dessin au trait), tracé comme pour les porte-clés : masque du sujet
    (transparence, sinon contraste avec le fond) puis contours. Centré sur (0, 0), moitié de diagonale = 1."""
    import cv2
    import numpy as np
    from PIL import Image

    from laser_studio.plugin_api import image_masks
    object_mask = image_masks.object_mask

    try:
        rgba = np.array(Image.open(file_path).convert("RGBA"))
    except Exception as e:                                    # fichier absent, illisible, format inconnu
        raise GarlandError("image_unreadable", file=file_path, reason=str(e)) from e
    h, w = rgba.shape[:2]
    if max(h, w) > IMAGE_MAX_PX:
        k = IMAGE_MAX_PX / max(h, w)
        rgba = cv2.resize(rgba, (max(1, int(w * k)), max(1, int(h * k))), interpolation=cv2.INTER_AREA)
        h, w = rgba.shape[:2]
    mask = object_mask(rgba, invert=invert)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))        # poussières
    found, _ = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    path = QPainterPath()
    path.setFillRule(Qt.FillRule.OddEvenFill)
    for contour in found:
        contour = cv2.approxPolyDP(contour, 0.8, True)
        if len(contour) < 3 or cv2.contourArea(contour) < 6.0:
            continue
        pts = contour.reshape(-1, 2)
        path.moveTo(float(pts[0][0]), float(h - pts[0][1]))             # Y vers le haut
        for x, y in pts[1:]:
            path.lineTo(float(x), float(h - y))
        path.closeSubpath()
    unit = _normalised_unit(path, file_path)
    # Le cadre de l'image entière, dans les mêmes unités que le tracé (utile pour recouvrir une lettre).
    raw = path.boundingRect()
    k = unit.boundingRect().width() / raw.width() if raw.width() > 0 else 1.0
    return _Motif(unit, w * k, h * k, (w / 2.0 - raw.center().x()) * k, (h / 2.0 - raw.center().y()) * k)


_MOTIFS: dict = {}            # (fonction, fichier, date, options) -> _Motif : le fichier n'est relu que s'il change


def _cached_motif(read, file_path: str, *options) -> _Motif:
    """Le dessin d'un fichier (`read` : _svg_unit_path ou _image_unit_path), gardé tant que le fichier ne change pas :
    tracer une image ou lire un SVG prend 150 à 190 ms, à ne pas refaire à chaque recalcul de l'aperçu."""
    try:
        stamp = os.path.getmtime(file_path)
    except OSError:
        return read(file_path, *options)          # fichier absent : l'erreur traduite vient de `read`
    key = (read.__name__, file_path, stamp, options)
    if key not in _MOTIFS:
        if len(_MOTIFS) >= 8:
            _MOTIFS.clear()
        _MOTIFS[key] = read(file_path, *options)
    return _MOTIFS[key]


def _normalised_unit(path: QPainterPath, file_path: str) -> QPainterPath:
    """Chemin centré sur (0, 0), mis à l'échelle pour que la moitié de sa diagonale vaille 1."""
    path.setFillRule(Qt.FillRule.OddEvenFill)
    rect = path.boundingRect()
    diagonal = (rect.width() ** 2 + rect.height() ** 2) ** 0.5
    if path.isEmpty() or diagonal <= 0:
        raise GarlandError("image_empty" if not file_path.lower().endswith(".svg") else "svg_empty", file=file_path)
    s = 2.0 / diagonal
    return _transformed(path, QTransform(s, 0, 0, s, -rect.center().x() * s, -rect.center().y() * s))


def _motif_path(kind: str, cx: float, cy: float, size: float, unit: _Motif | None) -> QPainterPath:
    if kind in ("svg", "image"):
        s = size / 2.0 * U
        return _transformed(unit.path, QTransform(s, 0, 0, s, cx * U, cy * U))
    return _union_polys(gl.motif_polygons(kind, cx, cy, size))


def _decor(body: QPainterPath, params: GarlandParams, svg: _Motif | None, avoid=None, ref_box=None):
    """(à retrancher, contours à graver) pour une lettre. Le dessin reste à `decor_margin_mm` du bord de la
    lettre et de ses vides. `layout` « single » : un dessin, le plus grand qui tienne (au plus `decor_size_mm`),
    au point le plus dégagé de la lettre ; « pattern » : un semis, dont on ne garde que les dessins entiers.
    « fill » (SVG ou image) : le dessin recouvre la lettre, ou toute la ligne (`ref_box`, boîte de la ligne), agrandi
    par `decor_zoom_pct` : ce qui dépasse du bord de la lettre est coupé.
    `avoid` : chemin à laisser libre (les trous d'accroche percés dans la lettre)."""
    if params.decor == "none":
        return None, []
    inner = body.subtracted(_halo(body, params.decor_margin_mm)).simplified()
    if avoid is not None:
        inner = inner.subtracted(avoid).simplified()
    polys = _contours(inner)
    if not polys:
        return None, []
    motifs = []
    if params.decor_layout == "fill":
        ref = ref_box if (ref_box is not None and params.decor_scope == "line") else _bbox(body)
        ref_w, ref_h = ref[2] - ref[0], ref[3] - ref[1]
        k = params.decor_zoom_pct / 100.0 * max(ref_w / svg.frame_w, ref_h / svg.frame_h)       # mm par unité
        cx = (ref[0] + ref[2]) / 2.0 + params.decor_dx_pct / 100.0 * ref_w
        cy = (ref[1] + ref[3]) / 2.0 + params.decor_dy_pct / 100.0 * ref_h
        motifs.append(_transformed(svg.path, QTransform(k * U, 0, 0, k * U, (cx - svg.frame_cx * k) * U,
                                                       (cy - svg.frame_cy * k) * U)))
    elif params.decor_layout == "single":
        pole = gl.pole_of_inaccessibility(polys)
        if pole is None:
            return None, []
        cx, cy, dist = pole
        radius = min(params.decor_size_mm / 2.0, dist * 0.92)
        if radius < gl.MIN_MOTIF_R_MM:
            return None, []
        motifs.append(_motif_path(params.decor, cx, cy, 2.0 * radius, svg))
    else:
        gap = params.decor_gap_mm
        if params.decor_mode == "cut":
            gap = max(gap, gl.MIN_WALL_MM)       # ajouré : une cloison plus fine casserait à la découpe
        pitch = params.decor_size_mm + gap
        for cx, cy in gl.tile_centers(gl.bounds_of(polys), pitch):
            motif = _motif_path(params.decor, cx, cy, params.decor_size_mm, svg)
            if inner.contains(motif):
                motifs.append(motif)
    if not motifs:
        return None, []
    # `united` et non addPath : un dessin SVG ou image suit la règle pair-impair, les autres le sens des contours.
    region = motifs[0].simplified()
    for motif in motifs[1:]:
        region = region.united(motif.simplified())
    region = region.simplified().intersected(inner).simplified()
    if region.isEmpty():
        return None, []
    if params.decor_mode == "cut":
        return region, []
    return None, _contours(region)


# -- pièces ----------------------------------------------------------------------------------------------------


def _piece(kind: str, label: str, shape: QPainterPath, engrave, bridges=()) -> GarlandPiece:
    return GarlandPiece(kind=kind, label=label, cut=_contours(shape.simplified()), engrave=engrave,
                        bridges=list(bridges))


def _ear_shape(body: QPainterPath, box, line_top: float, params: GarlandParams):
    """(lettre avec ses oreilles et leurs trous, abscisses des trous, ordonnée des trous) : chaque trou est percé
    dans une oreille ronde, reliée à la lettre par un cou qui descend jusqu'à son sommet."""
    hole_r = params.hole_d_mm / 2.0
    wall = params.hole_wall_mm
    ear_r = hole_r + wall
    cy = line_top + hole_r + 0.5 * wall
    xs = gl.hole_xs(box[0], box[2], params.holes, ear_r)
    outers, _inners = gl.classify_contours(_contours(body))
    shape = body
    for x in xs:
        attach = gl.attach_point(outers, x, box[0], box[2]) or (x, box[3])
        shape = shape.united(_poly_path(gl.circle_poly(x, cy, ear_r, 48)))
        neck = _stroke_line((x, cy), (attach[0], attach[1] - BODY_NECK_DEPTH_MM), 1.8 * ear_r)
        # Un cou plus large que la lettre (gros trou, petite lettre) ne descend pas sous elle, dans la ligne du dessous.
        neck = neck.intersected(_poly_path(gl.rect_poly(min(x, attach[0]) - ear_r, box[1], max(x, attach[0]) + ear_r,
                                                        cy + ear_r)))
        shape = shape.united(neck)
    holes = _union_polys([gl.circle_poly(x, cy, hole_r, 40) for x in xs])
    return shape.simplified().subtracted(holes).simplified(), xs, cy


def _garland(lines: list[list[_Item]], params: GarlandParams, svg):
    """Une pièce par lettre, les lettres alignées sur une ligne de base par ligne de texte. Trous d'accroche :
    « ears » (oreille ronde au-dessus de la lettre, pour une ficelle) ou « inside » (percés dans la lettre, pour
    relier les lettres entre elles)."""
    height = params.text_height_mm
    hole_r = params.hole_d_mm / 2.0
    ears = params.holes > 0 and params.hole_style == "ears"
    inside = params.holes > 0 and params.hole_style == "inside"
    ear_h = (2.0 * hole_r + 1.5 * params.hole_wall_mm) if ears else 0.0
    pitch = 1.3 * height + 2.0 * params.outline_mm + ear_h + params.line_gap_mm     # le contour épaissi déborde
    pieces: list[GarlandPiece] = []
    strings = []
    warnings: list[str] = []
    ear_r = hole_r + params.hole_wall_mm
    for index, items in enumerate(lines):
        y_base = -index * pitch
        cursor = 0.0
        placed = []
        for item in items:
            if item.body is None:
                cursor += SPACE_RATIO * height
                continue
            # L'écart se compte depuis les oreilles quand elles débordent de la lettre (i, l, j étroits, gros trou) :
            # deux oreilles voisines ne se touchent jamais.
            xs = gl.hole_xs(0.0, item.width, params.holes, ear_r) if ears else []
            left = min([0.0] + [x - ear_r for x in xs])
            right = max([item.width] + [x + ear_r for x in xs])
            placed.append((item, cursor - left))
            cursor += right - left + params.letter_gap_mm
        if not placed:
            continue
        line_w = cursor - params.letter_gap_mm
        bodies = [(item, item.placed(-line_w / 2.0 + x, y_base), item.placed_bridges(-line_w / 2.0 + x, y_base))
                  for item, x in placed]
        line_top = max(_bbox(body)[3] for _item, body, _b in bodies)
        boxes = [_bbox(body) for _item, body, _b in bodies]
        line_box = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), line_top)
        ear_xs = []
        ear_y = 0.0
        spots: list[gl.Point] = []
        for item, body, bridges in bodies:
            box = _bbox(body)
            shape = body
            holes = avoid = None
            if inside:
                mine = gl.hole_spots(_contours(body), params.holes, hole_r, params.hole_wall_mm,
                                     line_top - hole_r - params.hole_wall_mm - 1.0)
                if not mine:
                    warnings.append(f"no_hole:{item.ch}")
                else:
                    spots += mine
                    holes = _union_polys([gl.circle_poly(x, y, hole_r, 40) for x, y in mine])
                    avoid = _union_polys([gl.circle_poly(x, y, hole_r + params.decor_margin_mm, 40) for x, y in mine])
            cut_motifs, engrave = _decor(body, params, svg, avoid, line_box)
            if ears:
                shape, xs, ear_y = _ear_shape(body, box, line_top, params)
                ear_xs += xs
            elif holes is not None:
                shape = shape.subtracted(holes).simplified()
            if cut_motifs is not None:
                shape = shape.subtracted(cut_motifs)
            pieces.append(_piece("letter", item.ch, shape, engrave, bridges))
        if ear_xs:
            strings.append(((min(ear_xs) - ear_r, ear_y), (max(ear_xs) + ear_r, ear_y)))
        elif spots:
            mean_y = sum(y for _x, y in spots) / len(spots)
            strings.append(((min(x for x, _y in spots) - 2 * hole_r, mean_y),
                            (max(x for x, _y in spots) + 2 * hole_r, mean_y)))
    return pieces, strings, warnings


def _unit_layout(items: list[_Item], params: GarlandParams, per_piece: int):
    """Les pièces d'une ligne du prénom : [(lettres [(item, x)], x0, x1)]. Mot d'un bloc : toutes les lettres dans
    une seule pièce. Sinon une pièce par lettre, assez large pour porter ses encoches ou son tenon."""
    height = params.text_height_mm
    units = []
    cursor = 0.0
    if params.joined:
        letters = []
        start = None
        for item in items:
            if item.body is None:
                cursor += SPACE_RATIO * height
                continue
            if start is None:
                start = cursor
            letters.append((item, cursor))
            cursor += item.width + params.letter_gap_mm
        if letters:
            end = letters[-1][1] + letters[-1][0].width
            units.append((letters, start - PLINTH_OVERHANG_MM, end + PLINTH_OVERHANG_MM))
        return units
    for item in items:
        if item.body is None:
            cursor += SPACE_RATIO * height
            continue
        width = item.width + (2.0 * PLINTH_OVERHANG_MM if params.socle != "none" else 0.0)
        if params.socle == "cross":
            width = max(width, gl.min_unit_width(per_piece, params.slot_w_mm))
        elif params.socle == "base":
            width = max(width, 12.0)
        units.append(([(item, cursor + (width - item.width) / 2.0)], cursor, cursor + width))
        cursor += width + params.letter_gap_mm
    return units


def _notch_letter(shape: QPainterPath, x0: float, x1: float, y0: float, params: GarlandParams, per_piece: int,
                  feet: list[gl.Polygon]) -> QPainterPath:
    """Encoche(s) au bas de la lettre `shape` (sans barre) et un pied par encoche. Pas de place pour l'encoche (pointe
    d'un V…) : un petit talon plein est soudé sous la lettre pour la recevoir."""
    slot_w, depth = params.slot_w_mm, params.notch_depth_mm
    xs = gl.notch_spots(lambda x, y: shape.contains(QPointF(x * U, y * U)), x0, x1, y0, depth, slot_w, per_piece)
    if not xs:
        centre = (x0 + x1) / 2.0
        half = slot_w / 2.0 + 2.0 * gl.MIN_WALL_MM
        top = y0 + depth + 2.0 * gl.MIN_WALL_MM
        shape = shape.united(_poly_path(gl.rect_poly(centre - half, y0, centre + half, top)))
        xs = [centre]
    shape = shape.simplified()
    for x in xs:
        shape = shape.subtracted(_poly_path(gl.rect_poly(x - slot_w / 2.0, y0 - 0.5, x + slot_w / 2.0, y0 + depth)))
        feet.append(gl.foot_polygon(params.foot_width_mm, params.foot_height_mm, slot_w, depth))
    return shape


def _letter_tenons(shape: QPainterPath, x0: float, x1: float, y0: float, params: GarlandParams,
                   per_piece: int) -> tuple[QPainterPath, list[tuple[float, float]]]:
    """Tenon(s) sous la lettre `shape` (sans barre), là où le bas plat a de la matière : le tenon réduit si la
    lettre est étroite à cet endroit (jambage de A, H…). Rien de possible : un petit talon plein est soudé sous
    la lettre.
    Renvoie (lettre avec ses tenons, [(abscisse, longueur)])."""
    full = gl.tenon_length(x1 - x0, per_piece)
    spots: list[float] = []
    length = full
    for length in (full, 10.0, 8.0, 6.0, 4.0):
        if length > full:
            continue
        spots = gl.notch_spots(lambda x, y: shape.contains(QPointF(x * U, y * U)), x0, x1, y0, 2.0, length,
                               per_piece, wall=0.0)
        if spots:
            break
    if not spots:
        length = full
        centre = (x0 + x1) / 2.0
        shape = shape.united(_poly_path(gl.rect_poly(centre - length / 2.0, y0, centre + length / 2.0, y0 + 4.0)))
        spots = [centre]
    for x in spots:
        shape = shape.united(_poly_path(gl.rect_poly(
            x - length / 2.0, y0 - params.thickness_mm, x + length / 2.0, y0 + 0.5)))
    return shape.simplified(), [(x, length) for x in spots]


def _bridged(shape: QPainterPath, params: GarlandParams, bridges: list) -> QPainterPath:
    """La pièce avec ses morceaux détachés reliés (bridge_islands) ; les ponts ajoutés vont dans `bridges` (aperçu)."""
    out = bridge_islands(shape, _bridge_width(params.text_height_mm) * U)
    if out is not shape:
        bridges += _contours(out.subtracted(shape).simplified())
    return out


def _stand(lines: list[list[_Item]], params: GarlandParams, svg):
    """Prénom à poser : une pièce par mot (ou par lettre) avec son embase, puis les pieds ou les socles plats."""
    height = params.text_height_mm
    slot_w = params.slot_w_mm
    socle = params.socle
    flat = socle == "notch" or (socle == "base" and not params.plinth_bar)      # lettre au bas plat, sans barre
    has_plinth = not flat and (params.joined or socle != "none")
    plinth_h = params.plinth_h_mm if has_plinth else 0.0
    if socle in ("cross", "notch"):
        per_piece = params.feet_per_piece
    else:
        per_piece = 2 if params.joined else 1
    pitch = 1.3 * height + 2.0 * params.outline_mm + plinth_h + params.line_gap_mm
    pieces: list[GarlandPiece] = []
    feet: list[gl.Polygon] = []
    plates = []                         # (x0, x1, [(x centre du tenon, longueur)]) par ligne
    for index, items in enumerate(lines):
        y_base = -index * pitch
        units = _unit_layout(items, params, per_piece)
        if not units:
            continue
        shift = -(units[-1][2] + units[0][1]) / 2.0
        tenons = []
        line_box = (min(x + shift for _l, _a, _b in units for _i, x in _l),
                    y_base + min(i.box[1] for _l, _a, _b in units for i, _x in _l),
                    max(x + shift + i.width for _l, _a, _b in units for i, x in _l),
                    y_base + max(i.box[3] for _l, _a, _b in units for i, _x in _l))
        for letters, x0, x1 in units:
            x0, x1 = x0 + shift, x1 + shift
            bodies = [item.placed(x + shift, y_base) for item, x in letters]
            bridges = [c for item, x in letters for c in item.placed_bridges(x + shift, y_base)]
            engrave: list[gl.Polygon] = []
            cut_motifs = []
            bottom = y_base - plinth_h
            shape = None
            for body in bodies:
                motifs, art = _decor(body, params, svg, None, line_box)
                engrave += art
                if motifs is not None:
                    cut_motifs.append(motifs)
                if flat:
                    # Bas plat posé sur la ligne : l'encoche ou le tenon s'y appuie (jambages y, g, j coupés).
                    clip = gl.rect_poly(x0 - 50.0, y_base + PLINTH_CLIP_MM, x1 + 50.0, y_base + 4 * height)
                    body = body.intersected(_poly_path(clip))
                elif has_plinth:
                    # Un jambage (y, j, g…) ne dépasse pas sous l'embase : le dessous reste droit pour les encoches.
                    clip = gl.rect_poly(x0 - 50.0, bottom + PLINTH_CLIP_MM, x1 + 50.0, y_base + 4 * height)
                    body = body.intersected(_poly_path(clip))
                # `united` (jamais addPath) : les contours d'une police et ceux d'un rectangle n'ont pas le même
                # sens, et en addPath la partie commune s'annule au lieu de se souder : les lettres se détachent.
                shape = body.simplified() if shape is None else shape.united(body.simplified())
            if has_plinth:
                shape = shape.united(_poly_path(gl.rect_poly(x0, bottom, x1, y_base + PLINTH_OVERLAP_MM)))
            shape = shape.simplified()
            if params.bridge_parts and not flat:
                # Sur la pièce entière, avant les encoches : un trait d'union ou une apostrophe tient à l'embase.
                shape = _bridged(shape, params, bridges)
            if socle == "notch":
                shape = _notch_letter(shape, x0, x1, y_base + PLINTH_CLIP_MM, params, per_piece, feet)
            elif socle == "cross":
                for x in gl.attach_points(x0, x1, per_piece, slot_w, params.foot_every_mm):
                    shape = shape.subtracted(_poly_path(gl.rect_poly(
                        x - slot_w / 2.0, bottom - 0.5, x + slot_w / 2.0, bottom + params.notch_depth_mm)))
                    feet.append(gl.foot_polygon(params.foot_width_mm, params.foot_height_mm, slot_w,
                                                params.notch_depth_mm))
            elif socle == "base" and flat:
                shape, spots = _letter_tenons(shape, x0, x1, y_base + PLINTH_CLIP_MM, params, per_piece)
                tenons += spots
            elif socle == "base":
                xs = gl.attach_points(x0, x1, per_piece, slot_w, params.foot_every_mm)
                length = gl.tenon_length(x1 - x0, len(xs))
                for x in xs:
                    shape = shape.united(_poly_path(gl.rect_poly(
                        x - length / 2.0, bottom - params.thickness_mm, x + length / 2.0, bottom + 0.5)))
                    tenons.append((x, length))
            if params.bridge_parts and flat:
                # Sans embase, un signe posé haut (trait d'union seul) n'a que le talon de son encoche ou de son
                # tenon pour le tenir : on le relie après.
                shape = _bridged(shape, params, bridges)
            for motifs in cut_motifs:
                shape = shape.subtracted(motifs)
            label = "".join(item.ch for item, _x in letters)
            pieces.append(_piece("word" if params.joined else "letter", label, shape.simplified(), engrave, bridges))
        if socle == "base" and tenons:
            plates.append((units[0][1] + shift - params.plate_margin_mm, units[-1][2] + shift + params.plate_margin_mm,
                           tenons))
    _add_supports(pieces, feet, plates, params)
    return pieces, [], []


def _add_supports(pieces: list[GarlandPiece], feet, plates, params: GarlandParams) -> None:
    """Pose sous le prénom les pieds en croix et les socles plats, rangés serrés : les pieds par rangées qui ne
    dépassent pas la largeur du texte (ils ne s'étalent pas sur une seule ligne interminable), les socles plats
    dessous. Un ensemble compact, car l'image raster est calée sur l'ensemble et ne se déplace pas après."""
    box = gl.bounds_of([c for piece in pieces for c in piece.cut])
    if box is None:
        return
    gap_x, gap_y = 3.0, 6.0
    cursor_y = box[1] - gap_y
    if feet:
        row_w = max(box[2] - box[0], params.foot_width_mm)
        x, row_h = box[0], 0.0
        for foot in feet:
            fw, fh = params.foot_width_mm, params.foot_height_mm
            if x > box[0] and x + fw > box[0] + row_w + 1e-9:
                cursor_y -= row_h + gap_x
                x, row_h = box[0], 0.0
            pieces.append(GarlandPiece("foot", "pied", gl.shift_polygons([foot], x, cursor_y - fh)))
            x += fw + gap_x
            row_h = max(row_h, fh)
        cursor_y -= row_h + gap_y
    depth = params.plate_depth_mm
    for x0, x1, tenons in plates:
        cursor_y -= depth
        slots = [gl.rect_poly(x - (length + params.clearance_mm) / 2.0, cursor_y + (depth - params.slot_w_mm) / 2.0,
                              x + (length + params.clearance_mm) / 2.0, cursor_y + (depth + params.slot_w_mm) / 2.0)
                 for x, length in tenons]
        outline = gl.rounded_rect(x0, cursor_y, x1 - x0, depth, 3.0, 6)[:-1]     # contour ouvert, comme les autres
        pieces.append(GarlandPiece("plate", "socle", [outline] + slots))
        cursor_y -= gap_x


def _normalise(pieces: list[GarlandPiece], strings, warnings=()) -> GarlandResult:
    """Coin bas-gauche de l'ensemble à (0, 0) ; largeur et hauteur du résultat."""
    box = gl.bounds_of([c for piece in pieces for c in piece.cut + piece.engrave])
    if box is None:
        raise GarlandError("empty_text")
    dx, dy = -box[0], -box[1]
    moved = [GarlandPiece(p.kind, p.label, gl.shift_polygons(p.cut, dx, dy), gl.shift_polygons(p.engrave, dx, dy),
                          gl.shift_polygons(p.bridges, dx, dy)) for p in pieces]
    lines = [((a[0] + dx, a[1] + dy), (b[0] + dx, b[1] + dy)) for a, b in strings]
    return GarlandResult(pieces=moved, width=box[2] - box[0], height=box[3] - box[1], strings=lines,
                         warnings=list(warnings))


def build_garland(params: GarlandParams, family: str = "Sans Serif", bold: bool = True,
                  italic: bool = False) -> GarlandResult:
    """Guirlande ou prénom à poser, avec les réglages `params` et la police donnée. Lève GarlandError."""
    gl.validate(params)
    font_key = (family, bool(bold), bool(italic))
    missing: list[str] = []
    lines = [_letter_items(line, font_key, params, missing) for line in params.lines()]
    letters = [item for items in lines for item in items if item.body is not None]
    if not letters:
        # Rien à dessiner alors que le texte n'est pas vide : la police ne donne aucun contour (Rubik italique
        # de Fedora), ou aucun des caractères n'y existe (émoji seul).
        raise GarlandError("font_unreadable" if not _cap_height(*font_key) else "missing_only",
                           chars=" ".join(missing))
    thin = []
    for item in letters:
        if item.ch not in thin and _letter_body(item.ch, *font_key, params.text_height_mm, params.outline_mm,
                                                params.bridge_parts)[2]:
            thin.append(item.ch)
    svg = None
    if params.decor_raster:
        # L'image est gravée en raster (voir raster.py) : les pièces n'ont que leur découpe.
        params = dataclasses.replace(params, decor="none")
    if params.decor == "svg":
        svg = _cached_motif(_svg_unit_path, params.decor_svg)
    elif params.decor == "image":
        svg = _cached_motif(_image_unit_path, params.decor_image, params.decor_invert)
    if params.mode == "garland":
        pieces, strings, warnings = _garland(lines, params, svg)
    else:
        pieces, strings, warnings = _stand(lines, params, svg)
    if missing:
        warnings.append("missing:" + " ".join(missing))
    if thin:
        warnings.append("thin:" + "".join(thin))
    return _normalise(pieces, strings, warnings)


def warning_text(warning):
    """Texte traduit d'un avertissement de guirlande : `code:lettre` -> `garland.warn.<code>` (la lettre remplit
    `{letter}`). Code inconnu : l'avertissement tel quel."""
    code, _, letter = str(warning).partition(":")
    key = f"garland.warn.{code}"
    text = tr(key)
    if text == key:
        return str(warning)
    try:
        return text.format(letter=letter)
    except (KeyError, IndexError, ValueError):
        return text
