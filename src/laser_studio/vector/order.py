"""Safe execution order of cuts (without Qt): engrave before cutting, and cut the inside before the outside.

A cut part may move or tip as soon as its outer contour is cut: everything still to be engraved or cut INSIDE
(details, holes) must therefore be done before. Two rules:
  1. engraving and marking layers go before cutting layers;
  2. in a cutting layer, a contour contained in another is cut before it (the most nested first).

Part by part (split_into_pieces): each part is engraved then cut before the next one; an interruption only loses
the part in progress, not the whole plate.
"""
import numpy as np

from laser_common.cancel import checkpoint
from laser_studio.models.layer_modes import MODE_CUT as CUT_MODE
from laser_studio.models.layer_modes import MODE_FILL
from laser_studio.vector.plate_shapes import point_in_polygon


def polygon_area(poly):
    """Absolute area (shoelace formula); open or closed polygon alike.

    Args:
        poly: (x, y) points.

    Returns:
        The area.
    """
    n = len(poly)
    if n < 3:
        return 0.0
    s = 0.0
    for i in range(n):
        x0, y0 = poly[i - 1]
        x1, y1 = poly[i]
        s += x0 * y1 - x1 * y0
    return abs(s) / 2.0


def _bbox(poly):
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    return min(xs), min(ys), max(xs), max(ys)


def _samples(poly, count=6):
    """A few points spread over the contour (more reliable than a single vertex)."""
    n = len(poly)
    if n <= count:
        return list(poly)
    return [poly[(i * n) // count] for i in range(count)]


def nesting_depths(polygons, eps=1e-9):
    """For each polygon, the number of OTHER polygons containing it.

    A polygon contains another if its area is strictly larger, if its bounding rectangle contains that of the
    other and if all the sample points of the other are inside. Paths of fewer than 3 points (plain lines)
    contain nothing.

    Args:
        polygons: lists of points.
        eps: area tolerance.

    Returns:
        One depth per polygon.
    """
    n = len(polygons)
    boxes = [_bbox(p) if len(p) >= 1 else (0, 0, 0, 0) for p in polygons]
    areas = [polygon_area(p) for p in polygons]
    samples = [_samples(p) if len(p) >= 1 else [] for p in polygons]
    depths = [0] * n
    for i in range(n):
        checkpoint()
        if not samples[i]:
            continue
        bi = boxes[i]
        for j in range(n):
            if i == j or len(polygons[j]) < 3 or areas[j] <= areas[i] * (1 + eps) + eps:
                continue
            bj = boxes[j]
            if bi[0] < bj[0] - eps or bi[1] < bj[1] - eps or bi[2] > bj[2] + eps or bi[3] > bj[3] + eps:
                continue
            if all(point_in_polygon(x, y, polygons[j]) for x, y in samples[i]):
                depths[i] += 1
    return depths


def order_polygons_inner_first(polygons):
    """New list: the most nested contours first. At equal depth, the original order.

    Args:
        polygons: lists of points.

    Returns:
        The reordered list.
    """
    depths = nesting_depths(polygons)
    order = sorted(range(len(polygons)), key=lambda i: (-depths[i], i))
    return [polygons[i] for i in order]


def order_layers_for_cutting(items):
    """items: [(id, data)] where `data["layer"]["mode"]` is the mode of the layer. Return the engraving / marking
    layers first, then the cutting layers, each group keeping the order chosen by the user.

    Args:
        items: [(id, data)].

    Returns:
        The reordered list.
    """
    non_cut = [it for it in items if it[1]["layer"]["mode"] != CUT_MODE]
    cut = [it for it in items if it[1]["layer"]["mode"] == CUT_MODE]
    return non_cut + cut


def split_into_pieces(layers_data):
    """Part by part: `layers_data` (gcode.vector: `{id: {"layer", "polygons", "polygon_groups"}}`) split into one
    layers_data per part, in execution order. A part is an outer contour of a cutting layer, with everything
    inside it (holes, engravings, markings); order: bottom to top then left to right (Y upwards: starting from
    the origin). What is in no part goes last. Fewer than two parts: [layers_data], unchanged.

    Args:
        layers_data: {id: {"layer", "polygons", "polygon_groups"}}.

    Returns:
        One layers_data per part.
    """
    cut = [p for d in layers_data.values() if d["layer"]["mode"] == CUT_MODE for p in d["polygons"]]
    outers = [p for p, depth in zip(cut, nesting_depths(cut)) if depth == 0 and polygon_area(p) > 0]
    if len(outers) < 2:
        return [layers_data]
    boxes = [_bbox(p) for p in outers]
    areas = [polygon_area(p) for p in outers]
    own = {id(p): k for k, p in enumerate(outers)}
    rest = len(outers)

    def piece_of(polys):
        """Part containing the centre of `polys` (the smallest, for a part placed in the hole of another); `rest` if
        none.

        Args:
            polys: contours of an object.

        Returns:
            The part index.
        """
        if len(polys) == 1 and id(polys[0]) in own:
            return own[id(polys[0])]
        x0, y0, x1, y1 = _bbox([pt for poly in polys for pt in poly])
        cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        inside = [k for k, (bx0, by0, bx1, by1) in enumerate(boxes)
                  if bx0 <= cx <= bx1 and by0 <= cy <= by1 and point_in_polygon(cx, cy, outers[k])]
        return min(inside, key=areas.__getitem__) if inside else rest

    pieces = [{lid: {**d, "polygons": [], "polygon_groups": []} for lid, d in layers_data.items()}
              for _ in range(rest + 1)]
    for lid, d in layers_data.items():
        groups = d.get("polygon_groups") or [[p] for p in d["polygons"]]
        if d["layer"]["mode"] == MODE_FILL:
            # Remplissage : balayage par objet (polygon_groups) ; ses tracés suivent leur objet.
            where = {}
            for group in groups:
                k = piece_of(group)
                pieces[k][lid]["polygon_groups"].append(group)
                where.update((id(p), k) for p in group)
            for poly in d["polygons"]:
                pieces[where.get(id(poly), rest)][lid]["polygons"].append(poly)
        else:
            # Contours : chaque tracé à sa pièce (un objet peut porter plusieurs contours extérieurs).
            for poly in d["polygons"]:
                pieces[piece_of([poly])][lid]["polygons"].append(poly)
    order = sorted(range(rest), key=lambda k: (round(boxes[k][1], 1), boxes[k][0])) + [rest]
    return [pieces[k] for k in order if any(d["polygons"] for d in pieces[k].values())]


MAX_BATCH_ORDER = 3000      # au-delà, l'ordre se fait par rangées (le plus proche voisin devient trop long)
_PAIR_CHUNK = 2_000_000     # nombre maximal de couples de côtés testés d'un coup (mémoire bornée)


def _edge_array(group):
    """(Closed) sides of all the contours of a group: (N, 4) array of x1, y1, x2, y2."""
    edges = []
    for poly in group:
        pts = np.asarray(poly, dtype=np.float64)
        if len(pts) >= 2:
            edges.append(np.hstack([pts, np.roll(pts, -1, axis=0)]))
    return np.vstack(edges) if edges else np.empty((0, 4))


def _edges_cross(a, b):
    """True if a side of `a` properly cuts a side of `b` (exact contacts not counted)."""
    if not len(a) or not len(b):
        return False
    step = max(1, _PAIR_CHUNK // len(b))
    bx1, by1, bx2, by2 = (b[:, k] for k in range(4))
    for start in range(0, len(a), step):
        chunk = a[start:start + step]
        ax1, ay1, ax2, ay2 = (chunk[:, k, None] for k in range(4))
        d1 = (bx2 - bx1) * (ay1 - by1) - (by2 - by1) * (ax1 - bx1)      # côtés de a par rapport à la droite de b
        d2 = (bx2 - bx1) * (ay2 - by1) - (by2 - by1) * (ax2 - bx1)
        d3 = (ax2 - ax1) * (by1 - ay1) - (ay2 - ay1) * (bx1 - ax1)      # côtés de b par rapport à la droite de a
        d4 = (ax2 - ax1) * (by2 - ay1) - (ay2 - ay1) * (bx2 - ax1)
        if bool(np.any((d1 * d2 < 0) & (d3 * d4 < 0))):
            return True
    return False


def _inside(edges, x, y):
    """True if the point is in the material of the group (even-odd rule over all its contours: a hole is not
    material).

    Args:
        edges: array of sides.
        x: X.
        y: Y.

    Returns:
        True in the material.
    """
    x1, y1, x2, y2 = (edges[:, k] for k in range(4))
    straddle = (y1 > y) != (y2 > y)
    with np.errstate(divide="ignore", invalid="ignore"):
        cross_x = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
    return int(np.count_nonzero(straddle & (cross_x > x))) % 2 == 1


def groups_overlap(group_a, group_b):
    """True if the two groups of contours really overlap: their contours cross, or one is in the material of the
    other. An object placed in the hole of a ring does not overlap it, even if the bounding box of the ring
    contains it.

    Args:
        group_a: contours.
        group_b: contours.

    Returns:
        True if they overlap.
    """
    a, b = _edge_array(group_a), _edge_array(group_b)
    if not len(a) or not len(b):
        return False
    return (_edges_cross(a, b) or _inside(b, a[0, 0], a[0, 1]) or _inside(a, b[0, 0], b[0, 1]))


def object_batches(groups):
    """Object by object engraving: `groups` (one group of contours per object, see gcode.vector) -> list of batches,
    one batch per object or per bunch of objects that really overlap (see `groups_overlap`: they are scanned
    together, so that their overlap remains a union and not a double engraving). An object in the hole of a ring
    stays a separate batch, even if the box of the ring encloses it. The batches are in execution order: start
    from the lowest on the left, then each time the batch closest to the previous one.

    Args:
        groups: one group of contours per object.

    Returns:
        The batches, in execution order.
    """
    boxes = []
    for group in groups:
        pts = [p for poly in group for p in poly]
        if pts:
            boxes.append((_bbox(pts), group))
    if not boxes:
        return []
    parent = list(range(len(boxes)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    by_x = sorted(range(len(boxes)), key=lambda i: boxes[i][0][0])
    active = []                                        # boîtes dont le x_max n'est pas encore dépassé
    for i in by_x:
        x0, y0, _x1, y1 = boxes[i][0]
        active = [j for j in active if boxes[j][0][2] >= x0]
        for j in active:
            if boxes[j][0][1] <= y1 and y0 <= boxes[j][0][3] and find(i) != find(j) \
                    and groups_overlap(boxes[i][1], boxes[j][1]):
                parent[find(i)] = find(j)
        active.append(i)
    clusters = {}
    for i in range(len(boxes)):
        clusters.setdefault(find(i), []).append(i)
    batches = []
    for members in clusters.values():
        members.sort()
        xs0 = [boxes[i][0][0] for i in members]
        ys0 = [boxes[i][0][1] for i in members]
        xs1 = [boxes[i][0][2] for i in members]
        ys1 = [boxes[i][0][3] for i in members]
        batches.append(((min(xs0), min(ys0), max(xs1), max(ys1)), [boxes[i][1] for i in members]))
    if len(batches) > MAX_BATCH_ORDER:
        batches.sort(key=lambda b: (round(b[0][1], 1), b[0][0]))
        return [b[1] for b in batches]
    remaining = sorted(batches, key=lambda b: (round(b[0][1], 1), b[0][0]))
    ordered = [remaining.pop(0)]
    while remaining:
        checkpoint()
        px, py = (ordered[-1][0][0] + ordered[-1][0][2]) / 2.0, (ordered[-1][0][1] + ordered[-1][0][3]) / 2.0
        nearest = min(range(len(remaining)), key=lambda k: (
            ((remaining[k][0][0] + remaining[k][0][2]) / 2.0 - px) ** 2
            + ((remaining[k][0][1] + remaining[k][0][3]) / 2.0 - py) ** 2))
        ordered.append(remaining.pop(nearest))
    return [b[1] for b in ordered]
