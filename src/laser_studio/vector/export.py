"""Export of the vector drawing as SVG or DXF, without Qt.

The drawing arrives in mm, in the coordinates of the LSP bed (origin at the bottom left, Y upwards: that of
`VectorObject.world_path`): as a tree for SVG (groups and paths, in drawing order), split by layer for DXF. This
module only knows numbers:

    items = [ExportGroup("Keychain", [ExportShape("#000000", True, shape), ExportShape("#ff0000", False,
    shape)])]
    svg = svg_text(items, width_mm=300, height_mm=200, title="Plate")
    layers = [ExportLayer(name="Cut", color="#ff3b30", filled=False, shapes=[...])]
    dxf = dxf_text(layers, width_mm=300, height_mm=200)

A `shape` is a drawing object: a list of subpaths. A subpath is a list of segments, the first is ("M", x, y), the
following ones ("L", x, y) or ("C", x1, y1, x2, y2, x, y) (cubic Bézier). The adapter on the editor side
(controllers/vector_export.py) converts QPainterPath -> segments.

SVG 1.1, written with ElementTree (well formed and escaped by construction), with a <title> (document name, read
by screen readers): the tree of the drawing, one <g> per group (its name in inkscape:label), one <path> per path
in the color of its layer, in drawing order. A path of a filled layer (engraving) keeps its even-odd fill (holes
remain holes), the others are thin lines (0.1 mm). Bézier curves are preserved, including those of text. The file
is read back in LSP with its groups, their names and the order: the import finds the layer by the color (red =
cut, green = marking, black or dark gray = engraving); it is up to the caller to give each layer a color that LSP
reads back properly (controllers/vector_export.py).

DXF: R12 format (AC1009), the most widely read (LightBurn, LibreCAD, QCAD, Inkscape, AutoCAD…), units in mm. One
DXF layer per LSP layer, one POLYLINE per subpath; curves are flattened within 0.01 mm (`FLATNESS_MM`). Layer
names are brought down to ASCII (R12 does not know UTF-8).
"""
import colorsys
import math
import re
import unicodedata
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field

SVG_NS = "http://www.w3.org/2000/svg"
INKSCAPE_NS = "http://www.inkscape.org/namespaces/inkscape"

# Écart maximal (mm) entre une courbe de Bézier et les segments qui la remplacent dans un DXF.
FLATNESS_MM = 0.01
# Deux points plus proches que cela (mm) sont le même : un sous-tracé qui finit là où il commence est fermé.
CLOSE_EPS_MM = 1e-4
# Épaisseur du trait des calques non remplis (mm) dans le SVG.
HAIRLINE_MM = 0.1
# Nombre maximal de segments par courbe aplanie.
MAX_CURVE_STEPS = 200
# Un calque DXF R12 a 31 caractères au plus.
DXF_NAME_MAX = 31

# Le DXF R12 n'a pas de couleur vraie, seulement les index AutoCAD (ACI) : 1 à 6 sont les six teintes de base,
# 7 le noir, 8 et 9 des gris. Une couleur est « franche » (une teinte) au-delà de ces seuils (HSV, 0 à 1).
CHROMA_SATURATION = 0.35
CHROMA_VALUE = 0.35


@dataclass
class ExportLayer:
    """A layer to export: its name, its "#rrggbb" color, whether it is filled (engraving) or traced (cutting,
    marking), and its objects (`shapes`, see above).
    """
    name: str
    color: str = "#000000"
    filled: bool = False
    shapes: list = field(default_factory=list)


@dataclass
class ExportShape:
    """A path of the SVG: the "#rrggbb" color of its layer, whether it is filled (engraving), and its subpaths."""
    color: str
    filled: bool
    subpaths: list


@dataclass
class ExportGroup:
    """A group of the SVG: its name ("": unnamed) and its content, ExportShape or ExportGroup, from bottom to top."""
    name: str
    items: list = field(default_factory=list)


# -- géométrie

def _is_closed(subpath):
    """True if the subpath ends where it starts (and has enough to form a surface)."""
    if len(subpath) < 3:
        return False
    first, last = subpath[0], subpath[-1]
    return math.hypot(last[-2] - first[1], last[-1] - first[2]) <= CLOSE_EPS_MM


def _usable(subpath):
    """A subpath that only positions itself somewhere draws nothing."""
    return len(subpath) >= 2


def _cubic_steps(p0, p1, p2, p3, flatness=FLATNESS_MM):
    """Number of segments replacing the cubic p0..p3 within `flatness` (classic bound of the deviation of the curve
    from its chord: 3/4 · max|second difference| / n²).

    Args:
        p0: start.
        p1: first control point.
        p2: second control point.
        p3: end.
        flatness: allowed deviation in mm.

    Returns:
        The number of segments.
    """
    def second(a, b, c):
        return math.hypot(a[0] - 2 * b[0] + c[0], a[1] - 2 * b[1] + c[1])
    deviation = max(second(p0, p1, p2), second(p1, p2, p3))
    if deviation <= 0:
        return 1
    return max(1, min(MAX_CURVE_STEPS, math.ceil(math.sqrt(0.75 * deviation / flatness))))


def flatten(subpath, flatness=FLATNESS_MM):
    """Points [(x, y)] of a subpath, curves flattened. A closed subpath keeps its last point (equal to the first):
    it is up to the caller to remove it.

    Args:
        subpath: list of ("M" | "L" | curve) segments.
        flatness: allowed deviation in mm.

    Returns:
        The points.
    """
    points = []
    current = None
    for seg in subpath:
        kind = seg[0]
        if kind in ("M", "L"):
            current = (seg[1], seg[2])
            points.append(current)
        elif kind == "C" and current is not None:
            p1, p2, p3 = (seg[1], seg[2]), (seg[3], seg[4]), (seg[5], seg[6])
            steps = _cubic_steps(current, p1, p2, p3, flatness)
            for i in range(1, steps + 1):
                t = i / steps
                u = 1.0 - t
                a, b, c, d = u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t
                points.append((a * current[0] + b * p1[0] + c * p2[0] + d * p3[0],
                               a * current[1] + b * p1[1] + c * p2[1] + d * p3[1]))
            current = p3
    return points


def bounds(layers):
    """(xmin, ymin, xmax, ymax) in mm of everything exported (curves flattened), or None if there is nothing.

    Args:
        layers: export layers.

    Returns:
        (xmin, ymin, xmax, ymax), or None.
    """
    xs, ys = [], []
    for layer in layers:
        for shape in layer.shapes:
            for subpath in shape:
                if _usable(subpath):
                    for x, y in flatten(subpath):
                        xs.append(x)
                        ys.append(y)
    if not xs:
        return None
    return min(xs), min(ys), max(xs), max(ys)


# -- SVG

def _num(value):
    """Short number for a file: 4 decimals (0.1 µm), without useless zeros or "-0"."""
    text = f"{value:.4f}".rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


def _path_data(shape, height_mm):
    """`d` attribute of an object: all its subpaths (holes are part of them), Y flipped for SVG."""
    parts = []
    for subpath in shape:
        if not _usable(subpath):
            continue
        closed = _is_closed(subpath)
        segments = subpath[:-1] if closed and subpath[-1][0] == "L" else subpath
        for seg in segments:
            kind = seg[0]
            coords = list(seg[1:])
            flipped = [_num(v) if i % 2 == 0 else _num(height_mm - v) for i, v in enumerate(coords)]
            parts.append(f"{kind}{' '.join(flipped)}")
        if closed:
            parts.append("Z")
    return " ".join(parts)


def _hex_color(color):
    """"#rrggbb" (black failing that): the only format written to the file."""
    if isinstance(color, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", color.strip()):
        return color.strip().lower()
    return "#000000"


def _paint(shape):
    """Color attributes of a path: filled even-odd (engraving), otherwise thin line."""
    color = _hex_color(shape.color)
    if shape.filled:
        return {"fill": color, "fill-rule": "evenodd", "stroke": "none"}
    return {"fill": "none", "stroke": color, "stroke-width": _num(HAIRLINE_MM), "stroke-linejoin": "round"}


def _write_items(parent, items, height_mm):
    for item in items:
        if isinstance(item, ExportGroup):
            group = ET.SubElement(parent, "g", {"inkscape:label": item.name} if item.name else {})
            _write_items(group, item.items, height_mm)
            continue
        data = _path_data(item.subpaths, height_mm)
        if data:
            ET.SubElement(parent, "path", {"d": data, **_paint(item)})


def svg_text(items, width_mm, height_mm, title=""):
    """The drawing `items` (ExportShape and ExportGroup, from bottom to top) as SVG 1.1: 1 unit = 1 mm, `width` and
    `height` in mm. `title`: document name (<title> element), omitted if empty.

    Args:
        items: `ExportShape` and `ExportGroup` items.
        width_mm: page width.
        height_mm: page height.
        title: document name.

    Returns:
        The SVG document.
    """
    # Espaces de noms écrits tels quels (xmlns, inkscape:…) : ET.register_namespace changerait tout le module ET.
    root = ET.Element("svg", {
        "xmlns": SVG_NS, "xmlns:inkscape": INKSCAPE_NS, "version": "1.1",
        "width": f"{_num(width_mm)}mm", "height": f"{_num(height_mm)}mm",
        "viewBox": f"0 0 {_num(width_mm)} {_num(height_mm)}",
    })
    if title:
        ET.SubElement(root, "title").text = title
    _write_items(root, items, height_mm)
    ET.indent(root)
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode") + "\n"


# -- DXF

def dxf_layer_names(layers):
    """DXF layer names, one per layer and all different: without accents or forbidden characters, 31 characters at
    most; "0" is reserved by AutoCAD, an empty name becomes "LAYER".

    Args:
        layers: export layers.

    Returns:
        One name per layer.
    """
    names, used = [], set()
    for layer in layers:
        base = unicodedata.normalize("NFKD", layer.name or "").encode("ascii", "ignore").decode("ascii")
        base = re.sub(r'[<>/\\":;?*|=`,\s]+', "_", base).strip("_") or "LAYER"
        if base == "0":
            base = "LAYER"
        base = base[:DXF_NAME_MAX]
        name, n = base, 1
        while name.upper() in used:
            n += 1
            suffix = f"_{n}"
            name = base[:DXF_NAME_MAX - len(suffix)] + suffix
        used.add(name.upper())
        names.append(name)
    return names


def aci_color(color):
    """AutoCAD color index of "#rrggbb": for a pure color, the closest hue among red, yellow, green, cyan, blue and
    magenta (a bright green must not fall on a gray); otherwise a gray (8, 9) or black (7, which is displayed
    white on a dark background).

    Args:
        color: "#rrggbb".

    Returns:
        The color index.
    """
    r, g, b = (int(_hex_color(color)[i:i + 2], 16) / 255 for i in (1, 3, 5))
    hue, saturation, value = colorsys.rgb_to_hsv(r, g, b)
    if saturation >= CHROMA_SATURATION and value >= CHROMA_VALUE:
        # Teintes des ACI 1 à 6 : rouge 0°, jaune 60°, vert 120°, cyan 180°, bleu 240°, magenta 300°.
        return round(hue * 6) % 6 + 1
    if value < 0.35:
        return 7
    return 8 if value < 0.75 else 9


def _pair(code, value):
    return f"{code}\n{value}\n"


def dxf_text(layers, width_mm, height_mm):
    """The drawing as R12 DXF, in mm. The coordinates are those of the bed (origin at the bottom left, Y upwards),
    which is also the DXF direction: nothing is flipped.

    Args:
        layers: export layers.
        width_mm: bed width.
        height_mm: bed height.

    Returns:
        The DXF document.
    """
    names = dxf_layer_names(layers)
    out = []
    # En-tête : version, unités (4 = mm), emprise du plateau.
    out += [_pair(0, "SECTION"), _pair(2, "HEADER"),
            _pair(9, "$ACADVER"), _pair(1, "AC1009"),
            _pair(9, "$INSUNITS"), _pair(70, 4),
            _pair(9, "$EXTMIN"), _pair(10, 0.0), _pair(20, 0.0), _pair(30, 0.0),
            _pair(9, "$EXTMAX"), _pair(10, _num(width_mm)), _pair(20, _num(height_mm)), _pair(30, 0.0),
            _pair(0, "ENDSEC")]
    # Tables : type de ligne continu, puis les calques.
    out += [_pair(0, "SECTION"), _pair(2, "TABLES"),
            _pair(0, "TABLE"), _pair(2, "LTYPE"), _pair(70, 1),
            _pair(0, "LTYPE"), _pair(2, "CONTINUOUS"), _pair(70, 0), _pair(3, "Solid line"),
            _pair(72, 65), _pair(73, 0), _pair(40, 0.0),
            _pair(0, "ENDTAB"),
            _pair(0, "TABLE"), _pair(2, "LAYER"), _pair(70, len(layers))]
    for name, layer in zip(names, layers):
        out += [_pair(0, "LAYER"), _pair(2, name), _pair(70, 0), _pair(62, aci_color(layer.color)),
                _pair(6, "CONTINUOUS")]
    out += [_pair(0, "ENDTAB"), _pair(0, "ENDSEC")]
    # Entités : un POLYLINE (fermé ou non) par sous-tracé.
    out += [_pair(0, "SECTION"), _pair(2, "ENTITIES")]
    for name, layer in zip(names, layers):
        for shape in layer.shapes:
            for subpath in shape:
                if not _usable(subpath):
                    continue
                points = flatten(subpath)
                closed = _is_closed(subpath)
                if closed and len(points) > 1:
                    points = points[:-1]
                if len(points) < 2:
                    continue
                out += [_pair(0, "POLYLINE"), _pair(8, name), _pair(66, 1), _pair(70, 1 if closed else 0)]
                for x, y in points:
                    out += [_pair(0, "VERTEX"), _pair(8, name), _pair(10, _num(x)), _pair(20, _num(y)), _pair(30, 0)]
                out.append(_pair(0, "SEQEND"))
                out.append(_pair(8, name))
    out += [_pair(0, "ENDSEC"), _pair(0, "EOF")]
    return "".join(out)
