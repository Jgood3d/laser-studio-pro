#!/usr/bin/env python3
"""Photo d'un modèle paramétrique de la bibliothèque : rendu 3D monté et éclaté, dans une seule image.

    python tools/library_photo.py boite-lumineuse-led            # écrit <dossier du modèle>/<nom>_photo.png
    python tools/library_photo.py boite-lumineuse-led --out photo.png
    python tools/library_photo.py --list

Le modèle est tel que la fiche le donne aux dimensions par défaut : contours du générateur (`boite_led.py`), texte
découpé importé comme le fait la bibliothèque (vraies lettres de la police). L'image est celle de l'onglet « Photo » de
la fiche (le nom du fichier contient « photo »). À refaire quand le dessin du modèle change.

Outil de développement : en plus de PyQt6, il demande numpy, Pillow et mapbox-earcut
(`pip install numpy pillow mapbox-earcut`). Rendu logiciel (tampon de profondeur), sans OpenGL.
"""
import argparse
import io
import math
import os
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))

import numpy as np   # noqa: E402
import mapbox_earcut   # noqa: E402
from PIL import Image, ImageDraw, ImageFilter, ImageFont   # noqa: E402

from laser_studio_plugins.tools.library import bac_rangement, boite_led, marque_page   # noqa: E402

LIBRARY = os.path.join(REPO, "src", "laser_studio", "resources", "library")
FONT_FILE = os.path.join(REPO, "src", "laser_studio", "resources", "fonts", "Rubik-Regular.ttf")
BACKGROUND = (27, 31, 41)
WOOD = (226, 174, 112)
GLOW = (255, 168, 64)
EDGE = (38, 26, 16)
LED_STRIP = (255, 232, 180)
SUPERSAMPLE = 2


# ----------------------------------------------------------------------
# Geometry: triangle meshes
# ----------------------------------------------------------------------
class Mesh:
    """Triangles (n, 3, 3), normale par triangle, couleur de base et indicateur de surface éclairée par les LED."""

    def __init__(self, name, triangles, normals, color, lit):
        self.name = name
        self.triangles = np.asarray(triangles, dtype=float).reshape(-1, 3, 3)
        self.normals = np.asarray(normals, dtype=float).reshape(-1, 3)
        self.color = color
        self.lit = np.asarray(lit, dtype=bool)


def _signed_area(loop):
    return 0.5 * sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(loop, loop[1:] + loop[:1]))


def _inside(point, loop):
    x, y = point
    inside = False
    for a, b in zip(loop, loop[1:] + loop[:1]):
        if (a[1] > y) != (b[1] > y) and x < a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1]):
            inside = not inside
    return inside


def nest(contours):
    """[(extérieur, [trous])] : profondeur paire = matière, impaire = trou (imbrication pair-impair)."""
    loops = [c for c in contours if len(c) >= 3]
    areas = [abs(_signed_area(c)) for c in loops]
    depth, parent = [], []
    for i, loop in enumerate(loops):
        owner, count = -1, 0
        for j, other in enumerate(loops):
            if j != i and areas[j] > areas[i] and _inside(loop[0], other):
                count += 1
                if owner < 0 or areas[j] < areas[owner]:
                    owner = j
        depth.append(count)
        parent.append(owner)
    regions = {i: [] for i in range(len(loops)) if depth[i] % 2 == 0}
    for i, loop in enumerate(loops):
        if depth[i] % 2 == 1 and parent[i] in regions:
            regions[parent[i]].append(loop)
    return [(loops[i], regions[i]) for i in sorted(regions)]


def plate_mesh(name, contours, place, thickness, hole_lit=()):
    """Plaque de `thickness` mm : dessous, dessus (trous compris) et une paroi par arête, placées par `place`
    (u, v, f) -> (x, y, z). `hole_lit` : numéros de contours dont les parois sont éclairées par les LED (lettres)."""
    triangles, normals, lit = [], [], []

    def to3d(u, v, f):
        return np.array(place(u, v, f))

    origin = to3d(0, 0, 0)
    axis_u, axis_v, axis_f = to3d(1, 0, 0) - origin, to3d(0, 1, 0) - origin, to3d(0, 0, 1) - origin
    axis_f = axis_f / np.linalg.norm(axis_f)   # f goes from 0 to 1 through the thickness: direction only
    for index, (outer, holes) in enumerate(nest(contours)):
        rings = [outer] + holes
        flat = np.array([p for ring in rings for p in ring], dtype=np.float64)
        ends = np.cumsum([len(r) for r in rings]).astype(np.uint32)
        idx = mapbox_earcut.triangulate_float64(flat, ends).reshape(-1, 3)
        for f, sign in ((0.0, -1.0), (1.0, 1.0)):
            normal = sign * axis_f
            for a, b, c in idx:
                triangles.append([to3d(*flat[k], f) for k in (a, b, c)])
                normals.append(normal)
                lit.append(False)
        for ring_no, ring in enumerate(rings):
            side = 1.0 if _signed_area(ring) > 0 else -1.0
            if ring_no > 0:
                side = -side
            lit_ring = ring_no > 0 and (index, ring_no) in set(hole_lit)
            for p, q in zip(ring, ring[1:] + ring[:1]):
                du, dv = q[0] - p[0], q[1] - p[1]
                length = math.hypot(du, dv)
                if length < 1e-9:
                    continue
                normal = side * (dv / length) * axis_u - side * (du / length) * axis_v
                corners = [to3d(p[0], p[1], 0), to3d(q[0], q[1], 0), to3d(q[0], q[1], 1), to3d(p[0], p[1], 1)]
                for tri in ((0, 1, 2), (0, 2, 3)):
                    triangles.append([corners[k] for k in tri])
                    normals.append(normal)
                    lit.append(lit_ring)
    return Mesh(name, triangles, normals, WOOD, lit)


def block_mesh(name, lo, hi, color, lit=True):
    """Pavé aligné sur les axes (ruban LED)."""
    x0, y0, z0 = lo
    x1, y1, z1 = hi
    p = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    quads = [((0, 1, 3, 2), (0, 0, -1)), ((4, 6, 7, 5), (0, 0, 1)), ((0, 4, 5, 1), (0, -1, 0)),
             ((2, 3, 7, 6), (0, 1, 0)), ((0, 2, 6, 4), (-1, 0, 0)), ((1, 5, 7, 3), (1, 0, 0))]
    triangles, normals = [], []
    for ids, normal in quads:
        for tri in ((0, 1, 2), (0, 2, 3)):
            triangles.append([p[ids[k]] for k in tri])
            normals.append(normal)
    return Mesh(name, triangles, normals, color, [lit] * len(triangles))


def circle(cx, cy, radius, count=48):
    return [(cx + radius * math.cos(2 * math.pi * i / count), cy + radius * math.sin(2 * math.pi * i / count))
            for i in range(count)]


# ----------------------------------------------------------------------
# Model: LED light box
# ----------------------------------------------------------------------
def text_contours(values):
    """Contours (u, v) des lettres du texte lumineux, dans le repère du dessus : importés comme la bibliothèque le fait
    (police, taille et position du fichier), donc les vraies lettres découpées."""
    from PyQt6.QtWidgets import QApplication
    from laser_studio.ui.fonts import load_bundled_fonts
    from laser_studio.vector.svg_tree_import import import_library_svg
    import tempfile

    app = QApplication.instance() or QApplication([])
    load_bundled_fonts()
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "boite.svg")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(boite_led.boite_led_svg(values))
        objects = import_library_svg(path, lambda role: role, 0.0)
    del app

    def leaves(items):
        for item in items:
            if getattr(item, "children", None):
                yield from leaves(item.children)
            else:
                yield item

    flat = list(leaves(objects))
    top = next(o for o in flat if getattr(o, "name", "") == "dessus_outer").world_path().boundingRect()
    contours = []
    for obj in flat:
        if obj.kind == "text":
            for polygon in obj.world_path().toSubpathPolygons():
                contours.append([(p.x() - top.left(), top.bottom() - p.y()) for p in polygon])
    return contours


def box_meshes(values, explode):
    """Maillages de la boîte, éclatée de `explode` mm (0 = montée). Dessus, dessous, faces, côtés, ruban LED."""
    t = values["thickness"]
    length, width = values["length"], values["width"]
    pieces = boite_led.boite_led_pieces(values)
    letters = text_contours(values)
    diameter = boite_led.boite_led_cable_diameter(values)
    shift = {"Dessus": (0, 0, explode), "Dessous": (0, 0, -explode), "Face_avant": (0, -explode, 0),
             "Face_arriere": (0, 3.4 * explode, 0), "Cote_gauche": (-explode, 0, 0), "Cote_droit": (explode, 0, 0)}
    meshes = []
    for name, (outline, w, h) in pieces.items():
        contours = [outline]
        hole_lit = []
        if name == "Dessus":
            hole_lit = [(0, k + 1) for k in range(len(letters))]
            contours += letters
        if name == "Face_arriere" and diameter > 0:
            contours.append(circle(w / 2, h / 2, diameter / 2))
        base = boite_led.boite_led_placement(name, values)
        dx, dy, dz = shift[name]

        def place(u, v, f, base=base, dx=dx, dy=dy, dz=dz):
            x, y, z = base(u, v, f)
            return x + dx, y + dy, z + dz

        mesh = plate_mesh(name, contours, place, t, hole_lit)
        meshes.append(mesh)
    strip_w = 10.0
    meshes.append(block_mesh("Ruban", (t + 3, (width - strip_w) / 2, t + 0.01 - (explode and explode)),
                             (length - t - 3, (width + strip_w) / 2, t + 1.6 - (explode and explode)), LED_STRIP))
    return meshes


def light_interior(meshes, values):
    """Marque comme éclairées par les LED les faces tournées vers l'intérieur de la boîte (montée)."""
    t = values["thickness"]
    lo = (t, t, t)
    hi = (values["length"] - t, values["width"] - t, values["height"] - t)
    for mesh in meshes:
        if mesh.name == "Ruban":
            continue
        centers = mesh.triangles.mean(axis=1) + 0.05 * mesh.normals
        inside = np.all((centers > np.array(lo)) & (centers < np.array(hi)), axis=1)
        mesh.lit = mesh.lit | inside


# ----------------------------------------------------------------------
# Rendering: depth buffer
# ----------------------------------------------------------------------
class Camera:
    def __init__(self, yaw, pitch, centre, size, fov_scale):
        self.centre, self.size, self.fov = np.array(centre, dtype=float), size, fov_scale
        cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
        # Camera frame: right, up, forward (from the scene towards the eye, reversed)
        self.forward = np.array([sy * cp, cy * cp, -sp])          # view direction (from the eye towards the scene)
        self.right = np.array([cy, -sy, 0.0])
        self.up = np.cross(self.right, self.forward)
        self.right = np.cross(self.forward, self.up)
        self.distance = 4.0 * size

    def project(self, points):
        """(n, 3) -> (x, y) écran avant mise à l'échelle et profondeur le long du regard."""
        rel = points - self.centre
        depth = rel @ self.forward + self.distance
        return (rel @ self.right) / depth, (rel @ self.up) / depth, depth


def fit(camera, meshes, width, height, margin=0.9):
    """Échelle (px par unité d'écran) et décalage qui centrent et remplissent la vue."""
    points = np.vstack([m.triangles.reshape(-1, 3) for m in meshes])
    x, y, _ = camera.project(points)
    scale = min(width * margin / (x.max() - x.min()), height * margin / (y.max() - y.min()))
    return scale, (x.max() + x.min()) / 2, (y.max() + y.min()) / 2


def render(meshes, camera, width, height, glow_on):
    """Image (RVB flottant), masque de lueur, tampon d'identifiants. Tout au double de la définition finale."""
    scale, cx, cy = fit(camera, meshes, width, height)
    light1 = np.array([-0.45, -0.6, 0.75])
    light1 /= np.linalg.norm(light1)
    light2 = np.array([0.6, 0.25, 0.35])
    light2 /= np.linalg.norm(light2)
    image = np.zeros((height, width, 3))
    image[:] = BACKGROUND
    zbuf = np.full((height, width), np.inf)
    ids = np.full((height, width), -1, dtype=np.int32)
    normals_buf = np.zeros((height, width, 3))
    emissive = np.zeros((height, width))
    for mesh_no, mesh in enumerate(meshes):
        tri = mesh.triangles
        x, y, depth = camera.project(tri.reshape(-1, 3))
        sx = (x.reshape(-1, 3) - cx) * scale + width / 2
        sy = height / 2 - (y.reshape(-1, 3) - cy) * scale
        depth = depth.reshape(-1, 3)
        for k in range(len(tri)):
            if mesh.normals[k] @ camera.forward >= -1e-9:
                continue
            xs, ys, zs = sx[k], sy[k], depth[k]
            x0, x1 = max(int(math.floor(xs.min())), 0), min(int(math.ceil(xs.max())) + 1, width)
            y0, y1 = max(int(math.floor(ys.min())), 0), min(int(math.ceil(ys.max())) + 1, height)
            if x0 >= x1 or y0 >= y1:
                continue
            det = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
            if abs(det) < 1e-12:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
            w0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / det
            w1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / det
            w2 = 1.0 - w0 - w1
            eps = -1e-6
            covered = (w0 >= eps) & (w1 >= eps) & (w2 >= eps)
            if not covered.any():
                continue
            z = 1.0 / (w0 / zs[0] + w1 / zs[1] + w2 / zs[2])
            window = zbuf[y0:y1, x0:x1]
            win = covered & (z < window - 1e-9)
            if not win.any():
                continue
            window[win] = z[win]
            ids[y0:y1, x0:x1][win] = mesh_no
            normals_buf[y0:y1, x0:x1][win] = mesh.normals[k]
            shade = 0.4 + 0.46 * max(0.0, mesh.normals[k] @ light1) + 0.16 * max(0.0, mesh.normals[k] @ light2)
            base = np.array(mesh.color, dtype=float)
            glows = mesh.name == "Ruban" or (glow_on and mesh.lit[k])
            if mesh.name == "Ruban":
                color = base
            elif glows:
                color = np.array(GLOW) * (0.8 + 0.2 * shade)
            else:
                color = base * shade
            emissive[y0:y1, x0:x1][win] = 1.0 if glows else 0.0
            image[y0:y1, x0:x1][win] = color
    return image, emissive, ids, normals_buf, zbuf


def outline(image, ids, normals, zbuf, strength=0.55):
    """Trait sombre aux limites des pièces, aux plis et aux bords de silhouette."""
    edge = np.zeros(ids.shape, dtype=bool)
    zmax = float(zbuf[np.isfinite(zbuf)].max())
    for axis in (0, 1):
        for shift in (1,):
            a = np.roll(ids, shift, axis=axis)
            edge |= a != ids
            n = np.roll(normals, shift, axis=axis)
            edge |= np.linalg.norm(n - normals, axis=2) > 0.5
            z = np.roll(zbuf, shift, axis=axis)
            finite = np.isfinite(z) & np.isfinite(zbuf)
            with np.errstate(invalid="ignore"):
                edge |= finite & (np.abs(z - zbuf) > 0.012 * zmax)
    out = image.copy()
    out[edge] = out[edge] * (1 - strength) + np.array(EDGE) * strength
    return out


def view(meshes, yaw, pitch, size, glow_on):
    """Une vue : image PIL de `size` (largeur, hauteur) sur fond sombre, avec la lueur des LED."""
    width, height = size[0] * SUPERSAMPLE, size[1] * SUPERSAMPLE
    points = np.vstack([m.triangles.reshape(-1, 3) for m in meshes])
    centre = (points.max(axis=0) + points.min(axis=0)) / 2
    extent = float(np.linalg.norm(points.max(axis=0) - points.min(axis=0)))
    camera = Camera(yaw, pitch, centre, extent, 1.0)
    image, emissive, ids, normals, zbuf = render(meshes, camera, width, height, glow_on)
    image = outline(image, ids, normals, zbuf)
    picture = Image.fromarray(np.clip(image, 0, 255).astype(np.uint8))
    if emissive.any():
        mask = Image.fromarray((emissive * 255).astype(np.uint8))
        bloom = mask.filter(ImageFilter.GaussianBlur(10 * SUPERSAMPLE))
        wide = mask.filter(ImageFilter.GaussianBlur(26 * SUPERSAMPLE))
        add = (np.asarray(bloom, dtype=float)[..., None] * 0.42 + np.asarray(wide, dtype=float)[..., None] * 0.26)
        glow = np.array(GLOW, dtype=float) / 255.0
        result = np.asarray(picture, dtype=float) + add * glow
        picture = Image.fromarray(np.clip(result, 0, 255).astype(np.uint8))
    return picture.resize(size, Image.LANCZOS)


def compose(left, right, captions, size):
    """Les deux vues côte à côte, une légende sous chacune, sur le fond sombre."""
    sheet = Image.new("RGB", (size[0] * 2, size[1] + 56), BACKGROUND)
    sheet.paste(left, (0, 0))
    sheet.paste(right, (size[0], 0))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype(FONT_FILE, 22)
    for column, text in enumerate(captions):
        box = draw.textbbox((0, 0), text, font=font)
        draw.text((size[0] * column + (size[0] - (box[2] - box[0])) / 2, size[1] + 10), text, font=font,
                  fill=(226, 231, 240))
    return sheet


def box_photo(values):
    assembled = box_meshes(values, 0.0)
    light_interior(assembled, values)
    exploded = box_meshes(values, 0.65 * values["height"])
    size = (780, 560)
    left = view(assembled, math.radians(-22), math.radians(34), size, glow_on=True)
    right = view(exploded, math.radians(-30), math.radians(40), size, glow_on=False)
    return compose(left, right, ("Monté, ruban LED allumé", "Vue éclatée"), size)


# ----------------------------------------------------------------------
# Model: desk tray with a low front
# ----------------------------------------------------------------------
def tray_meshes(values, explode):
    """Maillages du bac, éclaté de `explode` mm (0 = monté)."""
    shift = {"Dessous": (0, 0, -explode), "Avant": (-explode, 0, 0), "Arriere": (explode, 0, 0),
             "Cote_gauche": (0, explode, 0), "Cote_droit": (0, -explode, 0)}
    meshes = []
    for name, (contour, _w, _h) in bac_rangement.bac_pieces(values).items():
        base = bac_rangement.bac_placement(name, values)

        def place(u, v, f, base=base, move=shift[name]):
            return tuple(a + b for a, b in zip(base(u, v, f), move))

        meshes.append(plate_mesh(name, [contour], place, values["thickness"]))
    return meshes


def tray_photo(values):
    values = dict(values, clearance=0.0)                    # joints closed on the picture
    size = (780, 560)
    angles = math.radians(52), math.radians(32)             # the low front on the left, the inside visible
    left = view(tray_meshes(values, 0.0), *angles, size, glow_on=False)
    right = view(tray_meshes(values, 0.45 * values["width"]), *angles, size, glow_on=False)
    return compose(left, right, ("Monté", "Vue éclatée"), size)


# ----------------------------------------------------------------------
# Model: bookmarks (the ten shapes, as the preview of the sheet shows them)
# ----------------------------------------------------------------------
def _landscape(path):
    """Write an example drawing (mountains and moon) to `path`, for the image zone."""
    width, height = 900, 1500
    picture = Image.new("L", (width, height), 235)
    draw = ImageDraw.Draw(picture)
    draw.ellipse((540, 170, 740, 370), fill=120)
    for level, (base, swing, phase) in enumerate(((760, 210, 0.4), (960, 160, 2.1), (1160, 110, 4.0))):
        ridge = [(x, base - swing * abs(math.sin(x / 210 + phase)) - 40 * math.sin(x / 67 + phase))
                 for x in range(0, width + 1, 6)]
        draw.polygon([(0, height), *ridge, (width, height)], fill=175 - 60 * level)
    for x in range(40, width, 95):
        top = 1090 + 90 * math.sin(x * 1.7)
        draw.polygon([(x, top), (x + 62, top + 330), (x - 62, top + 330)], fill=12)
    draw.rectangle((0, 1310, width, height), fill=12)
    picture.save(path)


def bookmark_photo(values):
    from PyQt6.QtCore import QBuffer
    from PyQt6.QtWidgets import QApplication
    from laser_studio.plugin_api import library_image, svg_import
    from laser_studio.ui.fonts import load_bundled_fonts
    from laser_studio_plugins.tools.library.thumbnails import details_preview
    app = QApplication.instance() or QApplication([])
    load_bundled_fonts()
    tall, column, margin = 560, 256, 28
    sheet = Image.new("RGB", (5 * column + margin, 2 * (tall + margin) + margin), BACKGROUND)
    # (shape, layout, border, name) from left to right, then on the second row.
    samples = ((1, 1, 1, "Emma"), (2, 1, 0, "Hugo"), (3, 2, 1, ""), (4, 1, 2, "Louise"), (5, 3, 1, "Camille"),
               (6, 1, 1, "Paul"), (7, 3, 0, "Nathan"), (8, 1, 0, "Zoé"), (9, 1, 1, "Alice"), (10, 1, 0, "Jules"))
    with tempfile.TemporaryDirectory() as folder:
        picture, drawing = os.path.join(folder, "image.png"), os.path.join(folder, "marque-page.svg")
        _landscape(picture)
        for index, (shape, layout, border, name) in enumerate(samples):
            with open(drawing, "w", encoding="utf-8") as handle:
                handle.write(marque_page.marque_page(dict(values, shape=shape, layout=layout, border=border)))
            texts = {field.key: svg_import.TextChange(text=name) for field in svg_import.find_texts(drawing, {})
                     if field.label == "Prénom"}
            image, _size, _pieces = details_preview(drawing, tall, {}, texts,
                                                    {"Image": library_image.ImageChoice(picture)})
            buffer = QBuffer()
            buffer.open(QBuffer.OpenModeFlag.ReadWrite)
            image.save(buffer, "PNG")
            tile = Image.open(io.BytesIO(bytes(buffer.data()))).convert("RGBA")
            row, place = divmod(index, 5)
            sheet.paste(tile, (margin + place * column + (column - margin - tile.width) // 2,
                               margin + row * (tall + margin)), tile)
    del app
    return sheet


MODELS = {
    "bac-rangement": (tray_photo, bac_rangement.BAC_DEFAULTS, os.path.join("bureau", "bac-rangement")),
    "boite-lumineuse-led": (box_photo, boite_led.BOITE_LED_DEFAULTS, os.path.join("lampes", "boite-lumineuse-led")),
    "marque-page-personnalisable": (bookmark_photo, marque_page.MARQUE_PAGE_DEFAULTS,
                                    os.path.join("bureau", "marque-page-personnalisable")),
}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("model", nargs="?", help="nom du modèle")
    parser.add_argument("--out", help="fichier PNG à écrire (défaut : dans le dossier du modèle)")
    parser.add_argument("--list", action="store_true", help="liste les modèles pris en charge")
    args = parser.parse_args(argv)
    if args.list or not args.model:
        print("\n".join(MODELS))
        return 0
    if args.model not in MODELS:
        print(f"Modèle inconnu : {args.model}", file=sys.stderr)
        return 2
    make, defaults, folder = MODELS[args.model]
    sheet = make(dict(defaults))
    out = args.out or os.path.join(LIBRARY, folder, f"{args.model}_photo.png")
    sheet.save(out, optimize=True)
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
