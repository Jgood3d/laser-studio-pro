"""Nœuds d'un tracé, comme dans Inkscape : chaque nœud a son point et, de part et d'autre, une poignée de
courbe (ou aucune). Un segment entre deux nœuds est une droite si aucun des deux n'a de poignée de son côté,
sinon une courbe de Bézier cubique (une poignée absente vaut le point du nœud).

Type d'un nœud (`kind`) : "cusp" (dur, poignées indépendantes), "smooth" (doux, poignées alignées),
"symmetric" (alignées et de même longueur) ou "auto" (lissage automatique : poignées recalculées d'après les
voisins quand l'un d'eux bouge). Il n'est pas enregistré : `infer_kinds` le déduit de la forme.

Calcul pur, sans Qt : la conversion depuis et vers un QPainterPath est dans vector/path_ops.py. Coordonnées en
mm, dans le repère local du tracé.
"""
import math
from dataclasses import dataclass, field, replace

import numpy as np

KINDS = ("cusp", "smooth", "symmetric", "auto")
_EPS = 1e-9


@dataclass
class Node:
    """Un nœud : son point et ses deux poignées."""
    x: float
    y: float
    handle_in: tuple | None = None       # poignée vers le nœud précédent
    handle_out: tuple | None = None      # poignée vers le nœud suivant
    kind: str = "cusp"


@dataclass
class Subpath:
    """Une suite de nœuds, ouverte ou fermée."""
    nodes: list = field(default_factory=list)
    closed: bool = False

    def segment_count(self):
        """Nombre de segments, celui de fermeture compris."""
        n = len(self.nodes)
        return n if self.closed and n > 1 else max(n - 1, 0)

    def neighbours(self, i):
        """(nœud précédent, nœud suivant) de i, None au bout d'un tracé ouvert."""
        n = len(self.nodes)
        prev = self.nodes[i - 1] if i > 0 or self.closed else None
        nxt = self.nodes[(i + 1) % n] if i < n - 1 or self.closed else None
        return prev, nxt

    def segment(self, i):
        """(p0, c1, c2, p3) du segment qui part du nœud i ; c1 et c2 valent None pour une droite."""
        a, b = self.nodes[i], self.nodes[(i + 1) % len(self.nodes)]
        if a.handle_out is None and b.handle_in is None:
            return (a.x, a.y), None, None, (b.x, b.y)
        return (a.x, a.y), a.handle_out or (a.x, a.y), b.handle_in or (b.x, b.y), (b.x, b.y)


def point_at(segment, t):
    """Point du segment au paramètre `t` (0 au début, 1 à la fin)."""
    p0, c1, c2, p3 = segment
    if c1 is None:
        return p0[0] + (p3[0] - p0[0]) * t, p0[1] + (p3[1] - p0[1]) * t
    u = 1.0 - t
    a, b, c, d = u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t
    return (a * p0[0] + b * c1[0] + c * c2[0] + d * p3[0],
            a * p0[1] + b * c1[1] + c * c2[1] + d * p3[1])


def nearest_t(segment, x, y, samples=32):
    """(t, distance²) du point du segment le plus proche de (x, y) : projection exacte sur une droite,
    échantillonnage affiné sur une courbe."""
    p0, c1, _c2, p3 = segment
    if c1 is None:
        dx, dy = p3[0] - p0[0], p3[1] - p0[1]
        length2 = dx * dx + dy * dy
        t = 0.0 if length2 < 1e-12 else min(1.0, max(0.0, ((x - p0[0]) * dx + (y - p0[1]) * dy) / length2))
    else:
        def dist2(t):
            px, py = point_at(segment, t)
            return (px - x) ** 2 + (py - y) ** 2
        t = min((i / samples for i in range(samples + 1)), key=dist2)
        step = 1.0 / samples
        for _ in range(20):                 # recherche locale autour du meilleur échantillon
            step /= 2.0
            t = min((max(0.0, t - step), t, min(1.0, t + step)), key=dist2)
    px, py = point_at(segment, t)
    return t, (px - x) ** 2 + (py - y) ** 2


def _lerp(p, q, t):
    return p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t


def split_segment(sub, i, t):
    """Ajoute un nœud au point t du segment i sans changer la forme (de Casteljau pour une courbe). Renvoie
    l'indice du nouveau nœud."""
    p0, c1, c2, p3 = sub.segment(i)
    a, b = sub.nodes[i], sub.nodes[(i + 1) % len(sub.nodes)]
    if c1 is None:
        node = Node(*_lerp(p0, p3, t))
    else:
        q0, q1, q2 = _lerp(p0, c1, t), _lerp(c1, c2, t), _lerp(c2, p3, t)
        r0, r1 = _lerp(q0, q1, t), _lerp(q1, q2, t)
        node = Node(*_lerp(r0, r1, t), handle_in=r0, handle_out=r1, kind="smooth")
        a.handle_out, b.handle_in = q0, q2
    sub.nodes.insert(i + 1, node)
    return i + 1


def sub_curve(segment, t0, t1):
    """(p0, c1, c2, p3) de la portion t0 -> t1 de la courbe `segment` (de Casteljau ; t0 > t1 la parcourt à
    l'envers)."""
    if t0 > t1:
        p0, c1, c2, p3 = sub_curve(segment, t1, t0)
        return p3, c2, c1, p0
    p0, c1, c2, p3 = segment
    if t1 < 1.0 - _EPS:                     # garde [0, t1]
        q0, q1, q2 = _lerp(p0, c1, t1), _lerp(c1, c2, t1), _lerp(c2, p3, t1)
        r0, r1 = _lerp(q0, q1, t1), _lerp(q1, q2, t1)
        p0, c1, c2, p3 = p0, q0, r0, _lerp(r0, r1, t1)
        t0 = t0 / t1 if t1 > _EPS else 0.0
    if t0 > _EPS:                           # puis [t0, 1] de ce morceau
        q0, q1, q2 = _lerp(p0, c1, t0), _lerp(c1, c2, t0), _lerp(c2, p3, t0)
        r0, r1 = _lerp(q0, q1, t0), _lerp(q1, q2, t0)
        p0, c1, c2 = _lerp(r0, r1, t0), r1, q2
    return p0, c1, c2, p3


def _curve_points(curves, t):
    """Points des courbes (n, 4, 2) aux paramètres t (n, k) : (n, k, 2)."""
    u = 1.0 - t
    weights = np.stack([u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t], axis=2)
    return weights @ curves


def _curves_through(points, curves, tolerance):
    """[{courbe: t}] : pour chaque point, les `curves` qui passent à `tolerance` près, et où (nearest_t, pour tous
    les points à la fois)."""
    found = [{} for _ in points]
    points, curves = np.asarray(points, dtype=float).reshape(-1, 2), np.asarray(curves, dtype=float)
    low, high = curves.min(axis=1) - tolerance, curves.max(axis=1) + tolerance
    for first in range(0, len(points), 500):               # par paquets, pour la mémoire
        block = points[first:first + 500]
        i, k = np.nonzero((block[:, :1] >= low[:, 0]) & (block[:, :1] <= high[:, 0]))
        inside = (block[i, 1] >= low[k, 1]) & (block[i, 1] <= high[k, 1])
        i, k = i[inside], k[inside]
        for start in range(0, len(i), 50_000):
            rows, which = i[start:start + 50_000] + first, k[start:start + 50_000]
            near, targets, every = curves[which], points[rows][:, None], np.arange(len(rows))

            def closest(t):
                return t[every, ((_curve_points(near, t) - targets) ** 2).sum(axis=2).argmin(axis=1)]

            step = 1.0 / 32
            t = closest(np.tile(np.arange(33) * step, (len(rows), 1)))
            for _ in range(20):                            # recherche locale autour du meilleur échantillon
                step /= 2.0
                t = closest(np.stack([np.maximum(0.0, t - step), t, np.minimum(1.0, t + step)], axis=1))
            distance2 = ((_curve_points(near, t[:, None]) - targets) ** 2).sum(axis=(1, 2))
            on = distance2 <= tolerance * tolerance
            for row, curve, value in zip(rows[on].tolist(), which[on].tolist(), t[on].tolist()):
                found[row][curve] = value
    return found


def restore_curves(subpaths, curves, tolerance=0.02):
    """Rend leurs courbes aux `subpaths` aplatis (résultat d'une opération booléenne de Qt, en petites
    droites) : une suite de nœuds posés sur une même courbe de `curves` [(p0, c1, c2, p3)…], dans un sens, est
    remplacée par la portion de cette courbe. `tolerance` : écart admis (mm) d'un nœud à la courbe (les
    points de croisement calculés par Qt sont sur les petites droites, pas tout à fait sur la courbe)."""
    if not curves:
        return subpaths
    all_hits = iter(_curves_through([(node.x, node.y) for sub in subpaths for node in sub.nodes], curves, tolerance))
    for sub in subpaths:
        nodes = sub.nodes
        n = len(nodes)
        hits = [next(all_hits) for _ in nodes]
        if n < 2:
            continue
        kept = [Node(nodes[0].x, nodes[0].y, nodes[0].handle_in, nodes[0].handle_out)]
        i, last = 0, n if sub.closed else n - 1          # segments i -> i + 1
        while i < last:
            j = (i + 1) % n
            common = [k for k in hits[i] if k in hits[j] and abs(hits[i][k] - hits[j][k]) > _EPS]
            if not common:
                kept.append(Node(nodes[j].x, nodes[j].y))
                i += 1
                continue
            k = common[0]
            direction = hits[j][k] > hits[i][k]
            end = i + 1                                   # la portion s'étend tant que t avance dans le même sens
            while end < last:
                b = (end + 1) % n
                t_a, t_b = hits[end % n].get(k), hits[b].get(k)
                if t_a is None or t_b is None or (t_b > t_a) != direction or abs(t_b - t_a) <= _EPS:
                    break
                end += 1
            _p0, c1, c2, _p3 = sub_curve(curves[k], hits[i][k], hits[end % n][k])
            kept[-1].handle_out = c1
            target = nodes[end % n]
            kept.append(Node(target.x, target.y, handle_in=c2))
            i = end
        if sub.closed and len(kept) > 1:                  # le dernier nœud ajouté est le premier, refait le tour
            kept[0].handle_in = kept.pop().handle_in
        sub.nodes = kept
    return subpaths


def move_node(sub, i, x, y):
    """Déplace le nœud i ; ses poignées le suivent. Lui et ses voisins en lissage automatique se relissent."""
    node = sub.nodes[i]
    dx, dy = x - node.x, y - node.y
    node.x, node.y = x, y
    if node.handle_in is not None:
        node.handle_in = (node.handle_in[0] + dx, node.handle_in[1] + dy)
    if node.handle_out is not None:
        node.handle_out = (node.handle_out[0] + dx, node.handle_out[1] + dy)
    n = len(sub.nodes)
    for j in {(i - 1) % n, i, (i + 1) % n}:
        if sub.nodes[j].kind == "auto":
            _auto_smooth(sub, j)


def delete_node(sub, i):
    """Retire le nœud i en gardant la forme, comme Inkscape : la courbe qui passait par lui est remplacée par
    une seule courbe ajustée au plus près (même départ et même arrivée, mêmes tangentes aux deux voisins). Un
    tracé fermé de moins de trois nœuds s'ouvre, et un tracé de moins de deux nœuds n'a plus de raison d'être :
    renvoie False dans ce cas."""
    n = len(sub.nodes)
    interior = sub.closed or 0 < i < n - 1
    if interior and n > 2:
        before, after = sub.segment((i - 1) % n), sub.segment(i)
        if before[1] is not None or after[1] is not None:
            points = [point_at(before, k / 12) for k in range(12)] + [point_at(after, k / 12) for k in range(13)]
            prev, nxt = sub.nodes[(i - 1) % n], sub.nodes[(i + 1) % n]
            t1 = _unit(_sub(before[1], before[0]) if before[1] is not None else _sub(before[3], before[0]))
            t2 = _unit(_sub(after[2], after[3]) if after[2] is not None else _sub(after[0], after[3]))
            c1, c2 = fit_cubic(points, t1, t2)
            prev.handle_out, nxt.handle_in = c1, c2
    del sub.nodes[i]
    if sub.closed and len(sub.nodes) < 3:
        sub.closed = False
    return len(sub.nodes) >= 2


def slide_sides(sub, chosen):
    """{nœud: côtés} où chaque nœud de `chosen` peut glisser le long du tracé : "prev" et "next" pour un nœud
    seul, le seul côté extérieur pour les bouts d'une suite de nœuds choisis (un segment glisse ainsi entre ses
    deux voisins), aucun pour ceux du milieu."""
    n = len(sub.nodes)
    sides = {}
    for i in chosen:
        before, after = sub.neighbours(i)
        sides[i] = tuple(side for side, node, j in (("prev", before, (i - 1) % n), ("next", after, (i + 1) % n))
                         if node is not None and j not in chosen)
    return sides


def slide_node(sub, i, side, t):
    """Le nœud i avance de la part t (0 à 1) du segment de son côté `side` ("prev" ou "next"), sur le segment
    lui-même. Un nœud doux garde au mieux la forme de la courbe ; un coin se déplace avec son angle. L'indice du
    nœud ne change pas."""
    if t <= 0:
        return
    closed, old, n = sub.closed, sub.nodes[i], len(sub.nodes)
    end = not closed and i in (0, n - 1)
    if side == "next":
        new, gone = sub.nodes[split_segment(sub, i, t)], i
    else:
        new, gone = sub.nodes[split_segment(sub, (i - 1) % n, 1.0 - t)], i + 1 if i else 0
    far = "handle_in" if side == "next" else "handle_out"
    if end or old.kind == "cusp":
        handle = None if end else getattr(old, far)
        setattr(new, far, None if handle is None else (handle[0] + new.x - old.x, handle[1] + new.y - old.y))
        new.kind = "cusp"
        del sub.nodes[gone]
    else:
        new.kind = "smooth"
        delete_node(sub, gone)
        sub.closed = closed                       # delete_node ouvre un contour de deux nœuds
    if side == "prev" and i == 0:
        sub.nodes.insert(0, sub.nodes.pop())      # posé sur le dernier segment : il reste le départ


def delete_segments(sub, indices):
    """Sous-tracés qui restent quand on retire de `sub` les segments `indices` (segment i : du nœud i au
    suivant) : un contour fermé s'ouvre là, un tracé ouvert s'y coupe en morceaux. Un morceau réduit à un seul
    nœud disparaît, et les poignées tournées vers un segment retiré aussi."""
    n = len(sub.nodes)
    removed = {i for i in indices if 0 <= i < sub.segment_count()}
    if not removed:
        return [sub]
    order = list(range(n))
    if sub.closed:          # on part juste après un segment retiré : le contour se lit alors comme un tracé ouvert
        first = min(removed)
        order = [(first + 1 + k) % n for k in range(n)]
    pieces, current = [], []
    for k, i in enumerate(order):
        current.append(i)
        if k == n - 1 or i in removed:
            pieces.append(current)
            current = []
    result = []
    for piece in pieces:
        if len(piece) < 2:
            continue
        nodes = [replace(sub.nodes[i]) for i in piece]
        nodes[0].handle_in = None
        nodes[-1].handle_out = None
        result.append(Subpath(nodes, closed=False))
    return result


def _sub(p, q):
    return p[0] - q[0], p[1] - q[1]


def _unit(v):
    length = math.hypot(*v)
    return (0.0, 0.0) if length < _EPS else (v[0] / length, v[1] / length)


def fit_cubic(points, t1, t2, iterations=10):
    """Poignées (c1, c2) de la cubique qui part de points[0] dans la direction t1, arrive à points[-1] depuis
    la direction t2 (vecteur unitaire vers l'intérieur de la courbe) et passe au plus près des autres points :
    moindres carrés sur la longueur des deux poignées (méthode de Schneider), puis recalage des paramètres. Le
    recalage peut s'éloigner quand une seule courbe ne peut pas suivre les points : la meilleure est gardée."""
    p0, p3 = points[0], points[-1]
    chord = math.hypot(*_sub(p3, p0))
    lengths = [0.0]
    for a, b in zip(points, points[1:]):
        lengths.append(lengths[-1] + math.hypot(*_sub(b, a)))
    total = lengths[-1] or 1.0
    params = [length / total for length in lengths]

    def handles(a1, a2):
        return (p0[0] + t1[0] * a1, p0[1] + t1[1] * a1), (p3[0] + t2[0] * a2, p3[1] + t2[1] * a2)

    best = handles(chord / 3.0, chord / 3.0)
    best_error = sum(nearest_t((p0, *best, p3), px, py)[1] for px, py in points)
    for _ in range(iterations):
        c11 = c12 = c22 = x1 = x2 = 0.0
        for (px, py), u in zip(points, params):
            b0, b1, b2, b3 = (1 - u) ** 3, 3 * u * (1 - u) ** 2, 3 * u * u * (1 - u), u ** 3
            a_1, a_2 = (t1[0] * b1, t1[1] * b1), (t2[0] * b2, t2[1] * b2)
            rx = px - (b0 + b1) * p0[0] - (b2 + b3) * p3[0]
            ry = py - (b0 + b1) * p0[1] - (b2 + b3) * p3[1]
            c11 += a_1[0] * a_1[0] + a_1[1] * a_1[1]
            c12 += a_1[0] * a_2[0] + a_1[1] * a_2[1]
            c22 += a_2[0] * a_2[0] + a_2[1] * a_2[1]
            x1 += a_1[0] * rx + a_1[1] * ry
            x2 += a_2[0] * rx + a_2[1] * ry
        det = c11 * c22 - c12 * c12
        if abs(det) < _EPS:
            break
        a1, a2 = (x1 * c22 - x2 * c12) / det, (c11 * x2 - c12 * x1) / det
        if a1 <= _EPS or a2 <= _EPS:                     # ajustement dégénéré : on garde la meilleure
            break
        candidate = handles(a1, a2)
        fits = [nearest_t((p0, *candidate, p3), px, py) for px, py in points]
        error = sum(d for _t, d in fits)
        if error < best_error:
            best, best_error = candidate, error
        params = [t for t, _d in fits]
    return best


# -- types de nœud et poignées ------------------------------------------------------------------------------

def _tangents(sub, i):
    """Directions (vers le nœud précédent, vers le suivant) au nœud i : sa poignée, sinon le voisin (droite)."""
    node = sub.nodes[i]
    prev, nxt = sub.neighbours(i)
    back = node.handle_in or ((prev.x, prev.y) if prev else None)
    ahead = node.handle_out or ((nxt.x, nxt.y) if nxt else None)
    return (None if back is None else _sub(back, (node.x, node.y)),
            None if ahead is None else _sub(ahead, (node.x, node.y)))


def infer_kinds(sub, tolerance=1e-3):
    """Type de chaque nœud d'après sa forme : doux si ses deux tangentes sont opposées (et qu'il a au moins une
    poignée), symétrique si en plus ses deux poignées ont la même longueur, dur sinon."""
    for i, node in enumerate(sub.nodes):
        node.kind = "cusp"
        back, ahead = _tangents(sub, i)
        if back is None or ahead is None or (node.handle_in is None and node.handle_out is None):
            continue
        u, v = _unit(back), _unit(ahead)
        if abs(u[0] * v[1] - u[1] * v[0]) < tolerance and u[0] * v[0] + u[1] * v[1] < 0:
            node.kind = "smooth"
            if node.handle_in and node.handle_out and abs(math.hypot(*back) - math.hypot(*ahead)) < tolerance * (
                    1.0 + math.hypot(*back)):
                node.kind = "symmetric"


def set_kind(sub, i, kind):
    """Change le type du nœud i. Doux ou symétrique : ses poignées sont alignées (direction moyenne, longueurs
    gardées, ou leur moyenne en symétrique) ; une poignée absente est créée au tiers du segment, qui devient
    une courbe, comme dans Inkscape."""
    node = sub.nodes[i]
    node.kind = kind
    if kind == "auto":
        _auto_smooth(sub, i)
        return
    if kind == "cusp":
        return
    prev, nxt = sub.neighbours(i)
    here = (node.x, node.y)
    back, ahead = _tangents(sub, i)
    if back is None and ahead is None:
        return
    if back is None or ahead is None:
        direction = _unit(ahead) if back is None else _unit(_sub(here, _add(here, back)))
    else:
        u, v = _unit(back), _unit(ahead)
        direction = _unit((v[0] - u[0], v[1] - u[1]))
    length_in = (math.hypot(*_sub(node.handle_in, here)) if node.handle_in
                 else math.hypot(*_sub((prev.x, prev.y), here)) / 3.0 if prev else 0.0)
    length_out = (math.hypot(*_sub(node.handle_out, here)) if node.handle_out
                  else math.hypot(*_sub((nxt.x, nxt.y), here)) / 3.0 if nxt else 0.0)
    if kind == "symmetric" and prev and nxt:
        length_in = length_out = (length_in + length_out) / 2.0
    if prev:
        node.handle_in = (here[0] - direction[0] * length_in, here[1] - direction[1] * length_in)
    if nxt:
        node.handle_out = (here[0] + direction[0] * length_out, here[1] + direction[1] * length_out)


def _auto_smooth(sub, i):
    """Lissage automatique d'Inkscape : poignées alignées sur la bissectrice des directions des voisins, chacune
    au tiers de la distance à son voisin (les poignées actuelles sont ignorées)."""
    node = sub.nodes[i]
    here = (node.x, node.y)
    prev, nxt = sub.neighbours(i)
    to_prev = _sub((prev.x, prev.y), here) if prev else None
    to_next = _sub((nxt.x, nxt.y), here) if nxt else None
    if to_prev and to_next:
        u, v = _unit(to_prev), _unit(to_next)
        direction = _unit((v[0] - u[0], v[1] - u[1]))
    elif to_prev or to_next:
        direction = _unit(to_next) if to_next else _unit((-to_prev[0], -to_prev[1]))
    else:
        return
    if to_prev:
        length = math.hypot(*to_prev) / 3.0
        node.handle_in = (here[0] - direction[0] * length, here[1] - direction[1] * length)
    if to_next:
        length = math.hypot(*to_next) / 3.0
        node.handle_out = (here[0] + direction[0] * length, here[1] + direction[1] * length)


def _add(p, v):
    return p[0] + v[0], p[1] + v[1]


def move_handle(sub, i, side, x, y):
    """Place la poignée `side` ("in" ou "out") du nœud i en (x, y). Nœud doux : l'autre poignée reste alignée
    (sa longueur gardée) ; symétrique : elle est son reflet. Dur : elle ne bouge pas. Un nœud en lissage
    automatique devient doux."""
    node = sub.nodes[i]
    if node.kind == "auto":
        node.kind = "smooth"                 # tirée à la main, comme dans Inkscape
    setattr(node, f"handle_{side}", (x, y))
    other = "out" if side == "in" else "in"
    if node.kind == "cusp" or getattr(node, f"handle_{other}") is None:
        return
    v = (x - node.x, y - node.y)
    length = math.hypot(*v)
    if length < _EPS:
        return
    if node.kind == "smooth":
        keep = math.hypot(*_sub(getattr(node, f"handle_{other}"), (node.x, node.y)))
        v = (v[0] / length * keep, v[1] / length * keep)
    setattr(node, f"handle_{other}", (node.x - v[0], node.y - v[1]))


def drawn_subpath(points, smooth):
    """Sous-tracé ouvert qui passe par `points` [(x, y)…] : droites, ou courbe lissée (`smooth`, nœuds en lissage
    automatique) comme le tracent les outils Courbe et Trait de l'éditeur."""
    sub = Subpath([Node(x, y) for x, y in points])
    for i in range(len(sub.nodes)) if smooth else ():
        set_kind(sub, i, "auto")
    return sub


def can_close(sub):
    """Le sous-tracé ouvert peut-il être fermé ? Il faut 3 nœuds, ou 2 reliés par une courbe."""
    n = len(sub.nodes)
    return not sub.closed and (n >= 3 or n == 2 and sub.segment(0)[1] is not None)


def close_subpaths(subpaths):
    """Ferme les sous-tracés ouverts (le dernier nœud est relié au premier) ; renvoie vrai si l'un l'a été. Une
    courbe se ferme en courbe : ses deux bouts passent en lissage automatique ; un tracé droit, par une droite."""
    closed = False
    for sub in subpaths:
        if not can_close(sub):
            continue
        sub.closed = closed = True
        for i in (0, len(sub.nodes) - 1):
            node = sub.nodes[i]
            if node.handle_in is not None or node.handle_out is not None:
                set_kind(sub, i, "auto")
    return closed


def set_segment(sub, i, curve):
    """Le segment qui part du nœud i devient une droite (`curve` faux : poignées retirées) ou une courbe
    (poignées au tiers de la droite, la forme ne change pas encore)."""
    a, b = sub.nodes[i], sub.nodes[(i + 1) % len(sub.nodes)]
    if not curve:
        a.handle_out = b.handle_in = None
    elif a.handle_out is None and b.handle_in is None:
        a.handle_out = (a.x + (b.x - a.x) / 3.0, a.y + (b.y - a.y) / 3.0)
        b.handle_in = (b.x - (b.x - a.x) / 3.0, b.y - (b.y - a.y) / 3.0)


# -- sauvegarde (projet JSON) ----------------------------------------------------------------------------

def to_data(subpaths):
    """[{"closed": bool, "nodes": [[x, y, in, out], …]}, …], in et out valant [x, y] ou None."""
    def handle(h):
        return None if h is None else [h[0], h[1]]
    return [{"closed": sub.closed, "nodes": [[n.x, n.y, handle(n.handle_in), handle(n.handle_out)]
                                             for n in sub.nodes]} for sub in subpaths]


def from_data(data):
    """Sous-tracés reconstruits depuis les données enregistrées."""
    def handle(h):
        return None if h is None else (float(h[0]), float(h[1]))
    return [Subpath([Node(float(x), float(y), handle(h_in), handle(h_out)) for x, y, h_in, h_out in sub["nodes"]],
                    bool(sub.get("closed")))
            for sub in data]


# -- arcs tangents (outil Trait, touche A) -------------------------------------------------------------------

def tangent_arc(p0, direction, p1):
    """Arc de cercle qui part de `p0` tangent à `direction` et arrive en `p1` : [(c1, c2, fin)] en courbes de
    Bézier cubiques (une par quart de tour au plus), et la direction d'arrivée. Une droite (aucune courbe) si
    `p1` est dans le prolongement de `direction`."""
    tx, ty = _unit(direction)
    cx, cy = p1[0] - p0[0], p1[1] - p0[1]
    chord = math.hypot(cx, cy)
    phi = math.atan2(tx * cy - ty * cx, tx * cx + ty * cy)       # angle de la tangente à la corde
    if chord < _EPS or abs(math.sin(phi)) < 1e-6 or abs(phi) > math.pi - 1e-3:
        return [], (cx, cy)
    radius = chord / (2 * abs(math.sin(phi)))
    side = 1.0 if phi > 0 else -1.0
    center = (p0[0] - side * ty * radius, p0[1] + side * tx * radius)
    sweep = 2 * phi
    pieces = max(1, math.ceil(abs(sweep) / (math.pi / 2)))
    step = sweep / pieces
    handle = 4.0 / 3.0 * math.tan(abs(step) / 4) * radius
    start = math.atan2(p0[1] - center[1], p0[0] - center[0])
    out = []
    for k in range(pieces):
        a0, a1 = start + k * step, start + (k + 1) * step
        q0 = (center[0] + radius * math.cos(a0), center[1] + radius * math.sin(a0))
        q1 = (center[0] + radius * math.cos(a1), center[1] + radius * math.sin(a1))
        if k == pieces - 1:
            q1 = (p1[0], p1[1])
        t0 = (-math.sin(a0) * side, math.cos(a0) * side)
        t1 = (-math.sin(a1) * side, math.cos(a1) * side)
        out.append(((q0[0] + t0[0] * handle, q0[1] + t0[1] * handle),
                     (q1[0] - t1[0] * handle, q1[1] - t1[1] * handle), q1))
    end_angle = start + sweep
    return out, (-math.sin(end_angle) * side, math.cos(end_angle) * side)


def polyline_with_arcs(points, arcs):
    """Sous-tracé ouvert par `points` [(x, y)…] : droites, sauf les segments d'arrivée aux indices `arcs`, qui
    sont des arcs tangents au segment précédent (le premier segment reste droit : il n'a pas de tangente)."""
    sub = Subpath([Node(*points[0])] if points else [])
    direction = None
    for i in range(1, len(points)):
        p0, p1 = points[i - 1], points[i]
        pieces, end_direction = tangent_arc(p0, direction, p1) if i in arcs and direction else ([], None)
        if not pieces:
            sub.nodes.append(Node(*p1))
            direction = (p1[0] - p0[0], p1[1] - p0[1])
            continue
        for c1, c2, end in pieces:
            sub.nodes[-1].handle_out = c1
            sub.nodes.append(Node(end[0], end[1], handle_in=c2))
        direction = end_direction
    return sub
