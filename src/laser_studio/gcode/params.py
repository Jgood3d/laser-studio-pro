"""Parameters of a job: a frozen object with named fields rather than a dictionary with text keys. A misspelled or
removed name (the old "SVG cutting") raises an error instead of being silently ignored, and each setting has a
single default, here. Without Qt.

    params = JobParams(width_mm=100, height_mm=80, origin_pos=ORIGIN_BOTTOM_LEFT, offset_x=0, offset_y=0,
                       speed_engrave=3000, power_engrave=40, laser_cmd="M4", s_max=1000)
    smaller = dataclasses.replace(params, width_mm=50)

Built by JobController.build_params; read by gcode.job, gcode.raster and the framing of the engraver.
"""
from dataclasses import dataclass
from laser_studio.core.constants import ORIGIN_CENTER
from laser_studio.gcode.common import OVERSCAN_FIXED, overscan_distance


@dataclass(frozen=True)
class JobParams:
    """Everything needed to generate the G-Code of a job: placement, image, options and overscan."""
    # Size and position of the job on the bed (mm).
    width_mm: float
    height_mm: float
    origin_pos: str                 # ORIGIN_BOTTOM_LEFT or ORIGIN_CENTER (the offset then designates the center)
    offset_x: float
    offset_y: float
    # Image engraving: that of its engraving layer.
    speed_engrave: float            # mm/min
    power_engrave: float            # %
    laser_cmd: str                  # GRBL Configuration command: "M4" (dynamic) or "M3"
    s_max: int                      # GRBL S-Max ($30)
    image_laser_cmd: str | None = None     # command of the engraving layer; None: laser_cmd
    image_overscan: bool | None = None     # overscan of the engraving layer; None: enable_overscan
    image_air: bool = False                   # air assist (M8) of the engraving layer during the image
    image_scan_angle: float = 0.0             # scan direction of the image (degrees, 0 = horizontal lines)
    algo: str = ""                  # dithering algorithm (raster.GRAYSCALE_ALGO: power according to gray)
    # Job header and end.
    homing: bool = False
    start_gcode: str = ""
    end_gcode: str = ""
    # Engrave before cutting; inner parts before outer ones (vector/order.py).
    safe_cut_order: bool = True
    # Vector layers part by part: each part engraved then cut before the next one (vector/order.py).
    piece_by_piece: bool = False
    # In the order of the "Objets" list of the editor, images included (vector/object_order.py); layers_data and images
    # must then be extracted with `by_object=True`. Takes precedence over piece_by_piece.
    object_order: bool = False
    # An edge shared by two cutting contours is only cut once (vector/merge_edges.py). No effect part
    # by part or object by object: each one is cut whole there.
    merge_edges: bool = False
    # Machine limits (gcode.timing.MachineLimits as a dictionary) for the duration; None: simple estimate.
    machine_limits: dict | None = None
    # Overscan and return line offset (GRBL Configuration).
    enable_overscan: bool = False
    overscan_mode: str = OVERSCAN_FIXED
    overscan_dist: float = 2.5      # mm, fixed distance mode
    overscan_pct: float = 2.5       # % of the speed (overscan_distance), percentage mode
    scan_offset_mm: float = 0.0
    # Engraving resolution (lines/mm): that of images linked to their parts (gcode.raster_objects).
    lines_mm: float = 10.0

    @property
    def image_cmd(self):
        """Laser command of the image engraving."""
        return self.image_laser_cmd or self.laser_cmd

    @property
    def image_overscan_enabled(self):
        """Overscan of the image engraving: that of its layer, otherwise the global setting."""
        return self.enable_overscan if self.image_overscan is None else self.image_overscan

    def overscan_for(self, speed):
        """Overscan distance (mm) at the engraving speed `speed`, whether enabled or not.

        Args:
            speed: engraving speed in mm/min.

        Returns:
            The distance in mm.
        """
        return overscan_distance(self.overscan_mode, self.overscan_pct, self.overscan_dist, speed)

    def vector_origin(self):
        """Origin of the vector layers on the bed (bottom left corner of the job, without overscan margin): the
        offset, or the offset minus half the size with a "Centre" (center) origin.

        Returns:
            (x, y) in mm.
        """
        if self.origin_pos == ORIGIN_CENTER:
            return self.offset_x - self.width_mm / 2.0, self.offset_y - self.height_mm / 2.0
        return self.offset_x, self.offset_y
