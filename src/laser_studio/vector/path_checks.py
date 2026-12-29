"""Checking of the paths before generation, without Qt: duplicate paths and almost closed paths.

A duplicate path (two superimposed objects, an import done twice, a nesting that copied an object without moving
it) is cut twice: the cut is slower, the edge burns, the engraving is darker. `merge_edges` only handles edges
shared between neighbouring contours; here, these are whole identical paths (same points, whatever the starting
point or direction).

An almost closed path (its two ends less than MAX_GAP_MM apart without touching) is made open: a cut leaves a
bridge there, a fill does not take it for a shape.

    issues = path_issues(layers_data)           # layers_data: vector.layer_data.extract_vector_layer_data
    keep = unique_polygons(polygons)            # without duplicates
"""
import math

DUPLICATE_TOL_MM = 0.02       # maximum gap between two points to call them merged
CLOSE_TOL_MM = 0.01           # a path returning to its start within less than this is closed (like merge_edges)
MAX_GAP_MM = 0.5              # maximum gap between the two ends of an "almost closed" path
MAX_POLYGONS = 20000          # beyond this, no check (the computation would be too long)


def _dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def is_closed(poly, tol=CLOSE_TOL_MM):
    """True if the path comes back to its starting point (within `tol` mm).

    Args:
        poly: (x, y) points.
        tol: distance in mm.

    Returns:
        True if closed.
    """
    return len(poly) >= 3 and _dist(poly[0], poly[-1]) <= tol


def _ring(poly):
    """(points, closed): for a closed path, the closing point is not repeated."""
    pts = [(float(x), float(y)) for x, y in poly]
    if is_closed(pts):
        return pts[:-1], True
    return pts, False


def _bbox(pts):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def _same_sequence(a, b, tol):
    return all(_dist(p, q) <= tol for p, q in zip(a, b))


def _same_ring(a, b, tol):
    """Two rings of the same length: same points, up to a start offset and a direction."""
    n = len(a)
    for seq in (b, b[::-1]):
        for shift in range(n):
            if _dist(a[0], seq[shift]) > tol:
                continue
            if all(_dist(a[k], seq[(shift + k) % n]) <= tol for k in range(n)):
                return True
    return False


def _same_shape(ring_a, ring_b, tol):
    (a, closed_a), (b, closed_b) = ring_a, ring_b
    if closed_a != closed_b or len(a) != len(b):
        return False
    if closed_a:
        return _same_ring(a, b, tol)
    return _same_sequence(a, b, tol) or _same_sequence(a, b[::-1], tol)


def find_duplicates(polygons, tol=DUPLICATE_TOL_MM):
    """[(kept, duplicate), …]: indices in `polygons`. The first path of each series is kept, the following ones are
    its duplicates (never a duplicate of a duplicate: all point to the first).

    Args:
        polygons: lists of points.
        tol: distance in mm.

    Returns:
        [(kept, duplicate), …].
    """
    n = len(polygons)
    if n < 2 or n > MAX_POLYGONS:
        return []
    rings = [_ring(p) for p in polygons]
    boxes = [_bbox(r[0]) if r[0] else None for r in rings]
    order = sorted((i for i in range(n) if boxes[i] is not None), key=lambda i: boxes[i][0])
    found, seen_duplicates = [], set()
    for pos, i in enumerate(order):
        if i in seen_duplicates:
            continue
        for j in order[pos + 1:]:
            if boxes[j][0] - boxes[i][0] > tol:
                break                                   # sorted by xmin: the next ones are farther
            if j in seen_duplicates:
                continue
            if all(abs(boxes[i][k] - boxes[j][k]) <= tol for k in range(4)) \
                    and _same_shape(rings[i], rings[j], tol):
                found.append((min(i, j), max(i, j)))
                seen_duplicates.add(max(i, j))
    return sorted(found, key=lambda pair: pair[1])


def unique_polygons(polygons, tol=DUPLICATE_TOL_MM):
    """The paths without their duplicates (the first of each series remains, order is preserved).

    Args:
        polygons: lists of points.
        tol: distance in mm.

    Returns:
        The paths without duplicates.
    """
    drop = {duplicate for _kept, duplicate in find_duplicates(polygons, tol)}
    return [p for i, p in enumerate(polygons) if i not in drop]


def find_nearly_closed(polygons, max_gap=MAX_GAP_MM, close_tol=CLOSE_TOL_MM):
    """[(index, gap in mm), …] of the open paths of at least 3 points whose two ends are more than `close_tol` and
    at most `max_gap` mm apart.

    Args:
        polygons: lists of points.
        max_gap: largest gap in mm.
        close_tol: gap of a closed path.

    Returns:
        [(index, gap), …].
    """
    found = []
    for i, poly in enumerate(polygons):
        if len(poly) < 3:
            continue
        gap = _dist(poly[0], poly[-1])
        if close_tol < gap <= max_gap:
            found.append((i, gap))
    return found


def path_issues(layers_data, tol=DUPLICATE_TOL_MM, max_gap=MAX_GAP_MM):
    """Check each layer of `layers_data` (`{id: {"layer": {...}, "polygons": [...]}}`): `[{"id", "name",
    "duplicates": number of duplicate paths, "nearly_closed": number of almost closed paths}]` for the
    problematic layers only.

    Args:
        layers_data: {id: {"layer", "polygons"}}.
        tol: duplicate tolerance.
        max_gap: largest gap.

    Returns:
        One dictionary per problematic layer.
    """
    issues = []
    for layer_id, data in layers_data.items():
        polygons = data.get("polygons") or []
        duplicates = len(find_duplicates(polygons, tol))
        nearly_closed = len(find_nearly_closed(polygons, max_gap))
        if duplicates or nearly_closed:
            issues.append({"id": layer_id, "name": data.get("layer", {}).get("name", str(layer_id)),
                           "duplicates": duplicates, "nearly_closed": nearly_closed})
    return issues


def remove_duplicates(layers_data, tol=DUPLICATE_TOL_MM):
    """Remove the duplicate paths from `layers_data`, in place, and return their number. The object groups
    (`polygon_groups`, one per object for the even-odd fill rule) also lose their duplicates: a group that
    becomes empty is removed.

    Args:
        layers_data: {id: data}, modified in place.
        tol: duplicate tolerance.

    Returns:
        Number of removed paths.
    """
    removed = 0
    for data in layers_data.values():
        polygons = data.get("polygons") or []
        duplicates = find_duplicates(polygons, tol)
        if not duplicates:
            continue
        removed += len(duplicates)
        drop = {id(polygons[d]) for _k, d in duplicates}
        data["polygons"] = [p for p in polygons if id(p) not in drop]
        groups = data.get("polygon_groups")
        if groups is not None:
            kept = [[p for p in group if id(p) not in drop] for group in groups]
            data["polygon_groups"] = [group for group in kept if group]
            if "group_objects" in data:                 # parallel to the groups (vector/object_order.py)
                data["group_objects"] = [number for number, group in zip(data["group_objects"], kept) if group]
    return removed
