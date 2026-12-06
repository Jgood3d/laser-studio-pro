"""Fusion des arêtes communes, sans Qt : une arête partagée par deux contours n'est coupée qu'une fois.

Deux pièces rangées côte à côte (imbrication « pièces jointives », puzzle, pavage…) ont une arête en commun :
sans traitement, le laser la coupe deux fois, une fois pour chaque pièce. `merge_shared_edges` repère les
tronçons de contours qui se recouvrent (parallèles, à moins de `tol` mm l'un de l'autre, sur au moins
quelques dixièmes de mm) et ne garde que celui du PREMIER contour de la liste ; chez les suivants, le tronçon
est retiré et le contour devient un tracé ouvert.

Un contour qui n'a rien en commun avec un autre est rendu tel quel (le même objet). Un contour dont on a
retiré un seul tronçon devient UN tracé ouvert qui, refermé en pensée, redonne le contour d'origine : l'ordre
de découpe (l'intérieur avant l'extérieur, `vector/order.py`) et l'appartenance des trous restent justes. Si
plusieurs tronçons sont retirés, il devient plusieurs tracés ouverts.

À appeler APRÈS la compensation du kerf (`vector/kerf.py`) : deux pièces écartées d'exactement un kerf ont, une
fois décalées de kerf/2 chacune, des arêtes qui se confondent, et c'est ce que l'on fusionne.
"""
import math

MERGE_TOL_MM = 0.05          # écart maximal entre deux arêtes pour les dire communes
MIN_OVERLAP_MM = 0.2         # recouvrement minimal pour compter (réduit pour un segment très court)
MIN_KEEP_MM = 0.02           # un reste plus court, au bord d'un tronçon retiré, est retiré aussi
CLOSE_TOL_MM = 0.01          # un tracé qui revient à son départ à moins de cela est fermé
MAX_SEGMENTS = 300000        # au-delà, rien n'est fusionné (le calcul serait trop long)
_CELL_MM = 2.0               # côté des cases de la grille de recherche des voisins
_EPS = 1e-9


def _closed(poly):
    return len(poly) >= 3 and math.hypot(poly[0][0] - poly[-1][0], poly[0][1] - poly[-1][1]) <= CLOSE_TOL_MM


def _ring(poly):
    """(points, fermé) : pour un tracé fermé, le point de fermeture n'est pas répété."""
    pts = [(float(x), float(y)) for x, y in poly]
    if _closed(pts):
        return pts[:-1], True
    return pts, False


class _Seg:
    __slots__ = ("owner", "k", "ax", "ay", "bx", "by", "length", "ux", "uy", "drops")

    def __init__(self, owner, k, a, b):
        self.owner, self.k = owner, k
        self.ax, self.ay = a
        self.bx, self.by = b
        dx, dy = self.bx - self.ax, self.by - self.ay
        self.length = math.hypot(dx, dy)
        self.ux = dx / self.length if self.length > 0 else 0.0
        self.uy = dy / self.length if self.length > 0 else 0.0
        self.drops = []                  # intervalles [t0, t1] (fraction du segment) à ne pas couper


def _overlap(a, b, tol):
    """Intervalles de recouvrement de deux segments : ((t0, t1) sur `a`, (t0, t1) sur `b`), fractions de leur
    longueur, ou None s'ils ne sont pas des arêtes communes."""
    # Le plus court des deux est comparé à la droite du plus long.
    if a.length >= b.length:
        long_, short, swapped = a, b, False
    else:
        long_, short, swapped = b, a, True
    ux, uy = long_.ux, long_.uy
    # Distances des deux extrémités du plus court à la droite du plus long.
    d0 = abs((short.ax - long_.ax) * uy - (short.ay - long_.ay) * ux)
    d1 = abs((short.bx - long_.ax) * uy - (short.by - long_.ay) * ux)
    if d0 > tol or d1 > tol:
        return None
    # Abscisses (en mm depuis le départ du plus long) des extrémités du plus court.
    t_a = (short.ax - long_.ax) * ux + (short.ay - long_.ay) * uy
    t_b = (short.bx - long_.ax) * ux + (short.by - long_.ay) * uy
    lo, hi = max(0.0, min(t_a, t_b)), min(long_.length, max(t_a, t_b))
    need = min(MIN_OVERLAP_MM, 0.5 * short.length)
    if hi - lo < max(need, _EPS):
        return None
    on_long = (lo / long_.length, hi / long_.length)
    span = t_b - t_a
    s0, s1 = (lo - t_a) / span, (hi - t_a) / span
    on_short = (max(0.0, min(s0, s1)), min(1.0, max(s0, s1)))
    # `a` est le plus long quand rien n'a été échangé : son intervalle est alors celui sur `long_`.
    return (on_short, on_long) if swapped else (on_long, on_short)


def _count_runs(flags, closed):
    """Nombre de séries de tronçons retirés (False) dans `flags` ; un contour fermé se lit en rond."""
    runs = 0
    for i, keep in enumerate(flags):
        if not keep and (flags[i - 1] if (closed or i > 0) else True):
            runs += 1
    return runs


def _union(intervals):
    out = []
    for lo, hi in sorted(intervals):
        if out and lo <= out[-1][1] + 1e-9:
            out[-1][1] = max(out[-1][1], hi)
        else:
            out.append([lo, hi])
    return out


def _find_pairs(segs, tol):
    """Paires (i, j), i < j, de segments de contours différents dont les boîtes se rejoignent (grille)."""
    cells = {}
    for n, s in enumerate(segs):
        x0, x1 = sorted((s.ax, s.bx))
        y0, y1 = sorted((s.ay, s.by))
        cx0, cx1 = int(math.floor((x0 - tol) / _CELL_MM)), int(math.floor((x1 + tol) / _CELL_MM))
        cy0, cy1 = int(math.floor((y0 - tol) / _CELL_MM)), int(math.floor((y1 + tol) / _CELL_MM))
        for cx in range(cx0, cx1 + 1):
            for cy in range(cy0, cy1 + 1):
                cells.setdefault((cx, cy), []).append(n)
    pairs = set()
    for members in cells.values():
        if len(members) < 2:
            continue
        for p in range(len(members)):
            for q in range(p + 1, len(members)):
                i, j = members[p], members[q]
                if segs[i].owner != segs[j].owner:
                    pairs.add((i, j) if i < j else (j, i))
    return pairs


def merge_shared_edges(polygons, tol=MERGE_TOL_MM):
    """Retire des contours les arêtes déjà coupées par un contour précédent de la liste.

    Renvoie (nouveaux tracés, longueur retirée en mm, nombre de tronçons retirés). Les tracés sont dans le
    même ordre ; un contour entamé est remplacé, à sa place, par ses tronçons restants (un tracé ouvert si le
    tronçon retiré est d'un seul tenant), un contour entièrement en double disparaît."""
    rings = [_ring(p) for p in polygons]
    segs = []
    by_owner = [[] for _ in rings]
    for owner, (pts, closed) in enumerate(rings):
        count = len(pts) if closed else len(pts) - 1
        for k in range(max(0, count)):
            a, b = pts[k], pts[(k + 1) % len(pts)]
            s = _Seg(owner, k, a, b)
            segs.append(s)
            by_owner[owner].append(s)
    if len(segs) < 2 or len(segs) > MAX_SEGMENTS:
        return list(polygons), 0.0, 0
    dropped_any = False
    for i, j in _find_pairs(segs, tol):
        a, b = segs[i], segs[j]
        if a.length <= _EPS or b.length <= _EPS:
            continue
        found = _overlap(a, b, tol)
        if found is None:
            continue
        (a_lo, a_hi), (b_lo, b_hi) = found
        # Le contour d'indice le plus bas garde son tracé ; l'autre le perd.
        if a.owner < b.owner:
            b.drops.append([b_lo, b_hi])
        else:
            a.drops.append([a_lo, a_hi])
        dropped_any = True
    if not dropped_any:
        return list(polygons), 0.0, 0

    result, removed_mm, removed_runs = [], 0.0, 0
    for owner, original in enumerate(polygons):
        pts, closed = rings[owner]
        if not any(s.drops for s in by_owner[owner]):
            result.append(original)
            continue
        # Éléments du contour, dans l'ordre : (départ, arrivée, gardé ?).
        items = []
        for s in by_owner[owner]:
            if not s.drops:
                items.append(((s.ax, s.ay), (s.bx, s.by), True))
                continue
            cuts = _union(s.drops)
            cursor = 0.0
            pieces = []
            for lo, hi in cuts:
                if lo > cursor:
                    pieces.append((cursor, lo, True))
                pieces.append((lo, hi, False))
                cursor = hi
            if cursor < 1.0:
                pieces.append((cursor, 1.0, True))
            for t0, t1, keep in pieces:
                p0 = (s.ax, s.ay) if t0 <= 0.0 else (s.ax + (s.bx - s.ax) * t0, s.ay + (s.by - s.ay) * t0)
                p1 = (s.bx, s.by) if t1 >= 1.0 else (s.ax + (s.bx - s.ax) * t1, s.ay + (s.by - s.ay) * t1)
                if keep and (t1 - t0) * s.length < MIN_KEEP_MM:
                    keep = False                        # une miette entre deux tronçons retirés
                items.append((p0, p1, keep))
        kept_len = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b, keep in items if keep)
        total_len = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b, keep in items)
        removed_mm += total_len - kept_len
        # Tronçons retirés d'un seul tenant (un contour entièrement retiré compte pour un).
        flags = [keep for _, _, keep in items]
        removed_runs += max(_count_runs(flags, closed), 1)
        if closed:
            first_drop = next(n for n, keep in enumerate(flags) if not keep) if not all(flags) else 0
            items = items[first_drop:] + items[:first_drop]
        chains, current = [], []
        for p0, p1, keep in items:
            if keep:
                if not current:
                    current = [p0]
                current.append(p1)
            elif current:
                chains.append(current)
                current = []
        if current:
            chains.append(current)
        result.extend(chain for chain in chains if len(chain) >= 2)
    return result, removed_mm, removed_runs
