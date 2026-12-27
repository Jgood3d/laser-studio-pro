"""Bookmarks of 140 x 50 mm: ten shapes, image and texts, without Qt.

A shape is a list of corners (x, y, radius) in mm, clockwise from the top left (Y downwards); every contour, and the
border line inside it, is made of straight lines and arcs. Generator of the library (see builders.py).
"""
import math
from dataclasses import dataclass

MARQUE_PAGE_DEFAULTS = {"shape": 1.0, "layout": 1.0, "border": 0.0, "hole": 5.0}
WIDTH_MM, HEIGHT_MM = 50.0, 140.0
# Layouts: image above two texts, image alone, texts along the length.
IMAGE_AND_TEXT, IMAGE_ONLY, LONG_TEXT = 1, 2, 3
# Insets of the border lines (mm): none, one line, two lines.
_BORDERS = {0: (), 1: (2.0,), 2: (1.6, 3.0)}
_RED = "fill:none;stroke:#ff0000;stroke-width:0.2"
_LINE = "fill:none;stroke:#000000;stroke-width:{:g};stroke-linecap:round;stroke-linejoin:round"
_BLACK = "fill:#000000;stroke:none"
_TEXT_ROOM_MM = 25.0         # height kept under the image for the two texts


@dataclass(frozen=True)
class Shape:
    """`corners`: [(x, y, radius)]; `area`: (x0, y0, x1, y1) free for the image and the texts; `hole_y`: height of the
    ribbon hole; `fit`: the rounded tips are pushed out so that the shape measures 50 x 140 mm exactly.
    """
    corners: tuple
    area: tuple
    hole_y: float = 10.0
    fit: bool = True


SHAPES = {
    # The three original drawings (DXF).
    1: Shape(((0, 0, 5), (50, 0, 5), (50, 140, 5), (0, 140, 5)), (5, 18, 45, 134), fit=False),
    2: Shape(((0, 0, 5), (50, 0, 5), (50, 105, 10), (25, 140, 3), (0, 105, 10)), (5, 18, 45, 106), fit=False),
    3: Shape(((15, 0, 5), (35, 0, 5), (35, 20, 5), (50, 20, 5), (50, 140, 5), (0, 140, 5), (0, 20, 5), (15, 20, 5)),
             (5, 26, 45, 134), fit=False),
    # Arch.
    4: Shape(((0, 0, 25), (50, 0, 25), (50, 140, 5), (0, 140, 5)), (5, 20, 45, 134)),
    # Ribbon with a swallow tail.
    5: Shape(((0, 0, 5), (50, 0, 5), (50, 140, 1), (25, 122, 1), (0, 140, 1)), (5, 18, 45, 117)),
    # Label with cut corners.
    6: Shape(((14, 0, 2), (36, 0, 2), (50, 14, 2), (50, 140, 3), (0, 140, 3), (0, 14, 2)), (5, 20, 45, 134)),
    # Pencil.
    7: Shape(((0, 0, 7), (50, 0, 7), (50, 108, 3), (25, 140, 2), (0, 108, 3)), (5, 26, 45, 102), hole_y=9.0),
    # Cat: two ears, the face is engraved.
    8: Shape(((2, 0, 2), (15, 14, 6), (35, 14, 6), (48, 0, 2), (50, 20, 12), (50, 140, 8), (0, 140, 8), (0, 20, 12)),
             (5, 52, 45, 134), hole_y=21.0),
    # Long heart.
    9: Shape(((0, 0, 11), (20, 0, 7), (25, 12, 0.8), (30, 0, 7), (50, 0, 11), (50, 98, 22), (25, 140, 3),
              (0, 98, 22)), (5, 30, 45, 100), hole_y=22.0),
    # Rocket.
    10: Shape(((25, 0, 3), (42, 32, 25), (42, 104, 4), (50, 118, 4), (50, 140, 2), (37, 131, 3), (13, 131, 3),
               (0, 140, 2), (0, 118, 4), (8, 104, 4), (8, 32, 25)), (12, 38, 38, 122), hole_y=20.0),
}


def _f(value):
    return f"{value:.3f}".rstrip("0").rstrip(".")


def _corner_arcs(corners):
    """Arc of each corner: (start, end, centre, radius, convex); radius 0: the corner itself.

    Args:
        corners: list of (x, y, radius), clockwise.

    Returns:
        One tuple per corner, points in mm.
    """
    arcs = []
    for i, (x, y, radius) in enumerate(corners):
        before, after = corners[i - 1], corners[(i + 1) % len(corners)]
        ax, ay = before[0] - x, before[1] - y
        bx, by = after[0] - x, after[1] - y
        la, lb = math.hypot(ax, ay), math.hypot(bx, by)
        ax, ay, bx, by = ax / la, ay / la, bx / lb, by / lb
        half = math.acos(max(-1.0, min(1.0, ax * bx + ay * by))) / 2
        reach = radius / math.tan(half)
        mx, my = ax + bx, ay + by
        size = math.hypot(mx, my)
        far = radius / math.sin(half)
        centre = (x + mx / size * far, y + my / size * far)
        convex = -ax * by + ay * bx > 0                 # clockwise contour, Y downwards
        arcs.append(((x + ax * reach, y + ay * reach), (x + bx * reach, y + by * reach), centre, radius, convex))
    return arcs


def _bounds(corners):
    """(x0, y0, x1, y1) of the rounded contour, in mm."""
    xs, ys = [], []
    for start, end, (cx, cy), radius, _convex in _corner_arcs(corners):
        a, b = (math.atan2(p[1] - cy, p[0] - cx) for p in (start, end))
        turn = math.remainder(b - a, 2 * math.pi)
        for k in range(33):
            angle = a + turn * k / 32
            xs.append(cx + radius * math.cos(angle))
            ys.append(cy + radius * math.sin(angle))
    return min(xs), min(ys), max(xs), max(ys)


def shape_corners(number):
    """Corners of a shape, its rounded tips pushed out so that it measures 50 x 140 mm (`Shape.fit`).

    Args:
        number: key of `SHAPES`.

    Returns:
        A list of (x, y, radius) in mm.
    """
    shape = SHAPES[number]
    corners = [tuple(map(float, corner)) for corner in shape.corners]
    if shape.fit:
        for _ in range(12):
            x0, y0, x1, y1 = _bounds(corners)
            corners = [((x - x0) * WIDTH_MM / (x1 - x0), (y - y0) * HEIGHT_MM / (y1 - y0), r) for x, y, r in corners]
    return corners


def contour(corners, inset=0.0):
    """Path data of a contour, or of the line that follows it `inset` mm inside.

    Args:
        corners: list of (x, y, radius), clockwise.
        inset: distance inside the contour in mm.

    Returns:
        The SVG path data (lines and arcs), closed.
    """
    parts = []
    for (x, y, _radius), (start, end, (cx, cy), radius, convex) in zip(corners, _corner_arcs(corners)):
        new = radius - inset if convex else radius + inset
        if radius > 0 and new > 0:
            k = new / radius
            sx, sy = cx + (start[0] - cx) * k, cy + (start[1] - cy) * k
            ex, ey = cx + (end[0] - cx) * k, cy + (end[1] - cy) * k
            parts.append(f"{_f(sx)} {_f(sy)} A{_f(new)} {_f(new)} 0 0 {1 if convex else 0} {_f(ex)} {_f(ey)}")
        else:                                  # corner tighter than the inset: the two lines meet at a point
            k = inset / radius if radius else 0.0
            parts.append(f"{_f(x + (cx - x) * k)} {_f(y + (cy - y) * k)}")
    return "M" + " L".join(parts) + " Z"


def _path(id_, style, d):
    return f'    <path id="{id_}" style="{style}" d="{d}"/>'


def _rounded_rect(x0, y0, x1, y1, radius=2.0):
    return contour([(x0, y0, radius), (x1, y0, radius), (x1, y1, radius), (x0, y1, radius)])


def _ornaments(number, corners, inset):
    """Engraved details of a shape (pencil, cat, rocket), outside the area of the image and of the texts.

    Args:
        number: key of `SHAPES`.
        corners: corners of the shape.
        inset: inset of the innermost border line in mm, 0 without border: the lines across the bookmark stop there.

    Returns:
        The SVG elements.
    """
    edge = inset or 0.6
    thin, line = _LINE.format(0.4), _LINE.format(0.7)
    if number == 7:
        tip = corners[3]
        side = corners[2]
        k = 0.7                                       # the lead: last 30 % of the point
        lead = [(side[0] + (tip[0] - side[0]) * k, side[1] + (tip[1] - side[1]) * k, 0), tip,
                (WIDTH_MM - side[0] + (tip[0] - WIDTH_MM + side[0]) * k, side[1] + (tip[1] - side[1]) * k, 0)]
        step, right = (WIDTH_MM - 2 * edge) / 6, _f(WIDTH_MM - edge)
        waves = f"M{_f(edge)} 107 " + " ".join(
            f"Q{_f(edge + (i + 0.5) * step)} 113 {_f(edge + (i + 1) * step)} 107" for i in range(6))
        return [_path("virole", line, f"M{_f(edge)} 18 L{right} 18 M{_f(edge)} 21.5 L{right} 21.5"),
                _path("bois", line, waves), _path("mine", _BLACK, contour(lead))]
    if number == 8:
        eyes = " ".join(f"M{x - 2.6} 32 A2.6 3.4 0 0 1 {x + 2.6} 32 A2.6 3.4 0 0 1 {x - 2.6} 32 Z"
                        for x in (15.0, 35.0))
        whiskers = " ".join(f"M{_f(25 + s * 9)} {y0} L{_f(25 + s * 20)} {y1}" for s in (-1, 1)
                            for y0, y1 in ((39, 37), (41, 41), (43, 45)))
        return [_path("yeux", _BLACK, eyes),
                _path("nez", _BLACK, contour([(22, 37, 0.6), (28, 37, 0.6), (25, 40.5, 0.6)])),
                _path("museau", line, "M25 40 L25 42 M25 42 Q22.5 46 19.5 43 M25 42 Q27.5 46 30.5 43"),
                _path("moustaches", thin, whiskers)]
    if number == 10:
        return [_path("coiffe", line, f"M{_f(8 + edge)} 34 Q25 37.5 {_f(42 - edge)} 34"),
                _path("tuyere", line, "M9 126.5 L41 126.5")]
    return []


def _text(id_, label, family, bold, size, x, y, content, turned):
    rotate = f' transform="rotate(-90 {_f(x)} {_f(y)})"' if turned else ""
    weight = "bold" if bold else "normal"
    style = (f"font-weight:{weight};font-size:{_f(size)}px;line-height:1.25;font-family:'{family}';"
             f"-inkscape-font-specification:'{family}{' Bold' if bold else ''}';text-anchor:middle;"
             "text-align:center;fill:#000000")
    return (f'    <text xml:space="preserve" style="{style}" x="{_f(x)}" y="{_f(y)}" id="text_{id_}" '
            f'inkscape:label="{label}"{rotate}>{content}</text>')


def _texts_and_image(shape, layout):
    """Image zone and replaceable texts of a layout, inside `shape.area`: the SVG elements."""
    x0, y0, x1, y1 = shape.area
    middle, width = (x0 + x1) / 2, x1 - x0
    lines = []
    image_bottom = {IMAGE_AND_TEXT: y1 - _TEXT_ROOM_MM, IMAGE_ONLY: y1}.get(layout)
    if image_bottom is not None:
        lines.append(f'    <path id="zone_image" inkscape:label="Zone image" data-image="Image" '
                     f'd="{_rounded_rect(x0, y0, x1, image_bottom)}" '
                     'style="fill:none;stroke:#8a8a8a;stroke-width:0.3;stroke-dasharray:2,2"/>')
    if layout == IMAGE_AND_TEXT:
        scale = width / 40.0
        lines.append(_text("prenom", "Prénom", "Dancing Script", True, 12 * scale, middle, y1 - 11, "Emma", False))
        lines.append(_text("message", "Message", "Rubik", False, 5 * scale, middle, y1 - 1.5, "Bonne lecture", False))
    elif layout == LONG_TEXT:
        centre = (y0 + y1) / 2
        scale = min(width / 40.0, (y1 - y0) / 80.0)
        lines.append(_text("prenom", "Prénom", "Dancing Script", True, 24 * scale, middle + 2 * scale, centre, "Emma",
                           True))
        lines.append(_text("message", "Message", "Rubik", False, 7 * scale, middle + 16 * scale, centre,
                           "Bonne lecture", True))
    return lines


def marque_page(values):
    """Bookmark of 140 x 50 mm.

    Args:
        values: settings `shape` (key of `SHAPES`), `layout` (1 image and texts, 2 image alone, 3 texts along the
            length), `border` (0 none, 1 or 2 lines) and `hole` (ribbon hole diameter in mm, 0 for none).

    Returns:
        The SVG document.
    """
    number, layout, border = (int(round(float(values.get(key, MARQUE_PAGE_DEFAULTS[key]))))
                              for key in ("shape", "layout", "border"))
    shape, corners, hole = SHAPES[number], shape_corners(number), float(values["hole"])
    cut = [_path("contour", _RED, contour(corners))]
    if hole > 0:
        cut.append(f'    <circle id="trou_ruban" style="{_RED}" cx="{_f(WIDTH_MM / 2)}" cy="{_f(shape.hole_y)}" '
                   f'r="{_f(hole / 2)}"/>')
    engrave = [_path(f"filet_{i}", _LINE.format(0.5), contour(corners, inset))
               for i, inset in enumerate(_BORDERS[border], 1)]
    engrave += _ornaments(number, corners, max(_BORDERS[border], default=0.0)) + _texts_and_image(shape, layout)
    return "\n".join([
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape"',
        f'     version="1.1" width="{WIDTH_MM:g}mm" height="{HEIGHT_MM:g}mm" viewBox="0 0 {WIDTH_MM:g} {HEIGHT_MM:g}">',
        '  <title>Marque-page personnalisable</title>',
        '  <g inkscape:groupmode="layer" inkscape:label="Cut" id="cut">', *cut, '  </g>',
        '  <g inkscape:groupmode="layer" inkscape:label="Engrave" id="engrave">', *engrave, '  </g>', '</svg>'])
