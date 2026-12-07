"""Nœuds d'un tracé, comme dans Inkscape : chaque nœud a son point et, de part et d'autre, une poignée de
courbe (ou aucune). Un segment entre deux nœuds est une droite si aucun des deux n'a de poignée de son côté,
sinon une courbe de Bézier cubique (une poignée absente vaut le point du nœud).

Calcul pur, sans Qt : la conversion depuis et vers un QPainterPath est dans vector/path_ops.py. Coordonnées en
mm, dans le repère local du tracé.
"""
from dataclasses import dataclass, field


@dataclass
class Node:
    x: float
    y: float
    handle_in: tuple | None = None       # poignée vers le nœud précédent
    handle_out: tuple | None = None      # poignée vers le nœud suivant


@dataclass
class Subpath:
    nodes: list = field(default_factory=list)
    closed: bool = False

    def segment_count(self):
        n = len(self.nodes)
        return n if self.closed and n > 1 else max(n - 1, 0)

    def segment(self, i):
        """(p0, c1, c2, p3) du segment qui part du nœud i ; c1 et c2 valent None pour une droite."""
        a, b = self.nodes[i], self.nodes[(i + 1) % len(self.nodes)]
        if a.handle_out is None and b.handle_in is None:
            return (a.x, a.y), None, None, (b.x, b.y)
        return (a.x, a.y), a.handle_out or (a.x, a.y), b.handle_in or (b.x, b.y), (b.x, b.y)


def point_at(segment, t):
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
        node = Node(*_lerp(r0, r1, t), handle_in=r0, handle_out=r1)
        a.handle_out, b.handle_in = q0, q2
    sub.nodes.insert(i + 1, node)
    return i + 1


def move_node(sub, i, x, y):
    """Déplace le nœud i ; ses poignées le suivent."""
    node = sub.nodes[i]
    dx, dy = x - node.x, y - node.y
    node.x, node.y = x, y
    if node.handle_in is not None:
        node.handle_in = (node.handle_in[0] + dx, node.handle_in[1] + dy)
    if node.handle_out is not None:
        node.handle_out = (node.handle_out[0] + dx, node.handle_out[1] + dy)


def delete_node(sub, i):
    """Retire le nœud i ; ses voisins gardent leurs poignées. Un tracé fermé de moins de trois nœuds s'ouvre,
    et un tracé de moins de deux nœuds n'a plus de raison d'être : renvoie False dans ce cas."""
    del sub.nodes[i]
    if sub.closed and len(sub.nodes) < 3:
        sub.closed = False
    return len(sub.nodes) >= 2


# -- sauvegarde (projet JSON) ----------------------------------------------------------------------------

def to_data(subpaths):
    """[{"closed": bool, "nodes": [[x, y, in, out], …]}, …], in et out valant [x, y] ou None."""
    def handle(h):
        return None if h is None else [h[0], h[1]]
    return [{"closed": sub.closed, "nodes": [[n.x, n.y, handle(n.handle_in), handle(n.handle_out)]
                                             for n in sub.nodes]} for sub in subpaths]


def from_data(data):
    def handle(h):
        return None if h is None else (float(h[0]), float(h[1]))
    return [Subpath([Node(float(x), float(y), handle(h_in), handle(h_out)) for x, y, h_in, h_out in sub["nodes"]],
                    bool(sub.get("closed")))
            for sub in data]
