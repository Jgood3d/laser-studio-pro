"""Contrôle des tracés avant génération, sans Qt : tracés en double et tracés presque fermés.

Un tracé en double (deux objets superposés, un import fait deux fois, une imbrication qui a copié un objet sans
le déplacer) est coupé deux fois : la découpe est plus lente, le bord brûle, la gravure est plus sombre.
`merge_edges` ne traite que les arêtes partagées entre contours voisins ; ici, ce sont des tracés entiers
identiques (même points, quel que soit le point de départ ou le sens).

Un tracé presque fermé (ses deux bouts à moins de MAX_GAP_MM l'un de l'autre sans se toucher) est rendu ouvert :
une découpe y laisse un pont, un remplissage ne le prend pas pour une forme.

    issues = path_issues(layers_data)           # layers_data : vector.layer_data.extract_vector_layer_data
    keep = unique_polygons(polygons)            # sans les doublons
"""
import math

DUPLICATE_TOL_MM = 0.02       # écart maximal entre deux points pour les dire confondus
CLOSE_TOL_MM = 0.01           # un tracé qui revient à son départ à moins de cela est fermé (comme merge_edges)
MAX_GAP_MM = 0.5              # écart maximal entre les deux bouts d'un tracé « presque fermé »
MAX_POLYGONS = 20000          # au-delà, aucun contrôle (le calcul serait trop long)


def _dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def is_closed(poly, tol=CLOSE_TOL_MM):
    """Vrai si le tracé revient à son point de départ (à `tol` mm près)."""
    return len(poly) >= 3 and _dist(poly[0], poly[-1]) <= tol


def _ring(poly):
    """(points, fermé) : pour un tracé fermé, le point de fermeture n'est pas répété."""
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
    """Deux anneaux de même longueur : mêmes points, à un décalage de départ et un sens près."""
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
    """[(gardé, doublon), …] : indices dans `polygons`. Le premier tracé de chaque série est gardé, les suivants
    sont ses doublons (jamais un doublon de doublon : tous pointent vers le premier)."""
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
                break                                   # triés par xmin : les suivants sont plus loin
            if j in seen_duplicates:
                continue
            if all(abs(boxes[i][k] - boxes[j][k]) <= tol for k in range(4)) \
                    and _same_shape(rings[i], rings[j], tol):
                found.append((min(i, j), max(i, j)))
                seen_duplicates.add(max(i, j))
    return sorted(found, key=lambda pair: pair[1])


def unique_polygons(polygons, tol=DUPLICATE_TOL_MM):
    """Les tracés sans leurs doublons (le premier de chaque série reste, l'ordre est conservé)."""
    drop = {duplicate for _kept, duplicate in find_duplicates(polygons, tol)}
    return [p for i, p in enumerate(polygons) if i not in drop]


def find_nearly_closed(polygons, max_gap=MAX_GAP_MM, close_tol=CLOSE_TOL_MM):
    """[(indice, écart en mm), …] des tracés ouverts d'au moins 3 points dont les deux bouts sont distants de
    plus de `close_tol` et d'au plus `max_gap` mm."""
    found = []
    for i, poly in enumerate(polygons):
        if len(poly) < 3:
            continue
        gap = _dist(poly[0], poly[-1])
        if close_tol < gap <= max_gap:
            found.append((i, gap))
    return found


def path_issues(layers_data, tol=DUPLICATE_TOL_MM, max_gap=MAX_GAP_MM):
    """Contrôle chaque calque de `layers_data` ({id: {"layer": {...}, "polygons": [...]}}) :
    [{"id", "name", "duplicates": nombre de tracés en double, "nearly_closed": nombre de tracés presque fermés}]
    pour les seuls calques qui posent problème."""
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
    """Retire les tracés en double de `layers_data`, en place, et renvoie leur nombre. Les groupes d'objets
    (`polygon_groups`, un par objet pour la règle pair-impair du remplissage) perdent aussi leurs doublons : un
    groupe devenu vide est retiré."""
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
            data["polygon_groups"] = [kept for kept in
                                      ([p for p in group if id(p) not in drop] for group in groups) if kept]
    return removed
