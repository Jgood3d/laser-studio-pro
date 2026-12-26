"""Engraving of a dithered image, line by line, with overscan and shift of the return lines (phase 1 of a job)."""
import numpy as np

from laser_common.cancel import checkpoint
from laser_studio.core.constants import ORIGIN_CENTER
from laser_studio.gcode.common import LaserMoves
from laser_studio.gcode.scan_frame import rotate_to_scan, scan_margin
from laser_studio.models.layer_modes import normalize_scan_angle

# Algorithme sans tramage : chaque pixel est gravé à une puissance
# proportionnelle à son gris (JobParams.algo).
GRAYSCALE_ALGO = "Niveaux de Gris"

def image_origin(params):
    """Bottom left corner of the image to engrave on the bed (mm), according to `params` (JobParams). "Centre"
    (center) origin: the job offset designates the centre of the image, without margin. Otherwise, offset plus, in
    X only, the overscan distance when it is active (image_overscan_distance): without this margin, the overscan of
    the first column would send the head to negative X as soon as the offset is 0. Inclined scan
    (params.image_scan_angle): the margin is split between X and Y according to the angle (image_overscan_margin),
    so that the overscan leaves the bed neither in X nor in Y. Vector objects receive the same margin when imported
    (vector/placement.py).

    Args:
        params: `JobParams` of the job.

    Returns:
        (x, y) in mm.
    """
    if params.origin_pos == ORIGIN_CENTER:
        return params.vector_origin()
    margin_x, margin_y = image_overscan_margin(params)
    return params.offset_x + margin_x, params.offset_y + margin_y


def image_scan_angle(params):
    """Scan angle (degrees, [0, 180[) of the image engraving: that of the engraving layer
    (JobParams.image_scan_angle); 0 (horizontal lines) if not given.

    Args:
        params: `JobParams` of the job.

    Returns:
        The angle in degrees.
    """
    try:
        return normalize_scan_angle(getattr(params, "image_scan_angle", 0.0) or 0.0)
    except (TypeError, ValueError):
        return 0.0


def image_overscan_margin(params):
    """(X margin, Y margin) in mm of the overscan of the image engraving, according to the scan angle: (distance, 0)
    for a horizontal scan; inclined, distance x |cos| and distance x |sin| plus one line pitch.

    Args:
        params: `JobParams` of the job.

    Returns:
        (X margin, Y margin) in mm.
    """
    distance, angle = image_overscan_distance(params), image_scan_angle(params)
    margin_x, margin_y = scan_margin(distance, angle)
    if angle and distance > 0:
        # Les lignes d'une image tournée sont posées sur le bord de leur rangée de points (demi-pas sous le
        # contenu, perpendiculairement au balayage) : un pas de plus pour que la tête ne passe jamais sous
        # l'origine quand le décalage est 0.
        pitch = 1.0 / max(float(getattr(params, "lines_mm", 10.0) or 10.0), 0.1)
        margin_x, margin_y = margin_x + pitch, margin_y + pitch
    return margin_x, margin_y


def image_overscan_distance(params):
    """Overscan (mm) of the image engraving: global setting and engraving layer (JobParams.image_overscan_enabled); 0
    if disabled.

    Args:
        params: `JobParams` of the job.

    Returns:
        The distance in mm.
    """
    if params.image_overscan_enabled:
        return params.overscan_for(params.width_mm)
    return 0.0


def raster_image_gcode(arr, params, progress=None, canvas=None, reverse=False):
    """G-Code of the engraving of the dithered image `arr` (0 = burnt, 255 = intact; gray in "Niveaux de Gris"
    (grayscale) mode), at size params.width_mm x params.height_mm (JobParams), bottom left corner at
    image_origin(params).

    Laser command: params.image_cmd ("M3" or "M4", that of the engraving layer), written once at the start; then
    only the S power of each move is driven (see LaserMoves), and M5 at the end. progress: function called with the
    progress (0 to 70 %), optional.

    Inclined scan (image_scan_angle(params) other than 0): the image is resampled on the canvas of the scan
    coordinates (gcode.scan_frame.rotate_to_scan), the lines are scanned as usual in these coordinates and each
    point is brought back to the machine. `canvas`: (frame, u0, v0, width, height) of an image ALREADY put on this
    canvas by the caller (bound images, dithered after rotation); `arr` is then not rotated a second time.

    The scanned lines go alternately from left to right then from right to left; the first one starts from the
    left, or from the right if `reverse` (engraving in several passes: starting from the other side at each pass
    avoids the same lines always being burnt in the same direction, which marks the material).

    Return (lines, duration in seconds, powers % of the engraved paths).

    Args:
        arr: dithered image, 0 = burnt.
        params: `JobParams` of the job.
        progress: progress callback (0 to 70), or None.
        canvas: (frame, u0, v0, width, height) of an already rotated image, or None.
        reverse: start the first line from the right.

    Returns:
        (lines, duration in seconds, powers %).
    """
    gcode = []
    total_time_seconds = 0.0
    total_power_samples = []

    s_max = params.s_max
    w_mm, h_mm = params.width_mm, params.height_mm
    image_x, image_y = image_origin(params)

    algo = params.algo
    frame = None
    if canvas is not None:
        frame, image_x, image_y, w_mm, h_mm = canvas
    else:
        angle = image_scan_angle(params)
        if angle:
            # Une image tramée garde chaque point tel quel (plus proche voisin) ; en niveaux de gris, on interpole.
            arr, frame, image_x, image_y, w_mm, h_mm = rotate_to_scan(
                arr, angle, image_x, image_y, w_mm, h_mm, nearest=(algo != GRAYSCALE_ALGO), fill=255)

    def travel(x, y, comment=""):
        if frame is not None:
            x, y = frame.to_machine(x, y)
        moves.travel(x, y, comment)

    def move(x, y, power, comment=""):
        if frame is not None:
            x, y = frame.to_machine(x, y)
        moves.move(x, y, power=power, feed=speed_engrave, comment=comment)

    speed_engrave = params.speed_engrave
    moves = LaserMoves(gcode)
    moves.laser(params.image_cmd)

    h, w = arr.shape
    step_x, step_y = w_mm / w, h_mm / h
    power_engrave = params.power_engrave
    overscan_dist = image_overscan_distance(params)

    # Décalage aller/retour (mm) : la mécanique et le délai d'allumage du
    # laser font que les lignes gravées en balayage retour (droite ->
    # gauche) tombent légèrement à côté de celles de l'aller. On décale
    # donc toute la ligne retour de cette valeur (positif = vers la
    # droite) pour que les contours verticaux se superposent.
    # Réglage propre à la machine ; se calibre avec le motif de test
    # « aller/retour » (voir gcode.calibration.bidir_test_gcode).
    scan_offset = params.scan_offset_mm

    scanned_rows = 0    # lignes réellement balayées (sens aller/retour, voir is_ltr)
    for y in range(h):
        checkpoint()
        if progress is not None and h > 0 and y % max(1, h // 50) == 0:
            # La gravure image occupe ~0-70% de la barre : c'est de très loin
            # la phase la plus longue (une ligne de gcode par transition de
            # puissance, sur potentiellement des centaines de milliers de pixels).
            progress(int((y / h) * 70))
        # Puissance de chaque pixel de la ligne, en une fois (même arrondi que power_value) : une
        # ligne vide n'est pas parcourue, et une ligne n'est balayée (avec son surbalayage) que de
        # son premier à son dernier pixel gravé.
        row_vals = arr[y, :].astype(np.float64)
        if algo == GRAYSCALE_ALGO:
            row_pct = power_engrave * (255.0 - row_vals) / 255.0
        else:
            row_pct = np.where(row_vals == 0, power_engrave, 0.0)
        row_s = np.maximum(0, np.rint((row_pct / 100.0) * s_max)).astype(np.int64)
        burned = np.flatnonzero(row_s > 0)
        if burned.size == 0:
            continue
        first_px, last_px = int(burned[0]), int(burned[-1])

        actual_y = image_y + (h - 1 - y) * step_y
        # Aller/retour alterné sur les lignes balayées (et non sur y) : deux lignes
        # séparées par des lignes vides ne partent pas du même bord.
        is_ltr = (scanned_rows % 2 == 0) != reverse
        scanned_rows += 1
        # Origine X de CETTE ligne : décalée du réglage aller/retour
        # pour les lignes retour (voir scan_offset plus haut).
        row_x0 = image_x if is_ltr else image_x + scan_offset
        seg_left = row_x0 + first_px * step_x
        seg_right = row_x0 + (last_px + 1) * step_x

        margin_start_x = seg_left - overscan_dist if is_ltr else seg_right + overscan_dist
        margin_end_x = seg_right + overscan_dist if is_ltr else seg_left - overscan_dist
        image_edge_x = seg_right if is_ltr else seg_left

        travel(margin_start_x, actual_y, "OVERSCAN_START" if overscan_dist > 0 else "")
        image_start_x = seg_left if is_ltr else seg_right

        if overscan_dist > 0:
            # Traverse la zone de surbalayage à puissance nulle avant d'atteindre le premier pixel : la
            # tête y prend sa vitesse.
            move(image_start_x, actual_y, 0)
            total_time_seconds += (abs(image_start_x - margin_start_x) / max(speed_engrave, 1)) * 60.0

        pixels = np.arange(first_px, last_px + 1) if is_ltr else np.arange(last_px, first_px - 1, -1)
        powers = row_s[pixels]
        # Seuls les pixels où la puissance change produisent une ligne de G-Code : la boucle ne passe que
        # par eux (une image de 2000 px de côté se génère plusieurs fois plus vite qu'en visitant chaque pixel).
        changes = np.flatnonzero(powers != np.concatenate(([0], powers[:-1])))

        cx = image_start_x
        # Une ligne de G-Code par changement de puissance, calculées pour toute la ligne d'un coup (une photo en
        # donne des millions) : chaque changement, et la puissance du run qui s'y termine.
        change_pixels = pixels[changes]
        change_powers = powers[changes]
        # Frontière entre le pixel précédent et celui-ci, dans le sens du balayage : bord gauche du pixel en
        # balayage gauche->droite, bord droit en droite->gauche.
        boundaries = (row_x0 + (change_pixels if is_ltr else change_pixels + 1) * step_x).tolist()
        # GRBL applique le S d'une ligne G1 au déplacement de CETTE ligne : le trajet jusqu'à la frontière
        # appartient au run qui se termine, donc il se fait à SA puissance.
        ending = [0] + change_powers[:-1].tolist()
        xs, xs_powers = [], []
        for boundary_x, ending_power in zip(boundaries, ending):
            if abs(boundary_x - cx) > 1e-9:
                xs.append(boundary_x)
                xs_powers.append(ending_power)
                total_time_seconds += (abs(boundary_x - cx) / max(speed_engrave, 1)) * 60.0
                cx = boundary_x
        if frame is None:
            moves.moves_x(xs, xs_powers, speed_engrave)
        else:
            for boundary_x, ending_power in zip(xs, xs_powers):
                move(boundary_x, actual_y, ending_power)
        last_p_val = int(change_powers[-1])
        total_power_samples.extend(row_pct[change_pixels[change_powers > 0]].tolist())

        if cx != image_edge_x:
            move(image_edge_x, actual_y, last_p_val)
            total_time_seconds += (abs(image_edge_x - cx) / max(speed_engrave, 1)) * 60.0
            cx = image_edge_x

        if overscan_dist > 0:
            move(margin_end_x, actual_y, 0, "OVERSCAN_END")
            total_time_seconds += (abs(margin_end_x - cx) / max(speed_engrave, 1)) * 60.0

    moves.off()
    return gcode, total_time_seconds, total_power_samples
