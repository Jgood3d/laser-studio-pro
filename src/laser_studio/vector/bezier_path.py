"""Conversion between the nodes of a path (vector/bezier_nodes.py, pure computation) and the QPainterPath that the
canvas draws and the project saves. Curves remain curves, in both directions.
"""
from PyQt6.QtGui import QPainterPath

from laser_studio.vector.bezier_nodes import Node, Subpath, infer_kinds

_SAME_POINT = 1e-9


def path_to_subpaths(path, kinds=True):
    """Nodes (vector/bezier_nodes.py) of a QPainterPath, curves included: a curve keeps its handles instead of being
    cut into small straight lines. A subpath coming back to its start is closed. `kinds`: deduce the type of the
    nodes (useless for saving, it is not kept).

    Args:
        path: the `QPainterPath`.
        kinds: deduce the node types.

    Returns:
        The `Subpath` list.
    """
    subpaths = []
    i, count = 0, path.elementCount()
    while i < count:
        el = path.elementAt(i)
        if el.type == QPainterPath.ElementType.MoveToElement or not subpaths:
            subpaths.append(Subpath([Node(el.x, el.y)]))
            i += 1
        elif el.type == QPainterPath.ElementType.CurveToElement and i + 2 < count:
            c2, end = path.elementAt(i + 1), path.elementAt(i + 2)
            subpaths[-1].nodes[-1].handle_out = (el.x, el.y)
            subpaths[-1].nodes.append(Node(end.x, end.y, handle_in=(c2.x, c2.y)))
            i += 3
        else:                                   # LineTo (or isolated CurveToData: treated as a line)
            subpaths[-1].nodes.append(Node(el.x, el.y))
            i += 1
    for sub in subpaths:
        first, last = sub.nodes[0], sub.nodes[-1]
        if len(sub.nodes) > 2 and abs(first.x - last.x) < _SAME_POINT and abs(first.y - last.y) < _SAME_POINT:
            first.handle_in = last.handle_in
            sub.nodes.pop()
            sub.closed = True
    subpaths = [sub for sub in subpaths if len(sub.nodes) >= 2]
    for sub in subpaths if kinds else ():
        infer_kinds(sub)
    return subpaths


def subpaths_to_path(subpaths):
    """QPainterPath of the subpaths.

    Args:
        subpaths: `Subpath` list.

    Returns:
        The `QPainterPath`.
    """
    path = QPainterPath()
    for sub in subpaths:
        if len(sub.nodes) < 2:
            continue
        path.moveTo(sub.nodes[0].x, sub.nodes[0].y)
        for i in range(sub.segment_count()):
            _p0, c1, c2, p3 = sub.segment(i)
            if c1 is None:
                path.lineTo(*p3)
            else:
                path.cubicTo(*c1, *c2, *p3)
        if sub.closed:
            path.closeSubpath()
    return path
