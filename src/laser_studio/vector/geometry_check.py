"""Checking of the geometry on the canvas, object by object, without Qt: what will engrave badly, shown before
generation (laser view of the editor). The check of the G-Code (vector/path_checks.py, gcode/preflight.py)
remains; here each problem designates the object concerned, to find it in one click.

    issues = object_issues(entries, bed_w, bed_h, spot=0.1)      # [(index, code)]

`entries`: one dict per object, in document order — "mode" (mode of its layer), "polylines" (its contours, lists
of (x, y) points in mm, world), "box" (xmin, ymin, xmax, ymax).

Codes: "outside" (sticks out of the bed), "open_fill" (open path on a fill layer: it will not be filled),
"duplicate" (same path as a previous object: cut twice), "crossing" (cutting contours that cross: the part will
fall into pieces), "too_fine" (detail finer than the laser spot: a stroke to fill thinner than it, or a contour
to cut smaller than twice it, which will only be a burnt dot).
"""
import math

from laser_studio.models.layer_modes import MODE_CUT, MODE_FILL
from laser_studio.vector.path_checks import find_duplicates, is_closed

BED_TOL_MM = 0.05
MAX_CROSSING_OBJECTS = 400     # au-delà, pas de recherche des croisements (trop longue)
ISSUE_CODES = ("outside", "open_fill", "too_fine", "duplicate", "crossing")


def _outside(box, bed_w, bed_h):
    return box is not None and (box[0] < -BED_TOL_MM or box[1] < -BED_TOL_MM or box[2] > bed_w + BED_TOL_MM
                                or box[3] > bed_h + BED_TOL_MM)


def _thickness(poly):
    """Thickness of a closed contour: 2 × area / perimeter (the width of a band, the radius of a disc)."""
    area = sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(poly, poly[1:])) / 2
    perimeter = sum(math.hypot(x2 - x1, y2 - y1) for (x1, y1), (x2, y2) in zip(poly, poly[1:]))
    return 2 * abs(area) / perimeter if perimeter else 0.0


def _too_fine(entry, spot):
    closed = [p for p in entry["polylines"] if len(p) >= 4 and is_closed(p)]
    if entry["mode"] == MODE_FILL:
        return any(_thickness(p) < spot for p in closed)
    if entry["mode"] == MODE_CUT:
        return any(max(max(x for x, _y in p) - min(x for x, _y in p), max(y for _x, y in p) - min(y for _x, y in p))
                   < 2 * spot for p in closed)
    return False


def _boxes_meet(a, b):
    return a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]


def _proper_cross(p1, p2, p3, p4, eps=1e-6):
    """True if [p1 p2] and [p3 p4] cross properly: neither parallel (a common edge is not a crossing), nor only
    touched by an end (two adjoining parts).

    Args:
        p1: start of the first segment.
        p2: its end.
        p3: start of the second segment.
        p4: its end.
        eps: margin at the ends, as a parameter fraction.

    Returns:
        True if they cross.
    """
    d1 = (p2[0] - p1[0], p2[1] - p1[1])
    d2 = (p4[0] - p3[0], p4[1] - p3[1])
    den = d1[0] * d2[1] - d1[1] * d2[0]
    if abs(den) < 1e-12:
        return False
    w = (p3[0] - p1[0], p3[1] - p1[1])
    t = (w[0] * d2[1] - w[1] * d2[0]) / den
    s = (w[0] * d1[1] - w[1] * d1[0]) / den
    return eps < t < 1 - eps and eps < s < 1 - eps


def _lines_cross(lines_a, lines_b):
    """True if a contour of `lines_a` crosses a contour of `lines_b`."""
    for a in lines_a:
        for b in lines_b:
            for p1, p2 in zip(a, a[1:]):
                for p3, p4 in zip(b, b[1:]):
                    if _proper_cross(p1, p2, p3, p4):
                        return True
    return False


def object_issues(entries, bed_w, bed_h, spot=0.0):
    """[(object index, code)] of the problems found, in the order of the objects then of ISSUE_CODES; `spot`: size
    of the laser spot (mm), 0 to not look for details that are too fine.

    Args:
        entries: one dictionary per object (`box`, `mode`, `polylines`…).
        bed_w: bed width in mm.
        bed_h: bed height in mm.
        spot: spot size in mm.

    Returns:
        [(object index, code), …].
    """
    found = set()
    for i, entry in enumerate(entries):
        if _outside(entry["box"], bed_w, bed_h):
            found.add((i, "outside"))
        if entry["mode"] == MODE_FILL and any(len(p) >= 2 and not is_closed(p) for p in entry["polylines"]):
            found.add((i, "open_fill"))
        if spot > 0 and _too_fine(entry, spot):
            found.add((i, "too_fine"))
    # Doublons : un objet dont tous les contours se retrouvent, à l'identique, dans un objet précédent.
    flat, owner = [], []
    for i, entry in enumerate(entries):
        for poly in entry["polylines"]:
            flat.append(poly)
            owner.append(i)
    twins = {}
    for kept, duplicate in find_duplicates(flat):
        if owner[kept] != owner[duplicate]:
            twins.setdefault(owner[duplicate], set()).add(duplicate)
    for i, polys in twins.items():
        if len(polys) == len(entries[i]["polylines"]):
            found.add((i, "duplicate"))
    cut = [i for i, entry in enumerate(entries) if entry["mode"] == MODE_CUT and entry["box"] is not None]
    if len(cut) <= MAX_CROSSING_OBJECTS:
        for pos, i in enumerate(cut):
            for j in cut[pos + 1:]:
                if (j, "duplicate") in found or (i, "duplicate") in found:
                    continue
                if _boxes_meet(entries[i]["box"], entries[j]["box"]) \
                        and _lines_cross(entries[i]["polylines"], entries[j]["polylines"]):
                    found.update({(i, "crossing"), (j, "crossing")})
    return sorted(found, key=lambda issue: (issue[0], ISSUE_CODES.index(issue[1])))
