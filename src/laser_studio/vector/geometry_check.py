"""Contrôle de la géométrie sur le canevas, objet par objet, sans Qt : ce qui gravera mal, montré avant la
génération (vue laser de l'éditeur). Le contrôle du G-Code (vector/path_checks.py, gcode/preflight.py) reste ; ici
chaque problème désigne l'objet en cause, pour le retrouver d'un clic.

    issues = object_issues(entries, bed_w, bed_h)      # [(indice, code)]

`entries` : un dict par objet, dans l'ordre du document — "mode" (mode de son calque), "polylines" (ses contours,
listes de points (x, y) en mm, monde), "box" (xmin, ymin, xmax, ymax).

Codes : "outside" (dépasse du plateau), "open_fill" (tracé ouvert sur un calque de remplissage : il ne sera pas
rempli), "duplicate" (même tracé qu'un objet précédent : coupé deux fois), "crossing" (contours de découpe qui se
croisent : la pièce tombera en morceaux).
"""
from laser_studio.models.layer_modes import MODE_CUT, MODE_FILL
from laser_studio.vector.path_checks import find_duplicates, is_closed

BED_TOL_MM = 0.05
MAX_CROSSING_OBJECTS = 400     # au-delà, pas de recherche des croisements (trop longue)
ISSUE_CODES = ("outside", "open_fill", "duplicate", "crossing")


def _outside(box, bed_w, bed_h):
    return box is not None and (box[0] < -BED_TOL_MM or box[1] < -BED_TOL_MM or box[2] > bed_w + BED_TOL_MM
                                or box[3] > bed_h + BED_TOL_MM)


def _boxes_meet(a, b):
    return a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]


def _proper_cross(p1, p2, p3, p4, eps=1e-6):
    """Vrai si [p1 p2] et [p3 p4] se croisent franchement : ni parallèles (une arête commune n'est pas un
    croisement), ni seulement touchés par un bout (deux pièces jointives)."""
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
    """Vrai si un contour de `lines_a` croise un contour de `lines_b`."""
    for a in lines_a:
        for b in lines_b:
            for p1, p2 in zip(a, a[1:]):
                for p3, p4 in zip(b, b[1:]):
                    if _proper_cross(p1, p2, p3, p4):
                        return True
    return False


def object_issues(entries, bed_w, bed_h):
    """[(indice de l'objet, code)] des problèmes trouvés, dans l'ordre des objets puis de ISSUE_CODES."""
    found = set()
    for i, entry in enumerate(entries):
        if _outside(entry["box"], bed_w, bed_h):
            found.add((i, "outside"))
        if entry["mode"] == MODE_FILL and any(len(p) >= 2 and not is_closed(p) for p in entry["polylines"]):
            found.add((i, "open_fill"))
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
