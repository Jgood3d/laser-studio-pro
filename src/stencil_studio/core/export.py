"""Text exports: SVG and DXF of the outlines, the frame and the engraved marks.

Part of the Stencil Studio computation (see `core/__init__.py`).
"""

import re

import numpy as np

from .layers import LAYER_COLORS


def polys_bbox(polys):
    """Compute the bounding rectangle of a list of polylines.

    Args:
        polys: Polylines, each a sequence of (x, y) points.

    Returns:
        The tuple (x0, y0, x1, y1), or None if there is no point.
    """
    pts = [np.asarray(q, float).reshape(-1, 2) for q in polys if len(q)]
    if not pts:
        return None
    a = np.vstack(pts)
    return (float(a[:, 0].min()), float(a[:, 1].min()), float(a[:, 0].max()), float(a[:, 1].max()))


def svg_string(polys_mm, w_mm, h_mm, frame=None, marks=None, layers=None, colors=None):
    """Build the SVG of a stencil, at scale (mm).

    Args:
        polys_mm: Closed outlines as (x, y) points in mm (layer CUT, red).
        w_mm: Width of the document in mm.
        h_mm: Height of the document in mm.
        frame: Framing rectangle (x0, y0, x1, y1) in mm (layer FRAME), or None.
        marks: Outlines of the engraved areas in mm (layer ENGRAVE), or None.
        layers: List of (name, outlines in mm) for a multilayer stencil, one colour per layer; replaces
            `polys_mm`. None or empty otherwise.
        colors: (r, g, b) of each layer, or None for the default layer colours.

    Returns:
        The SVG document as text.
    """
    if layers:       # multicouche : une couleur par couche (LSP crée un calque par couleur)
        return _layers_svg(layers, w_mm, h_mm, frame, colors, marks)
    parts = []
    for q in polys_mm:
        d = "M" + " L".join(f"{x:.3f},{y:.3f}" for x, y in q) + " Z"
        parts.append(f'<path d="{d}"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w_mm:.3f}mm" height="{h_mm:.3f}mm" '
            f'viewBox="0 0 {w_mm:.3f} {h_mm:.3f}">\n'
            f'<g id="CUT" fill="none" stroke="#ff0000" stroke-width="0.1">\n'
            + "\n".join(parts) + "\n</g>\n"
            + _marks_svg(marks)
            + (frame_svg(frame) if frame else "") + "</svg>\n")


def side_by_side_svg(svgs, gap_mm=10.0):
    """Put several exported SVGs into one, side by side from left to right.

    Used by the Qt version to import the plate, then the pieces of the light box, then the flex test. Groups keep
    their names (CUT, FRAME, front_1…); the <text> labels of the pieces are removed, otherwise the editor would
    cut them too.

    Args:
        svgs: SVG documents in mm with a viewBox starting at "0 0".
        gap_mm: Space in mm between two documents.

    Returns:
        The combined SVG document as text.
    """
    parts, x, height = [], 0.0, 0.0
    for svg in svgs:
        w, h = (float(v) for v in re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg).groups())
        body = svg[svg.index(">", svg.index("<svg")) + 1:svg.rindex("</svg>")]
        body = re.sub(r"<text\b.*?</text>", "", body, flags=re.S)
        parts.append(f'<g transform="translate({x:.3f},0)">{body}</g>')
        x, height = x + w + gap_mm, max(height, h)
    width = max(0.0, x - gap_mm)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.3f}mm" height="{height:.3f}mm" '
            f'viewBox="0 0 {width:.3f} {height:.3f}">\n' + "\n".join(parts) + "\n</svg>\n")


def _layers_svg(layers, w_mm, h_mm, frame=None, colors=None, marks=None):
    gs = []
    for i, (name, polys) in enumerate(layers):
        d = " ".join("M" + " L".join(f"{x:.3f},{y:.3f}" for x, y in q) + " Z" for q in polys)
        gs.append(f'<g id="{name}" fill="none" stroke="{("#%02x%02x%02x" % tuple(colors[i])) if colors else LAYER_COLORS[i % len(LAYER_COLORS)]}" stroke-width="0.1"><path d="{d}"/></g>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w_mm:.3f}mm" height="{h_mm:.3f}mm" '
            f'viewBox="0 0 {w_mm:.3f} {h_mm:.3f}">\n' + "\n".join(gs) + "\n" + _marks_svg(marks) + (frame_svg(frame) if frame else "") + "</svg>\n")


def _marks_svg(marks):
    """Layer ENGRAVE (filled engraved areas): engraved QR code."""
    if not marks:
        return ""
    d = " ".join("M" + " L".join(f"{x:.3f},{y:.3f}" for x, y in q) + " Z" for q in marks)
    return f'<g id="ENGRAVE" fill="#000000" stroke="none" fill-rule="evenodd"><path d="{d}"/></g>\n'


def frame_svg(frame):
    """Build the SVG group of the framing rectangle (layer FRAME).

    Args:
        frame: Rectangle (x0, y0, x1, y1) in mm.

    Returns:
        The `<g>` element as text.
    """
    x0, y0, x1, y1 = frame
    return (f'<g id="FRAME" fill="none" stroke="#00aa00" stroke-width="0.1">'
            f'<path d="M{x0:.3f},{y0:.3f} L{x1:.3f},{y0:.3f} L{x1:.3f},{y1:.3f} L{x0:.3f},{y1:.3f} Z"/></g>\n')


def frame_dxf_lines(frame, h_mm):
    """DXF entities of the framing rectangle (layer FRAME), Y axis pointing up.

    Args:
        frame: Rectangle (x0, y0, x1, y1) in mm, Y pointing down.
        h_mm: Height of the drawing in mm, used to flip the Y axis.

    Returns:
        The list of DXF lines, to insert in the ENTITIES section.
    """
    x0, y0, x1, y1 = frame
    L = ["0", "POLYLINE", "8", "FRAME", "66", "1", "70", "1"]
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        L += ["0", "VERTEX", "8", "FRAME", "10", f"{x:.4f}", "20", f"{h_mm - y:.4f}"]
    return L + ["0", "SEQEND", "8", "FRAME"]


def dxf_string(polys_mm, h_mm, layer="CUT", frame=None, marks=None, layers=None):
    """Build a minimal R12 DXF (closed POLYLINE), Y axis pointing up, in mm.

    Args:
        polys_mm: Closed outlines as (x, y) points in mm, Y pointing down.
        h_mm: Height of the drawing in mm, used to flip the Y axis.
        layer: Layer name of `polys_mm`.
        frame: Framing rectangle (x0, y0, x1, y1) in mm (layer FRAME), or None.
        marks: Outlines of the engraved areas in mm (layer ENGRAVE), or None.
        layers: List of (name, outlines in mm) for a multilayer stencil; replaces `polys_mm`. None or empty
            otherwise.

    Returns:
        The DXF file as text.
    """
    L = ["0", "SECTION", "2", "ENTITIES"]
    if layers:
        for name, polys in layers:
            for q in polys:
                L += ["0", "POLYLINE", "8", name, "66", "1", "70", "1"]
                for x, y in q:
                    L += ["0", "VERTEX", "8", name, "10", f"{x:.4f}", "20", f"{h_mm - y:.4f}"]
                L += ["0", "SEQEND", "8", name]
        polys_mm = []
    for q in polys_mm:
        L += ["0", "POLYLINE", "8", layer, "66", "1", "70", "1"]
        for x, y in q:
            L += ["0", "VERTEX", "8", layer, "10", f"{x:.4f}", "20", f"{h_mm - y:.4f}"]
        L += ["0", "SEQEND", "8", layer]
    for q in (marks or []):
        L += ["0", "POLYLINE", "8", "ENGRAVE", "66", "1", "70", "1"]
        for x, y in q:
            L += ["0", "VERTEX", "8", "ENGRAVE", "10", f"{x:.4f}", "20", f"{h_mm - y:.4f}"]
        L += ["0", "SEQEND", "8", "ENGRAVE"]
    if frame:
        L += frame_dxf_lines(frame, h_mm)
    L += ["0", "ENDSEC", "0", "EOF"]
    return "\n".join(L) + "\n"
