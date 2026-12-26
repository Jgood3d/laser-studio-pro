"""Framing path, without Qt: the rectangle containing the whole job, or the closest outline of what will really be
engraved or cut. Both start from the burnt strokes of the G-Code (gcode.preview, burn_segments: segments where the
laser is on), image and vector layers alike.

    paths = [box_path(burn_extent(segments))]     # X max, Y max, back to X0, then Y0
    paths = contour_paths(segments)               # the outline of each part, hollows included
"""
import numpy as np

# Écart (mm) en dessous duquel deux parties gravées sont cadrées ensemble (lettres d'un texte, lignes d'une
# image) ; c'est aussi la précision du tour.
FRAME_STEP_MM = 2.0
# Taille d'une case de la grille du contour (mm), agrandie pour un très grand job (au plus 4 000 cases de côté).
CONTOUR_CELL_MM = 0.5
CONTOUR_MAX_CELLS = 4000


def burn_extent(segments):
    """(x min, y min, x max, y max) of the burnt strokes, or None if there are none.

    Args:
        segments: burnt strokes, one (x0, y0, x1, y1) row each, in mm.

    Returns:
        (x min, y min, x max, y max) in mm, None without any stroke.
    """
    seg = np.asarray(segments, dtype=np.float64).reshape(-1, 4)
    if not seg.size:
        return None
    xs, ys = seg[:, [0, 2]], seg[:, [1, 3]]
    return float(xs.min()), float(ys.min()), float(xs.max()), float(ys.max())


def box_path(extent):
    """Outline of the `extent` rectangle (x min, y min, x max, y max) from its bottom left corner: to X max, up to Y
    max, back to X min, down to Y min.

    Args:
        extent: (x min, y min, x max, y max) in mm.

    Returns:
        The five points (x, y) of the closed rectangle.
    """
    x0, y0, x1, y1 = extent
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]


def _densify(seg, spacing):
    """Points along the segments (N, 4), at most `spacing` mm apart, ends included."""
    lengths = np.hypot(seg[:, 2] - seg[:, 0], seg[:, 3] - seg[:, 1])
    parts = np.maximum(1, np.ceil(lengths / spacing).astype(np.int64))
    counts = parts + 1
    first = np.repeat(np.cumsum(counts) - counts, counts)
    t = (np.arange(int(counts.sum())) - first) / np.repeat(parts, counts)
    owner = np.repeat(np.arange(len(seg)), counts)
    x = seg[owner, 0] + t * (seg[owner, 2] - seg[owner, 0])
    y = seg[owner, 1] + t * (seg[owner, 3] - seg[owner, 1])
    return x, y


def contour_paths(segments, step=FRAME_STEP_MM):
    """Closest outline of the burnt strokes: a fine grid is filled where the laser engraves, gaps smaller than `step`
    mm are closed (lines of an image, letters of a text), then the outer edge of each part is followed (inner holes
    do not count) and simplified to within `step` / 2. Follows the hollows (L-shaped part, star). List of closed
    paths [(x, y)…] in mm, from the largest to the smallest; None if there is no burnt stroke.

    Args:
        segments: burnt strokes, one (x0, y0, x1, y1) row each, in mm.
        step: width in mm of the gaps to close; also sets the simplification tolerance.

    Returns:
        Closed paths [(x, y), …] in mm, largest first; None without any stroke.
    """
    import cv2   # ici : chargé au premier cadrage du contour, pas au démarrage
    seg = np.asarray(segments, dtype=np.float64).reshape(-1, 4)
    if not seg.size:
        return None
    x0, y0, x1, y1 = burn_extent(seg)
    cell = max(CONTOUR_CELL_MM, (x1 - x0) / CONTOUR_MAX_CELLS, (y1 - y0) / CONTOUR_MAX_CELLS)
    margin = int(np.ceil(step / cell)) + 1                   # place pour refermer sans toucher le bord
    width = int((x1 - x0) / cell) + 1 + 2 * margin
    height = int((y1 - y0) / cell) + 1 + 2 * margin
    grid = np.zeros((height, width), dtype=np.uint8)
    x, y = _densify(seg, cell / 2.0)
    grid[((y - y0) / cell).astype(np.int64) + margin, ((x - x0) / cell).astype(np.int64) + margin] = 255
    size = int(np.ceil(step / cell)) | 1
    grid = cv2.morphologyEx(grid, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (size, size)))
    contours, _ = cv2.findContours(grid, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    paths = []
    for contour in sorted(contours, key=cv2.contourArea, reverse=True):
        points = cv2.approxPolyDP(contour, max(1.0, step / 2.0 / cell), True).reshape(-1, 2)
        path = [(round(float(x0 + (cx - margin) * cell), 3), round(float(y0 + (cy - margin) * cell), 3))
                for cx, cy in points]
        paths.append(path + [path[0]])
    return paths
