"""Jigsaw puzzle generator: knob with a narrow neck and a round head which overhangs the neck.

LSP reference: X right, Y up. Shared inner edges (exact interlocking).

Shape of the knob: three cubic Bézier curves (shoulder, neck, head). The reference size is the smallest dimension
of a piece (`knob_unit`), so that horizontal and vertical knobs have the same size even with rectangular pieces.
Two caps, measured on thousands of puzzles, prevent two neighbouring knobs from touching: the height of the head
(MAX_TAB_DEPTH) and the offset of a large knob towards a corner (see `generate_classic_jigsaw_puzzle`); the
minimum gap between two lines stays >= 0.1 x the smallest dimension of a piece over the whole range of the
sliders.
"""
from __future__ import annotations

import math
import random
from collections.abc import Sequence

Point = tuple[float, float]


class PuzzleError(ValueError):
    """Invalid puzzle parameters (message ready to display)."""

    def __init__(self, code, **info):
        super().__init__(code)
        self.code = code
        self.info = info


class PuzzlePiece:
    """One piece: its grid position and closed contour."""

    def __init__(self, col: int, row: int, points: list[Point]):
        self.id = (col, row)
        self.cut = points
        self.x = 0.0
        self.y = 0.0

    def placed(self):
        """Contour of the piece in bed coordinates.

        Returns:
            The list of (x, y) points in mm.
        """
        return self.cut


class PuzzleResult:
    """Result of a puzzle.

    `pieces`: one closed contour per piece (nominal, without kerf), used by the preview. Two neighbouring pieces
    share their border there: do NOT send them as is to the laser, each inner edge would be cut twice. `outline`:
    closed outer contour of the puzzle (rectangle, enlarged by kerf/2 by `apply_kerf`). `edges`: inner edges,
    each ONE single time, as open paths. This is what the laser cuts (with `outline`).
    """

    def __init__(self, pieces, width, height, x_offset, y_offset, outline=None, edges=None):
        self.pieces = pieces
        self.width = width
        self.height = height
        self.x_offset = x_offset
        self.y_offset = y_offset
        self.outline = outline if outline is not None else []
        self.edges = edges if edges is not None else []


class PuzzleParams:
    """Input parameters of a puzzle."""

    def __init__(
        self,
        width=119.21,
        height=65.02,
        nx=5,
        ny=4,
        x=0.0,
        y=0.0,
        kerf=0.1,
        style="Classique",
        cut_layer_id=None,
        seed=None,
        tab_depth=0.22,      # profondeur / longueur côté
        tab_span=0.34,       # largeur zone / longueur côté
        neck_width=0.45,     # largeur col / largeur tête  (0.35–0.55)
        pos_random=0.60,
        jitter=0.10,
        **_extra,
    ):
        self.width = float(width)
        self.height = float(height)
        self.nx = int(nx)
        self.ny = int(ny)
        self.x = float(x)
        self.y = float(y)
        self.kerf = float(kerf)
        self.style = style
        self.cut_layer_id = cut_layer_id
        self.seed = seed
        self.tab_depth = float(tab_depth)
        self.tab_span = float(tab_span)
        self.neck_width = float(neck_width)
        self.pos_random = float(pos_random)
        self.jitter = float(jitter)
        # alias rétrocompat
        self.tab_size = self.tab_depth
        self.tab_width = self.tab_span
        self.head_bulge = 1.0 / max(0.3, self.neck_width)


def validate_params(params: PuzzleParams):
    """Check the dimensions and the size of the knobs; raises PuzzleError if invalid.

    Args:
        params: `PuzzleParams` to check.

    Returns:
        The pair (piece width, piece height) in mm.

    Raises:
        PuzzleError: a setting is out of range or the pieces are under 3 mm.
    """
    if params.width <= 0 or params.height <= 0:
        raise PuzzleError("size", width=params.width, height=params.height)
    if params.nx < 1 or params.ny < 1:
        raise PuzzleError("grid", nx=params.nx, ny=params.ny)
    if params.kerf < 0:
        raise PuzzleError("kerf", value=params.kerf)
    piece_w = params.width / params.nx
    piece_h = params.height / params.ny
    min_side = min(piece_w, piece_h)
    if min_side < 3.0:
        raise PuzzleError("piece_too_small", side=min_side, minimum=3.0)
    # tab_depth est déjà un ratio dans generate_jigsaw_edge (depth = length * tab_depth)
    if params.tab_depth > 0.40:
        raise PuzzleError("tab_too_deep", value=params.tab_depth, maximum=0.40)
    if params.tab_span < 0.15 or params.tab_span > 0.55:
        raise PuzzleError("tab_span", value=params.tab_span)
    if not (0.25 <= params.neck_width <= 0.70):
        raise PuzzleError("neck_width", value=params.neck_width)
    # kerf ne doit pas manger toute la pièce
    if params.kerf > 0 and params.kerf >= min_side * 0.25:
        raise PuzzleError("kerf_too_large", value=params.kerf, side=min_side)
    return piece_w, piece_h


def _close_contour(pts: list[Point]) -> list[Point]:
    """Ensure a closed contour (last point = first)."""
    if len(pts) < 3:
        return pts
    x0, y0 = pts[0]
    x1, y1 = pts[-1]
    if abs(x0 - x1) > 1e-9 or abs(y0 - y1) > 1e-9:
        return list(pts) + [(x0, y0)]
    return list(pts)


def apply_kerf(result: PuzzleResult, kerf: float) -> PuzzleResult:
    """Compensate the width of the laser line.

    An inner edge is only cut once: the line removes kerf/2 from each of the two pieces which border it, so no
    correction is needed. Only the outer contour is enlarged by kerf/2, so that the finished puzzle has the
    requested dimensions. (The inner edges stop on the nominal border: the gap of kerf/2 is covered by the width
    of the line.)

    Args:
        result: puzzle, whose `outline` is replaced in place.
        kerf: width of the laser line in mm; 0, negative or None changes nothing.

    Returns:
        The same `result`.
    """
    if kerf is None or kerf <= 0:
        return result
    h = 0.5 * float(kerf)
    result.outline = _outline_rect(
        result.x_offset - h, result.y_offset - h,
        result.x_offset + result.width + h, result.y_offset + result.height + h,
    )
    return result


def _outline_rect(x0, y0, x1, y1) -> list[Point]:
    """Outer contour: closed rectangle, counterclockwise."""
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]


def _unique_edges(H_edges, V_edges) -> list[list[Point]]:
    """Flat inner edges, each only once (as open paths)."""
    return [list(e) for row in H_edges for e in row] + [list(e) for row in V_edges for e in row]


SEED_MAX = 9999           # graine tirée dans 0..SEED_MAX : courte, lisible si on l'affiche un jour


def new_seed() -> int:
    """A random seed: a new draw of the puzzle (new puzzle, "Another draw").

    Returns:
        An integer between 0 and `SEED_MAX`.
    """
    return random.randrange(SEED_MAX + 1)


GRID_MIN, GRID_MAX = 2, 50       # colonnes et lignes proposées par la fenêtre


def grid_for_count(count: int, width: float, height: float) -> tuple[int, int]:
    """(columns, rows) for about `count` pieces over `width` x `height` mm: first nearly square pieces, then a
    number close to the requested one (100 pieces over 119 x 65 mm: 13 x 7 = 91 pieces of 9.2 x 9.3 mm rather
    than 14 x 7 = 98 pieces of 8.5 x 9.3 mm).

    Args:
        count: wanted number of pieces.
        width: puzzle width in mm.
        height: puzzle height in mm.

    Returns:
        The pair (columns, rows), each between `GRID_MIN` and `GRID_MAX`.
    """
    count = max(1, int(count))
    width, height = max(width, 1e-6), max(height, 1e-6)

    def cost(grid):
        nx, ny = grid
        squareness = abs(math.log((width / nx) / (height / ny)))
        return squareness + 0.5 * abs(math.log(nx * ny / count))
    return min(((nx, ny) for nx in range(GRID_MIN, GRID_MAX + 1) for ny in range(GRID_MIN, GRID_MAX + 1)), key=cost)


# « Irrégularité » (un seul curseur, 0..1) règle les deux tirages des ergots : leur décalage le long du côté
# (pos_random = irrégularité) et leur variation de taille (jitter = irrégularité / 6). Les valeurs par défaut
# d'avant (0,60 et 0,10) font 60 %.
JITTER_PER_IRREGULARITY = 1 / 6


def irregularity_params(irregularity: float) -> tuple[float, float]:
    """(pos_random, jitter) of an irregularity between 0 and 1.

    Args:
        irregularity: value clamped between 0 and 1.

    Returns:
        The pair (pos_random, jitter) of `PuzzleParams`.
    """
    irregularity = max(0.0, min(1.0, float(irregularity)))
    # Arrondi : 60 % redonne exactement l'ancien 0,10 (0,6 / 6 = 0,0999…), donc le même puzzle qu'avant
    return irregularity, round(irregularity * JITTER_PER_IRREGULARITY, 9)


def irregularity_from(pos_random: float, jitter: float) -> float:
    """Irregularity (0..1) which replaces old separate settings: the average of the two, brought to the same scale
    (0.60 and 0.10 give 0.60).

    Args:
        pos_random: random offset of the knobs, 0..1.
        jitter: random size variation of the knobs.

    Returns:
        The irregularity, between 0 and 1.
    """
    return max(0.0, min(1.0, (float(pos_random) + float(jitter) / JITTER_PER_IRREGULARITY) / 2))


def build_puzzle(params: PuzzleParams, with_pieces: bool = True) -> PuzzleResult:
    """Complete puzzle. `with_pieces=False`: without the closed contours of the pieces (`pieces` empty), which only
    serve the preview; the import, which cuts `outline` and `edges`, does without them (10 to 15 % of the
    computation).

    Args:
        params: settings of the puzzle.
        with_pieces: False to leave `pieces` empty.

    Returns:
        The `PuzzleResult`, in mm.

    Raises:
        PuzzleError: invalid settings (see `validate_params`).
    """
    validate_params(params)
    style = getattr(params, "style", "Classique") or "Classique"
    seed = getattr(params, "seed", None)
    base = dict(
        width_mm=params.width, height_mm=params.height,
        cols=params.nx, rows=params.ny,
        x_offset=params.x, y_offset=params.y, seed=seed, with_pieces=with_pieces,
    )
    if style == "Organique":
        result = generate_wavy_grid_puzzle(**base)
    else:
        result = generate_classic_jigsaw_puzzle(
            **base,
            tab_depth=params.tab_depth,
            tab_span=params.tab_span,
            neck_width=getattr(params, "neck_width", 0.45),
            pos_random=getattr(params, "pos_random", 0.60),
            jitter_amt=getattr(params, "jitter", 0.10),
        )
    # Fermeture des pièces (aperçu) ; le kerf ne s'applique qu'au contour extérieur (voir apply_kerf)
    for piece in result.pieces:
        piece.cut = _close_contour(piece.cut)
    return apply_kerf(result, params.kerf)


def _lerp(a, b, t):
    return a + (b - a) * t


def _reverse(pts: Sequence[Point]) -> list[Point]:
    return list(reversed(pts))


def _straight(p0: Point, p1: Point, n: int = 4) -> list[Point]:
    return [(_lerp(p0[0], p1[0], i / n), _lerp(p0[1], p1[1], i / n)) for i in range(n + 1)]


CURVE_STEPS = 14          # points par segment de Bézier (3 segments par ergot)
MAX_TAB_DEPTH = 0.30      # hauteur maximale d'un ergot, en fraction de la plus petite dimension d'une pièce


_BEZIER_COEFS = {}         # steps -> coefficients de Bernstein, calculés une fois (mêmes flottants qu'avant)


def _bezier(p0, p1, p2, p3, steps):
    coefs = _BEZIER_COEFS.get(steps)
    if coefs is None:
        coefs = []
        for i in range(1, steps + 1):
            t = i / steps
            u = 1.0 - t
            coefs.append((u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t))
        _BEZIER_COEFS[steps] = coefs
    x0, y0 = p0
    x1, y1 = p1
    x2, y2 = p2
    x3, y3 = p3
    return [(a * x0 + b * x1 + c * x2 + d * x3, a * y0 + b * y1 + c * y2 + d * y3) for a, b, c, d in coefs]


def _pieces(H_edges, V_edges, cols, rows, dx, dy, x_offset, y_offset) -> list[PuzzlePiece]:
    """One contour per piece, assembled from the shared edges (preview only)."""
    pieces = []
    for r in range(rows):
        for c in range(cols):
            x0 = x_offset + c * dx
            x1 = x0 + dx
            y0 = y_offset + r * dy
            y1 = y0 + dy
            bottom = _straight((x0, y0), (x1, y0), 6) if r == 0 else list(V_edges[r - 1][c])
            right = _straight((x1, y0), (x1, y1), 6) if c == cols - 1 else list(H_edges[r][c])
            top = _straight((x1, y1), (x0, y1), 6) if r == rows - 1 else _reverse(V_edges[r][c])
            left = _straight((x0, y1), (x0, y0), 6) if c == 0 else _reverse(H_edges[r][c - 1])
            contour: list[Point] = []
            for edge in (bottom, right, top, left):
                start = 0 if not contour else 1
                contour.extend(edge[start:])
            pieces.append(PuzzlePiece(c, r, contour))
    return pieces


def generate_jigsaw_edge(
    p_start: Point,
    p_end: Point,
    tab_sign: int,
    *,
    tab_depth: float = 0.22,
    tab_span: float = 0.34,
    neck_width: float = 0.45,
    t_mid: float = 0.50,
    jitter: float = 0.0,
    knob_unit: float = None,
) -> list[Point]:
    """Edge with a knob: flat -> shoulder -> neck -> overhanging round head -> neck -> shoulder -> flat.

    tab_depth = height of the head, tab_span = width of the head, neck_width = width of the neck (relative),
    t_mid = position of the knob along the edge (0..1), jitter = variation of size of THIS knob (-0.25..+0.25).
    knob_unit = reference size (mm) of the knobs; by default the length of the edge.

    Args:
        p_start: first end (x, y) in mm.
        p_end: last end (x, y) in mm.
        tab_sign: 1 or -1 for the side of the knob (1 is left of the direction of travel), 0 for a
            straight edge.
        tab_depth: height of the head, ratio of the reference size, kept in 0.10..0.40.
        tab_span: width of the head, ratio kept in 0.18..0.50.
        neck_width: width of the neck, relative, kept in 0.30..0.65.
        t_mid: position of the knob along the edge, kept in 0.35..0.65.
        jitter: size variation of this knob, -0.25..0.25.
        knob_unit: reference size of the knob in mm, None for the length of the edge.

    Returns:
        The list of (x, y) points of the edge in mm.
    """
    x1, y1 = p_start
    x2, y2 = p_end
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    if length < 1e-9:
        return [p_start]
    if tab_sign == 0:
        return _straight(p_start, p_end, 6)

    ux, uy = dx / length, dy / length
    nx, ny = -uy * tab_sign, ux * tab_sign

    s = (knob_unit or length) / length       # ergot dimensionné sur knob_unit
    size = max(0.75, min(1.25, 1.0 + jitter))
    # Hauteur effective de la tête (variation de taille comprise), plafonnée : au-delà, un ergot
    # horizontal et un ergot vertical voisins finissent par se toucher.
    depth = min(max(0.10, min(0.40, tab_depth)) * size, MAX_TAB_DEPTH)
    t = (depth / 2.5) * s                                    # la tête monte à 2,5 t
    b = 2.0 * t * (max(0.18, min(0.50, tab_span)) / 0.34)    # demi-largeur (contrôle) de la tête
    a = t * (max(0.30, min(0.65, neck_width)) / 0.45)        # demi-largeur du col
    a = min(a, 0.80 * b)                                     # le col reste plus étroit que la tête
    c0 = max(0.35, min(0.65, t_mid))

    p = [
        (0.0, 0.0),
        (max(c0 - 0.30, 0.02), 0.0),
        (c0, -t),
        (c0 - a, t),
        (c0 - b, 3.0 * t),
        (c0 + b, 3.0 * t),
        (c0 + a, t),
        (c0, -t),
        (min(c0 + 0.30, 0.98), 0.0),
        (1.0, 0.0),
    ]
    p = [(x1 + ux * (along * length) + nx * (w * length), y1 + uy * (along * length) + ny * (w * length))
         for along, w in p]
    pts = [p[0]]
    pts += _bezier(p[0], p[1], p[2], p[3], CURVE_STEPS)
    pts += _bezier(p[3], p[4], p[5], p[6], CURVE_STEPS)
    pts += _bezier(p[6], p[7], p[8], p[9], CURVE_STEPS)
    return pts


def generate_classic_jigsaw_puzzle(
    width_mm, height_mm, cols=5, rows=4,
    x_offset=0.0, y_offset=0.0, seed=None, with_pieces=True,
    tab_depth=0.22, tab_span=0.34, neck_width=0.45,
    pos_random=0.60, jitter_amt=0.10,
) -> PuzzleResult:
    """Puzzle with classic jigsaw knobs.

    Args:
        width_mm: puzzle width in mm.
        height_mm: puzzle height in mm.
        cols: number of columns.
        rows: number of rows.
        x_offset: X of the bottom left corner in mm.
        y_offset: Y of the bottom left corner in mm.
        seed: seed of the draw, None for a random one.
        with_pieces: False to skip the contours of the pieces.
        tab_depth: height of the knobs, ratio of the piece size.
        tab_span: width of the knobs, ratio.
        neck_width: width of the necks, relative.
        pos_random: random offset of the knobs along the sides, 0..1.
        jitter_amt: random size variation of the knobs.

    Returns:
        The `PuzzleResult`, without kerf compensation.
    """
    rng = random.Random(seed)
    dx = width_mm / cols
    dy = height_mm / rows

    h_tabs = [[rng.choice((-1, 1)) for _ in range(max(0, cols - 1))] for _ in range(rows)]
    v_tabs = [[rng.choice((-1, 1)) for _ in range(cols)] for _ in range(max(0, rows - 1))]
    h_jit = [[rng.uniform(-1, 1) * jitter_amt for _ in range(max(0, cols - 1))] for _ in range(rows)]
    v_jit = [[rng.uniform(-1, 1) * jitter_amt for _ in range(cols)] for _ in range(max(0, rows - 1))]

    # Plus l'ergot est profond, moins on peut le décaler vers un coin : un ergot horizontal et un ergot
    # vertical voisins se feraient face dans le même coin. À profondeur maximale les ergots restent
    # centrés ; seuls leur taille et leur sens varient.
    deep = min(tab_depth * (1.0 + max(0.0, jitter_amt)), MAX_TAB_DEPTH)
    room = 1.0 - max(0.0, min(1.0, (deep - 0.18) / 0.12))

    def rand_mid():
        spread = 0.15 * max(0.0, min(1.0, pos_random)) * room
        return 0.5 + rng.uniform(-spread, spread)

    h_mid = [[rand_mid() for _ in range(max(0, cols - 1))] for _ in range(rows)]
    v_mid = [[rand_mid() for _ in range(cols)] for _ in range(max(0, rows - 1))]
    kw = dict(tab_depth=tab_depth, tab_span=tab_span, neck_width=neck_width, knob_unit=min(dx, dy))

    H_edges = []
    for r in range(rows):
        row = []
        for c in range(cols - 1):
            x = x_offset + (c + 1) * dx
            y0, y1 = y_offset + r * dy, y_offset + (r + 1) * dy
            row.append(generate_jigsaw_edge(
                (x, y0), (x, y1), tab_sign=-h_tabs[r][c],
                t_mid=h_mid[r][c], jitter=h_jit[r][c], **kw,
            ))
        H_edges.append(row)

    V_edges = []
    for r in range(rows - 1):
        row = []
        for c in range(cols):
            y = y_offset + (r + 1) * dy
            x0, x1 = x_offset + c * dx, x_offset + (c + 1) * dx
            row.append(generate_jigsaw_edge(
                (x0, y), (x1, y), tab_sign=v_tabs[r][c],
                t_mid=v_mid[r][c], jitter=v_jit[r][c], **kw,
            ))
        V_edges.append(row)

    pieces = _pieces(H_edges, V_edges, cols, rows, dx, dy, x_offset, y_offset) if with_pieces else []
    return PuzzleResult(
        pieces, width_mm, height_mm, x_offset, y_offset,
        outline=_outline_rect(x_offset, y_offset, x_offset + width_mm, y_offset + height_mm),
        edges=_unique_edges(H_edges, V_edges),
    )


def _wave_edge(p0, p1, amplitude, sign, steps=24):
    x1, y1 = p0
    x2, y2 = p1
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    if length < 1e-9 or sign == 0 or abs(amplitude) < 1e-9:
        return _straight(p0, p1, 6)
    ux, uy = dx / length, dy / length
    nx, ny = -uy, ux
    pts = []
    for i in range(steps + 1):
        t = i / steps
        window = math.sin(math.pi * t) ** 1.15
        bump = amplitude * sign * math.sin(math.pi * t) * window
        pts.append((x1 + t * dx + nx * bump, y1 + t * dy + ny * bump))
    return pts


def generate_wavy_grid_puzzle(
    width_mm, height_mm, cols=5, rows=4,
    x_offset=0.0, y_offset=0.0, seed=None, with_pieces=True,
) -> PuzzleResult:
    """Puzzle with wavy edges.

    Args:
        width_mm: puzzle width in mm.
        height_mm: puzzle height in mm.
        cols: number of columns.
        rows: number of rows.
        x_offset: X of the bottom left corner in mm.
        y_offset: Y of the bottom left corner in mm.
        seed: seed of the draw, None for a random one.
        with_pieces: False to skip the contours of the pieces.

    Returns:
        The `PuzzleResult`, without kerf compensation.
    """
    rng = random.Random(seed)
    dx = width_mm / cols
    dy = height_mm / rows
    amp_x, amp_y = dx * 0.11, dy * 0.11
    h_sign = [[rng.choice((-1, 1)) for _ in range(max(0, cols - 1))] for _ in range(rows)]
    v_sign = [[rng.choice((-1, 1)) for _ in range(cols)] for _ in range(max(0, rows - 1))]
    H_edges = []
    for r in range(rows):
        row = []
        for c in range(cols - 1):
            x = x_offset + (c + 1) * dx
            y0, y1 = y_offset + r * dy, y_offset + (r + 1) * dy
            row.append(_wave_edge((x, y0), (x, y1), amp_x, -h_sign[r][c]))
        H_edges.append(row)
    V_edges = []
    for r in range(rows - 1):
        row = []
        for c in range(cols):
            y = y_offset + (r + 1) * dy
            x0, x1 = x_offset + c * dx, x_offset + (c + 1) * dx
            row.append(_wave_edge((x0, y), (x1, y), amp_y, v_sign[r][c]))
        V_edges.append(row)
    pieces = _pieces(H_edges, V_edges, cols, rows, dx, dy, x_offset, y_offset) if with_pieces else []
    return PuzzleResult(
        pieces, width_mm, height_mm, x_offset, y_offset,
        outline=_outline_rect(x_offset, y_offset, x_offset + width_mm, y_offset + height_mm),
        edges=_unique_edges(H_edges, V_edges),
    )
