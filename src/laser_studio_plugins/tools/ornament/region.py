"""Assemblage d'une boule de Noël avec les opérations booléennes de Qt.

`geometry.py` décrit les formes ; ici on les soude pour obtenir les contours que le laser suit, chacun
UNE seule fois :

    matière = (disque ∪ accroche) − disque intérieur          l'anneau
    matière = matière ∪ ((prénom ∪ flocons ∪ suspentes ∪ barre) ∩ disque)
    matière = matière ∪ ponts            morceaux détachés (point d'un i, accent) reliés au reste
    matière = matière − trou de la ficelle

Les lettres qui se chevauchent (écriture cursive) sont d'abord fusionnées ; les contreformes (le trou d'un a,
d'un e, d'un o) restent des contours à part. Repère : Y vers le haut, en mm, coin bas-gauche de la boule à (0, 0).
"""
import threading
from collections import OrderedDict, namedtuple

import numpy as np
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPainterPath, QTransform

from laser_studio.plugin_api import bridge_islands, missing_glyphs, polygon_path
from laser_studio.plugin_api import text_path as common_text_path

from .geometry import SMALL_CUT_LETTERS_MM, SMALL_ENGRAVED_LETTERS_MM, TEXT_CAP_REF

SETTINGS_VERSION = 2   # 2 : « Taille du prénom » = hauteur des majuscules (avant : hauteur du prénom entier)
# Les courbes sont aplaties à 0,25 unité près ; on travaille en 1/FLATTEN_SCALE mm pour descendre sous 0,02 mm.
FLATTEN_SCALE = 20.0
# Largeur des ponts qui relient un morceau détaché au reste de la boule (mm), comme la guirlande et le porte-clés.
BRIDGE_MM = 1.5


def union_path(polygons):
    path = QPainterPath()
    path.setFillRule(Qt.FillRule.WindingFill)
    for points in polygons:
        path.addPath(polygon_path(points))
    return path.simplified()


def text_path(text, family, bold=False, italic=False):
    """Contour du prénom, Y vers le haut, majuscules de TEXT_CAP_REF unités (règle commune des outils à texte),
    lettres fusionnées. Chemin vide si pas de texte."""
    if not text.strip():
        return QPainterPath()
    return common_text_path(text, family, TEXT_CAP_REF, bold, italic)


def migrate_settings(saved, default_font):
    """Réglages enregistrés d'une version précédente, convertis une seule fois (`settings_version`) : une « Taille du
    prénom » réglée à la main était la hauteur du prénom entier (accents et jambages compris), c'est maintenant celle
    des majuscules. Recalculée sur le premier prénom enregistré, qui garde ainsi la même taille. Taille
    automatique (0) : rien à convertir."""
    out = dict(saved or {})
    if not out or int(out.get("settings_version", 1) or 1) >= SETTINGS_VERSION:
        return out
    name = next((line.strip() for line in str(out.get("name", "") or "").splitlines() if line.strip()), "")
    try:
        size = float(out.get("name_size") or 0.0)
    except (TypeError, ValueError):
        size = 0.0
        out.pop("name_size", None)
    if size > 0 and name:
        height = text_path(name, out.get("font") or default_font, out.get("bold", True),
                           out.get("italic", False)).boundingRect().height() / TEXT_CAP_REF
        if height > 0:
            out["name_size"] = round(min(max(size / height, 2.0), 300.0), 2)
    out["settings_version"] = SETTINGS_VERSION
    return out


def text_bounds(path):
    """(x0, y0, x1, y1) du contour du prénom, ou None s'il est vide."""
    if path.isEmpty():
        return None
    r = path.boundingRect()
    return (r.left(), r.top(), r.right(), r.bottom())


def _contours(region, dx, dy):
    """Contours fermés de `region`, en mm, décalés de (dx, dy). Les points en double sont retirés."""
    out = []
    for poly in region.toSubpathPolygons(QTransform.fromScale(FLATTEN_SCALE, FLATTEN_SCALE)):
        pts = []
        for p in poly:
            q = (p.x() / FLATTEN_SCALE + dx, p.y() / FLATTEN_SCALE + dy)
            if not pts or q != pts[-1]:
                pts.append(q)
        if len(pts) > 1 and pts[0] == pts[-1]:
            pts.pop()
        if len(pts) >= 3:
            out.append(pts)
    return out


def _rings(region):
    """Contours de `region` (QPolygonF, en 1/FLATTEN_SCALE mm) et leur profondeur : 0 pour l'extérieur de la boule,
    1 pour ses vides, 2 pour un morceau posé dans un vide (détaché), 3 pour le trou de ce morceau…"""
    polys = [p for p in region.toSubpathPolygons(QTransform.fromScale(FLATTEN_SCALE, FLATTEN_SCALE)) if p.count() >= 3]
    rects = [p.boundingRect() for p in polys]
    boxes = np.array([(r.left(), r.top(), r.right(), r.bottom()) for r in rects]).reshape(-1, 4)
    depth = []
    for i, poly in enumerate(polys):
        # Seuls les contours dont la boîte contient la sienne peuvent l'entourer (un remplissage « Treillis » en a
        # des milliers : le test du point dans le polygone ne se fait que sur ces quelques-uns).
        x0, y0, x1, y1 = boxes[i]
        around = np.flatnonzero((boxes[:, 0] <= x0) & (boxes[:, 1] <= y0) & (boxes[:, 2] >= x1) & (boxes[:, 3] >= y1))
        first = poly.first()
        depth.append(sum(1 for j in around if j != i and polys[j].containsPoint(first, Qt.FillRule.OddEvenFill)))
    return polys, depth


def _contours_of(polys, dx, dy):
    """Contours en mm (décalés de dx, dy) de QPolygonF en 1/FLATTEN_SCALE mm."""
    path = QPainterPath()
    for poly in polys:
        path.addPolygon(poly)
        path.closeSubpath()
    return _contours(QTransform.fromScale(1 / FLATTEN_SCALE, 1 / FLATTEN_SCALE).map(path), dx, dy)


def assemble(geometry, text=None, bridge=True):
    """Contours de découpe de la boule : `Assembly` (contours, ponts, îlots, contours des îlots, contours des ponts),
    en mm, coin bas-gauche à (0, 0).

    `text` : le chemin renvoyé par `text_path` (ou None). Le premier contour est l'extérieur, les suivants les
    contours intérieurs (trous, contreformes). `bridge` : les morceaux détachés (point d'un i, accent, tréma, trait
    d'union, lettre qui ne touche rien) sont reliés au reste par des ponts de BRIDGE_MM ; sinon ils sont comptés
    (`islands`) et leurs contours rendus à part (`island_contours`) pour que l'aperçu les montre."""
    disc = union_path(geometry.outer[:1])
    body = union_path(geometry.outer)
    inner = union_path(geometry.voids)

    solids = union_path(geometry.solids) if geometry.solids else QPainterPath()
    if geometry.cuts and not solids.isEmpty():
        solids = solids.subtracted(union_path(geometry.cuts))
    if geometry.late:
        solids = solids.united(union_path(geometry.late))
    # Remplissages à motif : les barres sont rognées à leur zone (au-dessus ou au-dessous du prénom), puis soudées.
    for bars, clip in geometry.fills:
        piece = union_path(bars).intersected(union_path([clip]))
        if not piece.isEmpty():
            solids = solids.united(piece)
    # Prénom découpé : les lettres sont soudées à l'anneau. Prénom gravé : elles restent hors de la découpe.
    if text is not None and not text.isEmpty() and geometry.text is not None and not geometry.engrave_text:
        t = geometry.text
        placed = QTransform(t.scale, 0, 0, t.scale, t.tx, t.ty).map(text)
        placed.setFillRule(Qt.FillRule.WindingFill)
        solids = solids.united(placed)
    solids = solids.intersected(disc) if not solids.isEmpty() else solids

    region = body.subtracted(inner)
    if not solids.isEmpty():
        region = region.united(solids)
    region = region.simplified()

    min_x, min_y, _max_x, _max_y = geometry.bounds
    # Morceaux détachés : comptés sur la pièce entière, avant les trous (ils ne changent rien aux morceaux).
    polys, depth = _rings(region)
    islands = sum(1 for d in depth if d >= 2 and d % 2 == 0)
    bridges, island_contours, bridge_contours = 0, [], []
    if islands and bridge:
        # En 1/FLATTEN_SCALE mm, comme `_contours` : les ponts fins y restent précis.
        scaled = QTransform.fromScale(FLATTEN_SCALE, FLATTEN_SCALE).map(region)
        joined = bridge_islands(scaled, BRIDGE_MM * FLATTEN_SCALE)
        back = QTransform.fromScale(1 / FLATTEN_SCALE, 1 / FLATTEN_SCALE)
        bridge_contours = _contours(back.map(joined.subtracted(scaled)), -min_x, -min_y)
        region, bridges, islands = back.map(joined), islands, 0
    elif islands:
        island_contours = _contours_of([p for p, d in zip(polys, depth) if d >= 2], -min_x, -min_y)
    if geometry.holes:
        region = region.subtracted(union_path(geometry.holes))
    region = region.simplified()

    contours = _contours(region, -min_x, -min_y)
    # Le plus grand contour (par aire de sa boîte) est l'extérieur : on le met en tête.
    contours.sort(key=lambda c: -((max(p[0] for p in c) - min(p[0] for p in c))
                                  * (max(p[1] for p in c) - min(p[1] for p in c))))
    return Assembly(contours, bridges, islands, island_contours, bridge_contours)


Assembly = namedtuple("Assembly", "contours bridges islands island_contours bridge_contours")


def assemble_engraving(geometry, text=None):
    """Contours GRAVÉS (prénom gravé sur la bande et filet) : (contours du prénom, contours du filet), dans le même
    repère que `assemble`. Le prénom garde ses contreformes (le trou d'un a, d'un e, d'un o) comme contours à part.
    Deux listes vides si le prénom est découpé."""
    if not geometry.engrave_text:
        return [], []
    min_x, min_y, _max_x, _max_y = geometry.bounds
    name = []
    if text is not None and not text.isEmpty() and geometry.text is not None:
        t = geometry.text
        placed = QTransform(t.scale, 0, 0, t.scale, t.tx, t.ty).map(text)
        placed.setFillRule(Qt.FillRule.WindingFill)
        name = _contours(placed.simplified(), -min_x, -min_y)
    frame = [[(x - min_x, y - min_y) for x, y in poly] for poly in geometry.frame]
    return name, frame


OrnamentParts = namedtuple("OrnamentParts", "geometry cut name frame bridges islands island_contours bridge_contours "
                                            "warnings")


def warnings_for(geometry, islands, missing=""):
    """Avertissements d'une boule, sans bloquer l'import : codes `ornament.warn.<code>` et leurs valeurs."""
    out = []
    if islands:
        out.append(("islands", {"n": islands}))
    t = geometry.text
    if t is not None:
        limit = SMALL_ENGRAVED_LETTERS_MM if geometry.engrave_text else SMALL_CUT_LETTERS_MM
        if t.cap_height < limit - 1e-6:
            out.append(("small_engraved" if geometry.engrave_text else "small_cut",
                        {"size": t.cap_height, "limit": limit}))
    if missing:
        out.append(("missing", {"chars": missing}))
    return out


def build_ornament_parts(params, family="Sans Serif", bold=False, italic=False):
    """Du paramétrage aux pièces : `OrnamentParts` (géométrie, contours de découpe, du prénom gravé, du filet gravé ;
    nombre de ponts ajoutés et de morceaux qui tomberaient, leurs contours pour l'aperçu ; avertissements)."""
    from .geometry import build_ornament

    text = text_path(params.name, family, bold, italic)
    geometry = build_ornament(params, text_bounds(text))
    name, frame = assemble_engraving(geometry, text)
    cut = assemble(geometry, text, params.bridge)
    missing = missing_glyphs(params.name, family, bold, italic) if params.name.strip() else ""
    return OrnamentParts(geometry, cut.contours, name, frame, cut.bridges, cut.islands, cut.island_contours,
                         cut.bridge_contours, warnings_for(geometry, cut.islands, missing))


# Boules déjà calculées (aperçu, vignettes des modèles, série) : l'import et un retour en arrière ne refont rien.
_CACHE: OrderedDict = OrderedDict()
_CACHE_MAX = 160
_CACHE_LOCK = threading.Lock()


def cached_parts(params, family="Sans Serif", bold=False, italic=False):
    """Comme `build_ornament_parts`, gardé en mémoire (les `_CACHE_MAX` dernières boules) ; sûr depuis un fil de
    calcul. Une `OrnamentError` n'est pas gardée : elle est levée à chaque appel."""
    key = (tuple(sorted(vars(params).items())), family, bool(bold), bool(italic))
    with _CACHE_LOCK:
        if key in _CACHE:
            _CACHE.move_to_end(key)
            return _CACHE[key]
    parts = build_ornament_parts(params, family, bold, italic)
    with _CACHE_LOCK:
        _CACHE[key] = parts
        while len(_CACHE) > _CACHE_MAX:
            _CACHE.popitem(last=False)
    return parts
