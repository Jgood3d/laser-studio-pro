"""3D model of the assembled box, without Qt: what is needed to draw a perspective rendering of the preview.

Each panel of the result of `geometry.build_box` is a plate of `thickness` mm: it is placed back into the space
of the box (X width, Y depth, Z height, Y = 0 on the front) and flat faces are derived from it (two wide faces,
one quadrilateral per edge of contour or of hole). The drawing sorts them from back to front (`visible_faces`)
and fills them: painter's algorithm, enough for a preview.

The lid opens: pin hinge (rigid plates turning around the rod), living hinge (the hinge zone bends, constant
length); angle 0 = closed.
"""
import math

from laser_studio.plugin_api import view_3d

from . import geometry as bg

# Communs avec les aperçus des plaques (vector/view_3d.py), gardés sous ces noms pour la fenêtre et les tests.
Face, MATERIALS, DEFAULT_MATERIAL = view_3d.Face, view_3d.MATERIALS, view_3d.DEFAULT_MATERIAL
project_point, view_gradient, visible_faces = view_3d.project_point, view_3d.view_gradient, view_3d.visible_faces

OPENABLE_LIDS = ("hinged", "pinned")
MAX_OPEN_DEG = 110.0
_ZONE_SLICES = 10                       # tranches de la zone courbe de la charnière vivante


# ----------------------------------------------------------------------
# Placement d'un panneau (u, v, f) -> (x, y, z) ; f = 0..1 dans l'épaisseur
# ----------------------------------------------------------------------
def panel_mapping(name, p, result):
    """Function (u, v, f) -> (x, y, z) of the panel `name`, box closed.

    Args:
        name: panel name.
        p: `BoxParams`.
        result: `BoxResult` of these parameters.

    Returns:
        A function (u, v, f) giving (x, y, z) in mm, f going from 0 to 1 through the thickness.

    Raises:
        KeyError: unknown panel name.
    """
    W, D, H = result.outer
    t, cl = p.thickness, p.clearance
    kind = bg.lid_kind(p)
    half = cl / 2.0
    if name == "front":
        return lambda u, v, f: (u, f * t, v)
    if name == "back":
        return lambda u, v, f: (W - u, D - t + f * t, v)
    if name == "left":
        return lambda u, v, f: (f * t, D - u, v)
    if name == "right":
        return lambda u, v, f: (W - t + f * t, u, v)
    if name == "bottom":
        return lambda u, v, f: (W - u, v, f * t)
    if name == "top":
        if kind == "sliding":
            _, front_h = bg.wall_heights(p, H)
            return lambda u, v, f: (half + u, v, front_h + half + f * t)
        return lambda u, v, f: (u, v, H - t + f * t)
    if name == "lip":
        return lambda u, v, f: (t + half + u, t + half + v, H - 2 * t + f * t)
    if name.startswith("hinge"):                        # plaque de charnière à axe : plan YZ
        i, j = (int(x) - 1 for x in name[len("hinge"):].split("_"))
        x0 = bg.pin_hinge_columns(p, W)[i][j][0]
        return lambda u, v, f: (x0 + f * t, u, v)
    if name.startswith("magnet_"):                      # plaques d'aimant : plan XY
        side, number = name[len("magnet_"):].rstrip("0123456789"), int(name[len("magnet_"):].lstrip("lidwa"))
        size, xs = bg.magnet_layout(p, W)
        x0 = xs[number - 1] - size / 2.0
        if side == "lid":
            return lambda u, v, f: (x0 + u, t + half + v, H - 2 * t + f * t)
        return lambda u, v, f: (x0 + u, t + v, H - 3 * t + f * t)
    if name.startswith("foot"):                         # pieds : plaques empilées sous le fond (z < 0)
        i, layer = (int(x) for x in name[len("foot"):].split("_"))
        x0, y0 = bg.foot_origins(p, W, D)[i - 1]
        return lambda u, v, f: (x0 + u, y0 + v, -layer * t + f * t)
    if name.startswith("divider_x"):
        pos = bg.divider_positions(W, int(p.dividers_x), t, p.ratios_x)[int(name[len("divider_x"):]) - 1]
        return lambda u, v, f: (pos + f * t, u, v)
    if name.startswith("divider_y"):
        pos = bg.divider_positions(D, int(p.dividers_y), t, p.ratios_y)[int(name[len("divider_y"):]) - 1]
        return lambda u, v, f: (u, pos + f * t, v)
    raise KeyError(name)


def _is_lid_part(name, p, result):
    """True for a part which follows the lid when it opens."""
    kind = bg.lid_kind(p)
    if name == "top":
        return kind == "pinned"
    if name.startswith("magnet_lid"):
        return kind in OPENABLE_LIDS
    if name.startswith("hinge") and kind == "pinned":
        i, j = (int(x) - 1 for x in name[len("hinge"):].split("_"))
        return not bg.pin_hinge_columns(p, result.outer[0])[i][j][1]
    return False


def _rotation(axis, degrees):
    """Rotation around an axis parallel to X through (y, z) = axis: the front edge of the lid goes up."""
    phi = -math.radians(degrees)
    c, s = math.cos(phi), math.sin(phi)
    ay, az = axis

    def apply(point):
        x, y, z = point
        dy, dz = y - ay, z - az
        return (x, ay + dy * c - dz * s, az + dy * s + dz * c)

    def apply_vec(vec):
        x, dy, dz = vec
        return (x, dy * c - dz * s, dy * s + dz * c)

    return apply, apply_vec


# ----------------------------------------------------------------------
# Charnière vivante : la zone de charnière se courbe (longueur constante)
# ----------------------------------------------------------------------
class LivingHinge:
    """Mean line of the hinge zone, in the (y, z) plane: starts from the top of the back wall, heading +Z, and turns
    forwards (-Y) by (90° - opening) in all.
    """

    def __init__(self, p, result, open_deg):
        W, D, H = result.outer
        self.t = p.thickness
        self.length = p.hinge_length
        self.wall_top = bg.wall_heights(p, H)[1]
        self.y0 = D - self.t / 2.0
        self.bend = math.radians(90.0 - open_deg)            # courbure totale ; 0 = tout droit
        self.start = self.wall_top + self.length             # v du début du couvercle

    def centre(self, s):
        """(y, z, heading) of the point at abscissa s on the mean line (heading: angle of the tangent from +Y).

        Args:
            s: abscissa along the mean line in mm, from the top of the back wall.

        Returns:
            The tuple (y in mm, z in mm, heading in radians).
        """
        psi0 = math.pi / 2.0
        k = self.bend / self.length
        psi = psi0 + k * s
        if abs(k) < 1e-9:
            return self.y0, self.wall_top + s, psi0
        return (self.y0 + (math.sin(psi) - math.sin(psi0)) / k,
                self.wall_top + (math.cos(psi0) - math.cos(psi)) / k, psi)

    def point(self, v, f):
        """(y, z) of the point of the back wall placed at (v, f), for v >= the start of the zone.

        Args:
            v: height on the unfolded back panel in mm.
            f: position through the thickness, 0..1.

        Returns:
            The pair (y, z) in mm.
        """
        t = self.t
        if v <= self.wall_top + 1e-12:
            return self.y0 + (f - 0.5) * t, v
        s = min(v - self.wall_top, self.length)
        y, z, psi = self.centre(s)
        extra = max(0.0, v - self.start)                      # suite à plat : le couvercle
        y += extra * math.cos(psi)
        z += extra * math.sin(psi)
        nx, nz = math.cos(psi - math.pi / 2.0), math.sin(psi - math.pi / 2.0)
        return y + (f - 0.5) * t * nx, z + (f - 0.5) * t * nz

    def lid_transform(self):
        """Rigid motion which brings the reference of the closed lid to its open position.

        Returns:
            The pair of functions (for a point (x, y, z), for a direction vector).
        """
        y_end, z_end, _ = self.centre(self.length)
        y_closed = LivingHinge.__new__(LivingHinge)
        y_closed.__dict__.update(self.__dict__)
        y_closed.bend = math.pi / 2.0
        y_c, z_c, _ = y_closed.centre(self.length)
        phi = self.bend - math.pi / 2.0                       # = -ouverture
        c, s = math.cos(phi), math.sin(phi)
        ty = y_end - (y_c * c - z_c * s)
        tz = z_end - (y_c * s + z_c * c)

        def apply(point):
            x, y, z = point
            return (x, y * c - z * s + ty, y * s + z * c + tz)

        def apply_vec(vec):
            x, dy, dz = vec
            return (x, dy * c - dz * s, dy * s + dz * c)

        return apply, apply_vec


# ----------------------------------------------------------------------
# Géométrie plane
# ----------------------------------------------------------------------
def _clip_loop(loop, v0, v1):
    """Closed contour clipped to v0 <= v <= v1 (Sutherland-Hodgman). May be empty."""
    def clip(points, keep, edge):
        out = []
        for i, cur in enumerate(points):
            prev = points[i - 1]
            a, b = keep(prev), keep(cur)
            if a != b:
                k = (edge - prev[1]) / (cur[1] - prev[1])
                out.append((prev[0] + k * (cur[0] - prev[0]), edge))
            if b:
                out.append(cur)
        return out

    pts = list(loop)
    if v0 > -1e8:
        pts = clip(pts, lambda q: q[1] >= v0 - 1e-12, v0)
    if pts and v1 < 1e8:
        pts = clip(pts, lambda q: q[1] <= v1 + 1e-12, v1)
    return pts if len(pts) >= 3 else []


def _clip_segment(a, b, v0, v1):
    """Segment ab restricted to v0 <= v <= v1, or None."""
    lo, hi = 0.0, 1.0
    dv = b[1] - a[1]
    if abs(dv) < 1e-12:
        return (a, b) if v0 - 1e-9 <= a[1] <= v1 + 1e-9 else None
    for edge, sign in ((v0, 1), (v1, -1)):
        k = (edge - a[1]) / dv
        if sign * dv > 0:
            lo = max(lo, k)
        else:
            hi = min(hi, k)
    if hi - lo < 1e-9:
        return None
    return ((a[0] + lo * (b[0] - a[0]), a[1] + lo * dv), (a[0] + hi * (b[0] - a[0]), a[1] + hi * dv))


def _unit(vec):
    n = math.sqrt(sum(c * c for c in vec))
    return tuple(c / n for c in vec) if n > 1e-12 else (0.0, 0.0, 0.0)


def _faces_of_slice(panel, fn, v0, v1, after, after_vec):
    """Faces of the slice v0..v1 of the panel, placed by `fn` then by the motion `after` (or None)."""
    place = (lambda u, v, f: after(fn(u, v, f))) if after else fn
    loops = [panel.cut] + list(panel.holes)
    faces = []
    clipped = [_clip_loop(loop, v0, v1) for loop in loops]
    if clipped[0]:
        cu = sum(q[0] for q in clipped[0]) / len(clipped[0])
        cv = sum(q[1] for q in clipped[0]) / len(clipped[0])
        a, b = place(cu, cv, 0.0), place(cu, cv, 1.0)
        thick = _unit((b[0] - a[0], b[1] - a[1], b[2] - a[2]))
        holes = [h for h in clipped[1:] if h]
        for f, sign in ((0.0, -1.0), (1.0, 1.0)):
            faces.append(Face([place(u, v, f) for u, v in clipped[0]],
                              [[place(u, v, f) for u, v in h] for h in holes],
                              tuple(sign * c for c in thick), panel.name))
    for loop in loops:                                          # matière à gauche du sens de parcours
        for i, a in enumerate(loop):
            b = loop[(i + 1) % len(loop)]
            seg = _clip_segment(a, b, v0, v1)
            if seg is None:
                continue
            (au, av), (bu, bv) = seg
            du, dv = bu - au, bv - av
            length = math.hypot(du, dv)
            if length < 1e-9:
                continue
            mu, mv = (au + bu) / 2.0, (av + bv) / 2.0
            nu, nv = dv / length, -du / length                  # normale sortante de la matière
            o = place(mu, mv, 0.5)
            p2 = place(mu + 0.05 * nu, mv + 0.05 * nv, 0.5)
            normal = _unit((p2[0] - o[0], p2[1] - o[1], p2[2] - o[2]))
            faces.append(Face([place(au, av, 0.0), place(bu, bv, 0.0), place(bu, bv, 1.0), place(au, av, 1.0)],
                              [], normal, panel.name))
    return faces


# ----------------------------------------------------------------------
# Modèle complet
# ----------------------------------------------------------------------
_GRAIN_STEP = 2.2                       # écart des lignes du veinage (mm)
_MIN_GRAIN_AREA = 60.0                  # mm² : sous cette taille (tranches), le veinage ne se verrait pas


def extent(faces):
    """(centre (x, y, z), radius) of a sphere containing all faces: passed to the view, the scale no longer changes
    when the view is rotated, the lid opened or the box exploded.

    Args:
        faces: faces of the 3D model.

    Returns:
        The pair (centre (x, y, z), radius) in mm; radius 1 at the origin without any face.
    """
    pts = [q for face in faces for q in face.points]
    if not pts:
        return (0.0, 0.0, 0.0), 1.0
    lo = [min(q[i] for q in pts) for i in range(3)]
    hi = [max(q[i] for q in pts) for i in range(3)]
    centre = tuple((a + b) / 2.0 for a, b in zip(lo, hi))
    return centre, max(max(math.dist(centre, q) for q in pts), 1.0)


def grain_lines(face, grain):
    """Grain of a face of the box, for Plate3DView: [(3D point, 3D point, opacity 0..255)], lines parallel to the
    longest side of the face (the wood fibre follows the length of the board), a bit irregular. Nothing for an
    edge or a plain material.

    Args:
        face: face with `points` and `normal`.
        grain: grain strength of the material, 0 or less for none.

    Returns:
        A list of (3D point, 3D point, opacity) segments.
    """
    pts = face.points
    if grain <= 0.0 or len(pts) < 3:
        return []
    a, b = max(zip(pts, pts[1:] + pts[:1]), key=lambda edge: math.dist(*edge))
    along = _unit(tuple(q - p for p, q in zip(a, b)))
    n = _unit(face.normal)
    across = _unit((n[1] * along[2] - n[2] * along[1], n[2] * along[0] - n[0] * along[2],
                    n[0] * along[1] - n[1] * along[0]))
    us = [sum(q[i] * along[i] for i in range(3)) for q in pts]
    ws = [sum(q[i] * across[i] for i in range(3)) for q in pts]
    u0, u1, w0, w1 = min(us), max(us), min(ws), max(ws)
    if (u1 - u0) * (w1 - w0) < _MIN_GRAIN_AREA:
        return []
    depth = sum(pts[0][i] * n[i] for i in range(3))                 # plan de la face

    def point(u, w):
        return tuple(along[i] * u + across[i] * w + n[i] * depth for i in range(3))

    lines = []
    for i in range(int((w1 - w0) / _GRAIN_STEP) + 1):
        w = w0 + i * _GRAIN_STEP + 0.35 * math.sin(i * 1.7) + 0.2 * math.sin(i * 0.43)
        alpha = int(18 + 30 * grain * (0.5 + 0.5 * math.sin(i * 2.3 + 1.0)))
        lines.append((point(u0, w), point(u1, w), alpha))
    return lines


def explode_faces(faces, centre, amount):
    """Move each part `amount` mm away from the centre of the box, along the dominant axis of its position (the
    dividers, which stay in the centre, do not move).

    Args:
        faces: faces of the closed box.
        centre: centre (x, y, z) of the box in mm.
        amount: distance in mm; 0 or less changes nothing.

    Returns:
        The list of faces moved apart.
    """
    if amount <= 0.0:
        return faces
    boxes = {}
    for face in faces:
        for q in face.points:
            b = boxes.setdefault(face.name, [list(q), list(q)])
            for i in range(3):
                b[0][i], b[1][i] = min(b[0][i], q[i]), max(b[1][i], q[i])
    shift = {}
    for name, (lo, hi) in boxes.items():
        off = [(low + h) / 2.0 - c for low, h, c in zip(lo, hi, centre)]
        axis = max(range(3), key=lambda i: abs(off[i]))
        if abs(off[axis]) < 1.0:
            continue
        vec = [0.0, 0.0, 0.0]
        vec[axis] = amount if off[axis] > 0 else -amount
        shift[name] = tuple(vec)
    out = []
    for face in faces:
        d = shift.get(face.name)
        if d is None:
            out.append(face)
            continue
        out.append(Face([tuple(a + b for a, b in zip(q, d)) for q in face.points],
                        [[tuple(a + b for a, b in zip(q, d)) for q in h] for h in face.holes],
                        face.normal, face.name))
    return out


def build_faces(p, result, open_deg=0.0, explode=0.0):
    """All faces of the assembled box; `open_deg` opens the lid (pin or living hinge); `explode` (0..1) spreads the
    parts to see the assembly.

    Args:
        p: `BoxParams`.
        result: `BoxResult` of these parameters.
        open_deg: opening angle of the lid in degrees.
        explode: spread of the parts, 0..1.

    Returns:
        The list of 3D faces.
    """
    faces = _build_closed_or_open(p, result, open_deg)
    if explode > 0.0:
        W, D, H = result.outer
        faces = explode_faces(faces, (W / 2.0, D / 2.0, H / 2.0), min(float(explode), 1.0) * 0.6 * max(W, D, H))
    return faces


def _build_closed_or_open(p, result, open_deg):
    kind = bg.lid_kind(p)
    W, D, H = result.outer
    t = p.thickness
    angle = min(max(float(open_deg), 0.0), MAX_OPEN_DEG) if kind in OPENABLE_LIDS else 0.0
    pin_motion = None
    living = None
    if kind == "pinned":
        pin_motion = _rotation((D - t / 2.0, H - t / 2.0), angle)
    elif kind == "hinged":
        living = LivingHinge(p, result, angle)
    faces = []
    for panel in result.panels:
        name = panel.name
        if living is not None and name == "back":
            faces += _living_back_faces(panel, p, result, living)
            continue
        fn = panel_mapping(name, p, result)
        motion = None
        if _is_lid_part(name, p, result):
            motion = pin_motion if kind == "pinned" else living.lid_transform()
        faces += _faces_of_slice(panel, fn, -1e9, 1e9, motion[0] if motion else None,
                                 motion[1] if motion else None)
    return faces


def _living_back_faces(panel, p, result, living):
    """Back wall of a living hinge: straight wall, curved zone (slices), then lid."""
    W = result.outer[0]
    base = panel_mapping("back", p, result)
    faces = _faces_of_slice(panel, base, -1e9, living.wall_top, None, None)

    def curved(u, v, f):
        y, z = living.point(v, f)
        return (W - u, y, z)

    n = _ZONE_SLICES
    cuts = [living.wall_top + living.length * k / n for k in range(n + 1)]
    for a, b in zip(cuts, cuts[1:]):
        faces += _faces_of_slice(panel, curved, a, b, None, None)
    faces += _faces_of_slice(panel, curved, living.start, 1e9, None, None)
    return faces
