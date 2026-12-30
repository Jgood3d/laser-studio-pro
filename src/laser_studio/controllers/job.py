"""Engraving job: parameters, checks before generation, generation of the G-Code in a thread, relief engraving,
quick estimate, export and import of the G-Code, test matrix and back and forth pattern.

The G-Code itself is computed by the gcode/ package (without Qt), in the threads of controllers/workers.py. This
controller does not touch widgets: it reads the models it is given, asks its questions through UserDialogs and
publishes its results through signals, which the window displays.

    job = JobController(layers, grbl, machine, placement, document, UserDialogs(window))
    job.generated.connect(job_display.show_generated)
    job.generate()
"""
import dataclasses
import traceback

import numpy as np
from PyQt6.QtCore import QCoreApplication, QEvent, QObject, pyqtSignal

from laser_studio.gcode import MATRIX_CUT, MATRIX_ENGRAVE, MATRIX_RELIEF, bidir_test_gcode, image_origin
from laser_studio.gcode.raster import image_overscan_margin, image_scan_angle
from laser_studio.gcode.scan_frame import scan_margin
from laser_studio.gcode.raster_objects import item_bounds, raster_extent, render_item, swept_row_lengths
from laser_studio.gcode.common import OVERSCAN_FIXED, OVERSCAN_PERCENT, overscan_distance
from laser_studio.gcode.params import JobParams
from laser_studio.gcode.relief import CUT_SILHOUETTE, relief_cut_polygon
from laser_studio.gcode.rotary import RotaryConfig, RotaryError, machine_gcode
from laser_common.gcode.timing import MachineLimits, straight_lines_seconds
from laser_common.grbl.commands import parse_grbl_settings
from laser_studio.gcode.test_matrix import matrix_cell_at
from laser_studio.i18n import tr
from laser_studio.i18n.durations import duration_text
from laser_studio.models.layer_modes import (
    MODE_CUT, MODE_FILL, layer_laser_cmd, layer_overscan_enabled, layer_scan_angle,
)
from laser_studio.models.layers import BASE_LAYER_DEFAULTS
from laser_studio.vector.layer_data import extract_raster_items, extract_vector_layer_data
from laser_studio.gcode import preflight
from laser_studio.gcode.preview import parse_preview_cached
from laser_studio.models.vector_objects import IGNORED_LAYER_ID
from laser_studio.vector import path_checks
from laser_studio.vector.object_order import loose_objects
from laser_studio.vector.path_checks import path_issues, remove_duplicates
from laser_studio.controllers.image_object_actions import remembered_algorithm
from laser_studio.controllers.workers import AdvancedGCodeWorker, PreviewWorker, ReliefGCodeWorker, TestMatrixWorker
from laser_studio.image.gain_test import build_gain_test_array
from laser_studio.core.debug_log import get_logger

log = get_logger()

# Bounds of the engraving speed (mm/min) and power (%) of an image.
ENGRAVE_SPEED_RANGE = (10, 20000)
ENGRAVE_POWER_RANGE = (0, 100)
# Bounds of the cutting of the old SVG mode.
CUT_SPEED_RANGE = (10, 5000)
CUT_POWER_RANGE = (0, 100)
CUT_PASSES_RANGE = (0, 99)




def _same_inputs(a, b):
    """Two computations would give the same G-Code: same settings, same outlines, same images."""
    if a is None or b is None or a[:2] != b[:2] or len(a[2]) != len(b[2]):
        return False
    for one, other in zip(a[2], b[2]):
        one, other = dict(vars(one)), dict(vars(other))
        if not all(np.array_equal(one.pop(name), other.pop(name)) for name in ("gray", "alpha")) or one != other:
            return False
    return True


def _clamp(value, bounds):
    low, high = bounds
    return min(max(int(value), low), high)


def estimate_duration_text(seconds):
    """Duration of the quick estimate (without the margin of accelerations, as its message says), in the same format
    as everywhere: i18n.durations.duration_text.

    Args:
        seconds: duration in seconds.

    Returns:
        The translated text.
    """
    return duration_text(seconds)


class JobController(QObject):
    """Preparation and generation of the job.

    Models: `layers` (LayersModel), `grbl` (GrblConfig), `machine` (MachineConfig), `placement` (JobPlacement:
    position, default lines/mm of the images, path optimization), `document` (VectorDocument: objects of the
    vector editor, images included). `dialogs`: UserDialogs.

    Signals:
    - started(): generation launched (the thread starts);
    - progress(pct);
    - generated(gcode, number_of_lines, average_power, duration): G-Code ready (job, test matrix or back and
      forth pattern);
    - failed(text): the generation failed in the thread;
    - stopped(): computation stopped without result (cancel, or failure of an automatic computation, said in the
      Launch block): the displayed G-Code remains the previous one;
    - settings_changed(): something which changes the G-Code has just changed;
    - reading(bool): an imported G-Code file is being read (True), or no longer is (False: shown by imported, or
      abandoned);
    - imported(gcode, path): imported G-Code file;
    - log(text): line for the console;
    - status(text): message for the status bar;
    - gcode_stale_changed(stale): the generated G-Code no longer matches the settings (a layer, the GRBL
      configuration, the placement or an object of the drawing changed since): to be generated again;
    - relief_cell_applied(speed, power): click on a cell of a relief test matrix: its settings are to be taken
      into the "Gravure en relief" (relief engraving) tab (ReliefController.apply_cell).
    """

    started = pyqtSignal()
    progress = pyqtSignal(int)
    # G-Code as `object` and not `str`: Qt would copy the tens of MB of a photo for each subscriber.
    generated = pyqtSignal(object, int, float, float)
    failed = pyqtSignal(str)
    stopped = pyqtSignal()
    settings_changed = pyqtSignal()
    reading = pyqtSignal(bool)
    imported = pyqtSignal(str, str)
    cleared = pyqtSignal()
    log = pyqtSignal(str)
    status = pyqtSignal(str)
    gcode_stale_changed = pyqtSignal(bool)
    # Problem that prevents computing (translated text, and where to fix it: "prepare", "layers", "grbl" or ""):
    # displayed in the Launch block instead of a window; ("", "") when there is none anymore.
    problem_changed = pyqtSignal(str, str)
    relief_cell_applied = pyqtSignal(int, int)

    # GRBL settings with no effect on the generated G-Code: changing them does not make it stale.
    GCODE_NEUTRAL_GRBL = {"frame_power_pct", "focus_power_pct", "grbl_settings", "countdown_s"}

    def __init__(self, layers, grbl, machine, placement, document, dialogs, *, parent=None):
        super().__init__(parent)
        self.layers = layers
        self.grbl = grbl
        self.machine = machine
        self.placement = placement
        self.document = document
        self.dialogs = dialogs
        # Cutting settings of the old SVG mode (removed): still read and written in projects and
        # material profiles (sp_c / pw_c / pass_c), and by a click on a cutting matrix.
        self.cut_speed = 300
        self.cut_power = 90
        self.cut_passes = 2
        # Last test matrix generated: a click on one of its cells in
        # the 2D preview applies its settings (see apply_matrix_cell).
        self.last_test_matrix_params = None
        self.worker = None
        self.matrix_worker = None
        self.gain_test_worker = None
        self.relief_worker = None
        # G-Code of the last generated job, and whether it no longer matches the settings (is_stale). A matrix, a test
        # pattern or an imported file do not depend on the tracked settings: never marked.
        self._job_gcode = None
        self._stale = False
        # Points to report before sending the last generated job (launch_notes): computed at generation
        # (_pending_notes), taken over by the job when it is ready (_set_job_gcode).
        self._pending_notes = []
        self._launch_notes = []
        self.problem = ("", "")
        # Computation in progress (drawing or relief): `_ticket` changes at each start and each stop; a result that
        # arrives with an old ticket is dropped. The threads are kept until their end (_ending).
        self.running = ""                        # "", "drawing" or "relief"
        self._ticket = 0
        self._reading = False                     # an imported G-Code is read in a thread
        self._ending = []
        self._changed_meanwhile = False          # a setting changed during the computation of a relief
        # Automatic computation (generate(auto=True)): never a window, and the displayed page does not change.
        self.automatic = False
        self.asking = False                      # the displayed problem is a question of that computation
        self._accepted = {}                      # answers given to the computation's questions, for the session
        self._inputs = None                      # what was used for the last drawing G-Code (_same_inputs)
        self._starting = None                    # same, for the computation in progress
        self._outdated = set()                   # G-Codes replaced while they were stale (is_stale)
        self.imported.connect(self.clear_problem)
        self.cleared.connect(self.clear_problem)
        self.generated.connect(lambda *_result: self._set_job_gcode(None))
        self.imported.connect(lambda *_args: self._set_job_gcode(None))
        for signal in (layers.changed, placement.changed):
            signal.connect(self.mark_stale)
        for signal in (document.object_added, document.object_removed, document.objects_changed,
                       document.objects_reset, document.order_changed):
            # Entering nodes and leaving them without modifying anything does not change the engraving.
            signal.connect(lambda *_args: None if document.unchanged else self.mark_stale())
        # Maximum speed: question before the computation, and estimated duration.
        machine.changed.connect(lambda changes: self.mark_stale() if "max_speed" in changes else None)
        grbl.changed.connect(lambda changes: self.mark_stale() if set(changes) - self.GCODE_NEUTRAL_GRBL else None)

    # -- stale G-Code

    def mark_stale(self, *_args):
        """A job setting has changed: the generated G-Code (if any) is to be generated again, and the displayed
        problem may have disappeared (it comes back at the next computation if still there). A running
        computation of the drawing is now useless: it is stopped.

        Args:
            _args: arguments of the signal, ignored.
        """
        self.clear_problem()
        self._changed_meanwhile = True
        if self.running == "drawing":
            self.cancel()
        if self._job_gcode is not None and not self._stale:
            self._stale = True
            self.gcode_stale_changed.emit(True)
        self.settings_changed.emit()

    def is_stale(self, gcode_text):
        """True if `gcode_text` is a job generated here and the settings changed since: the last one, or an older
        one ("Repeat"). False for an imported or hand edited G-Code, or that of a matrix.

        Args:
            gcode_text: G-Code to check.

        Returns:
            True if it is outdated.
        """
        if self._stale and gcode_text == self._job_gcode:
            return True
        return any(len(gcode_text) == length for length, _hash in self._outdated) \
            and (len(gcode_text), hash(gcode_text)) in self._outdated

    def needs_calculation(self, gcode_text):
        """True if the automatic computation may replace `gcode_text` (the console): nothing yet, or an outdated job
        of the drawing. Never a relief, a matrix, an imported or edited G-Code.

        Args:
            gcode_text: content of the console.

        Returns:
            True if it may be replaced.
        """
        return not gcode_text.strip() or (self._inputs is not None and self.is_stale(gcode_text))

    def _set_job_gcode(self, gcode_text):
        if self._stale and self._job_gcode is not None:
            self._outdated.add((len(self._job_gcode), hash(self._job_gcode)))
        if gcode_text is not None:
            self._outdated.discard((len(gcode_text), hash(gcode_text)))
        self._inputs = None
        self._job_gcode = gcode_text
        self._launch_notes = list(self._pending_notes) if gcode_text is not None else []
        if self._stale:
            self._stale = False
            self.gcode_stale_changed.emit(False)

    def clear(self):
        """"Nouveau" (new) or project opened: no more G-Code of the previous part, not even one still being
        computed.
        """
        self.cancel()
        self._new_ticket()                        # an imported file not yet shown no longer is
        for worker in (self.matrix_worker, self.gain_test_worker, self.relief_worker):
            if worker is not None:
                worker.blockSignals(True)
        # Those already emitted by the thread wait their turn: delivered now, they are erased with the rest.
        QCoreApplication.sendPostedEvents(None, QEvent.Type.MetaCall.value)
        self.last_test_matrix_params = None
        self._set_job_gcode(None)
        self._outdated.clear()
        self.cleared.emit()

    def is_empty(self):
        """True if the drawing has nothing to engrave (the objects of the "Ignored" layer do not count).

        Returns:
            True if there is nothing to engrave.
        """
        return all(o.is_ignored() for o in self.document.closed_objects())

    # -- computation in progress

    @property
    def computing(self):
        """True during any G-Code computation: drawing, relief, matrix or test grid. Nothing is sent to the
        engraver.
        """
        return bool(self.running) or any(
            worker is not None and worker.isRunning() for worker in (self.matrix_worker, self.gain_test_worker))

    def cancel(self):
        """Stop the computation of the drawing or of the relief ("Annuler" (cancel), changed setting, other
        computation): its result is thrown away, the displayed G-Code remains. The thread stops by itself in a
        fraction of a second. Return True if there was a computation to stop.

        Returns:
            True if a computation was stopped.
        """
        self.automatic = False
        if not self.running:
            return False
        worker = self.relief_worker if self.running == "relief" else self.worker
        self.running = ""
        self._new_ticket()
        worker.blockSignals(True)
        worker.requestInterruption()
        self.stopped.emit()
        return True

    def shutdown(self):
        """Application closing: computation stopped, threads waited for (destroyed while running, Qt stops short)."""
        self.cancel()
        for worker in self._ending:
            worker.requestInterruption()
            worker.wait(5000)
        self._ending = []

    def _start(self, worker, kind):
        """Start the thread `worker` ("drawing" or "relief"). Its signals carry the ticket of this computation:
        emitted before a stop and delivered after it, they are ignored.

        Args:
            worker: generation thread.
            kind: "drawing" or "relief".
        """
        # The previous thread (stopped, or just finished) is kept until its real end: Qt crashes if it is destroyed
        # before.
        self._ending = [old for old in self._ending if not old.isFinished()] + [worker]
        ticket = self._new_ticket()
        self.running, self._changed_meanwhile = kind, False
        worker.finished.connect(lambda *result: self._finished(ticket, result))
        worker.progress.connect(lambda pct: self.progress.emit(pct) if ticket == self._ticket else None)
        worker.error.connect(lambda text: self._failed(ticket, text))
        # The window displays the preview from the launch (it fills at the end).
        self.started.emit()
        worker.start()

    def _finished(self, ticket, result):
        if ticket != self._ticket:
            return
        kind, self.running = self.running, ""
        self.generated.emit(*result)                     # forgets the tracked G-Code…
        self._set_job_gcode(result[0])                   # … this one is tracked, up to date
        if kind == "drawing":
            self._inputs = self._starting
        if self._changed_meanwhile:
            self.mark_stale()

    def _failed(self, ticket, text):
        if ticket != self._ticket:
            return
        self.running = ""
        if not self.automatic:
            self.failed.emit(text)
            return
        log.error("Calcul automatique : %s", text)
        self.stopped.emit()
        self.report_problem(tr("gen.failed_body").format(error=text.split("\n", 1)[0]))

    # -- engraving settings of an image and of the old SVG cutting

    # The engraving of an image (dithering, color separation) uses the speed
    # and power of the engraving layer (LayersModel.engrave_layer). They
    # are READ in the layer at each use: there is no copy
    # that could diverge from the displayed layer.

    @property
    def engrave_speed(self):
        """Speed (mm/min) of the engraving of an image, integer, brought back within ENGRAVE_SPEED_RANGE."""
        layer = self.layers.engrave_layer()
        speed = layer.speed if layer else BASE_LAYER_DEFAULTS["engrave"][4]
        return _clamp(speed, ENGRAVE_SPEED_RANGE)

    @property
    def engrave_power(self):
        """Power (%) of the engraving of an image, integer, brought back within ENGRAVE_POWER_RANGE."""
        layer = self.layers.engrave_layer()
        power = layer.power if layer else BASE_LAYER_DEFAULTS["engrave"][3]
        return _clamp(power, ENGRAVE_POWER_RANGE)

    @property
    def image_overscan_enabled(self):
        """True if overscan applies to the engraving of an image: enabled in GRBL Configuration AND for the
        engraving layer.
        """
        return layer_overscan_enabled(self.layers.engrave_layer(), self.grbl.overscan_enabled)

    @property
    def image_laser_cmd(self):
        """Laser command ("M4" or "M3") of the engraving of an image: that of the engraving layer, otherwise that of
        GRBL Configuration.
        """
        return layer_laser_cmd(self.layers.engrave_layer(), self.grbl.laser_cmd)

    def set_engrave_settings(self, speed, power):
        """Write the speed (mm/min) and the power (%) of the engraving of an image into the engraving layer (e.g.
        cell of the test matrix, old project without layers). Integer values, brought back within
        ENGRAVE_SPEED_RANGE and ENGRAVE_POWER_RANGE.

        Args:
            speed: speed in mm/min.
            power: power in percent.
        """
        layer = self.layers.engrave_layer()
        if layer is not None:
            self.layers.update(layer.id, speed=_clamp(speed, ENGRAVE_SPEED_RANGE),
                               power=_clamp(power, ENGRAVE_POWER_RANGE))

    def set_cut_settings(self, speed, power, passes):
        """Speed (mm/min), power (%) and passes of the cut of the former SVG mode. Integer values, brought back
        within CUT_SPEED_RANGE, CUT_POWER_RANGE and CUT_PASSES_RANGE.

        Args:
            speed: speed in mm/min.
            power: power in percent.
            passes: number of passes.
        """
        self.cut_speed = _clamp(speed, CUT_SPEED_RANGE)
        self.cut_power = _clamp(power, CUT_POWER_RANGE)
        self.cut_passes = _clamp(passes, CUT_PASSES_RANGE)

    def to_project(self):
        """Engraving and cutting settings in the format of a saved project. Image engraving follows its layer (saved
        with the layers); its values are still written for old versions.

        Returns:
            The settings by key.
        """
        return {"speed_engrave": self.engrave_speed, "power_engrave": self.engrave_power,
                "speed_cut": self.cut_speed, "power_cut": self.cut_power, "passes_cut": self.cut_passes}

    def load_project(self, data):
        """Apply the settings of a project again. Old project without layers: its image engraving speed and power go
        into the engraving layer; with layers, the layers prevail.

        Args:
            data: project dictionary.
        """
        if "layers" not in data:
            self.set_engrave_settings(data.get("speed_engrave", 2000), data.get("power_engrave", 30))
        self.set_cut_settings(data.get("speed_cut", 300), data.get("power_cut", 90), data.get("passes_cut", 2))

    def check_engrave_layer(self):
        """Before engraving an image: if there is no layer in filled engraving mode, the first layer is used, and a
        message says so.
        """
        layer = self.layers.engrave_layer()
        if layer is None or layer.mode != MODE_FILL:
            self.status.emit(tr("vector.no_engrave_layer"))

    # -- parameters

    def overscan_margin(self):
        """Margin on the left (mm) left for overscan in front of an imported drawing or image; 0 if overscan is
        disabled. In percentage mode, that of the fastest engraving layer: the drawing may go to any of them.

        Returns:
            The margin in mm.
        """
        if not self.grbl.overscan_enabled:
            return 0.0
        return self._overscan_at(max([self.engrave_speed] + [
            layer.speed for layer in self.layers.layers if layer.mode == MODE_FILL and layer.enabled]))

    def _overscan_at(self, speed):
        """Overscan (mm) of the GRBL configuration at `speed` (mm/min), whether enabled or not."""
        return overscan_distance(self.overscan_mode_value(), self.grbl.overscan_pct, self.grbl.overscan_dist_mm, speed)

    def image_frame_vector(self):
        """(x, y, width, height) in mm of the image of an old project ("Graver une image" tab) in the coordinates of
        the vector objects (whose origin is that of the job: offset, or centre). Overscan margin included. Used
        to lay it on the canvas at the same place.

        Returns:
            The tuple (x, y, width, height) in mm.
        """
        params = self.build_params()
        ix, iy = image_origin(params)
        vx, vy = params.vector_origin()
        return float(ix - vx), float(iy - vy), float(params.width_mm), float(params.height_mm)

    def machine_limits(self):
        """Limits of the machine to estimate durations (gcode.timing.MachineLimits, as a dictionary): settings read
        with "Lire la config" (read the configuration: $110/$111, $120/$121, $11), otherwise maximum speed and
        acceleration of "Paramètres du graveur" (engraver settings).

        Returns:
            The limits.
        """
        settings = parse_grbl_settings(self.grbl.grbl_settings)
        return MachineLimits.from_grbl_settings(settings, self.machine.max_speed, self.machine.accel).to_dict()

    def overscan_mode_value(self):
        """Overscan mode in a language independent form: the menu labels are translated, the generator compares with
        OVERSCAN_PERCENT.

        Returns:
            `OVERSCAN_PERCENT` or `OVERSCAN_FIXED`.
        """
        return OVERSCAN_PERCENT if self.grbl.overscan_mode == 1 else OVERSCAN_FIXED

    def _overscan_values(self):
        return {
            'enable_overscan': self.grbl.overscan_enabled,
            'overscan_mode': self.overscan_mode_value(),
            'overscan_dist': self.grbl.overscan_dist_mm,
            'overscan_pct': self.grbl.overscan_pct,
            # Return line offset (mm), specific to the machine.
            'scan_offset_mm': self.grbl.scan_offset_mm,
        }

    def build_params(self):
        """Parameters of the G-Code generation (gcode.params.JobParams, see gcode.job.build_job_gcode).

        Returns:
            The job parameters.
        """
        return JobParams(
            **self.placement.geometry(),
            speed_engrave=self.engrave_speed,
            power_engrave=self.engrave_power,
            laser_cmd=self.grbl.laser_cmd,
            s_max=self.grbl.smax,
            # Image engraving: command and overscan of its engraving layer.
            image_laser_cmd=self.image_laser_cmd,
            image_overscan=self.image_overscan_enabled,
            image_air=bool(getattr(self.layers.engrave_layer(), "air", False)),
            image_scan_angle=layer_scan_angle(self.layers.engrave_layer()) if self.layers.engrave_layer() else 0.0,
            algo=remembered_algorithm(),           # image without its own dithering (old project)
            homing=self.grbl.homing_enabled,
            start_gcode=self.grbl.start_gcode,
            end_gcode=self.grbl.end_gcode,
            # Engrave before cutting; inner parts before outer ones (see vector/order.py).
            safe_cut_order=self.grbl.safe_cut_order,
            piece_by_piece=self.grbl.piece_by_piece,
            object_order=self.grbl.object_order,
            merge_edges=self.grbl.merge_edges,
            # Duration estimated as GRBL plans its moves (gcode.timing).
            machine_limits=self.machine_limits(),
            lines_mm=self.placement.lines_mm,
            **self._overscan_values(),
        )

    # -- job generation

    def generate(self, auto=False):
        """Check the job (size, speeds, overscan, confirmations), then launch the generation in a thread. Return
        True if it started.

        `auto`: computation the user did not ask for (controllers/auto_compute.py). It opens no window: a
        question or an error goes into the Launch block (problem_changed), except a question the user already
        answered for the same situation. It starts whatever its duration; drawing unchanged since the last
        computation, the G-Code becomes up to date again without computing anything.

        Args:
            auto: True for a computation the user did not ask for.

        Returns:
            True if it started.
        """
        self.asking = False
        if self.running == "drawing":
            if self.automatic and not auto:              # that computation is already in progress: it becomes requested
                self.automatic = False
                self.started.emit()
            return True
        self.cancel()
        self.automatic = auto
        try:
            return self._generate()
        except Exception as e:
            error_text = f"{e}\n\n{traceback.format_exc()}"
            if auto:
                log.error("Calcul automatique : %s", error_text)
                self.report_problem(tr("gen.failed_body").format(error=e))
                return False
            self.log.emit(f"\n; ERREUR AVANT GÉNÉRATION :\n; {error_text}")
            self.dialogs.error(tr("laser.error"), tr("gen.start_failed").format(error=error_text))
            return False

    def report_problem(self, text, target=""):
        """The computation stops on `text`: in the Launch block (problem_changed), and in the status bar and the log
        (log), so that a trace remains when the block is not displayed.

        Args:
            text: message.
            target: where to act on the problem, empty if nowhere.
        """
        self.problem = (text, target)
        self.log.emit(text)
        self.problem_changed.emit(text, target)

    def clear_problem(self, *_args):
        """Erase the displayed problem, if any, and emit problem_changed.

        Args:
            _args: arguments of the signal, ignored.
        """
        if self.problem[0]:
            self.problem = ("", "")
            self.problem_changed.emit("", "")

    def launch_notes(self, gcode_text):
        """Points to check before sending `gcode_text` (already translated sentences), in addition to those of the
        engraver: those noted at generation (objects on a disabled layer, small inner outlines cut without tab)
        and going beyond the bed. Empty for another G-Code than the last generated job (matrix, imported file,
        hand edited G-Code: its coordinates are not those of the job).

        Args:
            gcode_text: G-Code about to be sent, or None.

        Returns:
            The sentences.
        """
        if gcode_text is None or gcode_text != self._job_gcode:
            return []
        return list(self._launch_notes) + self._bed_notes(gcode_text)

    def _bed_notes(self, gcode_text):
        if RotaryConfig.from_settings(self.grbl).active:
            return []                      # rotary axis: Y goes around the object, no bed limit
        try:
            extent = preflight.segments_extent(parse_preview_cached(gcode_text).burn_segments)
        except Exception:                  # one extra check must never prevent sending the job
            log.warning("Contrôle du plateau : G-Code illisible", exc_info=True)
            return []
        over = preflight.outside_bed(extent, self.machine.bed_w, self.machine.bed_h)
        if not over:
            return []
        sides = ", ".join(f"{tr('laser.side_' + side)} {value:.1f} mm" for side, value in over.items())
        return [tr("laser.check_outside_bed").format(
            sides=sides, bed_w=self.machine.bed_w, bed_h=self.machine.bed_h)]

    def _disabled_layer_names(self, objects):
        """Disabled layers which carry objects of the drawing (in the order of the layers)."""
        used = {layer_id for obj in objects for layer_id, _path in obj.engraving_parts()}
        return [layer.name for layer in self.layers.layers
                if not layer.enabled and layer.id in used and layer.id != IGNORED_LAYER_ID]

    def _generation_notes(self, objects, layers_data):
        """Points to report at launch, noted in the drawing at generation time."""
        notes = []
        by_id = {layer.id: layer for layer in self.layers.layers}
        disabled = {}
        for obj in objects:
            for layer_id, _path in obj.engraving_parts():
                layer = by_id.get(layer_id)
                if layer_id != IGNORED_LAYER_ID and layer is not None and layer_id not in layers_data:
                    disabled[layer.name] = disabled.get(layer.name, 0) + 1
        for name, count in disabled.items():
            notes.append(tr("laser.check_disabled_layer").format(name=name, count=count))
        for data in layers_data.values():
            layer = data["layer"]
            if layer.get("mode") != MODE_CUT or layer.get("tabs"):
                continue
            small = preflight.small_inner_contours(data["polygons"])
            if small:
                notes.append(tr("laser.check_small_inner").format(
                    name=layer["name"], count=len(small), size=preflight.SMALL_INNER_MM))
        return notes

    def _check_vector_paths(self, layers_data):
        """Duplicate or almost closed paths (vector/path_checks.py): the generation stops on a question (remove the
        duplicates, continue as is, or cancel); nothing is asked if all is in order. Return False if the user
        cancels. The removed duplicates are removed from this G-Code only, the drawing is not modified.

        Args:
            layers_data: paths by layer, modified in place when duplicates are removed.

        Returns:
            False if the user cancels.
        """
        issues = path_issues(layers_data)
        if not issues:
            return True
        lines = []
        for issue in issues:
            if issue["duplicates"]:
                lines.append(tr("gen.paths_line_duplicates").format(name=issue["name"], count=issue["duplicates"]))
            if issue["nearly_closed"]:
                lines.append(tr("gen.paths_line_open").format(
                    name=issue["name"], count=issue["nearly_closed"], gap=path_checks.MAX_GAP_MM))
        has_duplicates = any(issue["duplicates"] for issue in issues)
        if self.automatic and tuple(lines) not in self._accepted:
            self.asking = True
            self.report_problem(tr("gen.auto_paths").format(lines="\n".join(lines)))
            return False
        choices = [("remove", tr("gen.paths_remove"))] if has_duplicates else []
        choices.append(("keep", tr("gen.paths_keep")))
        answer = self._accepted[tuple(lines)] if self.automatic else self.dialogs.choose(
            tr("gen.paths_title"), tr("gen.paths_body").format(lines="\n".join(lines)), choices)
        if answer is None:
            return False
        self._accepted[tuple(lines)] = answer
        if answer == "remove":
            removed = remove_duplicates(layers_data)
            log.info("Génération : %d tracé(s) en double retiré(s) du G-Code", removed)
        return True

    def _fits_bed(self, job_w, job_h, tab_dims):
        """True if a job of job_w x job_h mm fits on the bed; otherwise a warning (which names the tab `tab_dims`
        where to set the size) and False.

        Args:
            job_w: width of the job in mm.
            job_h: height of the job in mm.
            tab_dims: name of the tab where the size is set.

        Returns:
            True if it fits.
        """
        bed_w, bed_h = self.machine.bed_w, self.machine.bed_h
        rotary = RotaryConfig.from_settings(self.grbl)
        if rotary.active:
            # Rotary axis: Y goes around the object, the machine travel is not the limit.
            if job_w > bed_w or job_h > rotary.circumference_mm:
                self.dialogs.warning(tr("rotary.too_tall_title"), tr("rotary.too_tall_body").format(
                    job_w=job_w, job_h=job_h, bed_w=bed_w, circumference=rotary.circumference_mm))
                return False
        elif job_w > bed_w or job_h > bed_h:
            self.dialogs.warning(
                tr("gen.too_big_title"),
                tr("gen.too_big_body").format(
                    job_w=job_w, job_h=job_h, bed_w=bed_w, bed_h=bed_h,
                    tab_machine=tr("tab.machine_params"), tab_dims=tab_dims,
                ),
            )
            return False
        return True

    def _generate(self):
        self.clear_problem()
        max_speed_limit = self.machine.max_speed
        speeds_to_check = [(tr("gen.speed_row_engrave"), self.engrave_speed)]
        for layer in self.layers.layers:
            if layer.enabled:
                speeds_to_check.append((tr("gen.speed_row_layer").format(name=layer.name), layer.speed))
        over_limit = [(name, spd) for name, spd in speeds_to_check if spd > max_speed_limit]
        if over_limit:
            details = "\n".join(f"  • {name} : {spd:.0f} mm/min" for name, spd in over_limit)
            question = (max_speed_limit, details)
            if self.automatic:
                if question not in self._accepted:
                    self.asking = True
                    self.report_problem(tr("gen.auto_speed").format(limit=max_speed_limit, details=details), "layers")
                    return False
            elif not self.dialogs.ask_yes_no(
                    tr("gen.speed_limit_title"),
                    tr("gen.speed_limit_body").format(
                        limit=max_speed_limit, details=details, tab_machine=tr("tab.machine_params"),
                    )):
                return False
            self._accepted[question] = True

        # Objects of the "Ignoré" (ignored) layer are neither engraved nor cut: not counted.
        objects = [o for o in self.document.closed_objects() if not o.is_ignored()]
        params = self.build_params()

        # Geometric extraction of the vector layers (text/shapes): done
        # here in the main thread (Qt required), the result is pure
        # text/numbers, with no risk for the thread that will use it.
        vector_layers_data = extract_vector_layer_data(
            objects, self.layers, optimize_path=self.placement.optimize_path, by_object=params.object_order)
        if not self._check_vector_paths(vector_layers_data):
            return False
        self._pending_notes = self._generation_notes(objects, vector_layers_data)
        # Canvas images: each engraved at its place, with its settings.
        raster_items = extract_raster_items(objects, by_object=params.object_order)
        if params.object_order:
            boxes = [(item.object_number, item_bounds(item)) for item in raster_items]
            loose = loose_objects(vector_layers_data,
                                  [(number, ((x0 + x1) / 2, (y0 + y1) / 2)) for number, (x0, y0, x1, y1) in boxes])
            if loose:
                self._pending_notes.append(tr("laser.check_object_order").format(count=len(loose)))
        if not raster_items and not any(data["polygons"] for data in vector_layers_data.values()):
            # An empty G-Code went to "Graver" (engrave) without saying anything: we say why, and stay here.
            disabled = self._disabled_layer_names(objects)
            if disabled:
                self.report_problem(tr("gen.nothing_disabled").format(names=", ".join(disabled)), "layers")
            else:
                self.report_problem(tr("gen.nothing_title") + "\n" + tr("gen.nothing_body"), "prepare")
            return False
        if raster_items:
            self.check_engrave_layer()
            if params.image_overscan_enabled:
                extent = raster_extent(raster_items, params)
                overscan = scan_margin(params.overscan_for(params.speed_engrave), image_scan_angle(params))[0]
                if extent is not None and extent[0] - overscan < 0:
                    self.report_problem(tr("gen.raster_overscan_title") + "\n" + tr("gen.raster_overscan_body").format(
                        overscan=overscan, start=extent[0] - overscan, tab_grbl=tr("tab.grbl_config")), "grbl")
                    return False

        if params.enable_overscan:
            base_x = params.vector_origin()[0]
            for data in vector_layers_data.values():
                layer = data["layer"]
                if layer["mode"] != MODE_FILL or not data["polygons"] or not layer_overscan_enabled(layer, True):
                    continue
                min_x = min(p[0] for poly in data["polygons"] for p in poly)
                # Tilted scan of the layer: overshoot in X of distance x |cos angle|.
                vec_overscan_check = scan_margin(params.overscan_for(layer["speed"]), layer_scan_angle(layer))[0]
                if base_x + min_x - vec_overscan_check < 0:
                    self.report_problem(tr("gen.overscan_vec_title") + "\n" + tr("gen.overscan_vec_body").format(
                        name=layer['name'], overscan=vec_overscan_check,
                        start=base_x + min_x - vec_overscan_check, tab_grbl=tr("tab.grbl_config")), "grbl")
                    return False

        self._starting = (params, vector_layers_data, raster_items)
        if self.automatic and self._stale and _same_inputs(self._inputs, self._starting):
            self._stale = False                          # change undone, or with no effect on the engraving
            self.gcode_stale_changed.emit(False)
            return False
        self.worker = AdvancedGCodeWorker(None, params, vector_layers_data,
                                          layer_colors=self.layers.colors_by_name(), raster_items=raster_items)
        self._start(self.worker, "drawing")
        return True

    # -- relief engraving

    def relief_params(self, settings):
        """Parameters of the G-Code of a relief (gcode.params.JobParams): the placement of the job, the laser
        command, the overscan and the scanning of the engraving layer, but the size, resolution, speed and power
        of `settings` (ReliefSettings).

        Args:
            settings: relief settings.

        Returns:
            The job parameters.
        """
        return dataclasses.replace(
            self.build_params(), width_mm=settings.width_mm, height_mm=settings.height_mm,
            speed_engrave=settings.speed, power_engrave=settings.power, lines_mm=settings.lines_mm, algo="")

    def generate_relief(self, level_map, settings, tab_title, silhouette=None):
        """Check the relief then launch the generation of its G-Code in a thread. `level_map`: map of the layers
        (image.relief.to_levels); `settings`: ReliefSettings; `tab_title`: name of the tab, quoted in the
        messages. `silhouette`: outline of the cut following the silhouette (image.relief.silhouette_outline). As
        for the job: size compared with the bed, speed with the limit of the machine, overscan which must not
        leave the bed. Return True if the generation started.

        Args:
            level_map: map of levels.
            settings: relief settings.
            tab_title: name of the tab.
            silhouette: outline to cut, or None.

        Returns:
            True if the generation started.
        """
        try:
            return self._generate_relief(level_map, settings, tab_title, silhouette)
        except Exception as e:
            error_text = f"{e}\n\n{traceback.format_exc()}"
            self.log.emit(f"\n; ERREUR AVANT GÉNÉRATION :\n; {error_text}")
            self.dialogs.error(tr("laser.error"), tr("gen.start_failed").format(error=error_text))
            return False

    def _generate_relief(self, level_map, settings, tab_title, silhouette=None):
        self._pending_notes = []
        if not self._fits_bed(settings.width_mm, settings.height_mm, tab_title):
            return False
        if settings.speed > self.machine.max_speed and not self.dialogs.ask_yes_no(
                tr("gen.speed_limit_title"),
                tr("gen.speed_limit_body").format(
                    limit=self.machine.max_speed, tab_machine=tr("tab.machine_params"),
                    details=f"  • {tr('gen.speed_row_engrave')} : {settings.speed:.0f} mm/min")):
            return False
        params = self.relief_params(settings)
        if params.image_overscan_enabled:
            # Same check as for an image: the overscan margin must not leave the bed on the left.
            overscan = image_overscan_margin(params)[0]
            start = image_origin(params)[0] - overscan
            if start < 0:
                self.dialogs.error(
                    tr("gen.overscan_title"),
                    tr("gen.overscan_body").format(
                        overscan=overscan, offset=params.offset_x, start=start,
                        tab_dims=tab_title, tab_grbl=tr("tab.grbl_config")))
                return False
        cut = None
        if settings.cut:
            cut = self._relief_cut(settings, params, silhouette)
            if cut is None:
                return False
        self.cancel()
        self.relief_worker = ReliefGCodeWorker(level_map, params, settings.passes_per_level,
                                               layer_colors=self.layers.colors_by_name(), cut=cut,
                                               hatch=settings.hatch)
        self._start(self.relief_worker, "relief")
        return True

    def _relief_cut(self, settings, params, silhouette=None):
        """Cut around the relief (see gcode.relief.relief_gcode): settings of the first cutting layer (speed, power,
        passes, kerf, tabs, lead-in arcs), shape and margin of `settings`. Return None, with a message, if there
        is no cutting layer or if the outline leaves the bed.

        Args:
            settings: relief settings.
            params: job parameters.
            silhouette: outline of the image, or None.

        Returns:
            The cut description, or None.
        """
        layer = self.layers.layer_for_role("cut")
        if layer is None or layer.mode != MODE_CUT:
            self.dialogs.warning(tr("relief.cut_no_layer_title"), tr("relief.cut_no_layer_body"))
            return None
        x0, y0 = image_origin(params)
        if settings.cut_shape == CUT_SILHOUETTE:
            if not silhouette:
                self.dialogs.warning(tr("relief.cut_no_layer_title"), tr("relief.cut_no_silhouette_body"))
                return None
            outline = [(x0 + x, y0 + y) for x, y in silhouette]
        else:
            outline = relief_cut_polygon(settings.cut_shape, x0, y0, params.width_mm, params.height_mm,
                                         settings.cut_margin_mm)
        xs, ys = [p[0] for p in outline], [p[1] for p in outline]
        rotary = RotaryConfig.from_settings(self.grbl)
        bed_w, bed_h = self.machine.bed_w, self.machine.bed_h
        if min(xs) < 0 or max(xs) > bed_w or (not rotary.active and (min(ys) < 0 or max(ys) > bed_h)):
            self.dialogs.warning(tr("relief.cut_outside_title"), tr("relief.cut_outside_body").format(
                x_min=min(xs), x_max=max(xs), y_min=min(ys), y_max=max(ys), bed_w=bed_w, bed_h=bed_h))
            return None
        return {"layer": layer.to_dict(), "shape": settings.cut_shape, "margin": settings.cut_margin_mm,
                "outline": silhouette}

    # -- quick estimate

    def estimate(self):
        """QUICK estimate of the engraving/cutting time, without generating the complete G-Code: useful to adjust
        speed/resolution before launching a full computation (which may take time on a large image). Approximate:
        counts the acceleration at each line of the image, not the G0 moves nor the turns.
        """
        total_seconds = 0.0
        details = []

        # Canvas images: as at generation, each image dithered at its resolution, each line scanned from
        # its first to its last engraved pixel (empty lines skipped), plus the overscan on each side; each
        # line starts and stops (U-turn): acceleration and braking counted.
        linked = extract_raster_items([o for o in self.document.closed_objects() if not o.is_ignored()])
        if linked:
            params = self.build_params()
            angle = image_scan_angle(params)
            t = 0.0
            for item in linked:
                arr, _x, _y, w_mm, _h = render_item(item, params.lines_mm, params.algo, angle)
                overscan = params.overscan_for(self.engrave_speed) if params.image_overscan_enabled else 0.0
                lengths = swept_row_lengths(arr, w_mm) + 2 * overscan
                t += straight_lines_seconds(lengths, self.engrave_speed, self.machine_limits()["accel_x"])
            total_seconds += t
            details.append(tr("gen.raster_count").format(n=len(linked)) + " : " + estimate_duration_text(t))

        # What will be engraved, layer by layer: each object of a plain group on its layer, nothing for an
        # object of the "Ignoré" (ignored) layer.
        parts = [part for o in self.document.closed_objects() for part in o.engraving_parts()]
        for layer in self.layers.layers:
            if not layer.enabled:
                continue
            paths = [path for layer_id, path in parts if layer_id == layer.id]
            if not paths:
                continue
            if layer.mode == MODE_FILL:
                total_area = sum(p.boundingRect().width() * p.boundingRect().height() for p in paths)
                length_est = total_area / max(layer.line_interval, 0.02)
                t = (length_est / max(layer.speed, 1)) * 60.0
            else:
                total_len = sum(p.length() for p in paths)
                t = (total_len / max(layer.speed, 1)) * 60.0 * max(layer.passes, 1)
            total_seconds += t
            details.append(tr("gcode.layer_details").format(name=layer.name, duration=estimate_duration_text(t)))

        if total_seconds == 0.0:
            self.dialogs.info(tr("gcode.estimate_title"), tr("gcode.nothing_to_estimate"))
            return
        self.dialogs.info(
            tr("gcode.estimate_title_full"),
            tr("gcode.estimate_details").format(
                details="\n".join(details), total=estimate_duration_text(total_seconds)),
        )

    # -- export and import

    def export_gcode(self, extension, gcode_text):
        """Save `gcode_text` to a file chosen by the user (extension ".gcode", ".nc"…). Return the path, or "" if
        nothing was saved.

        Args:
            extension: ".gcode", ".nc"….
            gcode_text: G-Code to save.

        Returns:
            The path, or an empty string.
        """
        if not gcode_text.strip():
            self.dialogs.warning(tr("gcode.empty_title"), tr("gcode.empty_export"))
            return ""
        # Rotary axis: the saved file is that of the machine (Y converted).
        try:
            gcode_text = machine_gcode(gcode_text, RotaryConfig.from_settings(self.grbl))
        except RotaryError as error:
            self.dialogs.error(tr("rotary.error_title"), tr("rotary.error_body").format(reason=error))
            return ""
        path = self.dialogs.save_file(
            tr("gcode.export_title").format(extension=extension),
            f"job_laser{extension}",
            tr("gcode.file_filter").format(extension=extension),
        )
        if not path:
            return ""
        if not path.lower().endswith(extension):
            path += extension
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(gcode_text)
        except Exception as e:
            self.dialogs.error(tr("gcode.export_error_title"), tr("gcode.export_error").format(error=e))
            return ""
        self.dialogs.notify(tr("gcode.export_success").format(path=path))
        return path

    def import_gcode(self):
        """Import an existing G-Code file (generated by another tool: LaserGRBL, the kpc29laser/MGL multi-generator,
        a G-Code export of LightBurn, etc.) to display and view it, without going through the internal
        generation. Emits imported(gcode, path) once its preview has been read, in a thread.
        """
        path = self.dialogs.open_file(tr("gcode.import_title"), tr("gcode.import_filter"))
        if not path:
            return
        try:
            with open(path, encoding='utf-8', errors='replace') as f:
                gcode_text = f.read()
        except Exception as e:
            self.dialogs.error(tr("gcode.export_error_title"), tr("gcode.import_error").format(error=e))
            return
        self.cancel()
        # The preview is read in a thread, then the file is shown (imported). A started computation, another import or
        # "Nouveau" (new) in the meantime changes the ticket: this file is then no longer shown.
        ticket = self._new_ticket()
        worker = PreviewWorker(gcode_text, self.layers.colors_by_name())
        self._ending = [old for old in self._ending if not old.isFinished()] + [worker]
        worker.finished.connect(lambda: self._import_read(ticket, gcode_text, path))
        self._reading = True
        self.reading.emit(True)
        worker.start()

    def _import_read(self, ticket, gcode_text, path):
        if ticket == self._ticket:
            self._reading = False
            self.reading.emit(False)
            self.imported.emit(gcode_text, path)

    def _new_ticket(self):
        """New ticket: the results expected until now will be thrown away; a G-Code reading in progress is abandoned
        (reading(False)). Return the ticket.

        Returns:
            The ticket.
        """
        self._ticket += 1
        if self._reading:
            self._reading = False
            self.reading.emit(False)
        return self._ticket

    # -- test patterns

    def generate_bidir_test(self):
        """Generate the calibration pattern of the back and forth offset (see gcode.calibration.bidir_test_gcode)
        with the current speed, power and resolution.
        """
        if self.grbl.overscan_enabled:
            overscan = self._overscan_at(self.engrave_speed)
        else:
            overscan = 0.0
        geometry = self.placement.geometry()
        params = {
            'origin_pos': geometry['origin_pos'],
            'offset_x': geometry['offset_x'],
            'offset_y': geometry['offset_y'],
            'speed_engrave': self.engrave_speed,
            'power_engrave': self.engrave_power,
            's_max': self.grbl.smax,
            'laser_cmd': self.grbl.laser_cmd,
            'homing': self.grbl.homing_enabled,
            'start_gcode': self.grbl.start_gcode,
            'end_gcode': self.grbl.end_gcode,
            'overscan_dist': overscan,
            'line_pitch_mm': 1.0 / max(self.placement.lines_mm, 0.1),
            'machine_limits': self.machine_limits(),
        }
        self.cancel()
        result = bidir_test_gcode(params)
        # The memorized test matrix no longer matches the displayed G-Code.
        self.last_test_matrix_params = None
        self.generated.emit(*result)
        self.dialogs.info(tr("gen.bidir_test_title"), tr("gen.bidir_test_body"))

    def generate_gain_test(self, lines_mm=None, mirror=False):
        """Generate the test grid of dot gain (painted glass, Separation tab): one row per value of "Engraissement
        du point" (dot gain, 0 to 20), one column per tone (0 to 100 %), with the current resolution, speed,
        power and machine. Once engraved, find the row whose cells go regularly from black to light, and set the
        slider to the value written on the left. Return True if the generation started (False: grid larger than
        the bed). `lines_mm`, `mirror`: those of the Separation image (by default, the resolution of the job,
        without mirror).

        Args:
            lines_mm: resolution in lines per mm, None for that of the job.
            mirror: True to mirror the grid.

        Returns:
            True if the generation started.
        """
        lines_mm = self.placement.lines_mm if lines_mm is None else lines_mm
        arr, w_mm, h_mm = build_gain_test_array(lines_mm, mirror=mirror)
        bed_w, bed_h = self.machine.bed_w, self.machine.bed_h
        if w_mm > bed_w or h_mm > bed_h:
            self.dialogs.warning(
                tr("sep.gain_test_title"),
                tr("sep.gain_test_too_big").format(w=w_mm, h=h_mm, bed_w=bed_w, bed_h=bed_h))
            return False
        params = dataclasses.replace(self.build_params(), width_mm=w_mm, height_mm=h_mm, lines_mm=lines_mm,
                                     algo="Floyd-Steinberg")
        self.cancel()
        self.gain_test_worker = AdvancedGCodeWorker(arr, params, None)
        self.gain_test_worker.finished.connect(self._on_gain_test_ready)
        self.gain_test_worker.error.connect(self.failed)
        self.gain_test_worker.start()
        return True

    def _on_gain_test_ready(self, gcode, n_lines, avg_power, seconds):
        header = (
            "; --- TEST DE L'ENGRAISSEMENT DU POINT ---\n"
            "; Lignes de haut en bas : engraissement 0, 5, 10, 15, 20. "
            "Colonnes : 0 % (peinture intacte) a 100 % (verre degage).\n"
            "; Reperez la ligne dont les cases passent regulierement du noir au clair,\n"
            "; puis reglez Engraissement du point sur la valeur ecrite a gauche de cette ligne.\n"
        )
        self.generated.emit(header + gcode, n_lines + header.count("\n"), avg_power, seconds)
        self.dialogs.info(tr("sep.gain_test_title"), tr("sep.gain_test_done"))

    def generate_test_matrix(self, page_params, engraving, image_test=False, build_tile=None, relief=False):
        """Launch the generation of the test matrix.

        page_params: settings of the Test Matrix page (TestMatrixPage.matrix_params). engraving: True for speed x
        power, False for speed x passes. relief: True for speed x power in relief (each cell is a depth
        staircase); takes precedence over `engraving`, and the test from an image does not exist in this mode.
        image_test, build_tile: test from an image, each cell engraving the area build_tile(lines_mm) (None if
        impossible, message shown). Return True if the generation started.

        Args:
            page_params: settings of the Test Matrix page.
            engraving: True for speed and power, False for speed and passes.
            image_test: True to engrave an image in each cell.
            build_tile: gives the image area from the resolution.
            relief: True for the relief test.

        Returns:
            True if the generation started.
        """
        params = dict(page_params)
        if relief:
            mode, engraving, image_test = MATRIX_RELIEF, False, False
        else:
            mode = MATRIX_ENGRAVE if engraving else MATRIX_CUT
        # Language-independent mode: the generator and apply_matrix_cell compare a code.
        params.update({'mode': mode, 's_max': self.grbl.smax, 'machine_limits': self.machine_limits()})
        params.update(self._overscan_values())
        # Test from an image: each cell engraves the chosen area instead of a solid square.
        if engraving and image_test:
            tile = build_tile(params['lines_mm'])
            if tile is None:
                return False
            params['image_tile'] = tile
            params['cell_w'] = tile['w_mm']
            params['cell_h'] = tile['h_mm']
        self.last_test_matrix_params = dict(params)

        self.cancel()
        self.matrix_worker = TestMatrixWorker(params)
        self.matrix_worker.finished.connect(self.generated)
        self.matrix_worker.start()
        return True

    def apply_matrix_cell(self, x_mm, y_mm):
        """Click on the 2D preview: if the displayed G-Code is the last generated test matrix, apply the power and
        speed (or the number of passes) of the clicked cell to the engraving or cutting settings (in relief: to
        those of the "Gravure en relief" (relief engraving) tab, through relief_cell_applied).

        Args:
            x_mm: clicked X in mm.
            y_mm: clicked Y in mm.
        """
        params = self.last_test_matrix_params
        if not params:
            return
        try:
            cell = matrix_cell_at(params, x_mm, y_mm)
            if cell is None:
                return
            speed, value = cell
            if params.get('mode', MATRIX_ENGRAVE) == MATRIX_RELIEF:
                self.relief_cell_applied.emit(speed, value)
                self.log.emit(f">>> Case matrice appliquée : {speed} mm/min, {value}% (relief)")
            elif params.get('mode', MATRIX_ENGRAVE) == MATRIX_ENGRAVE:
                self.set_engrave_settings(speed, value)
                self.log.emit(f">>> Case matrice appliquée : {speed} mm/min, {value}% (gravure)")
            else:
                self.set_cut_settings(speed, round(params.get('single_power', self.cut_power)), value)
                self.log.emit(f">>> Case matrice appliquée : {speed} mm/min, {value} passe(s) (découpe)")
        except Exception:  # a click outside the matrix or a computation error must never crash the app
            log.warning("Clic sur la matrice de test : case non appliquée", exc_info=True)
