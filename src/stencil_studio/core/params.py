"""Settings (`Params`) and result (`Result`) of a stencil, version of the computation.

Part of the Stencil Studio computation (see `core/__init__.py`).
"""

from dataclasses import asdict, dataclass, fields
import numpy as np


VERSION = "2026.11.86"  # must be identical in core/params.py and studio.html


REF_SIZE = 1200.0  # reference size: pixel settings are expressed for 1200 px


@dataclass
class Params:
    """All the settings of a stencil.

    Lengths are in mm unless the field name or its comment says otherwise; `blur`, `smooth` and `simplify` are
    in pixels of a 1200 px image (`REF_SIZE`). The meaning and allowed values of each field are given next to it.
    """

    size_mm: float = 100.0        # final size (longest side)
    output: str = "stencil"        # stencil (shapes + bridges) | halftone (dot screen for photos)
    dot_pitch_mm: float = 1.6     # halftone: screen pitch
    min_web_mm: float = 0.5       # halftone: minimal material between two holes
    min_dot_mm: float = 0.35      # halftone: smallest cut hole (below: solid area)
    dot_angle: float = 45.0       # halftone: screen angle (degrees)
    dot_gamma: float = 1.0        # halftone: tone curve (>1 = more material)
    dot_contrast: float = 0.8     # halftone: 0 = stretched levels; 1 = equalised histogram (maximum contrast)
    dot_detail: float = 1.5       # halftone: local detail boost (0 = none)
    shape: str = "circle"         # circle | rect | none
    ring_mm: float = 4.0          # width of the outer ring
    bridge_mm: float = 1.5        # width of the bridges
    max_bridge_mm: float = 8.0    # island farther away: removed
    min_island_mm2: float = 10.0  # smaller island: removed
    min_feature_mm: float = 0.8   # smallest cuttable detail
    keep_thin: bool = True        # thicken thin lines instead of removing them
    grow_mm: float = 0.0          # line thickness: + thickens, - thins (total width change)
    mode: str = "local"           # local | global
    tone_source: str = "luminance" # luminance | darkest | mix
    auto_threshold: bool = True
    threshold: float = 128.0
    bias: float = 0.0
    texture: float = 1.0          # texture smoothing passes (0 = none)
    outline_mm: float = 1.0       # solid line along the subject outline (if subject isolated)
    blur: float = 1.5             # px at 1200 px
    contrast: bool = True
    invert: bool = False
    local_contrast: float = 10.0
    local_size: float = 0.125     # fraction of the image
    dark_offset: float = 90.0
    smooth: float = 2.0           # px at 1200 px
    simplify: float = 0.8         # px at 1200 px
    hang: str = "none"            # hanger: none | top | top_left | top_right | both
    hang_style: str = "round"     # round | drop
    hang_hole_mm: float = 3.0     # diameter of the hanging hole
    hang_tab_mm: float = 2.5      # material around the hole
    text_top: str = ""            # curved text in the ring (top)
    text_bottom: str = ""         # curved text in the ring (bottom)
    text_size_mm: float = 6.0     # capital height
    text_spacing: float = 12.0    # space between letters (% of height)
    text_bridge_mm: float = 0.7   # width of the bridges in letters (centres of A, O, B...)
    font: str = ""                # path of a .ttf font (empty = built-in font)
    eng_dpi: float = 195.0        # engraving: machine resolution (dots per inch)
    eng_dither: str = "stucki"    # stucki | floyd | atkinson | jarvis | burkes | sierra | bayer | threshold
    eng_levels: int = 2           # 2 = black / white; 3 and more = greyscale (different powers)
    eng_brightness: float = 0.0   # -100..100
    eng_contrast: float = 0.0     # -90..90
    eng_gamma: float = 1.0        # > 1 = lighter
    eng_sharpen: float = 1.0      # sharpness (0 = none)
    eng_invert: bool = False      # engrave the light areas (dark material that lightens)
    eng_border_mm: float = 1.0    # margin without engraving along the edge of the part
    eng_speed: float = 5500.0     # mm/min, for the duration estimate
    box_depth_mm: float = 25.0    # lightbox: inner depth
    box_thickness_mm: float = 3.0 # thickness of the frame material
    box_wall_mm: float = 10.0     # wall width
    box_screws: int = 4           # screws of the back (0 = glued)
    box_screw_mm: float = 3.0     # screw diameter (M3)
    export_frame: bool = False   # adds a framing rectangle (FRAME layer / Marking) to SVG and DXF exports
    box_support: str = "none"    # none | foot | wall | both: foot and/or keyholes in the back
    box_foot_h: float = 9.0       # depth of the foot groove (mm)
    box_key_head: float = 8.0     # screw head diameter for wall mounting (mm)
    box_key_shank: float = 4.0    # screw shank diameter (mm)
    box_center_mm: float = 0.0    # round hole in the middle of the back (diameter, 0 = none)
    box_cable_mm: float = 8.0     # cable hole in the back (0 = none)
    box_diffuser: bool = True     # diffuser plate between front and frames
    box_sheet_w: float = 400.0    # width of the sheet to cut (layout)
    box_gap_mm: float = 4.0       # space between parts
    box_style: str = "stack"      # stack (glued frames) | fingers (slotted walls, flexible on curves)
    box_rib_mm: float = 2.54  # fingers: gap between two cut lines of the flexible wall (= width of a rib)
    box_end_mm: float = 2.7    # fingers: distance of the central slots from the top / bottom edges
    box_fit_auto: bool = True     # fingers: tab clearance adjusted to curvature
    box_tab_solid: bool = False   # fingers: solid tabs (not crossed by the bending slots)
    box_mid_mm: float = 6.0  # fingers: material bridge in the middle between cells
    box_wall_parts: int = 1       # fingers: number of pieces of the curved wall (1 to 3)
    box_fit_mm: float = 0.1       # fingers: slot clearance (glue)
    box_lip_mm: float = 1.5       # fingers: overhang of the front and back around the wall
    line_pitch_mm: float = 1.5    # lines: gap between two lines
    line_angle: float = 30.0      # lines: angle (degrees)
    lp_points: int = 200          # low poly: approximate number of mesh vertices
    lp_beam_mm: float = 1.4       # low poly: width of the edges (beams) in mm
    lp_style: str = "solid"       # low poly: wire (edges only) | solid (solid dark facets) | shade (hole of each facet according to tone)
    lp_geo: bool = False          # low poly: geometric style (polygon silhouette, few vertices, dark patches as facets)
    lp_simplify: float = 1.2      # geometric low poly: silhouette simplification (% of the size)
    ml_layers: int = 4            # multilayer: number of stacked plates (the 1st = solid bottom)
    ml_invert: bool = False       # multilayer: light areas are the deepest (instead of dark ones)
    ml_sep: str = "tone"          # multilayer: tone (by brightness) | color (one plate per dominant colour)
    ml_order: str = ""            # colour multilayer: order of the colours from back to front (comma-separated indices)
    ml_bg: str = "front"          # multilayer: image background = colour of the front plate (front) | separate back plate (own)
    ml_bg_color: str = "#e8dcc8"  # multilayer: colour of the separate back plate (preview and export)
    ml_engrave: bool = False      # multilayer: engrave the details (faces...) on the front plate (ENGRAVE layer)
    ml_eng_level: float = 50.0    # multilayer: sensitivity of the detail engraving (0 to 100)
    ml_pins: bool = True          # multilayer: 3 identical alignment holes in the border of each layer
    ml_pin_mm: float = 3.0        # diameter of the alignment holes (dowels / screws)
    ml_picks: str = ""            # colour multilayer: colours picked with the eyedropper (comma-separated #rrggbb)
    ml_color_auto: bool = True    # colour multilayer: number of colours detected automatically (ml_layers = maximum)
    ml_pieces: bool = False       # multilayer: top plates = loose pieces to glue (no bridge)
    ml_mid_loose: bool = True     # multilayer: middle plates = loose pieces (glued on the solid plate behind): no visible bridge between colours
    keep_islands: bool = False    # internal: unconnected islands are kept as loose pieces (instead of removed)
    loose: bool = False           # internal: no bridges (loose pieces)
    ml_gap_mm: float = 6.0        # space between layers on the cutting sheet
    qr_kind: str = "text"         # qr: text (link, text...) | wifi
    qr_text: str = "https://exemple.fr"
    qr_ssid: str = ""
    qr_pass: str = ""
    qr_sec: str = "WPA"           # WPA | WEP | nopass
    qr_ec: str = "Q"              # error correction: L | M | Q | H
    qr_mode: str = "engrave"      # engrave (modules engraved on the plate) | cut (openwork modules, with bridges)
    qr_side_mm: float = 40.0      # side of the code (without the margin)
    qr_invert: bool = False       # inverted polarity (engrave the light modules / cut out the dark ones)
    qr_bridge_mm: float = 0.5     # bridge width in openwork mode
    ai_subject: bool = True       # detects the subject with a neural network if onnxruntime is installed (otherwise classic method)
    lp_auto: bool = True          # low poly: detects the subject by itself if the background is plain
    lp_level: float = 0.0         # low poly (solid): shift of the light/dark threshold (+ = more solid facets)
    lp_focus: float = 0.35         # low poly: 0 = uniform vertices, 1 = very dense on details
    lp_seed: int = 1              # low poly: variant of the vertex seeding
    line_break_mm: float = 30.0   # lines: maximum length of a slot before a bridge (0 = continuous slots)
    thicken_necks: bool = False   # widens the attachments thinner than the smallest detail (Qt version: yes)

    @classmethod
    def unknown_keys(cls, d):
        """List the received settings that this version of the computation does not know.

        Args:
            d: Settings received, as a dictionary, or None.

        Returns:
            The unknown keys, sorted.
        """
        names = {f.name for f in fields(cls)}
        return sorted(k for k in (d or {}) if k not in names)

    @classmethod
    def from_dict(cls, d):
        """Build the settings from a dictionary, ignoring the unknown keys.

        Values are taken as they are, without type conversion.

        Args:
            d: Settings by field name, or None for the default settings.

        Returns:
            The new `Params`.
        """
        names = {f.name: f.type for f in fields(cls)}
        out = {}
        for k, v in (d or {}).items():
            if k in names:
                out[k] = v
        return cls(**out)

    def to_dict(self):
        """Return the settings as a dictionary.

        Returns:
            A deep copy of every field, by name.
        """
        return asdict(self)


@dataclass
class Result:
    """Result of the computation of a stencil.

    The masks are uint8 arrays (1 = material) of the same size as the computed image, enlarged by the eyelet
    when there is one. Lengths are in mm; the meaning of the optional fields is given next to each.
    """

    rgb: np.ndarray
    gray: np.ndarray
    subject: object
    mat0: np.ndarray       # material after cleanup (before shape + bridges)
    mat: np.ndarray        # final material
    bridges: np.ndarray
    polys_mm: list
    w_mm: float
    h_mm: float
    stats: dict
    sheet: object = None   # mask 1 = plate present (outside plate: background)
    engrave: object = None  # engraving: dithered image (uint8, 0 = burnt) at machine resolution
    eng_dpi: float = 0.0
    tab: object = None      # eyelet area (mask, enlarged frame)
    hang_holes: object = None  # hanging holes [(x_mm, y_mm, r_mm)]
    base_sheet: object = None  # shape mask without the hanging tab
    marks: object = None       # qr: mask of the engraved areas (modules)
    marks_polys: object = None  # qr: outlines (mm) of the engraved areas, for the ENGRAVE layer
    layers: object = None       # multilayer: material (mask) of each layer, size of a tile
    layer_colors: object = None  # colour multilayer: (r, g, b) of each plate
    layer_boxes: object = None   # multilayer: (x0, y0, w, h) of each tile on the sheet
    layer_polys: object = None  # multilayer: [(name, outlines mm)] on the cutting sheet
    removed: object = None      # stencil: details removed by the cleanup (mask), see quality.py
    pad: tuple = (0, 0, 0, 0)   # margins (left, top, right, bottom) in px added around the image by the eyelet
