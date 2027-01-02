"""Tools of the vector editor (box, puzzle, Christmas ornaments, keychain, coaster, garland…) and placement jig. The
tools are plugins (laser_studio_plugins/tools/, see plugin_api.py): they share one window
(EditorForms.generators), the library included; the jig has its own. The controller prepares the ToolContext,
asks the tool for the arguments of its window then has it make its parts. It keeps, from one launch to the next
(interface preferences), the settings of each tool, the last tool shown and the size of the window, however it is
closed (Import, Cancel, Esc, cross):

    generators/settings/<tool key>   settings of the tool (JSON); unreadable: ignored
    generators/last                        last tool shown
    generators/geometry                    size, position and full screen of the window

    generators = GeneratorsController(editor, layout, forms, image_frame=..., busy=busy_cursor)
    actions.generator_requested.connect(generators.open_generators)        # `box`, `puzzle`…
"""
import json
import threading
from contextlib import nullcontext

from PyQt6.QtCore import QCoreApplication

from laser_studio.core.debug_log import get_logger
from laser_studio.core.preferences import ui_preferences
from laser_studio.i18n import tr
from laser_studio.i18n.errors import generator_error_text
from laser_studio.plugin_api import ToolContext
from laser_studio.plugin_loader import tool_plugin, tool_plugins
from laser_studio.vector import jig as jig_geometry
from laser_studio.vector import serial_duplicate as serial_dup
from laser_studio.vector.importers import jig_to_objects
from laser_studio.vector.serial_apply import object_bounds


log = get_logger()
_preloaded = False                   # preloading already started (once per launch)
SETTINGS_KEY = "generators/settings/{key}"
LAST_KEY = "generators/last"
GEOMETRY_KEY = "generators/geometry"


def _load_settings(key):
    """Saved settings of tool `key` (dict), or None: absent, unreadable or of another format."""
    raw = ui_preferences().get(SETTINGS_KEY.format(key=key))
    if not isinstance(raw, str) or not raw:
        return None
    try:
        settings = json.loads(raw)
    except ValueError:
        log.warning("Réglages enregistrés de l'outil %s illisibles : ignorés", key)
        return None
    return settings if isinstance(settings, dict) else None


class GeneratorsController:
    """`editor`: VectorEditorController (layers, machine, messages, selection, adding objects); `layout`:
    LayoutController (sheet size, nesting); `forms`: EditorForms. State of the interface read at each use:
    `image_frame()` (x, y, width, height) in mm of the image to engrave, to fit the puzzle, or None; `busy()`:
    wait cursor during a long computation; `job_offset()` / `set_job_offset(x, y)`: "Position du job" (job
    position) (keychain, coaster).
    """

    def __init__(self, editor, layout, forms, image_frame=lambda: None, busy=nullcontext,
                 job_offset=None, set_job_offset=None):
        self.editor = editor
        self.layers = editor.layers
        self.machine = editor.machine
        self.dialogs = editor.dialogs
        self.layout = layout
        self.forms = forms
        self._image_frame = image_frame
        self._job_offset = job_offset        # () -> (X, Y) of "Position du job" (job position), in mm
        self._set_job_offset = set_job_offset  # (X, Y) -> changes "Position du job" (job position)
        self._busy = busy
        self.settings = {}                   # last settings of each tool, by key (read on first request)
        self.jig_settings = None
        last = ui_preferences().get(LAST_KEY)
        self.last_generator = last if isinstance(last, str) and last else None   # tool displayed at closing

    def commands(self):
        """Commands of the tab (VectorEditorTab.command) handled by this controller.

        Returns:
            Functions by command name.
        """
        return {"generators": self.open_generators, "jig": self.open_jig_generator,
                **{kind: (lambda kind=kind: self.open_generators(kind))
                   for kind in (tool.key for tool in tool_plugins())}}

    def preload(self):
        """Launch, in a separate thread, the work the tools do in advance (ToolPlugin.preload: library thumbnails),
        only once per application launch. An error is noted in the log: the tool will redo it at opening. Return
        the launched thread, or None.

        Returns:
            The thread started, or None.
        """
        global _preloaded
        if _preloaded:
            return None
        _preloaded = True

        closing = threading.Event()

        def run():
            for tool in tool_plugins():
                if tool.preload is None:
                    continue
                try:
                    for _step in tool.preload() or ():
                        if closing.is_set():
                            return
                except Exception:  # optional preloading: never a stop because of it
                    log.exception("Préchargement de l'outil %s", tool.key)
        # No "daemon" thread: Python would kill it at exit in the middle of a Qt computation (font, path), which
        # aborts the program. We wait for it before QApplication disappears (closing in the first
        # seconds), and Python also waits for it at the end of the interpreter (tests). `closing` stops it after the
        # current step, so that closing does not wait for hundreds of thumbnails.
        thread = threading.Thread(target=run, name="preload-tools")
        thread.start()
        app = QCoreApplication.instance()
        if app is not None:
            app.aboutToQuit.connect(closing.set)
            app.aboutToQuit.connect(thread.join)
        return thread

    def context(self):
        """What the application lends to the tools (plugin_api.ToolContext), with the current state of the
        interface.

        Returns:
            A new tool context.
        """
        return ToolContext(self.editor, self.layout, busy=self._busy, image_frame=self._image_frame,
                           job_offset=self._job_offset, set_job_offset=self._set_job_offset)

    def open_generators(self, kind=None):
        """Generators window, opened on `kind` (the key of a tool; by default the last used); the accepted tool
        makes its parts and adds them to the editor. A tool whose `request` returns None has no page; asked
        directly, it shows its `unavailable` message.

        Args:
            kind: key of a tool, None for the last used.
        """
        if not self.editor.require_layers():
            return
        ctx = self.context()
        requests = {tool.key: tool.request(ctx, self.saved_settings(tool.key)) for tool in tool_plugins()}
        requests = {key: request for key, request in requests.items() if request is not None}
        if kind is not None and kind not in requests:
            tool = tool_plugin(kind)
            if tool is not None and tool.unavailable:
                self.dialogs.info(tr(tool.title), tr(tool.unavailable))
            return
        # First opening: the first generator, not a "getting started" page (library).
        last = self.last_generator if self.last_generator in requests else None
        start = kind or last or next((key for key in requests if not tool_plugin(key).start),
                                     next(iter(requests), None))

        def fresh(key):
            self.settings[key] = None            # settings refused by the tool: replaced at closing
            return tool_plugin(key).request(ctx, None)

        picked = self.forms.generators(start, requests, geometry=ui_preferences().get(GEOMETRY_KEY),
                                       on_close=self._closed, fresh=fresh)
        if picked is None:
            return
        kind, choice = picked
        self.last_generator = kind
        self.remember_settings(kind, choice.settings)
        tool_plugin(kind).build(ctx, choice)

    def saved_settings(self, key):
        """Last settings of tool `key`: those of this session, otherwise the saved ones, otherwise None.

        Args:
            key: key of the tool.

        Returns:
            The settings, or None.
        """
        if key not in self.settings:
            self.settings[key] = _load_settings(key)
        return self.settings[key]

    def remember_settings(self, key, settings):
        """Keep the settings of tool `key` for the next opening, and for the next launch if they can be written as
        JSON (otherwise: this session only).

        Args:
            key: key of the tool.
            settings: settings of the tool, None is ignored.
        """
        if settings is None:
            return
        self.settings[key] = settings
        try:
            ui_preferences().set(SETTINGS_KEY.format(key=key), json.dumps(settings))
        except (TypeError, ValueError):
            log.warning("Réglages de l'outil %s non enregistrables : gardés pour cette session", key)

    def _closed(self, current, page_settings, geometry):
        """Window closed, in whatever way: nothing of what was set is lost."""
        for key, settings in page_settings.items():
            self.remember_settings(key, settings)
        self.last_generator = current
        ui_preferences().set(LAST_KEY, current)
        if geometry:
            ui_preferences().set(GEOMETRY_KEY, geometry)

    def open_jig_generator(self):
        """Placement jig: a plate to cut with one pocket per object (dimensions of the selection, plus a clearance),
        to lay keychains, bottle openers, pens... always at the same place before engraving them. With the same
        columns and spacings as "Dupliquer en série" (duplicate in series), each copy falls into its pocket.
        """
        if not self.editor.require_layers():
            return
        objects = self.editor.selected_objects()
        box = serial_dup.union_bounds([object_bounds(o) for o in objects]) if objects else None
        choice = self.forms.jig(self.layers.layers, (box[2] - box[0]) if box else 0.0,
                                (box[3] - box[1]) if box else 0.0, box is not None,
                                self.machine.bed_w, self.machine.bed_h, self.jig_settings)
        if choice is None:
            return
        self.jig_settings = choice.settings
        try:
            jig = jig_geometry.build_jig(choice.params)
        except jig_geometry.JigError as e:
            self.dialogs.warning(tr("jig.title"), generator_error_text("jig", e, generic_key=f"jig.err.{e.code}"))
            return
        mode = choice.position_mode
        if mode == "around" and box:
            origin_x, origin_y = jig_geometry.plate_origin_around(jig, box[0], box[1])
        elif mode == "beside" and box:
            origin_x, origin_y = box[2] + 10.0, box[1]
        else:
            origin_x, origin_y = choice.position_xy
        new_objects = jig_to_objects(jig, choice.cut_layer, origin_x, origin_y, choice.with_base)
        self.editor.add_objects(new_objects, show=False)
        message = tr("jig.done").format(count=jig.count, pw=f"{jig.pocket_w:.1f}", ph=f"{jig.pocket_h:.1f}",
                                        w=f"{jig.plate_w:.1f}", h=f"{jig.plate_h:.1f}")
        total_w = jig.plate_w * (2 if choice.with_base else 1) + (10.0 if choice.with_base else 0.0)
        if (origin_x < 0 or origin_y < 0 or origin_x + total_w > self.machine.bed_w
                or origin_y + jig.plate_h > self.machine.bed_h):
            message += "\n\n" + tr("jig.out_of_bed").format(bed_w=f"{self.machine.bed_w:.0f}",
                                                           bed_h=f"{self.machine.bed_h:.0f}")
        self.dialogs.info(tr("jig.title"), message)
