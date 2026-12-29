"""G-Code of the vector layers (texts, shapes, imported SVG/DXF): filled engraving by line scanning, cutting and
marking of the contours (phase 3 of a job).

The input data is already purely numeric (polygons in mm, layer settings as dictionaries): see
vector.layer_data.extract_vector_layer_data, which prepares them in the interface thread.
"""
import math

from laser_common.cancel import checked, checkpoint
from laser_studio.gcode.common import LaserMoves, power_value
from laser_studio.gcode.scan_frame import ScanFrame
from laser_studio.models.layer_modes import (
    MODE_CUT as CUT_MODE, MODE_FILL as ENGRAVE_MODE, MODE_PERF as PERF_MODE, layer_laser_cmd, layer_overscan_enabled,
    layer_scan_angle,
)
from laser_studio.vector.contour import is_closed, perimeter, restart_at
from laser_studio.vector.kerf import compensate_kerf
from laser_studio.vector.lead import add_leads, lead_context
from laser_studio.vector.merge_edges import merge_shared_edges
from laser_studio.vector.order import (
    nesting_depths, object_batches, order_layers_for_cutting, order_polygons_inner_first,
)
from laser_studio.vector.perforate import perforate
from laser_studio.vector.tabs import cut_runs, cut_runs_at, effective_count, manual_centres

# Gap (mm) under which a path whose last point is not exactly the first one is still
# considered closed (rounding). Beyond that, it is a real open path, travelled only once.
CLOSE_GAP_MM = 0.01


def _scanline_fill_union(groups, y):
    """Filled segments at height y: even-odd rule inside each object (holes), then UNION of the objects. Before, all
    the contours of the layer were mixed in a single even-odd rule: two overlapping objects (crossing strokes,
    close letters) cancelled each other where they overlap and left a gap not engraved.

    Args:
        groups: one list of contours per object.
        y: height of the line in mm.

    Returns:
        Sorted, non overlapping (x start, x end) segments.
    """
    segments = []
    for group in groups:
        segments.extend(_scanline_fill_segments(group, y))
    if len(segments) < 2:
        return segments
    segments.sort()
    merged = [list(segments[0])]
    for a, b in segments[1:]:
        if a <= merged[-1][1] + 1e-9:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    return [(a, b) for a, b in merged]


def _scanline_fill_segments(polygons, y):
    """Scanline algorithm (even-odd): return the segments [x_start, x_end] filled by the horizontal line y, all
    contours together (handles holes, e.g. the inside of the letters 'o', 'a', 'e'...).

    Args:
        polygons: lists of (x, y) points.
        y: height of the line in mm.

    Returns:
        Sorted (x start, x end) segments.
    """
    xs = []
    for poly in polygons:
        n = len(poly)
        for i in range(n):
            x1, y1 = poly[i]
            x2, y2 = poly[(i + 1) % n]
            if y1 == y2:
                continue
            if (y1 <= y < y2) or (y2 <= y < y1):
                t = (y - y1) / (y2 - y1)
                xs.append(x1 + t * (x2 - x1))
    xs.sort()
    return [(a, b) for a, b in zip(xs[::2], xs[1::2]) if b - a > 1e-6]


def _overscan_runs(segments, overscan):
    """Group the segments of a line (already in the scanning direction) that will be engraved in a single pass.

    Two neighbouring segments go into the same group when the gap between them does not exceed twice the overscan:
    with one overscan per segment, the exit of one would go past the entry of the next and the head would turn
    back. Beyond that, each group keeps its overscan and the head jumps in G0 to the next one, always forwards.
    Without overscan, each segment is alone in its group.

    Args:
        segments: (start x, end x) segments in scanning order.
        overscan: overscan in mm.

    Returns:
        Lists of segments.
    """
    runs = []
    for seg in segments:
        if runs and overscan > 0:
            prev_sx, prev_ex = runs[-1][-1]
            direction = 1.0 if prev_ex >= prev_sx else -1.0
            if (seg[0] - prev_ex) * direction <= 2.0 * overscan:
                runs[-1].append(seg)
                continue
        runs.append([seg])
    return runs


DEFAULT_MANUAL_TAB_MM = 0.5      # width of a tab placed with the mouse if the layer gives none


def _layer_tabs(layer):
    """(number of tabs per contour, width in mm) of the layer; (0, 0.0) if the layer has none (tabs disabled, old
    project, unusable values).

    Args:
        layer: layer settings dictionary.

    Returns:
        (number of tabs, width in mm).
    """
    if not layer.get("tabs", False):
        return 0, 0.0
    try:
        count = max(0, int(layer.get("tab_count") or 0))
        width = max(0.0, float(layer.get("tab_width") or 0.0))
    except (TypeError, ValueError):
        return 0, 0.0
    return (count, width) if count > 0 and width > 0 else (0, 0.0)


def _layer_tab_width(layer):
    """Width (mm) of the tabs placed with the mouse: that of the layer, even if its spread tabs are switched off."""
    try:
        width = float(layer.get("tab_width") or 0.0)
    except (TypeError, ValueError):
        width = 0.0
    return width if width > 0 else DEFAULT_MANUAL_TAB_MM


def _pass_power(layer, pass_num, n_passes):
    """Power (%) of pass `pass_num` (0, 1, …) out of `n_passes`: that of the layer, or, if the ramp is enabled, a
    linear rise (or fall) from the layer power (first pass) to the final power `ramp_power` (last pass). No effect
    with a single pass.

    Args:
        layer: layer settings dictionary.
        pass_num: index of the pass, from 0.
        n_passes: number of passes.

    Returns:
        The power in %.
    """
    power = float(layer["power"])
    if n_passes < 2 or not layer.get("ramp", False):
        return power
    try:
        final = float(layer.get("ramp_power") or power)
    except (TypeError, ValueError):
        return power
    return power + (final - power) * pass_num / (n_passes - 1)


def _layer_perf(layer):
    """(stroke, gap) in mm of the perforation of a layer; default values if the layer has none (old project, unusable
    value).

    Args:
        layer: layer settings dictionary.

    Returns:
        (stroke, gap) in mm.
    """
    try:
        dash, gap = float(layer.get("perf_dash") or 2.0), float(layer.get("perf_gap") or 1.0)
    except (TypeError, ValueError):
        return 2.0, 1.0
    return (dash, gap) if dash > 0 and gap > 0 else (2.0, 1.0)


def _layer_kerf(layer):
    """Width of the kerf (mm) to compensate for this layer; 0.0 if compensation is disabled (box unchecked, old
    project, unusable value).

    Args:
        layer: layer settings dictionary.

    Returns:
        The kerf width in mm.
    """
    if not layer.get("kerf", False):
        return 0.0
    try:
        return max(0.0, float(layer.get("kerf_width") or 0.0))
    except (TypeError, ValueError):
        return 0.0


def _layer_lead(layer):
    """Radius (mm) of the lead in and lead out arcs of this layer; 0.0 if they are disabled (box unchecked, old
    project, unusable value).

    Args:
        layer: layer settings dictionary.

    Returns:
        The radius in mm.
    """
    if not layer.get("lead", False):
        return 0.0
    try:
        return max(0.0, float(layer.get("lead_radius") or 0.0))
    except (TypeError, ValueError):
        return 0.0


def _tabbed_polygons(polygons, count, width, manual=(), depths=None):
    """Cutting paths with their holding tabs: (new list of paths, number of tabs placed, parallel list: True for a
    section coming from a contour with tabs).

    Only closed outer contours receive tabs: holes (contour contained in an odd number of other contours) fall with
    their scrap, and a tab there would only hold the scrap. A contour too short to carry a tab is cut entirely (see
    vector.tabs.effective_count). The sections to cut of a same contour stay side by side, in the original order of
    the paths: the cutting order (inside before outside, nearest neighbour) is not changed.

    Args:
        polygons: contours, in cutting order.
        count: tabs per contour.
        width: tab width in mm.
        manual: (x, y) tabs placed by hand.
        depths: nesting depth of each contour; None: computed among `polygons`.

    Returns:
        (paths, number of tabs, parallel list of flags).
    """
    if depths is None:
        depths = nesting_depths(polygons)
    result, placed, is_run = [], 0, []
    for poly, depth in zip(polygons, depths):
        centres = manual_centres(poly, manual) if manual else []
        if centres:                     # tabs placed with the mouse: at their place, hole included
            runs = cut_runs_at(poly, centres, width)
            result.extend(runs)
            is_run.extend([True] * len(runs))
            placed += len(centres)
            continue
        if count > 0 and depth % 2 == 0 and is_closed(poly):
            n = effective_count(perimeter(poly), count, width)
            if n:
                runs = cut_runs(poly, count, width)
                result.extend(runs)
                is_run.extend([True] * len(runs))
                placed += n
                continue
        result.append(poly)
        is_run.append(False)
    return result, placed, is_run


def _prepared_polygons(layer, polygons, safe_cut_order, merge_edges, whole=None):
    """Contours of a layer ready to follow: kerf compensated and common edges merged (cutting), then safe cutting
    order. Return (contours, kerf note or None, edges note or None).

    Args:
        layer: layer settings dictionary.
        polygons: contours of the layer.
        safe_cut_order: cut inner contours first.
        merge_edges: cut common edges once.
        whole: vector.object_order.LayerContours of the whole layer when `polygons` is only a part of it.

    Returns:
        (contours, kerf note or None, edges note or None).
    """
    # Kerf compensation (cutting layer only): before the cutting order and the tabs, which
    # work on the offset contours.
    kerf_note = None
    kerf_width = _layer_kerf(layer) if layer["mode"] == CUT_MODE else 0.0
    if kerf_width > 0:
        polygons, n_shifted, n_skipped = (whole.compensated(polygons, kerf_width) if whole is not None
                                          else compensate_kerf(polygons, kerf_width))
        kerf_note = f"; Compensation du kerf : {kerf_width:g} mm ({n_shifted} contours décalés)"
        if n_skipped:
            kerf_note += f" ; ATTENTION : {n_skipped} contour(s) trop fin(s), non compensé(s)"
    merge_note = None
    if merge_edges and layer["mode"] == CUT_MODE:
        polygons, saved_mm, n_merged = merge_shared_edges(polygons)
        if n_merged:
            merge_note = f"; Arêtes communes coupées une seule fois : {n_merged} ({saved_mm:.1f} mm en moins)"
    if safe_cut_order and layer["mode"] == CUT_MODE:
        polygons = order_polygons_inner_first(polygons)
    return polygons, kerf_note, merge_note


def _cut_polygons(layer, polygons, manual=(), whole=None):
    """Cut sections of a contour layer, holding tabs removed (cutting): (sections, number of tabs, parallel list True
    for a section coming from a contour with tabs, width of the tabs). `manual`: tabs placed with the mouse (x, y),
    valid even if the spread tabs of the layer are switched off.

    Args:
        layer: layer settings dictionary.
        polygons: prepared contours.
        manual: (x, y) tabs placed by hand.
        whole: contours of the whole layer when `polygons` is only a part of it.

    Returns:
        (sections, number of tabs, flags, tab width in mm).
    """
    tab_count, tab_width = _layer_tabs(layer)
    if manual and tab_width <= 0:
        tab_width = _layer_tab_width(layer)
    if layer["mode"] == CUT_MODE and (tab_count > 0 or manual):
        cut, n_tabs, is_tab_run = _tabbed_polygons(
            polygons, tab_count, tab_width, manual, whole.depths(polygons) if whole is not None else None)
        return cut, n_tabs, is_tab_run, tab_width
    return polygons, 0, [False] * len(polygons), tab_width


def contour_preview(layers_data, safe_cut_order=False, merge_edges=False):
    """What the laser follows on the contour layers (cutting, marking, perforation), like the G-Code: [(layer,
    [section, …])] in execution order, kerf compensated and tabs removed (first pass, without lead arcs or
    perforation). Used by the laser view of the editor.

    Args:
        layers_data: extracted layers, {id: {"layer", "polygons", …}}.
        safe_cut_order: cut inner contours and cutting layers last.
        merge_edges: cut common edges once.

    Returns:
        [(layer, [section, …]), …] in execution order.
    """
    items = list(layers_data.items())
    if safe_cut_order:
        items = order_layers_for_cutting(items)
    result = []
    for _layer_id, data in items:
        layer, polygons = data["layer"], data["polygons"]
        if not polygons or layer["mode"] == ENGRAVE_MODE:
            continue
        whole = data.get("whole_layer")
        polygons, _kerf, _merge = _prepared_polygons(layer, polygons, safe_cut_order, merge_edges, whole)
        cut = _cut_polygons(layer, polygons, data.get("tab_points", ()), whole)[0]
        result.append((layer, [p for p in cut if len(p) >= 2]))
    return result


def build_vector_layers_gcode(layers_data, base_offset_x, base_offset_y, h_mm,
                               laser_cmd, s_max, overscan_dist=0.0, safe_cut_order=False, scan_offset=0.0,
                              merge_edges=False):
    """Build the G-Code ("Vector layers" phase) for all active layers, from the already extracted geometric data (see
    extract_vector_layer_data). The coordinates of the vector objects are already expressed in machine coordinates
    (origin bottom left, Y increasing upwards) through VectorObject.world_transform: no further inversion is needed
    here (unlike image engraving / imported SVG cutting, which remain top left / Y downwards).

    overscan_dist (mm, or function giving it from the speed of the layer): overscan distance applied to the fill
    lines (ENGRAVE_MODE mode, filled engraving), as for image engraving — the laser stays off during the overshoot on
    both sides.

    safe_cut_order: engrave before cutting (the cutting layers come after the others) and, within a cutting layer,
    cut the inner contours before those containing them (see vector_order): a part does not move before its details
    are done.

    scan_offset: shift (mm) of the fill lines swept in the return direction, to compensate the mechanical play and
    the laser switch on delay (same setting as for images; otherwise the contours of the fills are stair stepped
    and thin strokes break).

    merge_edges: in a cutting layer, an edge common to two contours is cut only once (see vector/merge_edges.py),
    after kerf compensation.

    Args:
        layers_data: extracted layers, {id: {"layer", "polygons", …}}.
        base_offset_x: X of the origin of the layers in mm.
        base_offset_y: Y of the origin of the layers in mm.
        h_mm: height of the job in mm.
        laser_cmd: "M3" or "M4".
        s_max: S value of 100 %.
        overscan_dist: overscan of the fills in mm, or function speed (mm/min) -> mm.
        safe_cut_order: cut after engraving, inside before outside.
        scan_offset: shift of the return lines in mm.
        merge_edges: cut common edges once.

    Returns:
        (lines, duration in seconds, powers %).
    """
    gcode = []
    moves = LaserMoves(gcode)
    total_time_seconds = 0.0
    power_samples = []

    def to_gcode_xy(x_mm, y_mm):
        return base_offset_x + x_mm, base_offset_y + y_mm

    items = list(layers_data.items())
    if safe_cut_order:
        items = order_layers_for_cutting(items)
    air_on = False                      # air assist (M8) turned on by a previous layer
    for _layer_id, data in items:
        layer = data["layer"]
        polygons = data["polygons"]
        if not polygons:
            continue
        whole = data.get("whole_layer")     # job in the order of the objects: the layer comes in several steps
        polygons, kerf_note, merge_note = _prepared_polygons(layer, polygons, safe_cut_order, merge_edges, whole)

        gcode.append(f"; --- CALQUE '{layer['name']}' [{layer['mode']}] ---")
        if bool(layer.get("air", False)) != air_on:
            air_on = not air_on
            gcode.append("M8 ; air assist" if air_on else "M9")
        if kerf_note:
            gcode.append(kerf_note)
        if merge_note:
            gcode.append(merge_note)
        if safe_cut_order and layer["mode"] == CUT_MODE:
            gcode.append("; Ordre de découpe : intérieur avant extérieur")
        speed = layer["speed"]
        power_val = power_value(layer["power"], s_max)
        # Laser command and overscan of THIS layer (global settings if the layer has none of its own).
        cmd = layer_laser_cmd(layer, laser_cmd)
        moves.laser(cmd)
        layer_overscan = 0.0
        if layer_overscan_enabled(layer, True):
            layer_overscan = overscan_dist(speed) if callable(overscan_dist) else overscan_dist

        if layer["mode"] == ENGRAVE_MODE:
            ys = [p[1] for poly in polygons for p in poly]
            if not ys:
                continue
            groups = data.get("polygon_groups") or [polygons]
            # Scan direction of the layer: at 0° the lines are horizontal (as always). Tilted, we
            # scan in a frame rotated around the layer center (gcode.scan_frame): polygons rotated
            # by -angle, horizontal lines in this frame, each written point brought back to the machine. The
            # overscan and the return line offset thus follow the scan direction.
            scan_angle = layer_scan_angle(layer)
            if scan_angle:
                xs_all = [p[0] for poly in polygons for p in poly]
                frame = ScanFrame(scan_angle, (min(xs_all) + max(xs_all)) / 2.0, (min(ys) + max(ys)) / 2.0)
                groups = [frame.to_scan_polygons(group) for group in groups]
                ys = [p[1] for group in groups for poly in group for p in poly]
                gcode.append(f"; Sens de balayage : {scan_angle:g} degrés")

                def to_xy(x_mm, y_mm, _frame=frame):
                    return to_gcode_xy(*_frame.to_machine(x_mm, y_mm))
            else:
                to_xy = to_gcode_xy
            # Object by object (layer option): each object, or pack of overlapping objects, is scanned
            # alone, then the head goes to the nearest. Otherwise the lines cross the whole layer: with distant
            # objects (the AprilTags in the four corners), the head travelled the bed at each line for nothing.
            if layer.get("by_object", False):
                batches = object_batches(groups)
                gcode.append(f"; Gravure objet par objet : {len(batches)} lots")
            else:
                batches = [groups]
            for batch in batches:
                ys = [p[1] for group in batch for poly in group for p in poly]
                if not ys:
                    continue
                y_min, y_max = min(ys), max(ys)
                step = max(layer["line_interval"], 0.02)
                y = y_min
                line_idx = 0
                while y <= y_max:
                    checkpoint()
                    segments = _scanline_fill_union(batch, y)
                    if segments:
                        ordered = segments if line_idx % 2 == 0 else list(reversed(
                            [(b + scan_offset, a + scan_offset) for a, b in segments]))
                        for run in _overscan_runs(ordered, layer_overscan):
                            if layer_overscan > 0:
                                # A single pass for the whole group: overscan before the first segment and
                                # after the last; between two segments, the head continues in the same direction,
                                # laser at 0 (like image engraving). Before, each segment had its own
                                # overscan: between two close letters, the head went past the letter then
                                # came back to get up to speed again before the next one.
                                first_sx, last_ex = run[0][0], run[-1][1]
                                direction = 1.0 if run[0][1] >= first_sx else -1.0
                                pre_x, pre_y = to_xy(first_sx - direction * layer_overscan, y)
                                post_x, post_y = to_xy(last_ex + direction * layer_overscan, y)

                                # Move before scanning with laser off.
                                moves.travel(pre_x, pre_y)
                                for sx_mm, ex_mm in run:
                                    real_sx, real_sy = to_xy(sx_mm, y)
                                    real_ex, real_ey = to_xy(ex_mm, y)
                                    # Approach (overscan, or gap since the previous segment) with laser at 0,
                                    # then the engraved segment: the head does not stop between the two.
                                    moves.move(real_sx, real_sy, 0, speed)
                                    moves.move(real_ex, real_ey, power_val, speed)
                                    power_samples.append(layer["power"])

                                # Scan exit with laser off.
                                moves.move(post_x, post_y, 0, speed)

                                run_mm = math.hypot(post_x - pre_x, post_y - pre_y)
                                total_time_seconds += (run_mm / max(speed, 1)) * 60.0
                            else:
                                sx_mm, ex_mm = run[0]
                                real_sx, real_sy = to_xy(sx_mm, y)
                                real_ex, real_ey = to_xy(ex_mm, y)
                                moves.travel(real_sx, real_sy)
                                moves.move(real_ex, real_ey, power_val, speed)
                                length = math.hypot(real_ex - real_sx, real_ey - real_sy)
                                total_time_seconds += (length / max(speed, 1)) * 60.0
                                power_samples.append(layer["power"])
                    y += step
                    line_idx += 1
        else:
            # Cut or Mark: contour(s) only
            # Safeguard: passes <= 0 (old material pass_c=0, badly migrated
            # profile…) produced an "empty" layer although the geometry
            # was indeed present. We force at least 1 pass.
            n_passes = max(1, int(layer.get("passes") or 1))
            # Holding tabs (cutting layer only): see _tabbed_polygons.
            cut_polygons, n_tabs, is_tab_run, tab_width = _cut_polygons(
                layer, polygons, data.get("tab_points", ()), whole)
            if n_tabs:
                gcode.append(f"; Ponts de maintien : {n_tabs} (largeur {tab_width:g} mm)")
            # Lead-in and lead-out arcs (cutting layer only): on closed contours that have no
            # tabs (a tab section starts on the tab itself, the mark does not bother there).
            lead_radius = _layer_lead(layer) if layer["mode"] == CUT_MODE else 0.0
            # Start shifted at each pass (multi-pass cutting only): the start and end of a
            # contour are the points that heat up the most (the head accelerates and slows down there, and the
            # closing point is cut twice). Starting again from the same point at each pass accumulates the burn there;
            # each pass therefore starts again from another point of the contour (restart_at), the first one staying as
            # it is.
            stagger = layer["mode"] == CUT_MODE and n_passes > 1
            plain_paths = cut_polygons
            lead_ctx = None
            if lead_radius > 0:
                lead_ctx = whole.leads() if whole is not None else lead_context(polygons)
            passes_paths, n_led, n_no_room = [], 0, 0
            for pass_num in range(n_passes):
                if stagger and pass_num > 0:
                    paths = [p if is_tab_run[i] else restart_at(p, pass_num / n_passes)
                             for i, p in enumerate(plain_paths)]
                else:
                    paths = plain_paths
                if lead_radius > 0:
                    paths, done, no_room = add_leads(paths, polygons, lead_radius, is_tab_run,
                                                     origins=plain_paths, context=lead_ctx)
                    if pass_num == 0:
                        n_led = done
                    n_no_room = max(n_no_room, no_room)
                passes_paths.append(paths)
            if lead_radius > 0:
                note = f"; Arcs d'entrée/sortie : rayon {lead_radius:g} mm ({n_led} contours)"
                if n_no_room:
                    note += f" ; ATTENTION : {n_no_room} contour(s) sans arc, faute de place"
                gcode.append(note)
            if stagger:
                gcode.append("; Départ décalé à chaque passe (évite de cumuler la brûlure au même point)")
            # Perforation: the path is cut into dashes separated by gaps.
            if layer["mode"] == PERF_MODE:
                perf_dash, perf_gap = _layer_perf(layer)
                passes_paths[0], n_dashes = perforate(passes_paths[0], perf_dash, perf_gap)
                passes_paths = [passes_paths[0]] * n_passes
                gcode.append(f"; Perforation : trait {perf_dash:g} mm, vide {perf_gap:g} mm ({n_dashes} traits)")
            ramped = n_passes > 1 and bool(layer.get("ramp", False))
            for pass_num in range(n_passes):
                pass_percent = _pass_power(layer, pass_num, n_passes)
                pass_val = power_value(pass_percent, s_max)
                if ramped:
                    gcode.append(f"; Passe {pass_num + 1}/{n_passes} (puissance {pass_percent:.0f} %)")
                elif n_passes > 1:
                    gcode.append(f"; Passe {pass_num + 1}/{n_passes}")
                for poly in checked(passes_paths[pass_num], every=64):
                    if len(poly) < 2:
                        continue
                    sx, sy = to_gcode_xy(*poly[0])
                    moves.travel(sx, sy)
                    cx, cy = sx, sy
                    # An open path (line, slot, puzzle edge) stays open: closing it made
                    # the laser go over the whole path again, in reverse. Only almost closed
                    # paths (rounding gap, less than CLOSE_GAP_MM) are closed.
                    if poly[0] != poly[-1] and math.hypot(poly[0][0] - poly[-1][0],
                                                          poly[0][1] - poly[-1][1]) <= CLOSE_GAP_MM:
                        pts = poly + [poly[0]]
                    else:
                        pts = poly
                    for (px, py) in pts[1:]:
                        nx, ny = to_gcode_xy(px, py)
                        moves.move(nx, ny, pass_val, speed)
                        total_time_seconds += (math.hypot(nx - cx, ny - cy) / max(speed, 1)) * 60.0
                        power_samples.append(pass_percent)
                        cx, cy = nx, ny

    moves.off()
    if air_on:
        gcode.append("M9")
    return gcode, total_time_seconds, power_samples
