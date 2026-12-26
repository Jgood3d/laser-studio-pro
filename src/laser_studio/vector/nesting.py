"""Automatic placement (nesting) of vector parts on a sheet — without Qt.

Each part is a group of contours (polygons in mm, Y upwards coordinates). The parts are placed one after the
other, the largest first, at the lowest and leftmost position where they disturb no already placed part, trying
several rotations. Collision is computed on a grid (cells of `cell` mm): real shape of the parts (not only their
rectangle), which allows fitting a small part into the hollow of a large one.

Guarantee: parts do not overlap and stay at least `spacing` mm from one another, and `margin` mm from the edge of
the sheet. The grid is deliberately cautious (never too close): the real gap may slightly exceed the requested
one, by about 2 cells.

Voids (`fill_voids`): the hollow of a letter (the round of an O, the belly of a D) is a VOID if it is a cutting
contour contained in another; smaller parts are stored there first, before going onto the sheet. An engraving
contour inside a part is never a void (it is on the material).

Adjoining parts (`touch`): once the arrangement is done, each part is pushed to the left then downwards until it
touches its neighbour (exact computation on the contours, not on the grid) within `touch_gap` mm: two parts with
straight edges then meet along a common edge, which `vector/merge_edges.py` cuts only once. `touch_gap` is worth
the kerf when its compensation is active.
"""
import math
from dataclasses import dataclass, field

import numpy as np
from PIL import Image, ImageDraw

from laser_studio.vector import order as vo
from laser_studio.vector.kerf import compensate_kerf

MIN_VOID_MM = 6.0             # un creux plus étroit que cela (trou d'accroche, œil d'un petit a) reste plein
_GRAZE_EPS = 1e-9
# Jeu laissé à une pièce collée (mm) : sans lui, deux pièces qui se longent se « touchent » à tort.
_SLACK = 1e-4

ANGLE_SETS = {
    "none": (0.0,),
    "flip": (0.0, 90.0),
    "quarters": (0.0, 90.0, 180.0, 270.0),
    "eighths": (0.0, 45.0, 90.0, 135.0, 180.0, 225.0, 270.0, 315.0),
}


@dataclass
class Placement:
    """Position found for a part: its rotation and its move."""
    index: int                    # position de la pièce dans la liste d'entrée
    angle: float                  # rotation (degrés, sens trigonométrique) autour du centre de la pièce
    pivot: tuple                  # centre du rectangle englobant d'origine (x, y)
    tx: float                     # translation appliquée APRÈS la rotation
    ty: float

    def apply(self, point):
        """New position of a point (x, y) of the part.

        Args:
            point: (x, y).

        Returns:
            The new (x, y).
        """
        return rotate_point(point, self.angle, self.pivot[0], self.pivot[1], self.tx, self.ty)


@dataclass
class NestResult:
    """Result of a nesting: the placed parts, the others and the sheet."""
    placements: list = field(default_factory=list)
    unplaced: list = field(default_factory=list)       # indices des pièces qui n'ont pas trouvé de place
    sheet: tuple = (0.0, 0.0, 0.0, 0.0)                # x0, y0, largeur, hauteur de la feuille
    extent: tuple = (0.0, 0.0)                         # largeur / hauteur occupées (depuis le coin de la feuille)
    piece_area: float = 0.0                            # aire totale des pièces placées (mm²)

    @property
    def utilization(self):
        """Share of the occupied area (bounding rectangle of the placed parts) actually covered by the parts."""
        area = self.extent[0] * self.extent[1]
        return self.piece_area / area if area > 0 else 0.0


def rotate_point(p, angle_deg, cx, cy, tx=0.0, ty=0.0):
    """Point `p` rotated around (cx, cy), then shifted by (tx, ty).

    Args:
        p: (x, y).
        angle_deg: angle, counterclockwise.
        cx: X of the centre.
        cy: Y of the centre.
        tx: X shift.
        ty: Y shift.

    Returns:
        (x, y).
    """
    a = math.radians(angle_deg)
    c, s = math.cos(a), math.sin(a)
    dx, dy = p[0] - cx, p[1] - cy
    return (cx + dx * c - dy * s + tx, cy + dx * s + dy * c + ty)


def bounds_of(polygons):
    """(x min, y min, x max, y max) of the polygons.

    Args:
        polygons: lists of points, not empty.

    Returns:
        (x min, y min, x max, y max).
    """
    xs = [p[0] for poly in polygons for p in poly]
    ys = [p[1] for poly in polygons for p in poly]
    return min(xs), min(ys), max(xs), max(ys)


def group_by_containment(shapes):
    """Group nested shapes: a hole or an engraved detail follows the part containing it.

    shapes: list of shapes, each being a list of polygons. A shape B is in a shape A if A is strictly larger, if
    the rectangle of A contains that of B and if all the sample points of B are inside A (even-odd rule: a point
    in a HOLE of A is not in A). Return a list of index groups; the first index of each group is the outer shape,
    the others are sorted.

    Args:
        shapes: one list of polygons per shape.

    Returns:
        Lists of shape indices.
    """
    n = len(shapes)
    boxes, areas, samples = [], [], []
    for polys in shapes:
        boxes.append(bounds_of(polys) if polys else (0, 0, 0, 0))
        areas.append(max((vo.polygon_area(p) for p in polys), default=0.0))
        samples.append([pt for poly in polys for pt in vo._samples(poly, 4)][:12])
    parent = [None] * n
    for j in range(n):
        if not samples[j]:
            continue
        best = None
        for i in range(n):
            if i == j or areas[i] <= areas[j] * (1 + 1e-9) + 1e-9:
                continue
            bi, bj = boxes[i], boxes[j]
            if bj[0] < bi[0] - 1e-9 or bj[1] < bi[1] - 1e-9 or bj[2] > bi[2] + 1e-9 or bj[3] > bi[3] + 1e-9:
                continue
            solids = [p for p in shapes[i] if len(p) >= 3]
            if not solids:
                continue
            inside = all(sum(1 for poly in solids if vo.point_in_polygon(x, y, poly)) % 2 == 1 for x, y in samples[j])
            if inside and (best is None or areas[i] < areas[best]):
                best = i
        parent[j] = best
    root = []
    for j in range(n):
        r = j
        while parent[r] is not None:
            r = parent[r]
        root.append(r)
    groups = {}
    for j in range(n):
        groups.setdefault(root[j], []).append(j)
    return [[r] + sorted(m for m in members if m != r) for r, members in sorted(groups.items())]


def _dilate(mask, r):
    """Square dilation of r cells (separable)."""
    if r <= 0:
        return mask
    out = mask.copy()
    for k in range(1, r + 1):
        out[:, k:] |= mask[:, :-k]
        out[:, :-k] |= mask[:, k:]
    mid = out.copy()
    for k in range(1, r + 1):
        out[k:, :] |= mid[:-k, :]
        out[:-k, :] |= mid[k:, :]
    return out


class _Piece:
    """Prepared part: solid contours (outer), strokes (open lines) and, with `fill_voids`, voids (cutting contours
    contained in another) used for the mask.

    cut_flags: one boolean per polygon, true for a cutting contour (None: all are). Only cutting contours make
    voids; an engraving placed on the part never does.
    """

    def __init__(self, index, polygons, cut_flags=None, fill_voids=False, min_void=MIN_VOID_MM):
        self.index = index
        self.polygons = polygons
        depths = vo.nesting_depths(polygons)

        def solid(p):
            return len(p) >= 3 and vo.polygon_area(p) > 1e-9
        self.solids = [p for p, d in zip(polygons, depths) if d == 0 and solid(p)]
        self.strokes = [p for p, d in zip(polygons, depths) if d == 0 and not solid(p) and len(p) >= 2]
        self.holes, self.islands = [], []
        if fill_voids:
            self._find_voids(cut_flags, min_void, solid)
        self.area = sum(vo.polygon_area(p) for p in self.solids)
        self.hole_area = (sum(vo.polygon_area(p) for p in self.holes)
                          - sum(vo.polygon_area(p) for p in self.islands))
        self.net_area = max(0.0, self.area - self.hole_area)
        x0, y0, x1, y1 = bounds_of(polygons)
        self.pivot = ((x0 + x1) / 2.0, (y0 + y1) / 2.0)
        self.size = (x1 - x0, y1 - y0)

    def _find_voids(self, cut_flags, min_void, solid):
        """Voids: cutting contours of depth 1 (among cutting contours) wide enough, and their islands (depth 2: the
        dot of a "®", the inside of an A in an O).

        Args:
            cut_flags: cutting flag of each polygon, or None.
            min_void: minimum width of a void in mm.
            solid: function telling if a polygon is a closed contour.
        """
        cut = [p for i, p in enumerate(self.polygons)
               if (cut_flags is None or (i < len(cut_flags) and cut_flags[i])) and solid(p)]
        if len(cut) < 2:
            return
        depth = vo.nesting_depths(cut)
        wide = set()
        for n, (poly, d) in enumerate(zip(cut, depth)):
            if d == 1:
                x0, y0, x1, y1 = bounds_of([poly])
                if min(x1 - x0, y1 - y0) >= min_void:
                    wide.add(n)
                    self.holes.append(poly)
        for n, (poly, d) in enumerate(zip(cut, depth)):
            if d == 2 and self._parent_of(n, cut, depth) in wide:
                self.islands.append(poly)

    @staticmethod
    def _parent_of(n, polys, depth):
        """Index of the smallest contour of depth `depth[n] - 1` containing `polys[n]`, or None."""
        probe = vo._samples(polys[n], 3)
        best = None
        for j, other in enumerate(polys):
            if depth[j] != depth[n] - 1 or j == n:
                continue
            if all(vo.point_in_polygon(x, y, other) for x, y in probe) and (
                    best is None or vo.polygon_area(other) < vo.polygon_area(polys[best])):
                best = j
        return best

    def contact(self):
        """Contours that block a neighbour: part, voids, islands and strokes.

        Returns:
            The contours.
        """
        return self.solids + self.holes + self.islands + self.strokes

    def mask(self, angle, cell, r):
        """(boolean mask dilated by r cells, bottom left corner of the body after rotation in mm, undilated body,
        void or None). The void is the mask of the cells strictly inside the voids of the part.

        Args:
            angle: rotation in degrees.
            cell: cell size in mm.
            r: dilation in cells.

        Returns:
            (mask, (x0, y0), undilated mask, void mask or None).
        """
        cx, cy = self.pivot

        def turned(polys):
            return [[rotate_point(p, angle, cx, cy) for p in poly] for poly in polys]
        solids, strokes = turned(self.solids), turned(self.strokes)
        holes, islands = turned(self.holes), turned(self.islands)
        x0, y0, x1, y1 = bounds_of(solids + strokes)
        w = int(math.ceil((x1 - x0) / cell)) + 1 + 2 * r
        h = int(math.ceil((y1 - y0) / cell)) + 1 + 2 * r

        def pixels(poly):
            return [((x - x0) / cell + r, (y - y0) / cell + r) for x, y in poly]
        img = Image.new("1", (w, h), 0)
        draw = ImageDraw.Draw(img)
        for poly in solids:
            pts = pixels(poly)
            draw.polygon(pts, fill=1)
            draw.line(pts + [pts[0]], fill=1, width=1)
        for poly, fill in [(q, 0) for q in holes] + [(q, 1) for q in islands]:
            pts = pixels(poly)
            draw.polygon(pts, fill=fill)
            draw.line(pts + [pts[0]], fill=1, width=1)          # la paroi reste de la matière
        for poly in strokes:
            draw.line(pixels(poly), fill=1, width=1)
        core = np.array(img, dtype=bool)
        void = None
        if holes:
            vimg = Image.new("1", (w, h), 0)
            vdraw = ImageDraw.Draw(vimg)
            for poly in holes:
                vdraw.polygon(pixels(poly), fill=1)
            for poly in holes + islands:
                pts = pixels(poly)
                vdraw.line(pts + [pts[0]], fill=0, width=1)
            for poly in islands:
                vdraw.polygon(pixels(poly), fill=0)
            void = np.array(vimg, dtype=bool)
        return _dilate(core, r), (x0, y0), core, void


def _obstacle_mask(obstacles, base_x, base_y, cell, r, W, H):
    """Mask (H x W) of the contours already on the sheet, dilated by r cells like that of a part. All contours are
    filled (a hole in an obstacle therefore remains forbidden); open strokes are drawn.

    Args:
        obstacles: contours on the sheet.
        base_x: X of the sheet.
        base_y: Y of the sheet.
        cell: cell size in mm.
        r: dilation in cells.
        W: width in cells.
        H: height in cells.

    Returns:
        The boolean mask.
    """
    img = Image.new("1", (W, H), 0)
    draw = ImageDraw.Draw(img)
    for poly in obstacles:
        if len(poly) < 2:
            continue
        pts = [((x - base_x) / cell + r, (y - base_y) / cell + r) for x, y in poly]
        if len(pts) >= 3:
            draw.polygon(pts, fill=1)
        draw.line(pts + [pts[0]], fill=1, width=1)
    return _dilate(np.array(img, dtype=bool), r)


def nest(pieces, sheet_w, sheet_h, spacing=2.0, margin=0.0, angles=ANGLE_SETS["quarters"], cell=1.0,
         origin=(0.0, 0.0), progress=None, obstacles=None, fill_voids=False, cut_flags=None,
         min_void=MIN_VOID_MM, touch=False, touch_gap=0.0):
    """Place `pieces` (list of lists of polygons in mm) on a sheet_w x sheet_h sheet whose bottom left corner is
    `origin`. Return a NestResult; for each Placement, p' = pivot + R(angle)(p - pivot) + (tx, ty).

    progress(done, total) is called after each part if provided (returning False interrupts it). obstacles:
    contours (list of polygons in mm) already on the sheet and not to be covered; they respect the same spacing
    as parts between themselves.

    fill_voids: the voids of parts (round of an O…) receive the smaller parts. `cut_flags[i][k]` says whether
    polygon k of part i is a cutting contour (only those make voids); None: all. min_void: minimum width of a
    void, in mm. touch: after the arrangement, pushes parts against one another (to `touch_gap` mm) so that they
    share edges; parts stored in a void and those containing some do not move.

    Args:
        pieces: polygons of each part, in mm.
        sheet_w: sheet width.
        sheet_h: sheet height.
        spacing: space between parts.
        margin: margin of the sheet.
        angles: rotations tried.
        cell: grid cell in mm.
        origin: bottom left corner of the sheet.
        progress: called with (done, total), False stops.
        obstacles: contours already on the sheet.
        fill_voids: put parts in voids.
        cut_flags: cutting flags of each part.
        min_void: minimum width of a void.
        touch: push parts together.
        touch_gap: gap left by `touch`.

    Returns:
        A `NestResult`.

    Raises:
        ValueError: non positive cell.
    """
    cell = float(cell)
    if cell <= 0:
        raise ValueError("cell")
    result = NestResult(sheet=(origin[0], origin[1], sheet_w, sheet_h))
    prepared = [_Piece(i, polys, cut_flags[i] if cut_flags and i < len(cut_flags) else None, fill_voids, min_void)
                for i, polys in enumerate(pieces) if polys]
    result.unplaced = [i for i, polys in enumerate(pieces) if not polys]
    usable_w, usable_h = sheet_w - 2 * margin, sheet_h - 2 * margin
    if usable_w <= 0 or usable_h <= 0:
        result.unplaced += [p.index for p in prepared]
        return result
    # Rayon de dilatation : moitié de l'écart voulu, plus 1 cellule pour couvrir les arrondis de la grille.
    r = int(math.ceil(spacing / (2.0 * cell))) + 1
    W = int(math.ceil(usable_w / cell)) + 2 * r
    H = int(math.ceil(usable_h / cell)) + 2 * r
    occ = np.zeros((H, W), dtype=bool)
    void_occ = np.zeros((H, W), dtype=bool)          # cellules à l'intérieur d'un creux d'une pièce déjà rangée
    have_voids = False
    base_x, base_y = origin[0] + margin, origin[1] + margin
    if obstacles:
        occ |= _obstacle_mask(obstacles, base_x, base_y, cell, r, W, H)

    order = sorted(prepared, key=lambda p: (-p.area, -(p.size[0] * p.size[1]), p.index))
    masks = {p.index: [(a,) + p.mask(a, cell, r) for a in angles] for p in order}
    hmax = max((m[1].shape[0] for ms in masks.values() for m in ms), default=1)
    wmax = max((m[1].shape[1] for ms in masks.values() for m in ms), default=1)

    def padded(n):
        return ((n + 15) // 16) * 16

    top_used = 0
    if obstacles:
        # La recherche ne regarde que les rangées jusqu'à `top_used` + la plus haute pièce : avec des obstacles,
        # elle doit d'emblée aller au-dessus du plus haut d'entre eux, sinon une pièce ne trouverait pas la place libre.
        filled_rows = np.nonzero(occ.any(axis=1))[0]
        if filled_rows.size:
            top_used = int(filled_rows.max()) + 1
    placed_boxes = []
    in_void = set()
    for done, piece in enumerate(order, 1):
        rows = min(H, top_used + hmax + 1)
        shape = (padded(rows + hmax - 1), padded(W + wmax - 1))
        fa = np.fft.rfft2(occ[:rows].astype(np.float64), s=shape)
        fv = None
        if have_voids:
            fv = np.fft.rfft2(np.logical_not(void_occ[:rows]).astype(np.float64), s=shape)
        best = None
        for angle, mask, (bx, by), core, void in masks[piece.index]:
            h, w = mask.shape
            if h > rows or w > W:
                continue
            fb = np.fft.rfft2(mask[::-1, ::-1].astype(np.float64), s=shape)
            corr = np.fft.irfft2(fa * fb, s=shape)[h - 1:rows, w - 1:W]
            free = corr < 0.5
            tier = 1
            if fv is not None:
                # Le corps de la pièce doit tenir ENTIÈREMENT dans des creux : aucune cellule hors creux.
                fc = np.fft.rfft2(core[::-1, ::-1].astype(np.float64), s=shape)
                outside = np.fft.irfft2(fv * fc, s=shape)[h - 1:rows, w - 1:W]
                inside = free & (outside < 0.5)
                if inside.any():
                    free, tier = inside, 0
            ys, xs = np.nonzero(free)
            if ys.size == 0:
                continue
            score = (ys + h).astype(np.int64) * (W + 1) + xs
            k = int(np.argmin(score))
            cand = (tier, int(score[k]), angle, int(ys[k]), int(xs[k]), mask, bx, by, void)
            if best is None or cand[:2] < best[:2]:
                best = cand
        if best is not None:
            tier, _, angle, y, x, mask, bx, by, void = best
            h, w = mask.shape
            occ[y:y + h, x:x + w] |= mask
            if void is not None:
                void_occ[y:y + h, x:x + w] |= void
                have_voids = True
            if tier == 0:
                in_void.add(piece.index)
            top_used = max(top_used, y + h)
            target_x = base_x + x * cell
            target_y = base_y + y * cell
            result.placements.append(Placement(piece.index, angle, piece.pivot, target_x - bx, target_y - by))
            result.piece_area += piece.net_area
            placed_boxes.append((target_x, target_y, target_x + (w - 2 * r) * cell, target_y + (h - 2 * r) * cell))
        else:
            result.unplaced.append(piece.index)
        if progress is not None and progress(done, len(order)) is False:
            result.unplaced += [p.index for p in order[done:]]
            break
    result.placements.sort(key=lambda pl: pl.index)
    result.unplaced.sort()
    if placed_boxes:
        result.extent = (max(b[2] for b in placed_boxes) - base_x, max(b[3] for b in placed_boxes) - base_y)
    if touch and result.placements:
        _compact(result, {p.index: p for p in prepared}, touch_gap, (base_x, base_y), obstacles or [])
    return result


# ---- pièces jointives : on pousse chaque pièce contre ses voisines, calcul exact sur les contours ----------

def _segments(polys):
    """(n, 4) array of the sides (x0, y0, x1, y1) of contours; a closed contour is closed again."""
    rows = []
    for poly in polys:
        n = len(poly)
        if n < 2:
            continue
        closed = n >= 3 and poly[0] != poly[-1]
        for k in range(n - 1):
            rows.append((poly[k][0], poly[k][1], poly[k + 1][0], poly[k + 1][1]))
        if closed:
            rows.append((poly[-1][0], poly[-1][1], poly[0][0], poly[0][1]))
    return np.array(rows, dtype=np.float64).reshape(-1, 4)


def _first_hit(vertices, segs, dx, dy, limit):
    """Smallest distance t >= 0 (at most `limit`) at which a ray leaving one of the `vertices` in the (dx, dy)
    direction, unit vector, meets one of the sides `segs`.

    Args:
        vertices: array of points.
        segs: array of sides.
        dx: X of the direction.
        dy: Y of the direction.
        limit: largest distance.

    Returns:
        The distance.
    """
    if len(vertices) == 0 or len(segs) == 0:
        return limit
    ax, ay = segs[:, 0], segs[:, 1]
    ex, ey = segs[:, 2] - ax, segs[:, 3] - ay
    denom = dx * ey - dy * ex
    usable = np.abs(denom) > 1e-12
    if not usable.any():
        return limit
    ax, ay, ex, ey, denom = ax[usable], ay[usable], ex[usable], ey[usable], denom[usable]
    best = limit
    step = max(1, 2_000_000 // max(1, len(ax)))
    for start in range(0, len(vertices), step):
        v = vertices[start:start + step]
        wx = ax[None, :] - v[:, 0][:, None]
        wy = ay[None, :] - v[:, 1][:, None]
        t = (wx * ey[None, :] - wy * ex[None, :]) / denom[None, :]
        u = (wx * dy - wy * dx) / denom[None, :]
        ok = (u >= -_GRAZE_EPS) & (u <= 1.0 + _GRAZE_EPS) & (t >= -_GRAZE_EPS)
        if ok.any():
            best = min(best, max(0.0, float(t[ok].min())))
    return best


def _slide_distance(moving, fixed, dx, dy, limit):
    """How far `moving` can slide in the (dx, dy) direction before touching `fixed`: lists of contours. At most
    `limit`. Rays from the vertices of one against the sides of the other, and conversely.

    The part is stopped `_SLACK` before contact (see _compact): a part that then runs along a neighbour no longer
    touches it exactly, and its corners no longer fall right on the ends of neighbouring sides.

    Args:
        moving: contours that move.
        fixed: obstacle contours.
        dx: X of the direction.
        dy: Y of the direction.
        limit: largest distance.

    Returns:
        The distance in mm.
    """
    if not moving or not fixed:
        return limit
    norm = math.hypot(dx, dy)
    dx, dy = dx / norm, dy / norm
    m_segs, f_segs = _segments(moving), _segments(fixed)
    m_pts = np.array([p for poly in moving for p in poly], dtype=np.float64).reshape(-1, 2)
    f_pts = np.array([p for poly in fixed for p in poly], dtype=np.float64).reshape(-1, 2)
    best = _first_hit(m_pts, f_segs, dx, dy, limit)
    return _first_hit(f_pts, m_segs, -dx, -dy, best)


def _box(polys):
    return bounds_of([poly for poly in polys if poly])


def _compact(result, preps, gap, corner, obstacles):
    """Push the parts to the left then downwards up to `gap` mm from their neighbours (two passes). Modifies the
    Placements (tx, ty) and the footprint of the result.

    Args:
        result: `NestResult`, modified in place.
        preps: prepared parts.
        gap: distance between parts.
        corner: sheet corner.
        obstacles: contours already on the sheet.
    """
    placements = {pl.index: pl for pl in result.placements}
    shapes = {i: [[placements[i].apply(p) for p in poly] for poly in preps[i].contact()] for i in placements}
    frozen = _hosts_and_guests(shapes, preps, placements)

    def grown(polys):
        if gap <= 0:
            return polys
        return compensate_kerf(polys, 2.0 * gap)[0]
    offset = {i: grown(polys) for i, polys in shapes.items()}
    wall = grown([list(p) for p in obstacles]) if obstacles else []
    order = sorted(placements, key=lambda i: (_box(shapes[i])[1], _box(shapes[i])[0]))
    for _ in range(2):
        moved = False
        for i in order:
            if i in frozen:
                continue
            for dx, dy in ((-1.0, 0.0), (0.0, -1.0)):
                x0, y0, x1, y1 = _box(shapes[i])
                limit = (x0 - corner[0]) if dx < -0.5 else (y0 - corner[1])
                if limit <= 1e-9:
                    continue
                # Voisines dont la boîte (élargie de gap) recouvre celle de la pièce dans l'autre axe.
                near = list(wall)
                for j, other in offset.items():
                    if j == i:
                        continue
                    ox0, oy0, ox1, oy1 = _box(other)
                    if dx < -0.5 and (oy1 < y0 or oy0 > y1):
                        continue
                    if dy < -0.5 and (ox1 < x0 or ox0 > x1):
                        continue
                    near.extend(other)
                d = _slide_distance(shapes[i], near, dx, dy, limit)
                if d >= limit - 1e-12:
                    d = limit                      # rien ne gêne : jusqu'au bord de la zone utile
                else:
                    d -= _SLACK                    # collée, mais pas pile : voir _SLACK
                if d <= 1e-9:
                    continue
                mx, my = (-d, 0.0) if dx < -0.5 else (0.0, -d)       # la dérive ne sert qu'au calcul
                shapes[i] = [[(x + mx, y + my) for x, y in poly] for poly in shapes[i]]
                offset[i] = [[(x + mx, y + my) for x, y in poly] for poly in offset[i]]
                placements[i].tx += mx
                placements[i].ty += my
                moved = True
        if not moved:
            break
    boxes = [_box(polys) for polys in shapes.values()]
    result.extent = (max(b[2] for b in boxes) - corner[0], max(b[3] for b in boxes) - corner[1])


def _hosts_and_guests(shapes, preps, placements):
    """Indices of the parts that must not move: those stored in the void of another (guests) and those receiving one
    (hosts). A guest follows its host, so both stay in place.

    Args:
        shapes: placed contours by part.
        preps: prepared parts.
        placements: placements by part.

    Returns:
        Set of part indices.
    """
    frozen = set()
    solids = {i: [[placements[i].apply(p) for p in poly] for poly in preps[i].solids] for i in placements}
    boxes = {i: _box(shapes[i]) for i in shapes}
    for guest in shapes:
        gx0, gy0, gx1, gy1 = boxes[guest]
        probe = [pt for poly in shapes[guest][:1] for pt in vo._samples(poly, 3)]
        for host in shapes:
            if host == guest:
                continue
            hx0, hy0, hx1, hy1 = boxes[host]
            if gx0 < hx0 or gy0 < hy0 or gx1 > hx1 or gy1 > hy1:
                continue
            if probe and all(sum(1 for poly in solids[host] if vo.point_in_polygon(x, y, poly)) % 2 == 1
                             for x, y in probe) and preps[host].holes:
                frozen.update((guest, host))
    return frozen
