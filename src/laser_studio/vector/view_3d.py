"""3D preview without Qt, common to the box and the plates (keychain, ornaments, coaster, garland): flat faces
(`Face`), materials (`MATERIALS`), projection (`project_point`) and back to front drawing order (`visible_faces`,
painter's algorithm). The model of the box is in the box plugin (model_3d.py), that of the plates in
vector/plate_3d.py.
"""
import math


class Face:
    """Flat polygon in space (`points`, possibly with `holes`), of outward normal `normal`."""
    __slots__ = ("points", "holes", "normal", "name")

    def __init__(self, points, holes, normal, name):
        self.points, self.holes, self.normal, self.name = points, holes, normal, name


# Matériaux : clé -> (couleur RVB, veinage 0..1 : 0 = uni comme l'acrylique)
MATERIALS = {
    "plywood": ((217, 172, 115), 1.0),
    "birch": ((233, 208, 163), 0.7),
    "oak": ((196, 152, 96), 1.0),
    "walnut": ((118, 82, 56), 0.9),
    "mdf": ((166, 130, 94), 0.25),
    "acrylic_black": ((46, 46, 52), 0.0),
    "acrylic_clear": ((176, 214, 232), 0.0),
}
DEFAULT_MATERIAL = "plywood"


# ----------------------------------------------------------------------
# Caméra
# ----------------------------------------------------------------------
def project_point(point, yaw, pitch):
    """(x, y, z) -> (screen x, screen y upwards, depth); depth increases moving away from the observer.

    Args:
        point: (x, y, z).
        yaw: yaw in radians.
        pitch: pitch in radians.

    Returns:
        (screen x, screen y, depth).
    """
    cy, sy = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)
    x, y, z = point
    rx = x * cy - y * sy
    ry = x * sy + y * cy
    return rx, z * cp + ry * sp, ry * cp - z * sp


def view_gradient(yaw, pitch):
    """Gradient of the depth: a face whose normal is opposed to it looks at the observer.

    Args:
        yaw: yaw in radians.
        pitch: pitch in radians.

    Returns:
        The gradient vector.
    """
    return (math.sin(yaw) * math.cos(pitch), math.cos(yaw) * math.cos(pitch), -math.sin(pitch))


_LIGHT = tuple(c / math.sqrt(0.45 ** 2 + 0.6 ** 2 + 0.75 ** 2) for c in (-0.45, -0.6, 0.75))


def visible_faces(faces, yaw, pitch):
    """[(face, screen points, screen holes, brightness 0..1)] from back to front, back faces discarded.

    Args:
        faces: faces of the model.
        yaw: yaw in radians.
        pitch: pitch in radians.

    Returns:
        [(face, points, holes, brightness), …].
    """
    grad = view_gradient(yaw, pitch)
    light = _LIGHT
    small = _small_parts(faces, yaw, pitch)
    out = []
    for face in faces:
        if sum(a * b for a, b in zip(face.normal, grad)) >= -1e-9:
            continue
        pts = [project_point(q, yaw, pitch) for q in face.points]
        depth = sum(q[2] for q in pts) / len(pts)
        if face.name in small:                    # une petite pièce se dessine d'un bloc, à la profondeur de son centre
            depth = small[face.name] + 1e-3 * depth
        shade = 0.45 + 0.55 * max(0.0, sum(a * b for a, b in zip(face.normal, light)))
        holes = [[project_point(q, yaw, pitch)[:2] for q in h] for h in face.holes]
        out.append((depth, face, [q[:2] for q in pts], holes, shade))
    out.sort(key=lambda item: -item[0])
    return [(face, pts, holes, shade) for _d, face, pts, holes, shade in out]


_SMALL_MM = 30.0


def _small_parts(faces, yaw, pitch):
    """{name: depth of the centre} of the parts smaller than _SMALL_MM in all directions (hinge and magnet plates):
    sorting their faces one by one scrambles them.

    Args:
        faces: faces of the model.
        yaw: yaw in radians.
        pitch: pitch in radians.

    Returns:
        {name: depth}.
    """
    boxes = {}
    for face in faces:
        for q in face.points:
            b = boxes.setdefault(face.name, [list(q), list(q)])
            for i in range(3):
                b[0][i], b[1][i] = min(b[0][i], q[i]), max(b[1][i], q[i])
    out = {}
    for name, (lo, hi) in boxes.items():
        if all(h - low < _SMALL_MM for low, h in zip(lo, hi)):
            out[name] = project_point(tuple((low + h) / 2.0 for low, h in zip(lo, hi)), yaw, pitch)[2]
    return out
