"""Library models: what their sheet offers before import, and the SVG reading bricks shared with
vector/svg_tree_import.py (which does the import itself, see import_library_svg).

Convention of the models (see resources/library/README.md):
- "Cut" (cutting), "Engrave" (engraving) and, optionally, "Mark" (marking) layers; the color of each path decides
  its layer on import (red, black, green), as for the "Importer" (import) button;
- options: a group whose sublayers are all hidden except one (the default one); the name of the group is the
  label of the choice, the name of each sublayer that of an option. Groups of the same name form a single choice
  (a "Shape" group in Cut and another in Engrave): find_variant_groups;
- replaceable texts (content, font, size): find_texts. A text that hollows the engraving is stored in a <mask>
  and remains replaceable;
- svg_preview applies the chosen options and texts to the file (preview of the sheet, then import).

Coordinates: SVG with Y downwards; editor with Y upwards (origin at the bottom left).
"""
import math
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import NamedTuple

import numpy as np
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QFont, QFontMetricsF, QPainterPath, QPainterPathStroker, QPolygonF, QTransform

from laser_studio.models.vector_objects import TextObject
from laser_studio.vector.fill_rule import rules_differ
from laser_studio.vector.svg_extract import _svg_path_element_to_single
from laser_studio.vector.svg_geometry import user_length

ROLE_CUT = "cut"
ROLE_ENGRAVE = "engrave"
ROLE_MARK = "mark"

# Nom du calque ou du groupe (sans tenir compte des majuscules) -> rôle.
ROLE_NAMES = {"cut": ROLE_CUT, "engrave": ROLE_ENGRAVE, "mark": ROLE_MARK}

# Éléments dont le contenu ne se dessine pas.
NON_RENDERED = {"defs", "metadata", "title", "desc", "namedview", "clipPath", "mask",
                "symbol", "marker", "pattern", "linearGradient", "radialGradient", "style",
                "script", "filter"}

# Taille d'une unité, en mm.
UNIT_MM = {"mm": 1.0, "cm": 10.0, "in": 25.4, "pt": 25.4 / 72, "pc": 25.4 / 6, "px": 25.4 / 96,
           "": 25.4 / 96}

INKSCAPE_NS = "http://www.inkscape.org/namespaces/inkscape"


class SvgImportError(Exception):
    """Unreadable SVG file."""


@dataclass
class VariantGroup:
    """Variant group: `key` (identifier of the group, passed in `variants`), `label` (displayed name), `options`
    [(key, name)] and the option visible in the file (`default`).
    """
    key: str
    label: str
    options: list
    default: str


@dataclass
class TextField:
    """Text of the model editable on import: `key` (passed in `texts`), `label` (displayed name), and what the file
    contains: `text`, `family` (font), `size_mm` (font size, in mm), `bold`.
    """
    key: str
    label: str
    text: str
    family: str = "Sans"
    size_mm: float = 5.0
    bold: bool = False


@dataclass
class TextChange:
    """Change of a text on import (value of `texts`); None: keep what the file says."""
    text: str = None
    family: str = None
    size_mm: float = None


def _text_change(value):
    """Value of `texts`: TextChange, or a plain string (new content)."""
    if value is None or isinstance(value, TextChange):
        return value
    if isinstance(value, dict):
        return TextChange(**value)
    return TextChange(text=str(value))


def _vertical_scale(transform):
    """Vertical scale of a transformation (size of one unit in height)."""
    return math.hypot(transform.m21(), transform.m22()) or 1.0


# -- lecture des attributs

def _local(tag):
    return tag.split("}")[-1] if isinstance(tag, str) else ""


def _attr(elem, name):
    """Attribute `name`, with or without namespace (inkscape:label...)."""
    if name in elem.attrib:
        return elem.attrib[name]
    for key, value in elem.attrib.items():
        if key.split("}")[-1] == name:
            return value
    return None


def _style(elem):
    """Style properties of the element: style="a:b;c:d" attribute and presentation attributes (fill="...",
    display="...").

    Args:
        elem: XML element.

    Returns:
        Property to value.
    """
    props = {}
    for name in ("display", "visibility", "fill", "stroke", "stroke-width", "stroke-linecap",
                 "stroke-linejoin", "font-family", "font-size", "font-weight", "font-style",
                 "text-anchor", "letter-spacing", "opacity"):
        value = elem.attrib.get(name)
        if value is not None:
            props[name] = value.strip()
    for part in (elem.attrib.get("style") or "").split(";"):
        if ":" in part:
            key, value = part.split(":", 1)
            props[key.strip()] = value.strip()
    return props


def _is_hidden(elem):
    style = _style(elem)
    return (style.get("display") == "none" or style.get("visibility") in ("hidden", "collapse")
            or style.get("opacity") in ("0", "0.0"))


def _label(elem):
    """Readable name: inkscape:label, otherwise id."""
    return (_attr(elem, "label") or elem.attrib.get("id") or "").strip()


def _plain(text):
    """Lowercase without accents, to compare names."""
    table = str.maketrans("àâäéèêëîïôöùûüç", "aaaeeeeiioouuuc")
    return text.lower().translate(table)


def role_of_label(label):
    """Role of a layer or group from its exact name ("Cut", "Engrave", "Mark", case insensitive), or None.

    Args:
        label: layer or group name, or None.

    Returns:
        The role, or None.
    """
    return ROLE_NAMES.get((label or "").strip().lower())


def _length_mm(value, default_unit="", px_mm=None):
    """SVG length ("30mm", "12.5", "1in") in mm, or None. `px_mm`: size of a px (or of a length without unit) in mm,
    25.4 / 96 by default (CSS).

    Args:
        value: SVG length, or None.
        default_unit: unit of a bare number.
        px_mm: size of a px in mm, or None.

    Returns:
        The length in mm, or None.
    """
    if value is None:
        return None
    match = re.fullmatch(r"\s*([-+]?[\d.]+(?:[eE][-+]?\d+)?)\s*([a-z%]*)\s*", value)
    if not match or match.group(2) == "%":
        return None
    unit = match.group(2) or default_unit
    if unit in ("", "px"):
        return float(match.group(1)) * (px_mm or UNIT_MM["px"])
    return float(match.group(1)) * UNIT_MM.get(unit, UNIT_MM["px"])


def _numbers(text):
    return [float(v) for v in re.findall(r"[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?", text or "")]


def parse_transform(text):
    """transform attribute -> QTransform (element coordinates -> parent coordinates).

    Args:
        text: `transform` attribute, or None.

    Returns:
        The `QTransform`.
    """
    result = QTransform()
    for name, args in re.findall(r"(matrix|translate|scale|rotate|skewX|skewY)\s*\(([^)]*)\)", text or ""):
        v = _numbers(args)
        t = QTransform()
        if name == "matrix" and len(v) == 6:
            t = QTransform(v[0], v[1], v[2], v[3], v[4], v[5])
        elif name == "translate" and v:
            t.translate(v[0], v[1] if len(v) > 1 else 0.0)
        elif name == "scale" and v:
            t.scale(v[0], v[1] if len(v) > 1 else v[0])
        elif name == "rotate" and v:
            if len(v) >= 3:
                t.translate(v[1], v[2])
                t.rotate(v[0])
                t.translate(-v[1], -v[2])
            else:
                t.rotate(v[0])
        elif name == "skewX" and v:
            t = QTransform(1, 0, math.tan(math.radians(v[0])), 1, 0, 0)
        elif name == "skewY" and v:
            t = QTransform(1, math.tan(math.radians(v[0])), 0, 1, 0, 0)
        # Transformations listées de gauche à droite : la dernière s'applique en premier.
        result = t * result
    return result


def viewbox_transform(viewbox, width, height, aspect="xMidYMid meet"):
    """Transformation from the viewBox (x, y, width, height) to a `width` × `height` area, according to
    preserveAspectRatio (SVG 1.1 § 7.8): "none" stretches, otherwise uniform scale ("meet": everything fits,
    "slice": the area is filled) and alignment xMin / xMid / xMax, yMin / yMid / yMax.

    Args:
        viewbox: (x, y, width, height).
        width: width of the area.
        height: height of the area.
        aspect: `preserveAspectRatio` value.

    Returns:
        The `QTransform`.
    """
    vx, vy, vw, vh = viewbox
    sx, sy = width / vw, height / vh
    parts = (aspect or "xMidYMid meet").replace("defer", "").split()
    align = parts[0] if parts else "xMidYMid"
    t = QTransform()
    if align == "none":
        t.scale(sx, sy)
        t.translate(-vx, -vy)
        return t
    scale = max(sx, sy) if len(parts) > 1 and parts[1] == "slice" else min(sx, sy)
    dx = {"xMin": 0.0, "xMid": 0.5, "xMax": 1.0}.get(align[:4], 0.5) * (width - vw * scale)
    dy = {"YMin": 0.0, "YMid": 0.5, "YMax": 1.0}.get(align[4:], 0.5) * (height - vh * scale)
    t.translate(dx, dy)
    t.scale(scale, scale)
    t.translate(-vx, -vy)
    return t


def _document_transform(root, px_mm=None):
    """Document units -> mm (viewBox, width, height, preserveAspectRatio). `px_mm`: size of a px (or of a length
    without unit) in mm, 25.4 / 96 by default (CSS).

    Args:
        root: root element.
        px_mm: size of a px in mm, or None.

    Returns:
        The `QTransform`.
    """
    px_mm = px_mm or UNIT_MM["px"]
    vb = _numbers(root.attrib.get("viewBox"))
    width = _length_mm(root.attrib.get("width"), px_mm=px_mm)
    height = _length_mm(root.attrib.get("height"), px_mm=px_mm)
    if len(vb) == 4 and vb[2] > 0 and vb[3] > 0:
        # Sans width / height : 1 unité du viewBox = 1 px (taille intrinsèque) ; un seul des deux : l'autre
        # suit les proportions du viewBox.
        if not width and not height:
            width, height = vb[2] * px_mm, vb[3] * px_mm
        elif not width:
            width = height * vb[2] / vb[3]
        elif not height:
            height = width * vb[3] / vb[2]
        return viewbox_transform(vb, width, height, root.attrib.get("preserveAspectRatio"))
    t = QTransform()
    t.scale(px_mm, px_mm)
    return t


def _parse(path):
    try:
        return ET.parse(path).getroot()
    except (ET.ParseError, OSError) as e:
        raise SvgImportError(str(e)) from e


# -- variantes

def _variant_options(group):
    """[(key, name, visible)] if `group` is an option group: at least two named sublayers (or groups), only one
    visible; otherwise None.

    Args:
        group: XML group.

    Returns:
        [(key, name, visible), …], or None.
    """
    children = [c for c in group if _local(c.tag) == "g" and _label(c)]
    if len(children) < 2 or len(children) != len([c for c in group if _local(c.tag) not in NON_RENDERED]):
        return None
    visible = [c for c in children if not _is_hidden(c)]
    if len(visible) != 1:
        return None
    return [(_label(c), _label(c), not _is_hidden(c)) for c in children]


def _chosen_option(group, options, variants):
    """Retained option of a variant group: that of `variants`, otherwise the option visible in the file."""
    chosen = (variants or {}).get(_label(group))
    if chosen in [key for key, _n, _v in options]:
        return chosen
    return next((key for key, _n, visible in options if visible), None)


def _visible_elements(root, variants):
    """Drawn elements (neither hidden nor discarded by an option), in document order: [(element, depth, role, ctm)];
    role: that of the Cut / Engrave / Mark layer containing it, or None; ctm: transformation from the coordinates
    of its parent to the mm of the document. The children of a <text> are not walked. The content of a <mask> is:
    a text that hollows the engraving is stored there, and remains replaceable.

    Args:
        root: root element.
        variants: chosen options, or None.

    Returns:
        [(element, depth, role, ctm), …].
    """
    result = []

    def walk(elem, depth, role, ctm, forced=False):
        tag = _local(elem.tag)
        if (tag in NON_RENDERED and tag != "mask") or (depth > 0 and _is_hidden(elem) and not forced):
            return
        if tag == "g":
            role = role_of_label(_label(elem)) or role
        result.append((elem, depth, role, ctm))
        if tag == "text":
            return
        own = parse_transform(elem.attrib.get("transform")) * ctm
        options = _variant_options(elem) if depth > 0 and tag == "g" else None
        if options:
            chosen = _chosen_option(elem, options, variants)
            for child in elem:
                if _label(child) == chosen:
                    walk(child, depth + 1, role, own, forced=True)
            return
        for child in elem:
            walk(child, depth + 1, role, own)

    walk(root, 0, None, _document_transform(root))
    return result


def find_variant_groups(path):
    """Variant groups of the file (see VariantGroup), in document order. The root layer of the layers is never one
    (a hidden construction layer is not a variant).

    Several groups of the same name form a single choice (options merged, default option of the first one): a
    "Shape" group in Cut and another in Engrave change the cut and the engraving together.

    Args:
        path: SVG file.

    Returns:
        The `VariantGroup` list.
    """
    root = _parse(path)
    groups = []
    by_key = {}

    def walk(elem, depth):
        if _local(elem.tag) in NON_RENDERED or (depth > 0 and _is_hidden(elem)):
            return
        if depth > 0 and _local(elem.tag) == "g":
            options = _variant_options(elem)
            if options:
                default = next((key for key, _n, visible in options if visible), options[0][0])
                found = by_key.get(_label(elem))
                if found is None:
                    found = VariantGroup(_label(elem), _label(elem), [], default)
                    by_key[found.key] = found
                    groups.append(found)
                for key, name, _v in options:
                    if key not in [k for k, _n in found.options]:
                        found.options.append((key, name))
                return
        for child in elem:
            walk(child, depth + 1)

    walk(root, 0)
    return groups


def find_texts(path, variants=None):
    """Imported texts (visible, in a Cut / Engrave / Mark layer, with the chosen options), to offer for modification
    (content, font, size): [TextField]. A multi-line text gives one field per line (key "name#1", "name#2"...).

    Args:
        path: SVG file.
        variants: chosen options, or None.

    Returns:
        The `TextField` list.
    """
    root = _parse(path)
    fields = []
    for elem, _depth, role, ctm in _visible_elements(root, variants):
        if _local(elem.tag) != "text" or role is None:
            continue
        runs = _text_runs(elem, {})
        name = _label(elem)
        if not name:
            continue                 # sans nom ni id : pas de clé pour le remplacer
        scale = _vertical_scale(parse_transform(elem.attrib.get("transform")) * ctm)
        for index, (content, _x, _y, _dx, run_style) in enumerate(runs):
            key = name if len(runs) == 1 else f"{name}#{index + 1}"
            label = name if len(runs) == 1 else f"{name} ({index + 1})"
            fields.append(TextField(key, label, content.strip(), _font_family(run_style),
                                    round(_font_size(run_style) * scale, 2), _is_bold(run_style)))
    return fields


IMAGE_SLOT_ATTRIBUTE = "data-image"


class ImageSlot(NamedTuple):
    """Area of a library model where the user can put an image: `key` (and label of the sheet) is the value of the
    `data-image` attribute of the shape drawing it; `path` its shape in mm, in document coordinates (Y
    downwards), with the chosen options.
    """
    key: str
    path: QPainterPath


def find_image_slots(path, variants=None):
    """Image areas of the model (visible shape carrying the `data-image` attribute, in a layer or not), with the
    chosen options: [ImageSlot]. An area is never imported or drawn: the sheet is what offers to put an image
    there (see library_image.py).

    Args:
        path: SVG file.
        variants: chosen options, or None.

    Returns:
        The `ImageSlot` list.
    """
    root = _parse(path)
    slots = []
    for elem, _depth, _role, ctm in _visible_elements(root, variants):
        key = (elem.attrib.get(IMAGE_SLOT_ATTRIBUTE) or "").strip()
        tag = _local(elem.tag)
        if not key or tag in ("g", "text") or any(slot.key == key for slot in slots):
            continue
        shape = _shape_path(elem, tag)
        if shape is None or shape.isEmpty():
            continue
        slots.append(ImageSlot(key, (parse_transform(elem.attrib.get("transform")) * ctm).map(shape)))
    return slots


# -- import

# Les opérations sur les tracés (union, différence) sont faites à cette échelle :
# Qt aplatit les courbes avec une tolérance d'environ 1 unité, trop grossière en mm.
BOOLEAN_SCALE = 100.0
# Écart toléré entre un trait épaissi et son contour allégé (bien moins qu'un point de laser).
STROKE_TOLERANCE_MM = 0.01


def _stroke_outline(geometry, style, width=None, dashes=None, unit_mm=1.0):
    """Stroke of a shape thickened into an area (shape coordinates), as an SVG viewer draws it: thickness
    `stroke-width` (or `width`, already in user units), ends and angles according to `stroke-linecap` /
    `stroke-linejoin`, dashes `dashes` ((lengths, offset) in user units, see svg_tree_import). `unit_mm`: size of
    a unit in mm, so that curves are as fine in a small enlarged drawing (24 unit icon) as in a large one. None
    without visible stroke.

    Args:
        geometry: path of the shape.
        style: computed style.
        width: stroke width in user units, or None.
        dashes: (lengths, offset), or None.
        unit_mm: size of a unit in mm.

    Returns:
        The area, or None.
    """
    stroke = (style.get("stroke") or "none").strip().lower()
    if width is None:
        width = (_numbers(style.get("stroke-width")) or [1.0])[0]
    if stroke in ("none", "transparent") or width <= 0:
        return None
    scale = BOOLEAN_SCALE * unit_mm
    if scale <= 0:
        return None
    stroker = QPainterPathStroker()
    stroker.setWidth(width * scale)
    stroker.setCapStyle({"round": Qt.PenCapStyle.RoundCap, "square": Qt.PenCapStyle.SquareCap}.get(
        (style.get("stroke-linecap") or "butt").strip(), Qt.PenCapStyle.FlatCap))
    stroker.setJoinStyle({"round": Qt.PenJoinStyle.RoundJoin, "bevel": Qt.PenJoinStyle.BevelJoin}.get(
        (style.get("stroke-linejoin") or "miter").strip(), Qt.PenJoinStyle.MiterJoin))
    miter = _numbers(style.get("stroke-miterlimit"))
    if miter:
        stroker.setMiterLimit(max(1.0, miter[0]))
    if dashes:
        # Qt compte les tirets en épaisseurs de trait.
        stroker.setDashPattern([max(v / width, 1e-6) for v in dashes[0]])
        stroker.setDashOffset(dashes[1] / width)
    outline = stroker.createStroke(QTransform.fromScale(scale, scale).map(geometry))
    if rules_differ(outline):
        # Le trait se recoupe (aux angles) : surface sans recouvrements, lisible en pair-impair comme le reste
        # de la gravure. Qt l'aplatit en milliers de petites droites : allégée à STROKE_TOLERANCE_MM près.
        outline = _fewer_points(outline.simplified(), STROKE_TOLERANCE_MM * BOOLEAN_SCALE)
    outline = QTransform.fromScale(1 / scale, 1 / scale).map(outline)
    outline.setFillRule(Qt.FillRule.OddEvenFill)
    return outline


def _fewer_points(path, tolerance):
    """Closed contours of `path` with fewer points, within `tolerance`."""
    import cv2     # lourd à charger : seulement quand un trait en a besoin
    corner = path.boundingRect().topLeft()     # float32 d'OpenCV : près de zéro, pour rester précis
    result = QPainterPath()
    for polygon in path.toSubpathPolygons():
        points = np.array([(p.x() - corner.x(), p.y() - corner.y()) for p in polygon], dtype=np.float32)
        kept = cv2.approxPolyDP(points, tolerance, True).reshape(-1, 2)
        if len(kept) >= 3:
            result.addPolygon(QPolygonF([QPointF(x + corner.x(), y + corner.y()) for x, y in kept.tolist()]))
            result.closeSubpath()
    return result


def _inherited(style):
    """Properties passed to children (not display or opacity)."""
    return {k: v for k, v in style.items() if k not in ("display", "visibility", "opacity")}


def _shape_path(elem, tag, length=None):
    """Geometry of an SVG shape in its own coordinates, or None. `length(name, default)`: value of a length
    attribute in user units (units, percentages: see svg_tree_import); by default, the first number of the
    attribute.

    Args:
        elem: XML element.
        tag: its local name.
        length: function reading a length attribute, or None.

    Returns:
        The `QPainterPath`, or None.
    """
    a = elem.attrib
    f = length or (lambda name, default=0.0: (_numbers(a.get(name)) or [default])[0])
    path = QPainterPath()
    if tag == "path":
        d = a.get("d")
        return _svg_path_element_to_single(d) if d else None
    if tag == "rect":
        w, h = f("width"), f("height")
        if w <= 0 or h <= 0:
            return None
        rx, ry = a.get("rx"), a.get("ry")
        rx_v = f("rx") if rx is not None else (f("ry") if ry is not None else 0.0)
        ry_v = f("ry") if ry is not None else rx_v
        rx_v, ry_v = min(rx_v, w / 2), min(ry_v, h / 2)
        if rx_v > 0 or ry_v > 0:
            path.addRoundedRect(f("x"), f("y"), w, h, rx_v, ry_v)
        else:
            path.addRect(f("x"), f("y"), w, h)
        return path
    if tag == "circle":
        r = f("r")
        if r <= 0:
            return None
        path.addEllipse(QPointF(f("cx"), f("cy")), r, r)
        return path
    if tag == "ellipse":
        rx, ry = f("rx"), f("ry")
        if rx <= 0 or ry <= 0:
            return None
        path.addEllipse(QPointF(f("cx"), f("cy")), rx, ry)
        return path
    if tag in ("polygon", "polyline"):
        v = _numbers(a.get("points"))
        if len(v) < 4:
            return None
        path.addPolygon(QPolygonF([QPointF(v[i], v[i + 1]) for i in range(0, len(v) - 1, 2)]))
        if tag == "polygon":
            path.closeSubpath()
        return path
    if tag == "line":
        path.moveTo(f("x1"), f("y1"))
        path.lineTo(f("x2"), f("y2"))
        return path
    return None


# -- textes

def _font_family(style):
    family = (style.get("font-family") or "Sans").split(",")[0].strip().strip("'\"")
    return family or "Sans"


def _is_bold(style):
    weight = (style.get("font-weight") or "normal").lower()
    return weight in ("bold", "bolder") or (weight.isdigit() and int(weight) >= 600)


def _font_size(style):
    return (_numbers(style.get("font-size")) or [16.0])[0]


def _line_height(style):
    """Line height in document units (Inkscape: "1.25", "125%" or "12.8px")."""
    size = _font_size(style)
    value = (style.get("line-height") or "").strip()
    number = (_numbers(value) or [None])[0]
    if number is None:
        return 1.25 * size
    if value.endswith("%"):
        return number / 100 * size
    if re.search(r"[a-z]", value):
        return number
    return number * size


def _span_style(parent, elem):
    """Style of a <tspan> (or of a <text> read alone), its font size brought to user units: "12pt", "1.5em" and
    "65%" (of the font of `parent`) included.

    Args:
        parent: style of the parent.
        elem: the element.

    Returns:
        The computed style.
    """
    own = _inherited(_style(elem))
    size = own.get("font-size")
    if size is not None:
        inherited = _font_size(parent)
        own["font-size"] = (f"{(_numbers(size) or [100.0])[0] / 100 * inherited:g}" if size.endswith("%")
                            else f"{user_length(size, font_size=inherited, default=inherited):g}")
    return {**parent, **own}


def _text_runs(text_elem, style):
    """[[text, x, y, dx, style]]: one line per positioned <tspan> (x, y, dx, dy), otherwise the whole text in one
    line. x None: the line follows the previous one, up to `dx` (superscript, subscript). Like Inkscape, a
    sodipodi:role="line" line is placed below the previous one (x and y of the text, plus one line height per
    line), whatever its own coordinates. `style`: computed style of the <text> ({}: read here).

    Args:
        text_elem: `<text>` element.
        style: computed style, {} to read it.

    Returns:
        [[text, x, y, dx, style], …].
    """
    # shortcut: une seule valeur par attribut (dx="0 2 4" lettre par lettre non lu), et les <tspan> imbriqués
    # ne se placent pas ; à revoir si des fichiers réels s'en servent.
    style = dict(style) or _span_style({}, text_elem)

    def shift(elem, name, elem_style):
        first = (elem.attrib.get(name) or "").replace(",", " ").split()[:1]
        return user_length(first[0], name[1], font_size=_font_size(elem_style)) if first else 0.0

    x0 = (_numbers(text_elem.attrib.get("x")) or [0.0])[0] + shift(text_elem, "dx", style)
    y0 = (_numbers(text_elem.attrib.get("y")) or [0.0])[0] + shift(text_elem, "dy", style)
    y = y0
    runs = []

    def add(text, x=None, dx=0.0, run_style=style, placed=False):
        """Add `text` to the last line, or start one (first, or positioned).

        Args:
            text: text to add.
            x: position, or None.
            dx: horizontal shift.
            run_style: style of the run.
            placed: start a new line.
        """
        text = re.sub(r"\s+", " ", text or "")
        if runs and not placed:
            runs[-1][0] = (runs[-1][0] + text).replace("  ", " ")
        elif text.strip():
            x = x0 if x is None and not runs else x
            runs.append([text if x is None else text.lstrip(), x, y, dx, run_style])

    add(text_elem.text)
    line = 0
    for tspan in text_elem:
        if _local(tspan.tag) != "tspan":
            continue
        if not _is_hidden(tspan):
            span_style = _span_style(style, tspan)
            content = "".join(tspan.itertext())
            xs, ys = _numbers(tspan.attrib.get("x")), _numbers(tspan.attrib.get("y"))
            dx, dy = shift(tspan, "dx", span_style), shift(tspan, "dy", span_style)
            if _attr(tspan, "role") == "line":
                y = y0 + line * _line_height(span_style)
                line += 1
                add(content, x0, 0.0, span_style, placed=True)
            elif content:
                # Une ligne vide (« <tspan dy="1.2em"> </tspan> ») descend quand même la suivante.
                y = (ys[0] if ys else y) + dy
                add(content, xs[0] + dx if xs else None, 0.0 if xs else dx, span_style,
                    placed=bool(xs or ys or dx or dy or not runs))
        add(tspan.tail)
    return runs


@dataclass
class _GlyphRun:
    """A line of text as the SVG draws it: content, font, and its path (`path`) and box (`box`) in mm, Y downwards."""
    text: str
    family: str
    bold: bool
    italic: bool
    path: QPainterPath
    box: object
    angle_deg: float = 0.0       # rotation du texte dans le SVG (sens horaire, Y vers le bas)
    upright_box: object = None   # boîte du texte remis droit : sa taille donne celle du texte
    baseline_mm: float = 0.0     # ordonnée de la ligne de base en mm, Y vers le bas (texte droit)
    size_mm: float = 0.0         # taille de la police en mm : celle que la fiche de la bibliothèque propose


def _text_glyphs(text_elem, ctm, style, changes=None):
    """Lines of a <text> (see _GlyphRun), modified by `changes` ({key: TextChange or new content}, see find_texts)."""
    changes = changes or {}
    ctm = parse_transform(text_elem.attrib.get("transform")) * ctm
    runs = _text_runs(text_elem, style)
    name = _label(text_elem)
    lines = []           # une entrée par suite de textes qui partagent un x : [x, ancrage, largeur, textes]
    pen = 0.0
    for index, (content, x, y, dx, run_style) in enumerate(runs):
        key = name if len(runs) == 1 else f"{name}#{index + 1}"
        change = _text_change(changes.get(key)) or TextChange()
        if change.text is not None:
            content = change.text
        size = _font_size(run_style)
        if change.size_mm:
            size = change.size_mm / _vertical_scale(ctm)      # mm -> unités du texte
        if size <= 0 or not content.strip():
            continue
        family = change.family or _font_family(run_style)
        bold = _is_bold(run_style)
        italic = (run_style.get("font-style") or "").lower() in ("italic", "oblique")
        font = QFont(family)
        font.setPixelSize(max(1, round(size * 100)))     # précision : dessiné en grand, puis réduit
        font.setBold(bold)
        font.setItalic(italic)
        spacing = user_length(run_style.get("letter-spacing"), "x", font_size=size)
        if spacing:
            font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, spacing * 100)
        text = content.strip()
        glyphs = QPainterPath()
        glyphs.addText(0, 0, font, text)
        if x is not None or not lines:
            lines.append([x or 0.0, (run_style.get("text-anchor") or "start").lower(), 0.0, []])
            pen = 0.0
        metrics = QFontMetricsF(font)
        start = pen + dx + metrics.horizontalAdvance(content[:len(content) - len(content.lstrip())]) / 100
        pen += dx + metrics.horizontalAdvance(content) / 100
        # L'espace après la dernière lettre compte dans la largeur, comme dans les navigateurs.
        lines[-1][2] = start + glyphs.boundingRect().right() / 100 + spacing
        lines[-1][3].append((start, y, text, family, bold, italic, size, glyphs))
    result = []
    for x, anchor, width, parts in lines:
        x += {"middle": -width / 2, "end": -width}.get(anchor, 0.0)
        for start, y, text, family, bold, italic, size, glyphs in parts:
            full = QTransform(0.01, 0, 0, 0.01, x + start, y) * ctm
            mapped = full.map(glyphs)
            box = mapped.boundingRect()
            if box.isEmpty():
                continue
            angle = math.degrees(math.atan2(full.m12(), full.m11()))
            upright = None
            if abs(angle) > 0.01:
                # Texte pivoté (rotate, matrix) : taille mesurée sur le texte remis droit.
                upright = (full * QTransform().rotate(-angle)).map(glyphs).boundingRect()
            result.append(_GlyphRun(text, family, bold, italic, mapped, box, angle, upright,
                                    baseline_mm=full.map(QPointF(0.0, 0.0)).y(),
                                    size_mm=size * _vertical_scale(ctm)))
    return result


def _text_object(run):
    """Editable text object of the editor (then placed by _fit_text)."""
    return TextObject(text=run.text, font_family=run.family, size_mm=1.0, bold=run.bold, italic=run.italic)


def _fit_rotated_text(obj, run, bed_h_mm):
    """Like _fit_text, for a text rotated in the SVG: size and spacing from the straightened text, then rotated
    around the centre of its path (opposite direction in the editor, Y upwards).

    Args:
        obj: text object, modified in place.
        run: imported text run.
        bed_h_mm: bed height.
    """
    if not run.upright_box:
        _fit_text(obj, run.box, bed_h_mm)
        return
    center = run.box.center()
    upright = QRectF(run.upright_box)
    upright.moveCenter(center)
    _fit_text(obj, upright, bed_h_mm)
    pivot_x, pivot_y = center.x(), bed_h_mm - center.y()
    rotation = QTransform().rotate(-run.angle_deg)
    dx, dy = rotation.map(obj.x_mm - pivot_x, obj.y_mm - pivot_y)
    obj.x_mm, obj.y_mm = pivot_x + dx, pivot_y + dy
    obj.rotation_deg = -run.angle_deg % 360.0


def _fit_text(obj, box, bed_h_mm):
    """Bring the text object to the height of `box` and centre it on it (editor coordinates, Y upwards). A text
    stretched in width in the SVG (scale(1.04, 0.96)...) cannot be in the editor: the width difference is made up
    by letter spacing.

    Args:
        obj: text object, modified in place.
        box: rectangle of the SVG text.
        bed_h_mm: bed height.
    """
    obj.x_mm = obj.y_mm = 0.0
    height = obj.world_path().boundingRect().height()
    if height > 0:
        obj.size_mm *= box.height() / height
    width = obj.world_path().boundingRect().width()
    gaps = len(obj.text) - 1
    if gaps > 0 and width > 0 and abs(box.width() - width) > 0.01 * width:
        obj.letter_spacing_mm = (box.width() - width) / gaps
    current = obj.world_path().boundingRect()
    target_cx = box.center().x()
    target_cy = bed_h_mm - box.center().y()
    obj.x_mm += target_cx - current.center().x()
    obj.y_mm += target_cy - current.center().y()


# -- fiche détail de la bibliothèque


def _set_style(elem, props):
    """Replace properties of the style attribute of `elem`."""
    if not props:
        return
    kept = [p for p in (elem.attrib.get("style") or "").split(";")
            if p.strip() and p.split(":", 1)[0].strip() not in props]
    elem.attrib["style"] = ";".join(kept + [f"{k}:{v}" for k, v in props.items()])
    for name in props:
        elem.attrib.pop(name, None)


def _set_visible(elem, visible):
    style = [p for p in (elem.attrib.get("style") or "").split(";")
             if p.strip() and not p.strip().startswith("display")]
    style.append("display:inline" if visible else "display:none")
    elem.attrib["style"] = ";".join(style)
    elem.attrib.pop("display", None)


def svg_preview(path, variants=None, texts=None, drop_hidden=False):
    """SVG content (bytes) as it will be imported, for the preview of the sheet: only the chosen option of each
    variant group is visible, texts are replaced (`texts`), and Inkscape text lines (sodipodi:role="line")
    receive their real position (an SVG viewer that does not know Inkscape would place them at 0, 0). `texts`: as
    for find_texts (content, font, size). `drop_hidden`: what remains hidden (unchosen options, construction
    layer) is removed from the file, for import: nothing of it reaches the editor.

    Args:
        path: SVG file.
        variants: chosen options, or None.
        texts: replaced texts, or None.
        drop_hidden: remove what is hidden.

    Returns:
        The SVG as bytes.

    Raises:
        SvgImportError: unreadable file.
    """
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    ET.register_namespace("inkscape", INKSCAPE_NS)
    ET.register_namespace("sodipodi", "http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd")
    try:
        tree = ET.parse(path)
    except (ET.ParseError, OSError) as e:
        raise SvgImportError(str(e)) from e
    root = tree.getroot()
    texts = texts or {}

    for elem, depth, _role, ctm in _visible_elements(root, variants):
        tag = _local(elem.tag)
        if depth > 0 and tag == "g":
            options = _variant_options(elem)
            if options:
                chosen = _chosen_option(elem, options, variants)
                for child in elem:
                    if _label(child):
                        _set_visible(child, _label(child) == chosen)
        if tag != "text":
            continue
        x0 = elem.attrib.get("x", "0")
        y0 = (_numbers(elem.attrib.get("y")) or [0.0])[0]
        style = {**_inherited(_style(elem))}
        spans = [t for t in elem if _local(t.tag) == "tspan" and not _is_hidden(t)]
        line = 0
        for tspan in spans:
            if _attr(tspan, "role") == "line":
                span_style = {**style, **_inherited(_style(tspan))}
                tspan.attrib["x"] = x0
                tspan.attrib["y"] = f"{y0 + line * _line_height(span_style):.4f}"
                line += 1
        name = _label(elem)
        lines = [t for t in spans if "".join(t.itertext()).strip()] or ([elem] if (elem.text or "").strip() else [])
        scale = _vertical_scale(parse_transform(elem.attrib.get("transform")) * ctm)
        for index, target in enumerate(lines):
            key = name if len(lines) == 1 else f"{name}#{index + 1}"
            change = _text_change(texts.get(key))
            if change is None:
                continue
            if change.text is not None:
                for child in list(target):
                    target.remove(child)
                target.text = change.text
            props = {}
            if change.family:
                props["font-family"] = f"'{change.family}'"
                props["-inkscape-font-specification"] = f"'{change.family}'"
            if change.size_mm:
                props["font-size"] = f"{change.size_mm / scale:.4f}px"
            for node in {target, elem}:
                _set_style(node, props)
    if drop_hidden:
        parents = {child: parent for parent in root.iter() for child in parent}
        for elem in [e for e in root.iter() if e is not root and (_is_hidden(e) or IMAGE_SLOT_ATTRIBUTE in e.attrib)]:
            if elem in parents and elem in list(parents[elem]):
                parents[elem].remove(elem)
    return ET.tostring(root, encoding="utf-8")
