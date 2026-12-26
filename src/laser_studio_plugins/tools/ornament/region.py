"""Assembly of a Christmas bauble with the boolean operations of Qt.

`geometry.py` describes the shapes; here they are welded to get the contours the laser follows, each ONE single
time:

    material = (disc ∪ hanger) − inner disc          the ring
    material = material ∪ ((name ∪ flakes ∪ rods ∪ bar) ∩ disc)
    material = material ∪ bridges        detached pieces (dot of an i, accent) linked to the rest
    material = material − string hole

The overlapping letters (cursive writing) are merged first; the counters (the hole of an a, an e, an o) stay
separate contours. Reference: Y up, in mm, bottom left corner of the bauble at (0, 0).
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
    """Union of polygons as a QPainterPath (winding fill).

    Args:
        polygons: list of contours in mm.

    Returns:
        The `QPainterPath`.
    """
    path = QPainterPath()
    path.setFillRule(Qt.FillRule.WindingFill)
    for points in polygons:
        path.addPath(polygon_path(points))
    return path.simplified()


def text_path(text, family, bold=False, italic=False):
    """Contour of the name, Y up, capitals of TEXT_CAP_REF units (common rule of the text tools), letters merged.
    Empty path without text.

    Args:
        text: name.
        family: font family.
        bold: bold text.
        italic: italic text.

    Returns:
        The `QPainterPath`.
    """
    if not text.strip():
        return QPainterPath()
    return common_text_path(text, family, TEXT_CAP_REF, bold, italic)


def migrate_settings(saved, default_font):
    """Saved settings of a previous version, converted only once (`settings_version`): a "Name size" set by hand was
    the height of the whole name (accents and descenders included), it is now that of the capitals. Recomputed on
    the first saved name, which thus keeps the same size. Automatic size (0): nothing to convert.

    Args:
        saved: saved settings, or None.
        default_font: font family used if none is saved.

    Returns:
        A new dictionary, empty without settings.
    """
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
    """(x0, y0, x1, y1) of the contour of the name, or None if it is empty.

    Args:
        path: `QPainterPath` of the name.

    Returns:
        The tuple (x0, y0, x1, y1), or None.
    """
    if path.isEmpty():
        return None
    r = path.boundingRect()
    return (r.left(), r.top(), r.right(), r.bottom())


def _contours(region, dx, dy):
    """Closed contours of `region`, in mm, offset by (dx, dy). Duplicate points are removed."""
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
    """Contours of `region` (QPolygonF, in 1/FLATTEN_SCALE mm) and their depth: 0 for the outside of the bauble, 1
    for its voids, 2 for a piece placed in a void (detached), 3 for the hole of this piece…

    Args:
        region: `QPainterPath` of the material.

    Returns:
        The pair (list of `QPolygonF`, list of their depths).
    """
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
    """Contours in mm (offset by dx, dy) of QPolygonF in 1/FLATTEN_SCALE mm."""
    path = QPainterPath()
    for poly in polys:
        path.addPolygon(poly)
        path.closeSubpath()
    return _contours(QTransform.fromScale(1 / FLATTEN_SCALE, 1 / FLATTEN_SCALE).map(path), dx, dy)


def assemble(geometry, text=None, bridge=True):
    """Cutting contours of the bauble: `Assembly` (contours, bridges, islands, contours of the islands, contours of
    the bridges), in mm, bottom left corner at (0, 0).

    `text`: the path returned by `text_path` (or None). The first contour is the outer one, the following ones
    the inner contours (holes, counters). `bridge`: the detached pieces (dot of an i, accent, diaeresis, hyphen,
    letter touching nothing) are linked to the rest by bridges of BRIDGE_MM; otherwise they are counted
    (`islands`) and their contours returned apart (`island_contours`) so that the preview shows them.

    Args:
        geometry: `OrnamentGeometry`.
        text: `QPainterPath` of the name, or None.
        bridge: True to link the detached pieces.

    Returns:
        The `Assembly`, in mm.
    """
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
    """ENGRAVED contours (name engraved on the band and rule): (contours of the name, contours of the rule), in the
    same reference as `assemble`. The name keeps its counters (the hole of an a, an e, an o) as separate
    contours. Two empty lists if the name is cut out.

    Args:
        geometry: `OrnamentGeometry`.
        text: `QPainterPath` of the name, or None.

    Returns:
        The pair (contours of the name, contours of the rule).
    """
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
    """Warnings of a bauble, without blocking the import: codes `ornament.warn.<code>` and their values.

    Args:
        geometry: `OrnamentGeometry`.
        islands: number of pieces that would fall.
        missing: characters absent from the font.

    Returns:
        A list of (code, values).
    """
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
    """From the parameters to the parts: `OrnamentParts` (geometry, cutting contours, contours of the engraved name
    and of the engraved rule; number of added bridges and of pieces which would fall, their contours for the
    preview; warnings).

    Args:
        params: `OrnamentParams`.
        family: font family.
        bold: bold text.
        italic: italic text.

    Returns:
        The `OrnamentParts`.

    Raises:
        OrnamentError: invalid settings.
    """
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
    """Like `build_ornament_parts`, kept in memory (the last `_CACHE_MAX` baubles); safe from a computation thread.
    An `OrnamentError` is not kept: it is raised at each call.

    Args:
        params: `OrnamentParams`.
        family: font family.
        bold: bold text.
        italic: italic text.

    Returns:
        The `OrnamentParts`, shared: do not modify.

    Raises:
        OrnamentError: invalid settings.
    """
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
