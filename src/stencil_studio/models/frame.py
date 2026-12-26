"""Cutting frame on the photo, computed as the web page does.

Same as `curAspect`, `isFull`, `freeOn`, `frameDims`, `clampFrame` and `getFrame` of `ui/studio.html`. The
frame is `{"cx", "cy", "w"}`: centre and width as fractions of the photo.

    f = clamp(state, 1600, 1200, {"cx": 0.5, "cy": 0.5, "w": 1.0})
    request_frame(state, 1600, 1200, f)            # {"cx", "cy", "w", "aspect", "full", "free", "rot"}
    centered_frame(state, 1600, 1200)              # both at once, starting frame
"""
import math


def aspect(state, iw, ih):
    """Width / height ratio of the frame (`curAspect`).

    Args:
        state: Settings of the page (`shape`, `aspect`, `custom_w`, `custom_h`).
        iw: Width of the photo in px.
        ih: Height of the photo in px.

    Returns:
        The ratio; 1 for a circle.
    """
    if state.get("shape") == "circle":
        return 1.0
    if state.get("aspect") == "custom":
        w, h = float(state.get("custom_w") or 1), float(state.get("custom_h") or 1)
        return max(0.1, min(10.0, w / h))
    if state.get("aspect") == "full":
        return iw / ih if iw and ih else 1.0
    return float(state.get("aspect") or 1)


def is_full(state):
    """Tell whether the frame takes the whole photo ("full" format, except for a circle) (`isFull`).

    Args:
        state: Settings of the page.

    Returns:
        True for the whole image.
    """
    return state.get("shape") != "circle" and state.get("aspect") == "full"


def rotation(state):
    """Rotation of the frame.

    Args:
        state: Settings of the page.

    Returns:
        The angle in degrees, 0 for the whole image.
    """
    return 0.0 if is_full(state) else float(state.get("rot") or 0)


def free_on(state):
    """Tell whether the frame is placed freely, and may then extend beyond the photo (`freeOn`).

    Args:
        state: Settings of the page.

    Returns:
        True if asked for, or if the frame is rotated; never for the whole image.
    """
    return (bool(state.get("free")) or rotation(state) != 0) and not is_full(state)


def dims(state, iw, ih, f):
    """Width and height of the frame in pixels of the photo (`frameDims`).

    Args:
        state: Settings of the page.
        iw: Width of the photo in px.
        ih: Height of the photo in px.
        f: Frame `{cx, cy, w}`.

    Returns:
        The pair (width, height) in px.
    """
    a = aspect(state, iw, ih)
    fw = f["w"] * iw
    fh = fw / a
    if free_on(state):
        return fw, fh
    if fh > ih:
        fh, fw = ih, ih * a
    if fw > iw:
        fw, fh = iw, iw / a
    return fw, fh


def clamp(state, iw, ih, f):
    """Bring the frame within its limits (`clampFrame`).

    Inside the photo, or, when placed freely, width from 0.05 to 10 and centre inside the photo.

    Args:
        state: Settings of the page.
        iw: Width of the photo in px.
        ih: Height of the photo in px.
        f: Frame `{cx, cy, w}`.

    Returns:
        A new frame.
    """
    if free_on(state):
        return {"cx": min(max(f["cx"], 0.0), 1.0), "cy": min(max(f["cy"], 0.0), 1.0),
                "w": min(10.0, max(0.05, f["w"]))}
    fw, fh = dims(state, iw, ih, f)
    return {"cx": min(max(f["cx"], fw / 2 / iw), 1 - fw / 2 / iw),
            "cy": min(max(f["cy"], fh / 2 / ih), 1 - fh / 2 / ih),
            "w": fw / iw}


def request_frame(state, iw, ih, f):
    """Frame as the page sends it to the computation (`getFrame`).

    Args:
        state: Settings of the page.
        iw: Width of the photo in px.
        ih: Height of the photo in px.
        f: Frame `{cx, cy, w}`.

    Returns:
        The dictionary `{cx, cy, w, aspect, full, free, rot}`.
    """
    return {"cx": f["cx"], "cy": f["cy"], "w": f["w"], "aspect": aspect(state, iw, ih), "full": is_full(state),
            "free": free_on(state), "rot": rotation(state)}


def centered_frame(state, iw, ih, width=1.0):
    """Starting frame (loading of an image): centred, of a given width, brought within its limits.

    Args:
        state: Settings of the page.
        iw: Width of the photo in px.
        ih: Height of the photo in px.
        width: Width as a fraction of the photo.

    Returns:
        The frame in the format of `request_frame`.
    """
    return request_frame(state, iw, ih, clamp(state, iw, ih, {"cx": 0.5, "cy": 0.5, "w": width}))


def frame_width_mm(state, iw, ih):
    """Width of the frame on the plate (`frameWidthMm`): the size applies to the longest side.

    Args:
        state: Settings of the page (`size_mm`, 100 by default).
        iw: Width of the photo in px.
        ih: Height of the photo in px.

    Returns:
        The width in mm.
    """
    return float(state.get("size_mm") or 100) * min(1.0, aspect(state, iw, ih))


def image_width_mm(state, iw, ih, f):
    """Width of the whole photo once placed on the plate (`syncImgMm`).

    Args:
        state: Settings of the page.
        iw: Width of the photo in px.
        ih: Height of the photo in px.
        f: Frame `{cx, cy, w}`.

    Returns:
        The width in mm, rounded to 0.1.
    """
    return round(frame_width_mm(state, iw, ih) / f["w"] * 10) / 10


def width_for_image_mm(state, iw, ih, mm):
    """Frame width that gives the photo a chosen width on the plate.

    Args:
        state: Settings of the page.
        iw: Width of the photo in px.
        ih: Height of the photo in px.
        mm: Wanted width of the whole photo in mm, at least 10.

    Returns:
        The frame width as a fraction of the photo.
    """
    return frame_width_mm(state, iw, ih) / max(10.0, float(mm))


def unit_polygon(shape):
    """Outline of a shape in the unit square, to draw the frame.

    Same formulas as the page (`unitPoly`) and as `core`.

    Args:
        shape: "tree", "heart"; any other value gives the star.

    Returns:
        A list of (x, y) points in 0..1.
    """
    if shape == "tree":
        half = [(0.5, 0), (0.70, 0.30), (0.60, 0.30), (0.82, 0.58), (0.70, 0.58), (0.96, 0.86), (0.58, 0.86),
                (0.58, 1.0)]
        return half + [(1 - x, y) for x, y in reversed(half)]
    if shape == "heart":
        pts = []
        for i in range(200):
            t = i / 200 * 2 * math.pi
            pts.append((16 * math.sin(t) ** 3,
                        -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))))
    else:
        pts = [((0.42 if k % 2 else 1) * math.cos(-math.pi / 2 + k * math.pi / 5),
                (0.42 if k % 2 else 1) * math.sin(-math.pi / 2 + k * math.pi / 5)) for k in range(10)]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    return [((x - x0) / (x1 - x0), (y - y0) / (y1 - y0)) for x, y in pts]
