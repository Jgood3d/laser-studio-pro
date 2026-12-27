"""Lead in and lead out arcs of cuts, without Qt.

The laser switching on right on the contour leaves a mark: a deeper dot (the piercing), sometimes a burn or an
offset where the head starts and stops. So that this mark falls in the scrap and not on the edge of the part, the
laser switches on beside the contour, on the scrap, and joins the starting point through a quarter circle TANGENT
to the path (arc lead in); once the contour is closed, it leaves the same way towards the scrap (arc lead out)
before switching off.

The scrap is:
  * outside an outer contour (a part);
  * inside a hole.
Same rule as for kerf and tabs: even or odd nesting depth (`order.nesting_depths`).

An arc is only placed if it has room: it must neither cross a contour nor touch the material of a neighbouring
part. Otherwise its radius is reduced (half, quarter), then the contour is cut without arc and counted
separately, so that the caller reports it. An open path (line, slit) has no "scrap" side: it is left as is.
"""
import math

import numpy as np

from laser_studio.vector.kerf import signed_area
from laser_studio.vector.order import nesting_depths
from laser_studio.vector.contour import closed_points, is_closed, restart_mid_longest_edge

# Trial radii, as fractions of the requested radius, and smallest radius placed (mm): below it, the arc is no
# longer useful and the contour is cut without arc.
RADIUS_FRACTIONS = (1.0, 0.5, 0.25)
MIN_RADIUS_MM = 0.2

# Points of a quarter circle (not counting the start point of the contour).
ARC_STEPS = 6

_EPS = 1e-9


def _edges(closed_polys):
    """Sides (x0, y0, x1, y1) of all the closed contours, as numpy arrays; None if there are none."""
    chunks = []
    for poly in closed_polys:
        pts = np.asarray(closed_points(poly), dtype=float)
        if len(pts) >= 2:
            chunks.append(np.hstack([pts[:-1], pts[1:]]))
    if not chunks:
        return None
    e = np.vstack(chunks)
    return e[:, 0], e[:, 1], e[:, 2], e[:, 3]


def _on_material(x, y, edges):
    """True if (x, y) is on material: contained in an odd number of closed contours (even-odd rule, like filling).
    Ray cast towards +x over all the sides.

    Args:
        x: X in mm.
        y: Y in mm.
        edges: sides of the contours (see `_edges`), or None.

    Returns:
        True on material.
    """
    if edges is None:
        return False
    x0, y0, x1, y1 = edges
    straddles = (y0 > y) != (y1 > y)
    dy = np.where(straddles, y1 - y0, 1.0)
    x_cross = x0 + (y - y0) * (x1 - x0) / dy
    return int(np.count_nonzero(straddles & (x < x_cross))) % 2 == 1


def _crosses(points, edges):
    """True if the broken line `points` properly cuts one of the sides (a mere contact in one point, like the
    arrival of the arc on the contour, is not a crossing).

    Args:
        points: (x, y) broken line.
        edges: sides of the contours, or None.

    Returns:
        True if it crosses a side.
    """
    if edges is None:
        return False
    ex0, ey0, ex1, ey1 = edges
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        d1 = (bx - ax) * (ey0 - ay) - (by - ay) * (ex0 - ax)
        d2 = (bx - ax) * (ey1 - ay) - (by - ay) * (ex1 - ax)
        d3 = (ex1 - ex0) * (ay - ey0) - (ey1 - ey0) * (ax - ex0)
        d4 = (ex1 - ex0) * (by - ey0) - (ey1 - ey0) * (bx - ex0)
        if np.any((d1 * d2 < 0) & (d3 * d4 < 0)):
            return True
    return False


def _arc(p0, tangent, waste_dir, radius, theta_from, theta_to):
    """Points of the quarter circle tangent to `tangent` at `p0`, on the `waste_dir` side (unit vectors), from angle
    theta_from to theta_to. The circle is centred at `radius` from `p0`, towards the scrap; at theta = 0 we are
    at `p0` and move in the `tangent` direction.

    Args:
        p0: point of tangency.
        tangent: unit tangent.
        waste_dir: unit vector towards the scrap.
        radius: radius in mm.
        theta_from: start angle.
        theta_to: end angle.

    Returns:
        The points.
    """
    cx, cy = p0[0] + radius * waste_dir[0], p0[1] + radius * waste_dir[1]
    out = []
    for k in range(ARC_STEPS + 1):
        theta = theta_from + (theta_to - theta_from) * k / ARC_STEPS
        c, s = math.cos(theta), math.sin(theta)
        out.append((cx - c * radius * waste_dir[0] + s * radius * tangent[0],
                    cy - c * radius * waste_dir[1] + s * radius * tangent[1]))
    return out


def _try_lead(pts, depth, radius, edges):
    """Lead in arc + contour + lead out arc for the closed contour `pts` as it was started, or None."""
    orient = 1.0 if signed_area(pts[:-1]) > 0 else -1.0
    p0 = pts[0]
    dx, dy = pts[1][0] - p0[0], pts[1][1] - p0[1]
    length = math.hypot(dx, dy)
    if length < _EPS:
        return None
    tangent = (dx / length, dy / length)
    # Left normal of the travel direction; the offcut is to the right of an outer counterclockwise contour.
    left = (-tangent[1], tangent[0])
    waste_side = -orient if depth % 2 == 0 else orient
    waste_dir = (waste_side * left[0], waste_side * left[1])

    for fraction in RADIUS_FRACTIONS:
        r = radius * fraction
        if r < MIN_RADIUS_MM:
            break
        lead_in = _arc(p0, tangent, waste_dir, r, -math.pi / 2, 0.0)
        lead_out = _arc(p0, tangent, waste_dir, r, 0.0, math.pi / 2)
        free = all(not _on_material(x, y, edges) for x, y in lead_in[:-1] + lead_out[1:])
        if free and not _crosses(lead_in, edges) and not _crosses(lead_out, edges):
            return lead_in[:-1] + pts + lead_out[1:]
    return None


def lead_path(poly, depth, radius, edges):
    """Closed contour `poly` preceded by its lead in arc and followed by its lead out arc, or None if the arc has no
    room (even reduced). The contour keeps its starting point; if there is no room there (corner of a hole, start
    too close to a neighbouring part), it is restarted from the middle of its longest side. `depth`: nesting
    depth of the contour; `edges`: sides of all the contours of the layer (see `_edges`).

    Args:
        poly: closed contour.
        depth: its nesting depth.
        radius: arc radius in mm.
        edges: sides of the contours of the layer.

    Returns:
        The path with arcs, or None.
    """
    pts = closed_points(poly)
    if len(pts) < 4:
        return None
    led = _try_lead(pts, depth, radius, edges)
    if led is None:
        led = _try_lead(restart_mid_longest_edge(pts), depth, radius, edges)
    return led


def lead_context(reference):
    """Nesting depths and sides of the closed contours of `reference`: computed only once when `add_leads` is called
    several times (once per pass) on the same contours.

    Args:
        reference: contours of the layer.

    Returns:
        (depth by contour id, sides).
    """
    closed_ref = [p for p in reference if is_closed(p)]
    depth_of = {id(p): d for p, d in zip(closed_ref, nesting_depths(closed_ref))}
    return depth_of, _edges(closed_ref)


def add_leads(paths, reference, radius, skip=None, origins=None, context=None):
    """Add the lead in and lead out arcs to the closed contours of `paths`.

    paths     : paths to cut, in order (list of lists of points).
    reference : the contours of the layer before any splitting into sections: they are what define the material
    and the nesting depth of each contour. A path of `paths` is only processed if it is one of them (same
    object), the others (tab sections) stay as they are.
    radius    : requested radius (mm).
    skip      : indices of `paths` to leave without arc.
    origins   : optional, list parallel to `paths`: the contour of `reference` each path comes from. Used when a
    path is the same contour restarted from another point (restart_at): it is no longer "the same object" but
    remains that contour. By default, each path is its own contour.
    context   : optional, result of `lead_context(reference)` if already computed.

    Return (new paths in the same order, number of contours given arcs, number of contours without arc for lack
    of room).

    Args:
        paths: paths to cut, in order.
        reference: contours before splitting.
        radius: radius in mm.
        skip: indices left without arc.
        origins: source contour of each path, or None.
        context: result of `lead_context`, or None.

    Returns:
        (paths, contours with arcs, contours without room).
    """
    if radius <= 0:
        return list(paths), 0, 0
    depth_of, edges = context if context is not None else lead_context(reference)
    result = list(paths)
    done = skipped = 0
    for i, path in enumerate(paths):
        origin = origins[i] if origins is not None else path
        if (skip and skip[i]) or id(origin) not in depth_of:
            continue
        led = lead_path(path, depth_of[id(origin)], radius, edges)
        if led is None:
            skipped += 1
        else:
            result[i] = led
            done += 1
    return result, done, skipped
