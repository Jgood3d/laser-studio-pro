"""Work area of the vector editor, without Qt: size of the bed, scale of the scene, conversion from machine
coordinates (mm, origin at the bottom left, Y upwards) to Qt scene coordinates (pixels, Y downwards), graduated
grid and zoom that fits a content in the window. The canvas (ui/vector_editor) draws from it.

    area = WorkArea(300.0, 200.0)
    area.to_scene(10.0, 5.0)        # (40.0, 780.0)
    area.to_mm(40.0, 780.0)         # (10.0, 5.0)
    area.grid().major_x             # (0.0, 20.0, 40.0, …, 300.0)
    fit_scale(120, 80, 900, 700, margin=60, max_scale=6.0)
"""
from dataclasses import dataclass

# Pixels de scène par millimètre : l'échelle de travail du canevas (le zoom de la vue s'y ajoute).
SCENE_PX_PER_MM = 4.0
# Pas des graduations principales selon le plus grand côté du plateau (mm) : (côté jusqu'à, pas).
GRID_STEPS = ((50, 5), (150, 10), (400, 20), (1000, 50))
GRID_STEP_MAX = 100
# Graduations secondaires (sans chiffre) entre deux graduations principales.
GRID_MINOR_DIVISIONS = 4
EPSILON_MM = 1e-6


def grid_step(span_mm):
    """Step of the main graduations (mm) for a bed whose long side measures `span_mm`.

    Args:
        span_mm: long side of the bed.

    Returns:
        The step in mm.
    """
    return next((step for limit, step in GRID_STEPS if span_mm <= limit), GRID_STEP_MAX)


def _marks(first, end, step, include_end):
    """Positions from `first` to `end` in steps of `step`, accumulated as the canvas has always drawn them (same
    floating point rounding); `end` included if `include_end`.

    Args:
        first: first position.
        end: last position.
        step: step.
        include_end: include `end`.

    Returns:
        The positions.
    """
    marks, value = [], first
    while (value <= end + EPSILON_MM) if include_end else (value < end - EPSILON_MM):
        marks.append(value)
        value += step
    return tuple(marks)


@dataclass(frozen=True)
class Grid:
    """Graduations of the grid, in mm: main ones (numbered, 0 and the edge included) and secondary ones."""
    step: float
    major_x: tuple
    major_y: tuple
    minor_x: tuple
    minor_y: tuple


@dataclass(frozen=True)
class WorkArea:
    """Bed of `width_mm` × `height_mm`, at `px_per_mm` scene pixels per mm."""
    width_mm: float = 100.0
    height_mm: float = 100.0
    px_per_mm: float = SCENE_PX_PER_MM

    @property
    def width_px(self):
        """Width of the bed on the scene, in pixels."""
        return self.width_mm * self.px_per_mm

    @property
    def height_px(self):
        """Height of the bed on the scene, in pixels."""
        return self.height_mm * self.px_per_mm

    def to_scene(self, x_mm, y_mm):
        """Machine point (mm, Y upwards) -> scene point (px, Y downwards).

        Args:
            x_mm: machine X.
            y_mm: machine Y.

        Returns:
            (x, y) in scene pixels.
        """
        s = self.px_per_mm
        return x_mm * s, self.height_mm * s - y_mm * s

    def to_mm(self, x_px, y_px):
        """Scene point (px, Y downwards) -> machine point (mm, Y upwards).

        Args:
            x_px: scene X.
            y_px: scene Y.

        Returns:
            (x, y) in mm.
        """
        s = self.px_per_mm
        return x_px / s, (self.height_mm * s - y_px) / s

    def grid(self):
        """Graduations of the bed (see grid_step).

        Returns:
            A `Grid`.
        """
        step = grid_step(max(self.width_mm, self.height_mm))
        minor = step / GRID_MINOR_DIVISIONS
        return Grid(step=step,
                    major_x=_marks(0.0, self.width_mm, step, True), major_y=_marks(0.0, self.height_mm, step, True),
                    minor_x=_marks(minor, self.width_mm, minor, False),
                    minor_y=_marks(minor, self.height_mm, minor, False))


def fit_scale(content_w, content_h, viewport_w, viewport_h, margin=60, max_scale=6.0):
    """Zoom that fits a content of `content_w` × `content_h` (scene px) in a window of `viewport_w` × `viewport_h`
    with `margin` px of margin around, capped at `max_scale` (a tiny object is not enlarged excessively); None
    while the window is smaller than its margins (not yet displayed at its size).

    Args:
        content_w: content width in px.
        content_h: content height.
        viewport_w: window width.
        viewport_h: window height.
        margin: margin in px.
        max_scale: highest zoom.

    Returns:
        The zoom, or None.
    """
    if viewport_w <= 2 * margin or viewport_h <= 2 * margin:
        return None
    return min((viewport_w - 2 * margin) / max(content_w, 1e-6),
               (viewport_h - 2 * margin) / max(content_h, 1e-6),
               max_scale)
