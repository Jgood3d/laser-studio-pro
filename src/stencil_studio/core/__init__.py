"""Photo to laser cutting silhouette processing (shared by the command line and the web interface).

No dependency on any interface: everything is pure functions on numpy arrays. The computation is split by
subject; this package exposes the names used by the API, the command line and the tests:

    params (settings, result) · framing (cropping) · subject (subject, face) · tones (tones -> material)
    plate (shapes, ring, eyelet, bridges, contours) · halftone (dot screen) · engraving
    lowpoly · qr · colors (palette) · layers (multilayer) · pipeline (process) · render (previews)
    export (SVG, DXF)
"""
from dataclasses import replace  # noqa: F401  (core.replace(params, …) : utilisé par l'API et les tests)

from .params import VERSION, Params, Result  # noqa: F401
from .framing import to_rgb, frame_box, rot_maps, crop_resize, valid_mask, codes_from_rgb  # noqa: F401
from .subject import remove_background, detect_face, ai_mask  # noqa: F401
from .plate import effective_ring, _load_font, _ring_path, extract_contours  # noqa: F401
from .engraving import engrave_png_bytes, svg_engrave_string  # noqa: F401
from .colors import color_classes  # noqa: F401
from .pipeline import layers_result, process  # noqa: F401
from .render import render_view  # noqa: F401
from .export import polys_bbox, svg_string, frame_svg, frame_dxf_lines, dxf_string  # noqa: F401
