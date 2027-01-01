"""Parametric models described by a file, without Qt: `drawing.json`, in the folder of a model, gives the parts by their
corners, in millimetres or as formulas of the settings (format explained in resources/library/README.md).

    values   {name: formula}                 intermediate values, each one from those above it
    tenons   {name: {from, to, size, …}}     rows of tenons, shared by the two sides of a joint
    pieces   {name: {outline, shapes}}       outline: corners, and between two corners {"tenons": row} or
             {name: {mirror}}                {"notches": row}; shapes: circle, rect, polygon, slots, text
    layout   {rows, gap, margin}             the parts on the sheet

The library can be downloaded: this is data, never code. Everything read is checked, and everything computed is bounded
(MAX_*): a wrong description raises `DrawingError`, never anything else. A key this version does not know is a tool of a
later version (`NewerToolError`): nothing is ignored in silence. A new tool is added here, with a higher
catalog.MODEL_FORMAT.
"""
import hashlib
import json
import math
import re
from html import escape

from .formula import FUNCTIONS, NAME, DrawingError, Formula, NewerToolError

FILE_NAME = "drawing.json"
MAX_BYTES = 128 * 1024          # size of the file
MAX_PIECES = 100                # parts described, and parts placed on the sheet
MAX_ITEMS = 2000                # entries of a list or of a table
MAX_TENONS = 1000               # tenons of a row
MAX_REPEAT = 1000               # copies of a shape
MAX_OPERATIONS = 200_000        # formulas, points and shapes of a whole drawing (about 0.2 s)
MAX_SVG = 2_000_000             # characters of the SVG
MAX_MM = 10_000.0               # coordinates and sheet
MIN_MM = 0.01                   # smallest size of a shape or of a tenon
LAYERS = ("cut", "engrave")
INDEX = "i"                     # number of the copy (0, 1, 2…) in the formulas of a repeated shape
_TOLERANCE = 1e-6
_FONT = re.compile(r"[A-Za-z0-9][A-Za-z0-9 -]{0,39}", re.ASCII)
_COMMENT = "comment"
_TOOLS = ("circle", "rect", "polygon", "slots", "text")


def _table(data, where, required=(), optional=()):
    """Check that `data` is a table with these keys; an unknown key belongs to a later version."""
    if not isinstance(data, dict):
        raise DrawingError("structure", where)
    for key in data:
        if key not in required and key not in optional and key != _COMMENT:
            raise NewerToolError(f"{where}: {key[:40]}")
    for key in required:
        if key not in data:
            raise DrawingError("missing", f"{where}: {key}")
    return data


def _entries(data, where, kind=dict):
    if not isinstance(data, kind):
        raise DrawingError("structure", where)
    if len(data) > MAX_ITEMS:
        raise DrawingError("limit", f"{where} ({len(data)} > {MAX_ITEMS})")
    return data


def _string(data, where, longest=100):
    """Displayed text: no control character (refused by XML), escaped when written."""
    if not isinstance(data, str) or not data.strip() or not data.isprintable():
        raise DrawingError("structure", where)
    if len(data) > longest:
        raise DrawingError("limit", f"{where} ({len(data)} > {longest})")
    return data


def _unique(pairs):
    """JSON table; a key written twice would silently hide the first one."""
    table = {}
    for key, value in pairs:
        if key in table:
            raise DrawingError("twice", key[:40])
        table[key] = value
    return table


def _not_a_number(text):
    raise DrawingError("number", text)


class _Run:
    """One calculation of a drawing: the values, and what remains of the allowed work."""

    def __init__(self, values):
        self.values = dict(values)
        self.rows = {}
        self._left = MAX_OPERATIONS

    def spend(self, count):
        self._left -= count
        if self._left < 0:
            raise DrawingError("limit", f"{MAX_OPERATIONS}")

    def number(self, formula):
        self.spend(formula.cost)
        return formula.compute(self.values)

    def mm(self, formula, smallest=-MAX_MM):
        """A length or a coordinate, between `smallest` and MAX_MM."""
        value = self.number(formula)
        if not smallest <= value <= MAX_MM:
            raise DrawingError("size", f"{formula.where} = {value:g}")
        return value


class Drawing:
    """The description of a model, read and checked; `svg` computes it. `digest`: fingerprint of the file."""

    def __init__(self, text, settings):
        """Read a description.

        Args:
            text: content of drawing.json, in bytes.
            settings: keys of the settings of the model, usable in the formulas.

        Raises:
            DrawingError: wrong description; NewerToolError if it asks for a more recent version.
        """
        if len(text) > MAX_BYTES:
            raise DrawingError("limit", f"{FILE_NAME} ({len(text)} > {MAX_BYTES})")
        self.digest = hashlib.sha1(text).hexdigest()
        try:
            data = json.loads(text.decode("utf-8-sig"), object_pairs_hook=_unique, parse_constant=_not_a_number)
        except DrawingError:
            raise
        except (ValueError, RecursionError) as e:
            raise DrawingError("json", str(e)[:200]) from e
        _table(data, FILE_NAME, ("title", "pieces", "layout"), ("values", "tenons"))
        self._names = set(settings)
        self._title = _string(data["title"], "title", 200)
        self._values = self._read_values(data.get("values", {}))
        self._rows = {}
        for name, row in _entries(data.get("tenons", {}), "tenons").items():
            if name != _COMMENT:
                if not NAME.fullmatch(name):
                    raise DrawingError("reserved", f"tenons: {name[:40]}")
                self._rows[name] = self._read_row(row, f"tenons/{name}")
        self._pieces = self._read_pieces(data["pieces"])
        self._read_layout(data["layout"])

    # -- reading

    def _formula(self, source, where, more=()):
        return Formula(source, self._names.union(more) if more else self._names, where)

    def _formulas(self, table, where, keys, more=()):
        return {key: self._formula(table[key], f"{where}/{key}", more) for key in keys if key in table}

    def _read_values(self, data):
        values = []
        for name, source in _entries(data, "values").items():
            if name == _COMMENT:
                continue
            if not NAME.fullmatch(name) or name in self._names or name in FUNCTIONS or name == INDEX:
                raise DrawingError("reserved", f"values: {name[:40]}")
            values.append((name, self._formula(source, f"values/{name}")))
            self._names.add(name)           # usable from the next line on: no circular reference possible
        return values

    def _read_row(self, data, where):
        keys = ("from", "to", "size", "margin", "spacing", "at_least")
        table = _table(data, where, keys[:5], keys[5:])
        return self._formulas({"at_least": 2, **table}, where, keys)

    def _row_name(self, name, where):
        if not isinstance(name, str) or name not in self._rows:
            raise DrawingError("name", f"{where}: {str(name)[:40]}")
        return name

    def _read_pieces(self, data):
        pieces = {}
        for name, piece in _entries(data, "pieces").items():
            if name == _COMMENT:
                continue
            where = f"pieces/{_string(name, 'pieces', 60)}"
            if isinstance(piece, dict) and "mirror" in piece:
                source = _table(piece, where, ("mirror",))["mirror"]
                if not isinstance(source, str) or source not in pieces or isinstance(pieces[source], str):
                    raise DrawingError("name", f"{where}/mirror: {str(source)[:40]}")
                pieces[name] = source
                continue
            _table(piece, where, ("outline",), ("shapes",))
            shapes = _entries(piece.get("shapes", []), f"{where}/shapes", list)
            pieces[name] = (self._read_outline(piece["outline"], f"{where}/outline"),
                            [self._read_shape(shape, f"{where}/shapes/{n}") for n, shape in enumerate(shapes, 1)])
        if not 0 < len(pieces) <= MAX_PIECES:
            raise DrawingError("limit", f"pieces ({len(pieces)}, 1-{MAX_PIECES})")
        return pieces

    def _read_outline(self, data, where):
        """("corners", [(corner, side to the next one or None)]), or a shape: ("circle" or "rect", formulas)."""
        if isinstance(data, dict):
            _table(data, where, (), ("circle", "rect"))
            tool, table = self._read_tool(data, where, ())
            return tool, table
        corners = []
        for n, item in enumerate(_entries(data, where, list), 1):
            place = f"{where}/{n}"
            if isinstance(item, dict):
                if not corners or corners[-1][1] is not None:
                    raise DrawingError("structure", place)
                corners[-1][1] = self._read_side(item, place)
            else:
                corners.append([self._read_point(item, place), None])
        if len(corners) < 3:
            raise DrawingError("structure", where)
        return "corners", corners

    def _read_point(self, data, where, more=()):
        if not isinstance(data, list) or len(data) != 2:
            raise DrawingError("structure", where)
        return tuple(self._formula(source, where, more) for source in data)

    def _read_side(self, data, where):
        _table(data, where, (), ("tenons", "notches", "depth", "reverse_from"))
        kinds = [kind for kind in ("tenons", "notches") if kind in data]
        if len(kinds) != 1:
            raise DrawingError("structure", where)
        formulas = self._formulas({"depth": "thickness", **data}, where, ("depth", "reverse_from"))
        if kinds[0] == "notches":
            formulas["clearance"] = self._formula("clearance", where)
        return kinds[0], self._row_name(data[kinds[0]], where), formulas

    def _read_tool(self, data, where, more):
        tools = [tool for tool in _TOOLS if tool in data]
        if len(tools) != 1:
            raise DrawingError("structure", where)
        tool, where = tools[0], f"{where}/{tools[0]}"
        table = data[tool]
        if tool == "polygon":
            points = _entries(table, where, list)
            if len(points) < 3:
                raise DrawingError("structure", where)
            return tool, [self._read_point(point, f"{where}/{n}", more) for n, point in enumerate(points, 1)]
        if tool == "circle":
            return tool, self._formulas(_table(table, where, ("x", "y", "diameter")), where, table, more)
        if tool == "rect":
            keys = ("x", "y", "width", "height", "radius")
            return tool, self._formulas({"radius": 0, **_table(table, where, keys[:4], keys[4:])}, where, keys, more)
        if tool == "slots":
            _table(table, where, ("tenons",), ("x", "y", "width", "reverse_from"))
            if ("x" in table) == ("y" in table):
                raise DrawingError("structure", where)
            formulas = self._formulas({"width": "thickness + clearance", **table}, where,
                                      ("x", "y", "width", "reverse_from"), more)
            formulas["clearance"] = self._formula("clearance", where)
            return tool, (self._row_name(table["tenons"], where), formulas)
        keys = ("x", "y", "size")
        _table(table, where, ("content", *keys), ("label", "font", "bold"))
        content = _string(table["content"], f"{where}/content", 200)
        font, bold = table.get("font", "Rubik"), table.get("bold", False)
        if not isinstance(font, str) or not _FONT.fullmatch(font) or not isinstance(bold, bool):
            raise DrawingError("structure", where)
        label = _string(table.get("label", content[:60]), f"{where}/label", 60)
        return tool, (content, label, font, bold, self._formulas(table, where, keys, more))

    def _read_shape(self, data, where):
        _table(data, where, (), (*_TOOLS, "layer", "when", "repeat"))
        layer = data.get("layer", "engrave" if "text" in data else "cut")
        if not isinstance(layer, str) or layer not in LAYERS:
            raise NewerToolError(f"{where}/layer: {str(layer)[:40]}")
        if "text" in data and layer != "engrave":
            raise NewerToolError(f"{where}/text: {layer}")
        control = self._formulas(data, where, ("when", "repeat"))
        return layer, control, *self._read_tool(data, where, (INDEX,) if "repeat" in control else ())

    def _read_layout(self, data):
        _table(data, "layout", ("rows",), ("gap", "margin"))
        self._sheet = self._formulas({"gap": 5, "margin": 5, **data}, "layout", ("gap", "margin"))
        self._sheet_rows = []
        placed = []
        for n, row in enumerate(_entries(data["rows"], "layout/rows", list), 1):
            names = _entries(row, f"layout/rows/{n}", list)
            for name in names:
                if not isinstance(name, str) or name not in self._pieces:
                    raise DrawingError("name", f"layout/rows/{n}: {str(name)[:40]}")
            if not names:
                raise DrawingError("structure", f"layout/rows/{n}")
            self._sheet_rows.append(names)
            placed += names
        if len(placed) > MAX_PIECES:
            raise DrawingError("limit", f"layout/rows ({len(placed)} > {MAX_PIECES})")
        for name in self._pieces:
            if name not in placed:
                raise DrawingError("missing", f"layout/rows: {name}")

    # -- calculation

    def svg(self, values):
        """The drawing for these settings: Cut and Engrave layers, as the other models of the library.

        Args:
            values: {key of a setting: value}, for every setting.

        Returns:
            The SVG document.

        Raises:
            DrawingError: these settings give an impossible or too large drawing.
        """
        run = _Run(values)
        for name, formula in self._values:
            run.values[name] = run.number(formula)
        for name, row in self._rows.items():
            run.rows[name] = _tenons(run, row, name)
        pieces = {}
        for name, piece in self._pieces.items():
            pieces[name] = _mirrored(pieces[piece]) if isinstance(piece, str) else self._piece(run, name, piece)
        return self._write(run, pieces)

    def _piece(self, run, name, piece):
        """(shapes, box): each shape is (layer, kind, data); the outline is the first one."""
        (kind, outline), contents = piece
        where = f"pieces/{name}/outline"
        if kind == "corners":
            drawn = [("polygon", _outline(run, outline, where))]
        else:
            drawn = _shape(run, kind, outline)
        box = _box(*drawn[0])
        if box[2] - box[0] < MIN_MM or box[3] - box[1] < MIN_MM:
            raise DrawingError("size", where)
        shapes = [("cut", *drawn[0])]
        for layer, control, tool, data in contents:
            if "when" in control and not run.number(control["when"]):
                continue
            count = 1
            if "repeat" in control:
                count = int(run.number(control["repeat"]))
                if count > MAX_REPEAT:
                    raise DrawingError("limit", f"{control['repeat'].where} ({count} > {MAX_REPEAT})")
            for index in range(count):
                if "repeat" in control:
                    run.values[INDEX] = float(index)
                shapes += [(layer, *shape) for shape in _shape(run, tool, data)]
        return shapes, box

    def _write(self, run, pieces):
        gap, margin = (run.mm(self._sheet[key], 0.0) for key in ("gap", "margin"))
        layers = {layer: [] for layer in LAYERS}
        ids, labels = set(), set()
        top, sheet_w = margin, 0.0
        for names in self._sheet_rows:
            left, row_h = margin, 0.0
            for name in names:
                shapes, (x0, y0, x1, y1) = pieces[name]
                ident = _free(re.sub(r"[^a-z0-9_-]", "_", name.lower()), ids, "_")
                for n, (layer, kind, data) in enumerate(shapes):
                    run.spend(len(data) if kind == "polygon" else 1)
                    own = f'id="{ident}" inkscape:label="{escape(name)}"' if n == 0 else (
                        f'id="{_free(f"{ident}_{n}", ids, "_")}"')
                    layers[layer].append("  " + _element(kind, _moved(kind, data, left - x0, top - y0), own, labels))
                left += x1 - x0 + gap
                row_h = max(row_h, y1 - y0)
            sheet_w = max(sheet_w, left - gap + margin)
            top += row_h + gap
        sheet_h = top - gap + margin
        if max(sheet_w, sheet_h) > MAX_MM:
            raise DrawingError("size", f"layout: {sheet_w:.0f} x {sheet_h:.0f} mm")
        svg = [
            '<?xml version="1.0" encoding="UTF-8" standalone="no"?>',
            (f'<svg version="1.1" width="{sheet_w:.2f}mm" height="{sheet_h:.2f}mm" '
             f'viewBox="0 0 {sheet_w:.2f} {sheet_h:.2f}"'),
            '     xmlns="http://www.w3.org/2000/svg"',
            '     xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape">',
            f'<title>{escape(self._title)}</title>',
            ('<g inkscape:groupmode="layer" id="cut" inkscape:label="Cut" fill="none" stroke="#ff0000" '
             'stroke-width="0.15">'),
            *layers["cut"], '</g>',
        ]
        if layers["engrave"]:
            svg += ['<g inkscape:groupmode="layer" id="engrave" inkscape:label="Engrave" fill="#000000" stroke="none">',
                    *layers["engrave"], '</g>']
        content = "\n".join([*svg, '</svg>'])
        if len(content) > MAX_SVG:
            raise DrawingError("limit", f"SVG ({len(content)} > {MAX_SVG})")
        return content


def _free(name, used, separator):
    """`name`, or `name_2`, `name_3`… if it is already used."""
    found, n = name, 1
    while found in used:
        n += 1
        found = f"{name}{separator}{n}"
    used.add(found)
    return found


def _tenons(run, row, name):
    """Tenons of a row, spread evenly between `from` and `to`: [(from, to)], at least one. The first and the last stay
    at `margin` from the ends; the distance between two is close to `spacing`, and never less than twice their size.
    """
    start, end = run.mm(row["from"]), run.mm(row["to"])
    size, spacing = run.mm(row["size"], MIN_MM), run.mm(row["spacing"], MIN_MM)
    margin, at_least = run.mm(row["margin"], 0.0), run.number(row["at_least"])
    if end - start < size:
        raise DrawingError("fit", f"tenons/{name}")
    first, last = start + margin + size / 2, end - margin - size / 2
    span = last - first
    gaps = min(max(at_least - 1, round(span / spacing)), span // (2 * size))
    if gaps < 1:
        middle = (start + end) / 2
        return [(middle - size / 2, middle + size / 2)]
    gaps = int(gaps)
    if gaps >= MAX_TENONS:
        raise DrawingError("limit", f"tenons/{name} ({gaps + 1} > {MAX_TENONS})")
    run.spend(gaps)
    centres = [first + span * n / gaps for n in range(gaps + 1)]
    return [(centre - size / 2, centre + size / 2) for centre in centres]


def _cells(run, row, formulas):
    """Places of a row on a side, widened by the clearance (half on each side) and counted from `reverse_from`."""
    play = run.mm(formulas["clearance"], 0.0) / 2 if "clearance" in formulas else 0.0
    cells = [(a - play, b + play) for a, b in run.rows[row]]
    run.spend(len(cells))
    if "reverse_from" in formulas:
        origin = run.mm(formulas["reverse_from"])
        cells = [(origin - b, origin - a) for a, b in cells]
    return sorted(cells)


def _outline(run, corners, where):
    """Contour of a part: its corners, with the tenons and the notches of its sides."""
    points = [(run.mm(x), run.mm(y)) for (x, y), _side in corners]
    following = points[1:] + points[:1]
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, following))
    if abs(area) < MIN_MM:
        raise DrawingError("size", where)
    contour = []
    for n, (start, end) in enumerate(zip(points, following)):
        contour.append(start)
        side = corners[n][1]
        if side is not None:
            contour += _side(run, side, start, end, 1 if area > 0 else -1)
    run.spend(len(contour))
    return [p for n, p in enumerate(contour) if math.dist(p, contour[n - 1]) > _TOLERANCE]


def _side(run, side, start, end, turn):
    """Points added between two corners by a row of tenons (outwards) or of notches (inwards). `turn`: 1 if the contour
    goes clockwise on the screen, otherwise -1.
    """
    kind, row, formulas = side
    along = 0 if abs(start[1] - end[1]) < _TOLERANCE else 1          # 0: horizontal side, 1: vertical one
    place = f"{formulas['depth'].where}: {row}"
    if abs(start[1 - along] - end[1 - along]) >= _TOLERANCE:
        raise DrawingError("slanted", place)
    forwards = end[along] > start[along]
    low, high = sorted((start[along], end[along]))
    outwards = turn * (1 if forwards else -1) * (-1 if along == 0 else 1)
    depth = run.mm(formulas["depth"], MIN_MM) * (outwards if kind == "tenons" else -outwards)
    level = start[1 - along]
    points, previous = [], low
    for a, b in _cells(run, row, formulas):
        if a < previous - _TOLERANCE or b > high + _TOLERANCE:
            raise DrawingError("fit", place)
        previous = b
        points += [(a, level), (a, level + depth), (b, level + depth), (b, level)]
    if not forwards:
        points.reverse()
    return points if along == 0 else [(x, y) for y, x in points]


def _shape(run, tool, data):
    """What a tool draws: [(kind, data)], kind "polygon" [(x, y)], "circle" (x, y, radius), "rect" (x, y, width, height,
    radius) or "text" (x, y, size, content, label, font, bold).
    """
    run.spend(1)
    if tool == "polygon":
        return [("polygon", [(run.mm(x), run.mm(y)) for x, y in data])]
    if tool == "circle":
        return [("circle", (run.mm(data["x"]), run.mm(data["y"]), run.mm(data["diameter"], MIN_MM) / 2))]
    if tool == "rect":
        width, height = run.mm(data["width"], MIN_MM), run.mm(data["height"], MIN_MM)
        radius = min(run.mm(data["radius"], 0.0), width / 2, height / 2)
        return [("rect", (run.mm(data["x"]), run.mm(data["y"]), width, height, radius))]
    if tool == "slots":
        row, formulas = data
        width = run.mm(formulas["width"], MIN_MM)
        run.spend(len(run.rows[row]))
        if "x" in formulas:
            x = run.mm(formulas["x"])
            return [("rect", (x, a, width, b - a, 0.0)) for a, b in _cells(run, row, formulas)]
        y = run.mm(formulas["y"])
        return [("rect", (a, y, b - a, width, 0.0)) for a, b in _cells(run, row, formulas)]
    content, label, font, bold, formulas = data
    return [("text", (run.mm(formulas["x"]), run.mm(formulas["y"]), run.mm(formulas["size"], 0.5), content, label,
                      font, bold))]


def _box(kind, data):
    """(x0, y0, x1, y1) of an outline, without the noise of the calculation."""
    if kind == "circle":
        x, y, radius = data
        box = x - radius, y - radius, x + radius, y + radius
    elif kind == "rect":
        x, y, width, height, _radius = data
        box = x, y, x + width, y + height
    else:
        xs, ys = zip(*data)
        box = min(xs), min(ys), max(xs), max(ys)
    return tuple(round(value, 6) for value in box)


def _mirrored(piece):
    """The same part seen from its other face (left and right swapped); the texts stay readable."""
    shapes, box = piece
    both = box[0] + box[2]
    mirrored = []
    for layer, kind, data in shapes:
        if kind == "polygon":
            data = [(both - x, y) for x, y in data]
        elif kind == "rect":
            data = (both - data[0] - data[2], *data[1:])
        else:
            data = (both - data[0], *data[1:])
        mirrored.append((layer, kind, data))
    return mirrored, box


def _moved(kind, data, dx, dy):
    if kind == "polygon":
        return [(x + dx, y + dy) for x, y in data]
    return (data[0] + dx, data[1] + dy, *data[2:])


def _element(kind, data, own, labels):
    """SVG element; `own`: its id and label. `labels`: names of the texts already used, one field each in the sheet."""
    if kind == "polygon":
        path = " L ".join(f"{x:.3f} {y:.3f}" for x, y in data)
        return f'<path {own} d="M {path} Z"/>'
    if kind == "circle":
        return f'<circle {own} cx="{data[0]:.3f}" cy="{data[1]:.3f}" r="{data[2]:.3f}"/>'
    if kind == "rect":
        x, y, width, height, radius = data
        corners = f' rx="{radius:.3f}"' if radius else ""
        return f'<rect {own} x="{x:.3f}" y="{y:.3f}" width="{width:.3f}" height="{height:.3f}"{corners}/>'
    x, y, size, content, label, font, bold = data
    style = (f"font-weight:{'bold' if bold else 'normal'};font-size:{size:.2f}px;line-height:1.25;"
             f"font-family:'{font}';text-anchor:middle;text-align:center;fill:#000000")
    return (f'<text xml:space="preserve" {own} inkscape:label="{escape(_free(label, labels, " "))}" style="{style}" '
            f'x="{x:.3f}" y="{y:.3f}">{escape(content)}</text>')
