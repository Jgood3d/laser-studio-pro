"""QR code: content, matrix and merged outlines of the modules, without Qt.

The matrix comes from the QR encoder of Stencil Studio, lent by plugin_api (`qr_code`): one encoder for the
application.
"""
from dataclasses import dataclass

import numpy as np

# Below this module side the code is hard to read once engraved: same limit as the engraving mode of the QR code
# of Stencil Studio (a diode spot of 0.1 to 0.2 mm burns over the edges of the light modules).
MIN_MODULE_MM = 0.8
MIN_QUIET = 4                # quiet zone asked by the QR code standard, in modules
EC_LEVELS = ("L", "M", "Q", "H")
SECURITIES = ("WPA", "WEP", "nopass")


@dataclass
class QrResult:
    """Outlines of a QR code.

    Attributes:
        polygons: closed contours in mm, Y upwards, origin at the bottom left of the code with its quiet zone;
            even-odd fill (a contour inside another is a hole).
        modules: modules on a side of the code, without quiet zone.
        module_mm: side of a module in mm.
        engraved: number of engraved modules (quiet zone included when inverted).
        text: encoded text.
        grid: engraved modules (True), quiet zone included, rows from the top.
    """

    polygons: list
    modules: int
    module_mm: float
    engraved: int
    text: str
    grid: np.ndarray


def payload(kind, text="", ssid="", password="", security="WPA"):
    """Text to encode; Wi-Fi in the standard format, escaped like `qr_payload` of Stencil Studio.

    Built here without OpenCV: the page calls it in the interface thread.

    Args:
        kind: "text" (link or free text) or "wifi".
        text: link or text, for "text".
        ssid: network name, for "wifi".
        password: network password, for "wifi".
        security: "WPA", "WEP" or "nopass", for "wifi".

    Returns:
        The text to encode, possibly empty.
    """
    if kind != "wifi":
        return str(text or "")

    def esc(value):
        """Escape the special characters of the Wi-Fi format."""
        return "".join("\\" + ch if ch in '\\;,:"' else ch for ch in str(value or ""))

    security = security if security in SECURITIES else "WPA"
    secret = "" if security == "nopass" else f"P:{esc(password)};"
    return f"WIFI:T:{security};S:{esc(ssid)};{secret};"


def grid_outlines(grid):
    """Boundaries of the True cells of a grid, adjacent cells merged.

    Each loop keeps the filled side on its right (clockwise on screen, rows going down): outer contours turn
    clockwise, holes counter-clockwise. Two cells touching only by a corner give two loops.

    Args:
        grid: 2D boolean array, row 0 at the top.

    Returns:
        A list of loops, each a list of (x, y) vertices in cells (y going down), corners only.
    """
    g = np.pad(np.asarray(grid, bool), 1)
    rows, cols = np.nonzero(g[1:-1, 1:-1])
    edges = {}
    for r, c in zip(rows.tolist(), cols.tolist()):
        gr, gc = r + 1, c + 1
        if not g[gr - 1, gc]:
            edges.setdefault((c, r), []).append((1, 0))
        if not g[gr, gc + 1]:
            edges.setdefault((c + 1, r), []).append((0, 1))
        if not g[gr + 1, gc]:
            edges.setdefault((c + 1, r + 1), []).append((-1, 0))
        if not g[gr, gc - 1]:
            edges.setdefault((c, r + 1), []).append((0, -1))
    loops = []
    while edges:
        start = next(iter(edges))
        point, direction = start, None
        loop = []
        while True:
            outs = edges[point]
            if direction is None or len(outs) == 1:
                step = outs[0]
            else:
                # Corner shared by two diagonal cells: turn right, around the current cell
                dx, dy = direction
                step = next(d for d in ((-dy, dx), (dx, dy), (dy, -dx)) if d in outs)
            outs.remove(step)
            if not outs:
                del edges[point]
            if step != direction:
                loop.append(point)
            direction = step
            point = (point[0] + step[0], point[1] + step[1])
            if point == start:
                break
        loops.append(loop)
    return loops


def signed_area(loop):
    """Shoelace area of a loop in cells, positive for an outer contour of `grid_outlines`.

    Args:
        loop: (x, y) vertices, y going down.

    Returns:
        The signed area.
    """
    return 0.5 * sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(loop, loop[1:] + loop[:1]))


def build_qr(text, ec="Q", size_mm=30.0, quiet=4, invert=False):
    """Outlines of the QR code of `text`.

    Args:
        text: text to encode.
        ec: error correction level, "L", "M", "Q" or "H".
        size_mm: side of the code with its quiet zone, in mm.
        quiet: quiet zone around the code, in modules.
        invert: light modules on an engraved background (the quiet zone is engraved too).

    Returns:
        A `QrResult`.

    Raises:
        ValueError: the text is empty or too long, or the encoding failed (see `qr_code.qr_matrix`).
    """
    from laser_studio.plugin_api import qr_code     # lent module: OpenCV loaded at the first code
    matrix = qr_code.qr_matrix(text, ec)
    grid = np.pad(matrix, int(quiet))
    if invert:
        grid = ~grid
    side = grid.shape[0]
    module = float(size_mm) / side
    polygons = [[(x * module, (side - y) * module) for x, y in loop] for loop in grid_outlines(grid)]
    return QrResult(polygons, matrix.shape[0], module, int(grid.sum()), text, grid)


def scan_check(result, invert=False):
    """Read the code back, as a phone would, with the check of Stencil Studio.

    The code is rendered as it will look: engraving darkens the material, except for an inverted code, made for a
    material that engraving lightens (slate, anodised metal, dark wood); both are then read the right way round.

    Args:
        result: `QrResult` to read.
        invert: the code is inverted (engraving lightens the material).

    Returns:
        "ok", "inverted" (readable only in negative) or "fail".
    """
    from laser_studio.plugin_api import qr_code     # lent module: OpenCV loaded at the first code
    px = 4
    dark = ~result.grid if invert else result.grid
    picture = np.kron(dark.astype(np.uint8), np.ones((px, px), np.uint8))
    side = picture.shape[0]
    return qr_code.qr_scan_check(picture, dict(x0=0, y0=0, S=side, n=result.grid.shape[0], text=result.text))
