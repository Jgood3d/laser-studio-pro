"""Workspace alignment: camera pixels → machine mm homography through AprilTags.

The camera is fixed to the ceiling / frame. A pattern of N AprilTags is engraved at known positions (mm), they are
detected in the image (after distortion correction), and the 3×3 homography turning a pixel point into machine
coordinates is computed (origin bottom left, Y upwards).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from collections.abc import Sequence

import cv2
import numpy as np

# Famille AprilTag utilisée (DICT_APRILTAG_36h11 est la plus robuste et
# largement supportée par OpenCV ≥ 4.7).
APRILTAG_DICT = cv2.aruco.DICT_APRILTAG_36h11


@dataclass
class AlignmentTarget:
    """A marker to engrave / detect."""
    tag_id: int
    # Centre du tag dans le repère machine (mm), origine bas-gauche, Y↑
    cx_mm: float
    cy_mm: float
    size_mm: float          # côté du carré noir extérieur du tag


@dataclass
class WorkspaceAlignment:
    """Result of the alignment: pixel → mm homography."""
    # H : [x_mm, y_mm, 1]^T ~ H @ [u, v, 1]^T  (u = col, v = row image)
    homography: np.ndarray           # 3×3
    inverse: np.ndarray              # 3×3  (mm → pixel)
    image_size: tuple[int, int]      # (width, height) de l'image utilisée
    used_tags: list[int] = field(default_factory=list)
    reprojection_error_mm: float = 0.0
    # Hauteur du plan des tags au-dessus du plateau : 0 pour des tags imprimés à plat sur le plateau,
    # l'épaisseur de la matière quand ils sont gravés dessus.
    tag_height_mm: float = 0.0

    def to_dict(self) -> dict:
        """The alignment as a JSON serializable dictionary.

        Returns:
            The homography and its inverse, image size, tags used, error and tag height.
        """
        return {
            "homography": self.homography.tolist(),
            "inverse": self.inverse.tolist(),
            "image_size": list(self.image_size),
            "used_tags": list(self.used_tags),
            "reprojection_error_mm": float(self.reprojection_error_mm),
            "tag_height_mm": float(self.tag_height_mm),
        }

    @classmethod
    def from_dict(cls, data: dict) -> WorkspaceAlignment:
        """Alignment read back from a to_dict() dictionary.

        Args:
            data: dictionary written by to_dict().

        Returns:
            The alignment.
        """
        H = np.array(data["homography"], dtype=np.float64)
        inv = np.array(data.get("inverse") or np.linalg.inv(H), dtype=np.float64)
        return cls(
            homography=H,
            inverse=inv,
            image_size=tuple(data["image_size"]),
            used_tags=list(data.get("used_tags", [])),
            reprojection_error_mm=float(data.get("reprojection_error_mm", 0.0)),
            tag_height_mm=float(data.get("tag_height_mm", 0.0)),
        )


def generate_apriltag_targets(
    bed_w: float,
    bed_h: float,
    margin_mm: float = 20.0,
    tag_size_mm: float = 40.0,
    grid: tuple[int, int] = (2, 2),
) -> list[AlignmentTarget]:
    """Lay a grid of AprilTags on the bed (2×2 by default: the 4 corners).

    `margin_mm`: distance between the edge of the bed and the edge of the tag (it is also the frame the template
    draws, the size of the tag). A 20 mm inset avoids the edges of the bed (rails, stops, corners of the image
    where the lens distorts most). Identifiers go from 0 to (cols*rows - 1), row by row starting from the bottom
    left (machine coordinates, Y↑).

    Args:
        bed_w: bed width in mm.
        bed_h: bed height in mm.
        margin_mm: distance between the edge of the bed and the edge of a tag.
        tag_size_mm: side of a tag in mm.
        grid: (columns, rows), at least 2 × 2.

    Returns:
        The targets, row by row from the bottom left.

    Raises:
        ValueError: grid smaller than 2 × 2, or bed too small for the margin and tag size.
    """
    cols, rows = grid
    if cols < 2 or rows < 2:
        raise ValueError("La grille d'alignement doit avoir au moins 2×2 tags")
    side = tag_cut_side_mm(tag_size_mm)
    half = side / 2.0
    x0, x1 = margin_mm + half, bed_w - margin_mm - half
    y0, y1 = margin_mm + half, bed_h - margin_mm - half
    # Deux carrés voisins ne doivent pas se toucher : il faut de la place pour les découper.
    gap = side + 2.0 * tag_quiet_mm(tag_size_mm)
    if (x1 - x0) / (cols - 1) < gap or (y1 - y0) / (rows - 1) < gap:
        raise ValueError("Plateau trop petit pour la marge et la taille de tag demandées")

    xs = [x0 + i * (x1 - x0) / (cols - 1) for i in range(cols)]
    ys = [y0 + j * (y1 - y0) / (rows - 1) for j in range(rows)]

    targets: list[AlignmentTarget] = []
    tag_id = 0
    for cy in ys:                        # j=0 → bas
        for cx in xs:
            targets.append(AlignmentTarget(tag_id=tag_id, cx_mm=cx, cy_mm=cy, size_mm=tag_size_mm))
            tag_id += 1
    return targets


def _tag_image(tag_id: int, size_px: int = 200, border_bits: int = 1) -> np.ndarray:
    """Binary image (0/255) of a 36h11 AprilTag."""
    dictionary = cv2.aruco.getPredefinedDictionary(APRILTAG_DICT)
    # generateImageMarker existe depuis OpenCV 4.7
    return cv2.aruco.generateImageMarker(dictionary, tag_id, size_px, borderBits=border_bits)


def apriltag_black_cells(tag_id: int, border_bits: int = 1) -> np.ndarray:
    """Grid of the cells of a 36h11 AprilTag (8×8 with its border): True = black cell.

    Args:
        tag_id: identifier in the 36h11 family.
        border_bits: width of the black border in cells.

    Returns:
        Boolean array of the cells, True when black.
    """
    img = _tag_image(tag_id, size_px=6 + 2 * border_bits, border_bits=border_bits)
    return img == 0


def _cell_rectangles(mask: np.ndarray) -> list[list[int]]:
    """Checked cells of a grid -> rectangles [col_start, col_end, row_start, row_end] (end excluded): a row of
    neighbouring cells, then vertical merging of identical rows.

    Args:
        mask: boolean grid of cells.

    Returns:
        The rectangles [col_start, col_end, row_start, row_end].
    """
    n_rows, n_cols = mask.shape
    rects = []
    open_runs = {}  # (col_debut, col_fin) -> rectangle encore extensible vers le bas
    for r in range(n_rows):
        runs, c = [], 0
        while c < n_cols:
            if mask[r, c]:
                c0 = c
                while c < n_cols and mask[r, c]:
                    c += 1
                runs.append((c0, c))
            else:
                c += 1
        still_open = {}
        for run in runs:
            rect = open_runs.get(run)
            if rect is not None and rect[3] == r:
                rect[3] = r + 1
            else:
                rect = [run[0], run[1], r, r + 1]
                rects.append(rect)
            still_open[run] = rect
        open_runs = still_open
    return rects


def apriltag_engrave_polygons(target: AlignmentTarget, negative: bool = False) -> list[list[tuple[float, float]]]:
    """The real pattern of an AprilTag, to engrave: rectangles (mm, Y upwards), centred on the target. Neighbouring
    cells are grouped into rectangles (a row of cells, then vertical merging of identical rows).

    By default (`negative` false), the tag: the BLACK cells are engraved; the white cells are not, the light
    material makes them. The tag is `target.size_mm` wide, black border included; it needs a light area all around.

    `negative`: the outline, for a material that the laser darkens (wood) or a dark material: the WHITE cells and a
    one cell ring around the tag are engraved; the black cells and the border remain bare material. The tag is then
    a negative (the detector recognizes it); its square and corners are the same. It needs a light area around the
    ring (see `tag_engrave_footprint_mm`).

    Args:
        target: tag with its position and size in mm.
        negative: True engraves the white cells and a ring around the tag.

    Returns:
        The rectangles to engrave, each a list of (x, y) corners in mm.
    """
    cells = apriltag_black_cells(target.tag_id)
    n_rows, n_cols = cells.shape
    cell = target.size_mm / n_cols
    x_left = target.cx_mm - target.size_mm / 2.0
    y_top = target.cy_mm + target.size_mm / 2.0

    polygons = []
    for c0, c1, r0, r1 in _cell_rectangles(~cells if negative else cells):
        xa, xb = x_left + c0 * cell, x_left + c1 * cell
        ya, yb = y_top - r1 * cell, y_top - r0 * cell
        polygons.append([(xa, ya), (xb, ya), (xb, yb), (xa, yb)])
    if negative:
        # L'anneau : quatre rectangles (haut, bas, côtés) qui laissent le carré du tag en matière.
        x0, x1 = x_left, x_left + target.size_mm
        y1, y0 = y_top, y_top - target.size_mm
        for xa, ya, xb, yb in ((x0 - cell, y1, x1 + cell, y1 + cell), (x0 - cell, y0 - cell, x1 + cell, y0),
                               (x0 - cell, y0, x0, y1), (x1, y0, x1 + cell, y1)):
            polygons.append([(xa, ya), (xb, ya), (xb, yb), (xa, yb)])
    return polygons


def tag_engrave_footprint_mm(size_mm: float, negative: bool = False) -> float:
    """Side of the square taken by an engraved tag: the tag, plus its ring in `negative` mode.

    Args:
        size_mm: side of the tag in mm.
        negative: True for the tag engraved with its ring.

    Returns:
        The side in mm.
    """
    return size_mm * (1.25 if negative else 1.0)


def tag_quiet_mm(size_mm: float) -> float:
    """Light area to keep around the tag (at least one cell): the material of the bed, or the white of the paper.

    Args:
        size_mm: side of the tag in mm.

    Returns:
        The width of the light area in mm, at least 6.
    """
    return max(6.0, size_mm * 0.15)


def tag_cut_side_mm(size_mm: float) -> float:
    """Side of the cut out square and of the template frame: that of the tag (40 mm for a 40 mm tag), without margin.
    The printed tag is cut along its black edge and placed in the frame of the same size.

    Args:
        size_mm: side of the tag in mm.

    Returns:
        The side of the square in mm.
    """
    return float(size_mm)


TAG_CELLS = 8      # un tag 36h11 = 6×6 cases de données + 1 case de bordure de chaque côté


def _detector(inverted: bool) -> cv2.aruco.ArucoDetector:
    params = cv2.aruco.DetectorParameters()
    params.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
    params.cornerRefinementWinSize = 5
    params.adaptiveThreshWinSizeMin = 3
    params.adaptiveThreshWinSizeMax = 63
    params.adaptiveThreshWinSizeStep = 6
    params.minMarkerPerimeterRate = 0.02
    params.detectInvertedMarker = inverted
    return cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(APRILTAG_DICT), params)


def _detect_pass(gray: np.ndarray, scale: float, expected) -> dict[int, np.ndarray]:
    """One detection pass (normal tag then inverted tag), corners brought back to the scale of the original image."""
    found: dict[int, np.ndarray] = {}
    for inverted in (False, True):
        corners, ids, _rejected = _detector(inverted).detectMarkers(gray)
        if ids is None:
            continue
        for quad, tag_id in zip(corners, ids.flatten()):
            tid = int(tag_id)
            if expected is not None and tid not in expected:
                continue
            found.setdefault(tid, quad.reshape(4, 2).astype(np.float64) / scale)
    return found


def detect_apriltag_corners(
    image: np.ndarray,
    expected_ids: Sequence[int] | None = None,
) -> dict[int, np.ndarray]:
    """Detect the AprilTags and return {tag_id: corners (4×2, pixels)}.

    Corner order: top left, top right, bottom right, bottom left of the TAG (not of the image).

    Tags engraved on a dark material (painted black) appear as negatives: they are searched for too. If tags are
    missing, a new attempt is made with enhanced contrast then with the image enlarged ×2 (small tags).

    Args:
        image: BGR or grayscale image.
        expected_ids: identifiers to keep and search for, None to keep every tag.

    Returns:
        Corners in pixels of each tag found, by identifier.
    """
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image.ndim == 3 else image
    expected = None if expected_ids is None else {int(i) for i in expected_ids}
    wanted = len(expected) if expected is not None else None

    found = _detect_pass(gray, 1.0, expected)
    if wanted is None or len(found) < wanted:
        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8)).apply(gray)
        for tid, quad in _detect_pass(clahe, 1.0, expected).items():
            found.setdefault(tid, quad)
    if wanted is None or len(found) < wanted:
        big = cv2.resize(gray, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)
        for tid, quad in _detect_pass(big, 2.0, expected).items():
            found.setdefault(tid, quad)
    return found


def tag_cell_px(corners: np.ndarray) -> float:
    """Size of a tag cell in the image, in pixels (≥ 6 recommended, 4 = limit).

    Args:
        corners: the 4 corners of a tag in pixels.

    Returns:
        The size of a cell in pixels.
    """
    sides = [np.linalg.norm(corners[i] - corners[(i + 1) % 4]) for i in range(4)]
    return float(np.mean(sides)) / TAG_CELLS


def detect_apriltags(
    image: np.ndarray,
    expected_ids: Sequence[int] | None = None,
) -> dict[int, tuple[float, float]]:
    """Centres of the detected AprilTags: {tag_id: (u, v)} in pixels (origin top left).

    Args:
        image: BGR or grayscale image.
        expected_ids: identifiers to keep, None for all.

    Returns:
        Centre (u, v) of each tag found, by identifier.
    """
    return {tid: (float(q[:, 0].mean()), float(q[:, 1].mean()))
            for tid, q in detect_apriltag_corners(image, expected_ids).items()}


def _target_corners_mm(t: AlignmentTarget) -> np.ndarray:
    """Corners of the tag in machine mm (Y↑), in the order top left, top right, bottom right, bottom left."""
    h = t.size_mm / 2.0
    return np.array([[t.cx_mm - h, t.cy_mm + h], [t.cx_mm + h, t.cy_mm + h],
                     [t.cx_mm + h, t.cy_mm - h], [t.cx_mm - h, t.cy_mm - h]], dtype=np.float64)


def _apply_h(H: np.ndarray, pts: np.ndarray) -> np.ndarray:
    p = (H @ np.hstack([pts, np.ones((len(pts), 1))]).T).T
    return p[:, :2] / p[:, 2:3]


def merge_detections(
    observations: Sequence[dict[int, np.ndarray]],
    max_dev_px: float = 3.0,
) -> dict[int, np.ndarray]:
    """Merge several captures: {tag_id: corners (4×2)} for each tag seen at least once.

    The gantry hides different tags depending on its position: a tag missing from one capture is taken from
    another. A tag seen several times is averaged (median from 3 views) to reduce noise; if its views differ by
    more than `max_dev_px` (tag half hidden by the gantry), the view where it looks largest is kept.

    Args:
        observations: one result of detect_apriltag_corners() per capture.
        max_dev_px: spread in pixels above which the views of a tag are not averaged.

    Returns:
        Corners of each tag, by identifier.
    """
    views: dict[int, list[np.ndarray]] = {}
    for obs in observations:
        for tid, quad in obs.items():
            views.setdefault(int(tid), []).append(np.asarray(quad, dtype=np.float64))
    merged: dict[int, np.ndarray] = {}
    for tid, quads in views.items():
        if len(quads) == 1:
            merged[tid] = quads[0]
            continue
        stack = np.stack(quads)                                   # (n, 4, 2)
        centre = np.median(stack, axis=0) if len(quads) >= 3 else stack.mean(axis=0)
        if float(np.abs(stack - centre).max()) <= max_dev_px:
            merged[tid] = centre
        else:
            merged[tid] = max(quads, key=tag_cell_px)
    return merged


def compute_alignment(
    targets: Sequence[AlignmentTarget],
    detections: dict[int, np.ndarray],
    image_size: tuple[int, int],
    min_tags: int = 3,
    tag_height_mm: float = 0.0,
) -> WorkspaceAlignment:
    """Pixel → mm homography from the 4 CORNERS of each detected tag.

    The orientation of a stuck tag does not matter: it is found again for each tag from a first estimate made with
    the centres. Raise ValueError if there are fewer than `min_tags` tags.

    Args:
        targets: tags with their known position on the bed.
        detections: corners in pixels by identifier.
        image_size: (width, height) of the image.
        min_tags: minimum number of known tags detected.
        tag_height_mm: height of the tags above the bed.

    Returns:
        The alignment.

    Raises:
        ValueError: not enough tags, or no plausible homography.
    """
    by_id = {t.tag_id: t for t in targets}
    ids = sorted(tid for tid in detections if tid in by_id)
    if len(ids) < min_tags:
        raise ValueError(
            f"Pas assez de tags détectés ({len(ids)} < {min_tags}). "
            "Vérifiez l'éclairage, le contraste, la taille des tags et que la caméra voit tout le plateau."
        )

    # 1. Première estimation avec les centres (donne l'orientation de chaque tag).
    px_c = np.array([detections[i].mean(axis=0) for i in ids], dtype=np.float64)
    mm_c = np.array([[by_id[i].cx_mm, by_id[i].cy_mm] for i in ids], dtype=np.float64)
    if len(ids) >= 4:
        H0, _ = cv2.findHomography(px_c, mm_c, 0)
    else:
        affine = cv2.getAffineTransform(px_c[:3].astype(np.float32), mm_c[:3].astype(np.float32))
        H0 = np.vstack([affine, [0.0, 0.0, 1.0]])
    if H0 is None:
        raise ValueError("Impossible de calculer l'homographie (points dégénérés)")

    # 2. Pour chaque tag, la rotation (0/90/180/270°) qui colle le mieux, puis ajustement sur tous les coins.
    src, dst = [], []
    for tid in ids:
        quad = detections[tid]
        canon = _target_corners_mm(by_id[tid])
        pred = _apply_h(H0, quad)
        best = min(range(4), key=lambda s: np.linalg.norm(pred - np.roll(canon, -s, axis=0), axis=1).sum())
        src.extend(quad.tolist())
        dst.extend(np.roll(canon, -best, axis=0).tolist())
    src_pts, dst_pts = np.array(src), np.array(dst)
    H, mask = cv2.findHomography(src_pts, dst_pts, method=cv2.RANSAC, ransacReprojThreshold=3.0)
    if H is None:
        raise ValueError("Impossible de calculer l'homographie (points dégénérés)")

    err = np.linalg.norm(_apply_h(H, src_pts) - dst_pts, axis=1)
    inl = mask.ravel().astype(bool) if mask is not None else np.ones(len(err), bool)
    mean_err = float(err[inl].mean()) if inl.any() else float(err.mean())
    # Garde-fous : un tag doit mesurer à peu près sa taille réelle une fois ramené en mm, et l'erreur rester faible.
    # Sinon (tag mal reconnu, tags posés ailleurs que sur le gabarit), l'image de la caméra se retrouverait
    # minuscule ou déformée en fond de l'éditeur.
    for tid in ids:
        mm_quad = _apply_h(H, detections[tid])
        side = float(np.mean([np.linalg.norm(mm_quad[i] - mm_quad[(i + 1) % 4]) for i in range(4)]))
        expected = by_id[tid].size_mm
        if not 0.7 * expected <= side <= 1.3 * expected:
            raise ValueError(
                f"Le tag {tid} mesure {side:.0f} mm après alignement au lieu de {expected:g} mm : "
                "les tags ne sont pas aux positions du gabarit, ou un tag est mal reconnu."
            )
    if mean_err > 5.0:
        raise ValueError(
            f"Erreur d'alignement trop grande ({mean_err:.1f} mm) : vérifiez que chaque tag est dans son "
            "cadre, avec le bon numéro, et que la calibration optique est à la même résolution."
        )
    try:
        inv = np.linalg.inv(H)
    except np.linalg.LinAlgError:
        inv = np.linalg.pinv(H)
    return WorkspaceAlignment(homography=H, inverse=inv, image_size=image_size,
                              used_tags=ids, reprojection_error_mm=mean_err,
                              tag_height_mm=float(tag_height_mm))


def compute_homography(
    targets: Sequence[AlignmentTarget],
    detections: dict[int, tuple[float, float]],
    image_size: tuple[int, int],
    min_tags: int = 4,
) -> WorkspaceAlignment:
    """Compute the pixel → mm homography from the detections.

    Raise ValueError if there are fewer than `min_tags` correspondences.

    Args:
        targets: tags with their known position on the bed.
        detections: centre (u, v) in pixels by identifier.
        image_size: (width, height) of the image.
        min_tags: minimum number of correspondences.

    Returns:
        The alignment.

    Raises:
        ValueError: not enough tags, or degenerate points.
    """
    src = []  # pixels (u, v)
    dst = []  # mm (x, y)
    used = []
    by_id = {t.tag_id: t for t in targets}
    for tid, (u, v) in detections.items():
        if tid not in by_id:
            continue
        t = by_id[tid]
        src.append([u, v])
        dst.append([t.cx_mm, t.cy_mm])
        used.append(tid)

    if len(used) < min_tags:
        raise ValueError(
            f"Pas assez de tags détectés ({len(used)} < {min_tags}). "
            "Vérifiez l'éclairage, le contraste et que la caméra voit tout le plateau."
        )

    src_pts = np.array(src, dtype=np.float64)
    dst_pts = np.array(dst, dtype=np.float64)
    H, mask = cv2.findHomography(src_pts, dst_pts, method=cv2.RANSAC, ransacReprojThreshold=3.0)
    if H is None:
        raise ValueError("Impossible de calculer l'homographie (points dégénérés)")

    # Erreur de reprojection moyenne (mm)
    ones = np.ones((len(src_pts), 1))
    pix_h = np.hstack([src_pts, ones])
    pred = (H @ pix_h.T).T
    pred = pred[:, :2] / pred[:, 2:3]
    err = np.linalg.norm(pred - dst_pts, axis=1)
    if mask is not None:
        inliers = mask.ravel().astype(bool)
        mean_err = float(err[inliers].mean()) if inliers.any() else float(err.mean())
    else:
        mean_err = float(err.mean())

    try:
        inv = np.linalg.inv(H)
    except np.linalg.LinAlgError:
        inv = np.linalg.pinv(H)

    return WorkspaceAlignment(
        homography=H,
        inverse=inv,
        image_size=image_size,
        used_tags=sorted(used),
        reprojection_error_mm=mean_err,
    )


def pixel_to_mm(
    u: float, v: float, alignment: WorkspaceAlignment
) -> tuple[float, float]:
    """Turn an image point (u, v) into machine coordinates (x_mm, y_mm).

    Args:
        u: column in pixels.
        v: row in pixels, downwards.
        alignment: workspace alignment.

    Returns:
        The pair (x_mm, y_mm) in machine coordinates, in the plane of the tags.
    """
    p = alignment.homography @ np.array([u, v, 1.0], dtype=np.float64)
    return float(p[0] / p[2]), float(p[1] / p[2])


def mm_to_pixel(
    x_mm: float, y_mm: float, alignment: WorkspaceAlignment
) -> tuple[float, float]:
    """Turn a machine point (x_mm, y_mm) into a pixel (u, v).

    Args:
        x_mm: machine X in mm.
        y_mm: machine Y in mm.
        alignment: workspace alignment.

    Returns:
        The pair (u, v) in pixels.
    """
    p = alignment.inverse @ np.array([x_mm, y_mm, 1.0], dtype=np.float64)
    return float(p[0] / p[2]), float(p[1] / p[2])


def camera_pose_from_alignment(
    alignment: WorkspaceAlignment, camera_matrix: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Position of the camera relative to the bed, deduced from the alignment.

    `camera_matrix`: matrix of the RECTIFIED camera (`LensCalibration.new_camera_matrix`). The tags are in the
    plane located `alignment.tag_height_mm` above the bed (0 if they are printed flat on it). Return (R, t, C): R
    and t go from the machine coordinates (mm, Z upwards, Z = 0 at bed level) to the camera coordinates, C is the
    optical centre in mm. Raise ValueError if the result is not plausible (wrong camera matrix, doubtful
    alignment).

    Args:
        alignment: workspace alignment.
        camera_matrix: matrix of the rectified camera.

    Returns:
        The tuple (R, t, C) of rotation, translation and optical centre in mm.

    Raises:
        ValueError: the pose cannot be computed or is implausible.
    """
    A = np.linalg.inv(np.asarray(camera_matrix, dtype=np.float64)) @ alignment.inverse
    n1, n2 = np.linalg.norm(A[:, 0]), np.linalg.norm(A[:, 1])
    if not np.isfinite(n1 + n2) or n1 <= 0 or n2 <= 0 or not 0.7 <= n1 / n2 <= 1.43:
        raise ValueError("pose de la caméra non calculable à partir de l'alignement")
    s = 2.0 / (n1 + n2)
    r1, r2, t_plane = A[:, 0] * s, A[:, 1] * s, A[:, 2] * s
    if t_plane[2] < 0:                             # l'origine du plateau doit être devant la caméra
        r1, r2, t_plane = -r1, -r2, -t_plane
    U, _sv, Vt = np.linalg.svd(np.column_stack([r1, r2, np.cross(r1, r2)]))
    R = U @ Vt                                     # rotation la plus proche (orthonormale)
    if np.linalg.det(R) < 0:
        raise ValueError("pose de la caméra non calculable à partir de l'alignement")
    # L'alignement décrit le plan z = tag_height : t_plane = tag_height * r3 + t.
    t = t_plane - float(alignment.tag_height_mm) * R[:, 2]
    C = -R.T @ t
    if not (50.0 <= C[2] <= 20000.0):
        raise ValueError(f"hauteur de caméra estimée invraisemblable ({C[2]:.0f} mm)")
    return R, t, C


def camera_height_mm(alignment: WorkspaceAlignment, camera_matrix: np.ndarray) -> float:
    """Estimated height of the camera above the bed, in mm.

    Args:
        alignment: workspace alignment.
        camera_matrix: matrix of the rectified camera.

    Returns:
        The height in mm.
    """
    return float(camera_pose_from_alignment(alignment, camera_matrix)[2][2])


def plane_inverse_at_height(
    alignment: WorkspaceAlignment, camera_matrix: np.ndarray, height_mm: float
) -> np.ndarray:
    """mm → pixels homography for the horizontal plane located `height_mm` above the BED (top of a thick part). For
    the height of the tags, it is `alignment.inverse`.

    Args:
        alignment: workspace alignment.
        camera_matrix: matrix of the rectified camera.
        height_mm: height of the plane above the bed in mm.

    Returns:
        The 3×3 homography from mm to pixels.

    Raises:
        ValueError: the height is too close to the camera, or the pose cannot be computed.
    """
    if abs(height_mm - alignment.tag_height_mm) < 1e-9:
        return alignment.inverse
    R, t, C = camera_pose_from_alignment(alignment, camera_matrix)
    if height_mm >= C[2] * 0.9:
        raise ValueError(f"épaisseur {height_mm:g} mm trop proche de la caméra (à {C[2]:.0f} mm)")
    K = np.asarray(camera_matrix, dtype=np.float64)
    return K @ np.column_stack([R[:, 0], R[:, 1], height_mm * R[:, 2] + t])


def warp_to_bed(
    image: np.ndarray,
    alignment: WorkspaceAlignment,
    bed_w: float,
    bed_h: float,
    px_per_mm: float = 5.0,
    thickness_mm: float | None = None,
    camera_matrix: np.ndarray | None = None,
    offset_mm: tuple[float, float] = (0.0, 0.0),
) -> np.ndarray:
    """Project the camera image into the machine coordinates (orthographic image).

    `thickness_mm`: thickness of the material, measured from the bed; None = stay in the plane of the tags, without
    correction. Otherwise the plane of the TOP of the part is rectified instead of the plane of the tags
    (`alignment.tag_height_mm`), which removes the parallax shift; no effect if both heights are equal. Otherwise
    requires `camera_matrix` (that of the rectified camera) and raises ValueError if the camera pose cannot be
    computed.

    `offset_mm`: correction of the remaining shift (X, Y in machine mm, Y upwards): the image is moved by this
    vector on the bed (positive X: to the right, positive Y: upwards). (0, 0): no correction.

    The result has a size of (bed_w * px_per_mm) × (bed_h * px_per_mm). Image origin = bottom left machine corner;
    image Y towards the top of the bed is handled by flipping vertically for Qt display (origin top left).

    Args:
        image: camera image, rectified if `camera_matrix` is used.
        alignment: workspace alignment.
        bed_w: bed width in mm.
        bed_h: bed height in mm.
        px_per_mm: resolution of the result.
        thickness_mm: thickness of the material in mm, None for the plane of the tags.
        camera_matrix: matrix of the rectified camera, needed to correct a thickness.
        offset_mm: shift (X, Y) applied on the bed, Y upwards.

    Returns:
        The image of the bed, origin at the top left.

    Raises:
        ValueError: `camera_matrix` is missing to correct the thickness, or the pose cannot be computed.
    """
    out_w = max(1, int(round(bed_w * px_per_mm)))
    out_h = max(1, int(round(bed_h * px_per_mm)))

    # Matrice qui envoie un pixel de l'image de sortie vers les mm machine,
    # puis vers les pixels caméra via inverse.
    # Pixel sortie (col, row) avec row=0 en haut → y_mm = bed_h - row/px_per_mm
    # x_mm = col / px_per_mm
    scale = 1.0 / px_per_mm
    # [x_mm]   [ scale   0    0      ] [col]
    # [y_mm] = [ 0   -scale  bed_h  ] [row]
    # [ 1  ]   [ 0      0     1     ] [ 1 ]
    bed_from_out = np.array([
        [scale, 0.0, -float(offset_mm[0])],
        [0.0, -scale, bed_h - float(offset_mm[1])],
        [0.0, 0.0, 1.0],
    ], dtype=np.float64)
    # pixel_cam = inverse @ bed_from_out @ pixel_out
    if thickness_mm is not None and abs(thickness_mm - alignment.tag_height_mm) > 1e-9:
        if camera_matrix is None:
            raise ValueError("matrice de la caméra nécessaire pour corriger l'épaisseur")
        inverse = plane_inverse_at_height(alignment, camera_matrix, thickness_mm)
    else:
        inverse = alignment.inverse
    M = inverse @ bed_from_out
    # M va de la sortie vers la caméra (« dst → src ») : sans WARP_INVERSE_MAP, OpenCV l'inverserait et l'image
    # de la caméra se retrouverait minuscule et déplacée dans le plateau.
    return cv2.warpPerspective(image, M, (out_w, out_h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
