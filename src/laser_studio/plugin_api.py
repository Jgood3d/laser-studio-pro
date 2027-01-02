"""Contract of the Laser Studio Pro plugins: what a plugin declares so that the application displays and uses it,
without the application naming it.

Only one type for now: the vector editor tool (box, puzzle, Christmas ornaments…), described by ToolPlugin. From it
the application derives its page in the generators window, its entry in the Tools menu and its button offered in
the toolbar. The tools are in laser_studio_plugins/tools/ (one folder each), found at startup by plugin_loader.py.

A plugin receives a ToolContext (what the application lends it: layers, bed, messages, placing of objects…) and
finds here the helpers common to several tools. With plugin_ui.py (Qt helpers for its windows), this is the only
module of laser_studio it imports: tests/test_tool_plugins.py checks it.

No Qt at import: the window of a tool is only built (and its module imported) when it is first opened, and the
helpers that need numpy, PIL or the models import them when used.
"""
import importlib
from collections.abc import Callable
from contextlib import nullcontext
from dataclasses import dataclass
from types import SimpleNamespace

from laser_studio.core.debug_log import get_logger
from laser_studio.i18n import get_current_language, tr
from laser_studio.i18n.errors import format_numbers, generator_error_text
from laser_studio.models.layer_modes import MODE_CUT, MODE_FILL

# Application modules lent to plugins, imported on first request (Qt, numpy, OpenCV…):
#     from laser_studio.plugin_api import nesting
# In a plugin, request them where they are used (in the function), not at the top of a module loaded at startup.
LENT_MODULES = {
    "boolean_ops": "laser_studio.vector.boolean_ops",          # union, intersection of paths
    "dithering": "laser_studio.image.dithering",               # dithering (ALGORITHMS, algorithm_label), tones
    "library_image": "laser_studio.vector.library_image",      # engraving image of a library model
    "image_masks": "laser_studio.vector.image_masks",          # mask of an object, of a part; polygons of an SVG
    "nesting": "laser_studio.vector.nesting",                  # nesting of the parts of a sheet
    "paths": "laser_studio.core.paths",                        # resource folders (resource_candidates)
    "plate_3d": "laser_studio.vector.plate_3d",                # 3D preview of plates
    "plate_shapes": "laser_studio.vector.plate_shapes",        # circle, star
    "plate_texture": "laser_studio.vector.plate_texture",      # raster image on the top of a plate in 3D
    "qr_code": "stencil_studio.core.qr",                       # QR code encoder shared with Stencil Studio
    "sheet_raster": "laser_studio.vector.sheet_raster",        # raster image of a sheet (one image, rotated parts)
    "svg_import": "laser_studio.vector.svg_import",
    "svg_tree_import": "laser_studio.vector.svg_tree_import",  # reading an SVG like the "Importer" (import) button
    "update_check": "laser_studio.core.update_check",          # search for new versions: once a day, closed messages
    "vector_objects": "laser_studio.models.vector_objects",    # editor objects (GroupObject, RasterObject…)
    "vectorize": "laser_studio.image.vectorize",               # PNG -> SVG conversion
    "view_3d": "laser_studio.vector.view_3d",                  # projection, materials of 3D previews
}

__all__ = [
    "GENERATOR_OFFSET_MM", "MODE_CUT", "MODE_FILL", "ToolContext", "ToolPlugin", "app_version", "bridge_islands",
    "center_group",
    "compound_path_object", "font_choice", "format_numbers", "generator_error_text", "get_current_language",
    "get_logger",
    "group_piece_image", "image_file_filter", "image_file_preview", "merge_path_objects", "path_object",
    "piece_images", "place_at_job_offset", "polygon_path", "raster_algo", "sheet_choice", "subject_mask",
    "stencil_export_objects", "svg_file_objects",
    "text_object", "tr", "ui_preferences", "user_data_dir", *LENT_MODULES,
    "cap_height_ratio", "missing_glyphs", "parse_names", "text_path",
]


def __getattr__(name):
    """Lent module (LENT_MODULES), imported on first request.

    Args:
        name: attribute requested on this module.

    Returns:
        The lent module.

    Raises:
        AttributeError: `name` is not a lent module.
    """
    if name in LENT_MODULES:
        return importlib.import_module(LENT_MODULES[name])
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

log = get_logger()

# Tools build their parts at the origin; ToolContext.import_objects then places them (overscan
# margin, or next to the objects already there).
GENERATOR_OFFSET_MM = 0.0


@dataclass(frozen=True)
class ToolPlugin:
    """A tool of the vector editor.

    - `key`: stable identifier ("box" command, "generator_box" button of the saved toolbar);
    - `title`: translation key of the name in the generators window;
    - `menu_title`: translation key of the Tools menu entry (and of the toolbar button);
    - `icon`: name of the embedded Breeze icon;
    - `dialog(parent, *arguments)`: settings window;
    - `choice(window)`: what the accepted window returns (with at least `settings`, kept for the next opening);
    - `request(ctx, saved)`: the arguments of the window (tuple), `saved` being the last accepted settings or None;
    - `build(ctx, choice)`: makes the parts and places them in the editor (ctx.import_objects);
    - `texts`: its translations ({key: {language: text}}), added to those of the application when it is discovered;
      its keys start with its key ("puzzle.…");
    - `order`: position in the generators window and the Tools menu (from smallest to largest);
    - `toolbar`: offered in the list of toolbar buttons;
    - `toolbar_key`: identifier of the button already saved under another name than `generator_<key>` (library:
      "library"), or None;
    - `unavailable`: key of the message displayed when `request` returns None (the tool then has no page);
    - `start`: key of the label of a "getting started" button (first group of the home of the empty canvas, "Créer"
      (create) bar of the tab), instead of a button among the generators; `tip`: its tooltip;
    - `preload()`: work done in advance, in a separate thread, shortly after startup (library thumbnails), so that
      the window opens fast; no graphical Qt apart from QImage / QPainterPath / QFont. Long work is a generator:
      the application can stop it at each `yield` when it closes;
    - `short_title`: key of the short name in the list and the header of the generators window ("Boîte" (box)), or
      None for `title`; `description`: key of the line describing it under this name ("Boîte à encoches sur mesure"
      (custom finger joint box));
    - `help_page`: relative link of its page on the documentation site ("aide/outil-boite/" for
      documentation/aide/outil-boite.md), opened in the browser by the help button and F1 of the generators window,
      or None.
    """
    key: str
    title: str
    menu_title: str
    icon: str
    dialog: Callable
    choice: Callable
    request: Callable
    build: Callable
    order: int = 100
    toolbar: bool = True
    texts: dict | None = None
    toolbar_key: str | None = None
    unavailable: str | None = None
    start: str | None = None
    tip: str | None = None
    preload: Callable | None = None
    short_title: str | None = None
    description: str | None = None
    help_page: str | None = None

    @property
    def toolbar_id(self):
        """Identifier of the button in the toolbar, saved in the preferences: do not change it."""
        return self.toolbar_key or f"generator_{self.key}"


class ToolContext:
    """What the application lends a tool, built by GeneratorsController at each opening.

    - `layers` (list of layers), `bed_w`, `bed_h` (bed, mm);
    - `dialogs`: messages (warning, info, notify, error, confirm_yes_no);
    - `import_objects(objects, keep_position=False, plates=True)`: places the parts (one undo step); returns the
      created items, empty if the user gave up; `plates`: offers several plates if they overflow the bed; `spread` is
      then true if the user accepted (nesting is no longer to be advised);
    - `busy()`: wait cursor during a long computation (context manager);
    - `image_frame()`: (x, y, width, height) in mm of the canvas image (selected, or the only one), or None;
    - `image_picture(max_px=1024)`: this image, read only (a QImage copy, at most `max_px` px on a side), placed in
      this frame as on the canvas (top of the image = top of the frame), or None; only ask for it when the tool
      shows it (the copy costs);
    - `image_object(path)`: image object (RasterObject) of the file, made like the image import of the editor (size
      from its resolution, reduced to the bed; engraving layer; default settings), placed at (0, 0) and not yet
      added: the tool passes it to `import_objects` with its parts. None if the file is unreadable (the error is
      displayed). To show it beforehand, in a separate thread: `image_file_preview`;
    - `sheet_default()`, `remember_sheet(w, h)`: size of the material sheet, shared with nesting;
    - `job_offset()`: (X, Y) of "Position du job" (job position), or None when the application does not give them;
      `set_job_offset(x, y)` changes them;
    - `select(items)`: selects the placed items (ready for nesting);
    - `nest(items)`: selects the placed items and opens nesting;
    - `layer_for_role(role)`: identifier of the layer of that role ("cut", "engrave", "mark"), otherwise of the
      default SVG layer.
    """

    def __init__(self, editor, layout, busy=nullcontext, image_frame=lambda: None, job_offset=None,
                 set_job_offset=None):
        self.editor = editor
        self.layout = layout
        self.layers = editor.layers.layers
        self.bed_w, self.bed_h = editor.machine.bed_w, editor.machine.bed_h
        self.dialogs = editor.dialogs
        self.busy = busy
        self._image_frame = image_frame
        self._job_offset = job_offset
        self._set_job_offset = set_job_offset
        self.spread = False

    def import_objects(self, objects, keep_position=False, plates=True):
        """Place the parts in the editor in one undo step and return the created items (empty list if the user gives
        up). `keep_position`: they already have their place, do not move them.

        Args:
            objects: editor objects to place.
            keep_position: keep their coordinates.
            plates: offer to spread them over several plates if they overflow the bed.

        Returns:
            The created canvas items (those of the displayed plate).
        """
        manager = self.editor.plates
        if manager is not None:
            manager.spread = False
        items = self.editor.import_objects(objects, keep_position=keep_position,
                                           plates=plates and not keep_position)
        self.spread = bool(items) and manager is not None and manager.spread
        return items

    def image_frame(self):
        """(x, y, width, height) in mm of the canvas image (selected, or the only one); None if there is none or if it
        is unreadable (logged).

        Returns:
            (x, y, width, height) in mm, or None.
        """
        try:
            return self._image_frame()
        except Exception:
            log.warning("Cadre de l'image illisible, outil non calé dessus", exc_info=True)
            return None

    def image_picture(self, max_px=1024):
        """Copy (QImage, at most `max_px` px on a side) of the image of image_frame(), or None (no image, or
        unreadable: logged).

        Args:
            max_px: longest side of the copy, in pixels.

        Returns:
            The `QImage`, or None.
        """
        try:
            return self.editor.images.picture(max_px)
        except Exception:
            log.warning("Image du canevas illisible, outil sans image", exc_info=True)
            return None

    def image_object(self, path):
        """Image object (RasterObject) of the file `path`, not yet placed: pass it to import_objects. None if the file
        is unreadable (the error is displayed).

        Args:
            path: image file.

        Returns:
            The `RasterObject`, or None.
        """
        return self.editor.importer.image_file_object(path)

    def sheet_default(self):
        """(width, height) in mm of the proposed sheet: the last one entered, otherwise the bed.

        Returns:
            (width, height) in mm.
        """
        return self.layout.sheet_default()

    def remember_sheet(self, width, height):
        """Keep the sheet size (mm) for the next windows, nesting included.

        Args:
            width: sheet width in mm.
            height: sheet height in mm.
        """
        self.layout.remember_sheet(width, height)

    def job_offset(self):
        """(X, Y) of "Position du job" (job position) in mm, or None when the application does not allow reading and
        changing it.

        Returns:
            (x, y) in mm, or None.
        """
        if self._job_offset is None or self._set_job_offset is None:
            return None
        x, y = self._job_offset()
        return float(x), float(y)

    def set_job_offset(self, x, y):
        """Change "Position du job" (job position) (mm). Only call it if job_offset() does not return None.

        Args:
            x: X offset in mm.
            y: Y offset in mm.
        """
        self._set_job_offset(x, y)

    def select(self, items):
        """Select these canvas items, and only them.

        Args:
            items: canvas items.
        """
        self.editor.canvas.scene_obj.clearSelection()
        for item in items:
            item.setSelected(True)

    def nest(self, items):
        """Select the items and open the nesting window.

        Args:
            items: canvas items to nest.
        """
        self.select(items)
        self.layout.open_nesting()

    def layer_for_role(self, role):
        """Identifier of the layer of role `role` ("cut", "engrave", "mark"), otherwise of the default SVG layer.

        Args:
            role: "cut", "engrave" or "mark".

        Returns:
            The layer identifier.
        """
        return self.editor.layers.layer_for_role(role).id


# -- helpers shared by the tools


def font_choice(dialog):
    """Choice of a window with text: settings, font and layers (keychain, coaster, garland).

    Args:
        dialog: tool window offering `params`, `font_options`, `cut_layer_id`, `engrave_layer_id` and `settings`.

    Returns:
        Namespace with `params`, `font`, `cut_layer`, `engrave_layer` and `settings`.
    """
    return SimpleNamespace(params=dialog.params(), font=dialog.font_options(), cut_layer=dialog.cut_layer_id(),
                           engrave_layer=dialog.engrave_layer_id(), settings=dialog.settings())


def sheet_choice(dialog):
    """Like font_choice, plus the job position and the sheet (keychain, coaster).

    Args:
        dialog: as for `font_choice`, plus `job_offset`, `sheet_entries` and `sheet_gap`.

    Returns:
        The namespace of `font_choice` with `job_offset`, `sheet_entries` and `gap`.
    """
    choice = font_choice(dialog)
    choice.job_offset, choice.sheet_entries, choice.gap = (dialog.job_offset(), dialog.sheet_entries(),
                                                           dialog.sheet_gap())
    return choice


def place_at_job_offset(ctx, choice, place):
    """Call `place()` (true if the placing happened) with "Position du job" (job position) set to `choice.job_offset`:
    the raster image and the cut take it into account. Cancelled or refused, the position gets its value back.

    Args:
        ctx: the `ToolContext`.
        choice: choice of the window; its `job_offset` is optional.
        place: function without arguments that places the objects.

    Returns:
        What `place()` returned.
    """
    previous = ctx.job_offset()
    wanted = getattr(choice, "job_offset", None)
    shifted = previous is not None and wanted is not None and any(
        abs(a - b) > 1e-9 for a, b in zip(wanted, previous))
    if shifted:
        ctx.set_job_offset(*wanted)
    placed = place()
    if not placed and shifted:
        ctx.set_job_offset(*previous)
    return placed


def raster_algo(choice):
    """Dithering algorithm chosen in the tool; "Par défaut" (default) (""): the last one chosen by the user, as for an
    imported image. Read from `choice.raster_algo`, otherwise `choice.params.raster_algo` or
    `choice.settings["raster_algo"]`.

    Args:
        choice: choice of the tool window.

    Returns:
        The algorithm name.
    """
    # Imported here: like the other helpers of this module, nothing is loaded before the first tool.
    from laser_studio.controllers.image_object_actions import remembered_algorithm
    algo = getattr(choice, "raster_algo", None)
    if algo is None and getattr(choice, "params", None) is not None:
        algo = getattr(choice.params, "raster_algo", None)
    if algo is None and isinstance(getattr(choice, "settings", None), dict):
        algo = choice.settings.get("raster_algo")
    return (algo or "").strip() or remembered_algorithm()


def piece_images(ctx, path, crop_px, box, layer_id, algo="", brightness=0, contrast=0):
    """Factory of images bound to the parts: returns `raster_for(res, offset_x, offset_y)` -> RasterObject or None,
    which cuts out of the image `path` (area `crop_px`, placed in the frame `box` = x, y, width, height in mm,
    contour coordinates) the share of part `res`: its frame, whitened outside its cut. A single image serves a lone
    part as well as each part of a sheet or a batch. None if the image is unreadable (the error is displayed).
    `algo`: dithering specific to each RasterObject (see raster_algo). `brightness` / `contrast` (−100…+100): tones
    applied to the source before cutting per part.

    Args:
        ctx: the `ToolContext`.
        path: image file.
        crop_px: area of the image used, in pixels.
        box: (x, y, width, height) in mm where that area is placed.
        layer_id: layer of the images.
        algo: dithering algorithm, "" for the default one.
        brightness: −100…+100.
        contrast: −100…+100.

    Returns:
        The function `raster_for`, or None if the image is unreadable.
    """
    # Imported here: numpy, PIL and the models are only loaded at the first tool that engraves an image.
    import math

    import numpy as np
    from PIL import Image

    from laser_studio.image.size import open_grayscale_image
    from laser_studio.models.vector_objects import RasterObject
    from laser_studio.vector.image_masks import piece_mask

    try:
        image, _dpi = open_grayscale_image(path)
    except Exception as e:
        ctx.dialogs.error(tr("image.error_title"), tr("image.load_error").format(error=e))
        return None
    if brightness or contrast:
        from laser_studio.image.dithering import apply_tone
        image = apply_tone(image, brightness, contrast)
    left, top, right, bottom = crop_px
    if right - left >= 1 and bottom - top >= 1:
        sheet = Image.new("L", (right - left, bottom - top), 255)
        sheet.paste(image, (-left, -top))
        image = sheet
    pixels = np.array(image.convert("L"))
    box_x, box_y, box_w, box_h = box
    height_px, width_px = pixels.shape
    ppm_x, ppm_y = width_px / box_w, height_px / box_h

    def raster_for(res, offset_x, offset_y):
        contours = getattr(res, "base_contours", None)
        if not contours:
            return None
        xs = [p[0] for poly in contours for p in poly]
        ys = [p[1] for poly in contours for p in poly]
        px0 = max(int(math.floor((min(xs) - box_x) * ppm_x)), 0)
        px1 = min(int(math.ceil((max(xs) - box_x) * ppm_x)), width_px)
        py0 = max(int(math.floor((box_y + box_h - max(ys)) * ppm_y)), 0)
        py1 = min(int(math.ceil((box_y + box_h - min(ys)) * ppm_y)), height_px)
        if px1 - px0 < 1 or py1 - py0 < 1:
            return None
        zone = (box_x + px0 / ppm_x, box_y + box_h - py1 / ppm_y, (px1 - px0) / ppm_x, (py1 - py0) / ppm_y)
        gray = pixels[py0:py1, px0:px1].copy()
        mask = piece_mask(contours, zone, (px1 - px0, py1 - py0))
        gray[mask == 0] = 255
        if not (gray < 255).any():
            return None                 # nothing to engrave on this part
        raster = RasterObject(width_mm=zone[2], height_mm=zone[3], x_mm=zone[0] + offset_x,
                              y_mm=zone[1] + offset_y, layer_id=layer_id, algo=algo)
        raster.set_image(gray, mask)
        return raster

    return raster_for


def subject_mask(rgb):
    """AI background removal of an RGB image (numpy array h × w × 3): (0/1 mask of the subject or None, reason if the
    AI is missing, "" otherwise). U2-Net model of Stencil Studio, onnxruntime optional; mask None: subject not
    found.

    Args:
        rgb: RGB image as an h × w × 3 array.

    Returns:
        (mask or None, reason why the AI is missing or "").
    """
    try:
        from stencil_studio import subject_ai       # loads onnxruntime on first request
    except Exception as e:                           # package missing (partial installation)
        return None, str(e)
    if not subject_ai.has_runtime():
        return None, "onnxruntime"
    return subject_ai.mask(rgb), ""


def image_file_filter():
    """Filter of the file chooser window: the images the import of the editor can open.

    Returns:
        The translated file filter.
    """
    # Imported here: the import controller loads numpy; nothing is loaded before the first tool
    from laser_studio.controllers.vector_import import IMAGE_EXTENSIONS
    return tr("image.files_filter").format(patterns=" ".join(f"*{ext}" for ext in IMAGE_EXTENSIONS))


def image_file_preview(path, bed_w, bed_h, max_px=1024):
    """(grayscale QImage of at most `max_px` px on a side, (width, height) in mm) of the image file `path`, at the
    size ToolContext.image_object (the image import of the editor) will give it on a bed of `bed_w` × `bed_h` mm.
    Made for a separate thread (a large photo reads in a few tenths of a second): QImage only, no widget. Raise an
    exception if the file is unreadable.

    Args:
        path: image file.
        bed_w: bed width in mm.
        bed_h: bed height in mm.
        max_px: longest side of the preview, in pixels.

    Returns:
        (grayscale `QImage`, (width, height) in mm).
    """
    # Imported here: PIL and QtGui are only loaded at the first tool that shows an image
    from PyQt6.QtGui import QImage

    from laser_studio.image.size import natural_size_mm, open_grayscale_image
    gray, dpi = open_grayscale_image(path)
    w_mm, h_mm, _dpi, _shrunk = natural_size_mm(*gray.size, dpi, bed_w, bed_h)
    gray.thumbnail((max_px, max_px))
    data = gray.tobytes()
    image = QImage(data, gray.width, gray.height, gray.width, QImage.Format.Format_Grayscale8).copy()
    return image, (w_mm, h_mm)


def path_object(points, closed, tag, layer_id, shift_x=0.0, shift_y=0.0):
    """A path (points in mm, Y upwards) -> editor object, shifted by (shift_x, shift_y); None if it is reduced to a
    point. `tag`: origin of the object ("puzzle:edge"…).

    Args:
        points: (x, y) points in mm.
        closed: close the path.
        tag: origin of the object.
        layer_id: layer of the object.
        shift_x: X shift in mm.
        shift_y: Y shift in mm.

    Returns:
        The editor object, or None.
    """
    from laser_studio.vector.importers import _path_object   # Qt: loaded at the first part
    return _path_object(points, closed, tag, layer_id, shift_x, shift_y)


def merge_path_objects(objects, tag):
    """A single object gathering the paths of `objects` (same layer), or None.

    Args:
        objects: path objects of one layer.
        tag: origin of the merged object.

    Returns:
        The merged object, or None.
    """
    from laser_studio.vector.svg_extract import _merge_path_objects   # Qt: loaded at the first part
    return _merge_path_objects(objects, source_tag=tag)


def text_object(text, layer_id, font_family="Arial", size_mm=5.0, bold=False, italic=False):
    """An editable text of the editor, placed at the origin (position it afterwards, for instance with center_group).

    Args:
        text: content.
        layer_id: layer of the object.
        font_family: font family name.
        size_mm: text size in mm.
        bold: bold face.
        italic: italic face.

    Returns:
        The `TextObject`.
    """
    from laser_studio.models.vector_objects import TextObject   # Qt: loaded at the first part
    return TextObject(text=text, font_family=font_family, size_mm=size_mm, bold=bold, italic=italic,
                      layer_id=layer_id, x_mm=0.0, y_mm=0.0)


def center_group(objects, cx, cy, width_mm=0.0):
    """Optionally scale the objects to width `width_mm` (proportions kept), then centre their frame on (cx, cy), in
    mm. The objects are modified in place and returned.

    Args:
        objects: editor objects.
        cx: X of the centre in mm.
        cy: Y of the centre in mm.
        width_mm: width to reach in mm, 0 to keep the size.

    Returns:
        The same objects.
    """
    from laser_studio.vector.importers import center_group as center   # Qt: loaded at the first part
    return center(objects, cx, cy, width_mm)


def svg_file_objects(path, layer_id, bed_h_mm):
    """The SVG file `path` read like the "Importer" (import) button, its visible part merged into one path on
    `layer_id`: [object], or [] if it is empty.

    Args:
        path: SVG file.
        layer_id: layer of the object.
        bed_h_mm: bed height in mm.

    Returns:
        A list with the merged object, or empty.
    """
    from laser_studio.vector.importers import svg_file_objects as read   # Qt: loaded at the first part
    return read(path, layer_id, bed_h_mm)


def stencil_export_objects(ctx, path):
    """The SVG or DXF exported by Stencil Studio as editor objects, sorted into the layers like an export of the web
    page (CUT, FRAME, ENGRAVE; LAYER_n: layer created if needed), not yet placed: (objects, summary message). Pass
    them to `ctx.import_objects`. Raise an error if the file is unreadable or empty.

    Args:
        ctx: the `ToolContext`.
        path: SVG or DXF file of Stencil Studio.

    Returns:
        (objects, summary message).
    """
    from laser_studio.controllers.stencil_import import import_summary   # Qt: loaded at the first placement
    objects, stats = ctx.editor.importer.stencil_objects(path)
    return objects, import_summary(path, stats)


def app_version():
    """Version number of the application ("3.0.9").

    Returns:
        The version.
    """
    from laser_studio.core.version import APP_VERSION   # read at each call: replaceable in tests
    return APP_VERSION


def user_data_dir():
    """User data folder, for the files of a tool (presets…).

    Returns:
        The folder path.
    """
    from laser_studio.core.paths import get_autosave_dir
    return get_autosave_dir()


def compound_path_object(polygons, tag, layer_id, shift_x=0.0, shift_y=0.0, closed=True):
    """Several closed contours (mm, Y upwards) -> ONE editor object (even-odd fill: a contour inside another is a
    hole), or None. `closed=False`: open paths, left as they are.

    Args:
        polygons: list of contours, each a list of (x, y) points in mm.
        tag: origin of the object.
        layer_id: layer of the object.
        shift_x: X shift in mm.
        shift_y: Y shift in mm.
        closed: close the contours.

    Returns:
        The editor object, or None.
    """
    from laser_studio.vector.importers import _compound_path_object   # Qt: loaded at the first part
    return _compound_path_object(polygons, tag, layer_id, shift_x, shift_y, closed)


def group_piece_image(objects, start, raster, only_plate=False):
    """Group the objects of a part (objects[start:], modified in place) with its raster image: the part, its engraving
    and its image move together. `only_plate`: only the first plate takes the image.

    Args:
        objects: objects of the parts, modified in place.
        start: index of the first object of the part.
        raster: image object of the part.
        only_plate: only the first plate takes the image.
    """
    from laser_studio.vector.importers import group_piece_image as group   # Qt: loaded at the first part
    group(objects, start, raster, only_plate)


def bridge_islands(path, width):
    """Connect to the rest of the part (QPainterPath) each detached piece (dot of an i, accent, hyphen…) with the
    shortest stroke, of width `width` in the unit of the path: nothing falls off when cutting. To call on the whole
    part, before the ears, holes and notches.

    Args:
        path: `QPainterPath` of the part.
        width: width of the bridges, in the unit of the path.

    Returns:
        The connected path.
    """
    from laser_studio.vector.path_ops import bridge_islands as bridge   # Qt: loaded on first use
    return bridge(path, width)


def polygon_path(points):
    """Closed QPainterPath of the polygon, always counterclockwise ("winding" fill).

    Args:
        points: vertices of the polygon.

    Returns:
        The `QPainterPath`.
    """
    from laser_studio.vector.path_ops import polygon_path as path   # Qt: loaded on first use
    return path(points)


def text_path(text, family, cap_height_mm, bold=False, italic=False, letter_spacing=100.0, line_spacing=1.15):
    """Outline of the text in mm (QPainterPath, Y upwards, lines centred on x = 0, baseline of the first one at y = 0)
    whose "H" measures `cap_height_mm`: the common rule of "Hauteur du texte" (text height). Cached.

    Args:
        text: content, one line per newline.
        family: font family name.
        cap_height_mm: height of the "H" in mm.
        bold: bold face.
        italic: italic face.
        letter_spacing: in percent of the normal spacing.
        line_spacing: line pitch as a factor.

    Returns:
        The `QPainterPath`.
    """
    from laser_studio.vector.text_outline import text_path as path   # Qt: loaded on first use
    return path(text, family, cap_height_mm, bold, italic, letter_spacing, line_spacing)


def cap_height_ratio(family, bold=False, italic=False):
    """Height of the "H" of the font relative to its size (about 0.7): used to convert an old height.

    Args:
        family: font family name.
        bold: bold face.
        italic: italic face.

    Returns:
        The ratio.
    """
    from laser_studio.vector.text_outline import cap_height_ratio as ratio   # Qt: loaded on first use
    return ratio(family, bold, italic)


def parse_names(text):
    """One line = one copy (one first name): empty lines ignored, leading and trailing spaces removed.

    Args:
        text: one name per line.

    Returns:
        The list of names.
    """
    from laser_studio.vector.serial_duplicate import parse_names as parse   # loaded on first use
    return parse(text)


def missing_glyphs(text, family, bold=False, italic=False):
    """Characters of the text that the font cannot draw (emoji…): they will be missing from the engraving.

    Args:
        text: content to check.
        family: font family name.
        bold: bold face.
        italic: italic face.

    Returns:
        The missing characters.
    """
    from laser_studio.vector.text_outline import missing_glyphs as missing   # Qt: loaded on first use
    return missing(text, family, bold, italic)


def ui_preferences():
    """Interface preferences (get_int, set…), for a tool setting kept from one session to the next.

    Returns:
        The preferences object.
    """
    from laser_studio.core.preferences import ui_preferences as preferences   # Qt: loaded on first use
    return preferences()
