"""G-Code of a complete job: header, image engraving (phase 1), vector layers (phase 3), end of job. Phase 2 (cutting
of a whole SVG, old mode) no longer exists: it drew a laser stroke between the contours of a same path; the cutting
layers replace it.
"""
import numpy as np

from laser_studio.gcode.common import GcodeResult, job_duration, start_lines
from laser_studio.gcode.raster import raster_image_gcode
from laser_studio.gcode.raster_objects import raster_objects_gcode
from laser_studio.gcode.vector import build_vector_layers_gcode
from laser_studio.vector.object_order import object_steps
from laser_studio.vector.order import split_into_pieces


def build_job_gcode(processed_array, params, vector_layers_data=None, progress=None, raster_items=None):
    """G-Code of the job.

    processed_array: dithered image to engrave (numpy array), or None. vector_layers_data: vector layers (see
    vector.layer_data.extract_vector_layer_data), or None. raster_items: images bound to their parts
    (gcode.raster_objects.RasterItem), engraved after the image, or None. params: job settings
    (gcode.params.JobParams, see JobController.build_params). progress: function called with the progress (0 to
    100), optional.

    Return a GcodeResult.

    Args:
        processed_array: dithered image, or None.
        params: `JobParams` of the job.
        vector_layers_data: extracted vector layers, or None.
        progress: progress callback (0 to 100), or None.
        raster_items: images bound to parts, or None.

    Returns:
        A `GcodeResult`.
    """
    def report(pct):
        if progress is not None:
            progress(pct)

    gcode = ["; --- G-CODE HYBRIDE GRBL PRO ---"]
    gcode.extend(start_lines(params.homing, params.start_gcode))

    total_power_samples = []
    total_time_seconds = 0.0
    base_offset_x, base_offset_y = params.vector_origin()

    if processed_array is not None:
        gcode.append("; --- PHASE 1 : GRAVURE IMAGE (SURBALAYAGE ACTIF) ---")
        if params.image_air:
            gcode.append("M8 ; air assist")
        lines, seconds, samples = raster_image_gcode(processed_array, params, progress=report)
        gcode.extend(lines)
        if params.image_air:
            gcode.append("M9")
        total_time_seconds += seconds
        total_power_samples.extend(samples)
        report(70)

    # Each filled layer has its own overscan, according to its speed.
    vector_overscan = params.overscan_for if params.enable_overscan else 0.0

    def engrave_images(items, start, end):
        gcode.append("; --- PHASE 1 : GRAVURE IMAGE (IMAGES LIÉES À LEURS PIÈCES) ---")
        lines, seconds, samples = raster_objects_gcode(
            items, params, progress=lambda pct: report(int(start + pct * (end - start) / 100)))
        gcode.extend(lines)
        total_power_samples.extend(samples)
        return seconds

    def engrave_layers(piece):
        lines, seconds, samples = build_vector_layers_gcode(
            piece, base_offset_x, base_offset_y, params.height_mm,
            params.laser_cmd, params.s_max, overscan_dist=vector_overscan,
            safe_cut_order=params.safe_cut_order, scan_offset=params.scan_offset_mm,
            merge_edges=params.merge_edges and not params.piece_by_piece and not params.object_order,
        )
        gcode.extend(lines)
        total_power_samples.extend(samples)
        return seconds

    if params.object_order:
        # In the order of the list of objects: each one entirely (images, then layers) before the next one.
        raster_items = raster_items or []
        steps = object_steps(vector_layers_data or {}, {item.object_number for item in raster_items})
        for number, step in enumerate(steps, 1):
            gcode.append(f"; --- OBJET {number}/{len(steps)} ---")
            start, end = 85 * (number - 1) / len(steps), 85 * number / len(steps)
            if step.images:
                total_time_seconds += engrave_images(
                    [item for item in raster_items if item.object_number in step.images], start, end)
            if step.layers_data:
                total_time_seconds += engrave_layers(step.layers_data)
            report(int(end))
    else:
        if raster_items:
            total_time_seconds += engrave_images(raster_items, 0, 85)
        report(85)
        if vector_layers_data:
            gcode.append("; --- PHASE 3 : CALQUES VECTORIELS (TEXTE & FORMES) ---")
            # Part by part: each part engraved then cut before the next one (vector/order.py).
            pieces = split_into_pieces(vector_layers_data) if params.piece_by_piece else [vector_layers_data]
            for number, piece in enumerate(pieces, 1):
                if len(pieces) > 1:
                    gcode.append(f"; --- PIÈCE {number}/{len(pieces)} ---")
                total_time_seconds += engrave_layers(piece)

    end_gcode = params.end_gcode.strip()
    if end_gcode:
        gcode.append("; --- G-Code de Fin ---")
        gcode.append(end_gcode)
    else:
        if gcode[-1] != "M5":                 # each phase already ends with the laser off
            gcode.append("M5")
        gcode.append("G0 X0 Y0\n; FIN DU TRAVAIL")

    avg_power = float(np.mean(total_power_samples)) if total_power_samples else 0.0
    text = "\n".join(gcode)
    seconds = job_duration(text, params.machine_limits, total_time_seconds)
    report(100)
    return GcodeResult(text, len(gcode), avg_power, seconds)
