"""3D model of flat parts (keychains, Christmas ornaments), without Qt: what is needed to draw the perspective
preview.

The generators give flat closed contours (mm, Y upwards). Here they are made into a plate `thickness` mm thick:

  - `nest_contours` sorts the contours by nesting (like the "even-odd" fill of the laser: a contour in a contour
    is a hole, a contour in a hole is an island);
  - `extrude` derives flat faces from them (top, bottom, one quadrilateral per edge), in the format of
    `view_3d.Face`;
  - the engraving is an overlay placed on the top (`kind = "engrave"`), of the color of burnt material;
  - the 2 layer keychain stacks the letters on the background (`tier` 0 then 1).

The sorting (`visible_faces`) is not that of `view_3d`: a plate is a low and wide part, which the pure painter's
algorithm would scramble (letters glued to the background, walls of a hole below the top). So it is drawn layer
by layer (the lowest first, seen from above), and within a layer the walls from back to front, then the top which
covers what it must hide, then the engraving.
"""
import math

from laser_studio.vector import view_3d
from laser_studio.vector.view_3d import DEFAULT_MATERIAL, Face

DEFAULT_THICKNESS = 3.0
MIN_THICKNESS = 0.5
MAX_THICKNESS = 25.0
SIMPLIFY_MM = 0.03                       # tolérance d'allègement des contours : invisible à l'écran
_ENGRAVE_LIFT = 0.01                     # la gravure flotte à peine au-dessus du dessus (pas de scintillement)
_ENGRAVE_TIER = 100
_LIGHT = tuple(c / math.sqrt(0.45 ** 2 + 0.6 ** 2 + 0.75 ** 2) for c in (-0.45, -0.6, 0.75))   # comme `view_3d`
_MIN_GRAIN_AREA = 60.0                   # mm² : sous cette taille, le veinage ne se verrait pas
_GRAIN_STEP = 2.2

# Gravure : couleur de la matière marquée par le laser (bois brûlé ; acrylique dépoli)
ENGRAVE_COLORS = {
    "plywood": (112, 78, 44),
    "birch": (150, 108, 64),
    "oak": (98, 66, 36),
    "walnut": (62, 38, 24),
    "mdf": (84, 60, 40),
    "acrylic_black": (176, 176, 186),
    "acrylic_clear": (236, 246, 252),
}


class PlateFace(Face):
    """Face of a plate: `tier` = layer (0 = the lowest), `kind` = "body" (material) or "engrave"."""
    __slots__ = ("tier", "kind")

    def __init__(self, points, holes, normal, name, tier=0, kind="body"):
        super().__init__(points, holes, normal, name)
        self.tier, self.kind = tier, kind


def engrave_color(material):
    """Color of the engraving on the `material` material (key of `view_3d.MATERIALS`).

    Args:
        material: material key.

    Returns:
        The color.
    """
    return ENGRAVE_COLORS.get(material, ENGRAVE_COLORS[DEFAULT_MATERIAL])


def clamp_thickness(value):
    """Thickness brought back within the limits of the 3D preview.

    Args:
        value: thickness in mm.

    Returns:
        The bounded thickness.
    """
    return min(max(float(value), MIN_THICKNESS), MAX_THICKNESS)


# ----------------------------------------------------------------------
# Contours : allègement, imbrication
# ----------------------------------------------------------------------
def signed_area(loop):
    """Algebraic area (positive: counterclockwise).

    Args:
        loop: (x, y) points.

    Returns:
        The area.
    """
    return 0.5 * sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(loop, loop[1:] + loop[:1]))


def _rdp(pts, tol):
    """Ramer-Douglas-Peucker of an open chain (without recursion: a letter contour has thousands of points)."""
    n = len(pts)
    keep = [False] * n
    keep[0] = keep[-1] = True
    stack = [(0, n - 1)]
    while stack:
        i, j = stack.pop()
        (ax, ay), (bx, by) = pts[i], pts[j]
        dx, dy = bx - ax, by - ay
        length = math.hypot(dx, dy)
        best, index = -1.0, -1
        for k in range(i + 1, j):
            px, py = pts[k]
            d = math.hypot(px - ax, py - ay) if length < 1e-12 else abs(dx * (py - ay) - dy * (px - ax)) / length
            if d > best:
                best, index = d, k
        if best > tol:
            keep[index] = True
            stack.append((i, index))
            stack.append((index, j))
    return [p for p, k in zip(pts, keep) if k]


def simplify_loop(loop, tol=SIMPLIFY_MM):
    """Closed contour relieved of its nearly aligned points (within `tol` mm); never fewer than 3 points.

    Args:
        loop: (x, y) points.
        tol: allowed deviation in mm.

    Returns:
        The list of points.
    """
    pts = [tuple(p) for p in loop]
    if len(pts) > 1 and pts[0] == pts[-1]:
        pts.pop()
    if len(pts) <= 8:
        return pts
    x0, y0 = pts[0]
    far = max(range(1, len(pts)), key=lambda i: (pts[i][0] - x0) ** 2 + (pts[i][1] - y0) ** 2)
    out = _rdp(pts[:far + 1], tol)[:-1] + _rdp(pts[far:] + [pts[0]], tol)[:-1]
    return out if len(out) >= 3 else pts


def _inside(point, loop):
    """Is the point inside the contour? (ray casting)"""
    x, y = point
    inside = False
    for a, b in zip(loop, loop[1:] + loop[:1]):
        if (a[1] > y) != (b[1] > y) and x < a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1]):
            inside = not inside
    return inside


def nest_contours(contours):
    """[(outer contour, [holes])]: the depth of a contour is the number of contours containing it; even depth =
    material, odd = hole of its smallest container. Islands in a hole (the inside of an "o" cut out of a disc)
    are material again.

    Args:
        contours: lists of points.

    Returns:
        [(outer, [holes]), …].
    """
    loops = [list(c) for c in contours if len(c) >= 3]
    areas = [abs(signed_area(c)) for c in loops]
    boxes = [(min(p[0] for p in c), min(p[1] for p in c), max(p[0] for p in c), max(p[1] for p in c)) for c in loops]
    parent, depth = [], []
    for i, loop in enumerate(loops):
        x, y = loop[0]
        owner, count = -1, 0
        for j, other in enumerate(loops):
            if j == i or areas[j] <= areas[i]:
                continue
            bx0, by0, bx1, by1 = boxes[j]
            if x < bx0 or x > bx1 or y < by0 or y > by1 or not _inside((x, y), other):
                continue
            count += 1
            if owner < 0 or areas[j] < areas[owner]:
                owner = j
        parent.append(owner)
        depth.append(count)
    holes = {i: [] for i in range(len(loops)) if depth[i] % 2 == 0}
    for i, loop in enumerate(loops):
        if depth[i] % 2 == 1 and parent[i] in holes:
            holes[parent[i]].append(loop)
    return [(loops[i], holes[i]) for i in sorted(holes)]


def regions_of(contours, tol=SIMPLIFY_MM):
    """Simplified then nested contours: [(outer, [holes])].

    Args:
        contours: lists of points.
        tol: simplification in mm.

    Returns:
        [(outer, [holes]), …].
    """
    return nest_contours([simplify_loop(c, tol) for c in contours])


# ----------------------------------------------------------------------
# Faces
# ----------------------------------------------------------------------
def extrude(regions, z0, z1, name, tier=0):
    """Faces of the z0..z1 plate: bottom, top (with their holes) and one wall per edge of each contour.

    Args:
        regions: [(outer, [holes])].
        z0: bottom height.
        z1: top height.
        name: part name.
        tier: layer rank.

    Returns:
        The `PlateFace` list.
    """
    faces = []
    for outer, holes in regions:
        for z, sign in ((z0, -1.0), (z1, 1.0)):
            faces.append(PlateFace([(x, y, z) for x, y in outer], [[(x, y, z) for x, y in h] for h in holes],
                                   (0.0, 0.0, sign), name, tier))
        for loop, is_hole in [(outer, False)] + [(h, True) for h in holes]:
            side = 1.0 if signed_area(loop) > 0 else -1.0
            if is_hole:
                side = -side                       # la matière est autour d'un trou : la normale rentre dans le trou
            for a, b in zip(loop, loop[1:] + loop[:1]):
                du, dv = b[0] - a[0], b[1] - a[1]
                length = math.hypot(du, dv)
                if length < 1e-9:
                    continue
                faces.append(PlateFace([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], [],
                                       (side * dv / length, -side * du / length, 0.0), name, tier))
    return faces


def engraving(regions, z, name="engrave"):
    """Engraved overlay placed at height `z` (the top of the part).

    Args:
        regions: [(outer, [holes])].
        z: height of the top.
        name: part name.

    Returns:
        The `PlateFace` list.
    """
    return [PlateFace([(x, y, z + _ENGRAVE_LIFT) for x, y in outer],
                      [[(x, y, z + _ENGRAVE_LIFT) for x, y in h] for h in holes],
                      (0.0, 0.0, 1.0), name, _ENGRAVE_TIER, "engrave")
            for outer, holes in regions]


def plate_faces(cut, engrave=(), thickness=DEFAULT_THICKNESS):
    """Plate cut according to `cut` (outer, holes, islands), engraved according to `engrave`.

    Args:
        cut: cut contours.
        engrave: engraved contours.
        thickness: thickness in mm.

    Returns:
        The `PlateFace` list.
    """
    t = clamp_thickness(thickness)
    faces = extrude(regions_of(cut), 0.0, t, "plate")
    if engrave:
        faces += engraving(regions_of(engrave), t)
    return faces


def keychain_faces(result, thickness=DEFAULT_THICKNESS):
    """Keychain (`keychain_generator.KeychainResult` of ONE first name). Classic: plate engraved with the first
    name. 2 layers: the solid background, and on top the upper plate (same contour, same thickness) whose first
    name is cut right through: the background is seen through the letters. The letters are contours within the
    contour of the plate: the even-odd nesting makes holes of them. Letters to glue: the plate, and the letters
    cut out separately, glued on top (the placement engraving is hidden underneath).

    Args:
        result: `KeychainResult` of one name.
        thickness: thickness in mm.

    Returns:
        The `PlateFace` list.
    """
    t = clamp_thickness(thickness)
    if getattr(result, "glue_letters", False):
        faces = extrude(regions_of(result.base_contours), 0.0, t, "base", 0)
        return faces + extrude(regions_of(result.text_contours), t, 2.0 * t, "letters", 1)
    if getattr(result, "two_layers", False):
        faces = extrude(regions_of(result.base_contours), 0.0, t, "base", 0)
        top = regions_of(list(result.base_contours) + list(result.text_contours))
        return faces + extrude(top, t, 2.0 * t, "top", 1)
    return plate_faces(result.base_contours, result.text_contours, t)


def garland_faces(result, thickness=DEFAULT_THICKNESS):
    """Garland or standing first name (`GarlandResult`): all parts flat, as on the sheet (letters, feet, flat
    bases), each extruded by `thickness`; the vector engraved drawing is placed on top.

    Args:
        result: `GarlandResult`.
        thickness: thickness in mm.

    Returns:
        The `PlateFace` list.
    """
    t = clamp_thickness(thickness)
    faces = []
    for piece in result.pieces:
        if piece.cut:
            faces += plate_faces(piece.cut, piece.engrave, t)
    return faces


def ornament_faces(parts, thickness=DEFAULT_THICKNESS):
    """Christmas ornament (`ornament_region.OrnamentParts`): cut plate, first name and fillet engraved if any.

    Args:
        parts: `OrnamentParts`.
        thickness: thickness in mm.

    Returns:
        The `PlateFace` list.
    """
    return plate_faces(parts.cut, list(parts.name) + list(parts.frame), thickness)


def extent(faces):
    """(centre, radius) of a sphere containing all the faces: the scale does not move when rotating.

    Args:
        faces: `PlateFace` list.

    Returns:
        (centre, radius).
    """
    pts = [q for face in faces for q in face.points]
    if not pts:
        return (0.0, 0.0, 0.0), 1.0
    lo = [min(q[i] for q in pts) for i in range(3)]
    hi = [max(q[i] for q in pts) for i in range(3)]
    centre = tuple((a + b) / 2.0 for a, b in zip(lo, hi))
    return centre, max(max(math.dist(centre, q) for q in pts), 1.0)


# ----------------------------------------------------------------------
# Ordre de dessin
# ----------------------------------------------------------------------
def visible_faces(faces, yaw, pitch):
    """[(face, screen points, screen holes, brightness 0..1)] in drawing order, back faces discarded.

    Top view (pitch >= 0): layer by layer going up; within a layer the walls from back to front (a top covers the
    bottom of the walls of a hole, never the reverse), then the top; the engraving last. Bottom view: the reverse
    (the upper layer is the farthest).

    Args:
        faces: `PlateFace` list.
        yaw: yaw of the view.
        pitch: pitch of the view.

    Returns:
        [(face, points, holes, brightness), …].
    """
    grad = view_3d.view_gradient(yaw, pitch)
    above = pitch >= 0.0
    out = []
    for face in faces:
        if sum(a * b for a, b in zip(face.normal, grad)) >= -1e-9:
            continue
        pts = [view_3d.project_point(q, yaw, pitch) for q in face.points]
        depth = sum(q[2] for q in pts) / len(pts)
        shade = 0.45 + 0.55 * max(0.0, sum(a * b for a, b in zip(face.normal, _LIGHT)))
        holes = [[view_3d.project_point(q, yaw, pitch)[:2] for q in h] for h in face.holes]
        cap = 1 if abs(face.normal[2]) > 0.5 else 0
        out.append(((face.tier if above else -face.tier, cap, -depth), face, [q[:2] for q in pts], holes, shade))
    out.sort(key=lambda item: item[0])
    return [(face, pts, holes, shade) for _key, face, pts, holes, shade in out]


# ----------------------------------------------------------------------
# Veinage du bois
# ----------------------------------------------------------------------
def grain_lines(face, grain):
    """Grain of a top or bottom face: [(3D point, 3D point, opacity 0..255)], lines parallel to X (the wood grain
    follows the length of the sheet), a bit irregular. Nothing for a small face or a plain material.

    Args:
        face: `PlateFace`.
        grain: grain strength, 0 for none.

    Returns:
        [(point, point, opacity), …].
    """
    if grain <= 0.0 or face.kind != "body" or abs(face.normal[2]) < 0.5:
        return []
    xs = [q[0] for q in face.points]
    ys = [q[1] for q in face.points]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    if (x1 - x0) * (y1 - y0) < _MIN_GRAIN_AREA:
        return []
    z = face.points[0][2]
    lines = []
    for i in range(int((y1 - y0) / _GRAIN_STEP) + 1):
        y = y0 + i * _GRAIN_STEP + 0.35 * math.sin(i * 1.7) + 0.2 * math.sin(i * 0.43)
        alpha = int(18 + 30 * grain * (0.5 + 0.5 * math.sin(i * 2.3 + 1.0)))
        lines.append(((x0, y, z), (x1, y, z), alpha))
    return lines
