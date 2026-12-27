"""Plates of the vector editor: a drawing larger than the bed is spread over several beds, engraved one after the
other (the calculation is in vector/plates.py, the plates themselves in models/vector_document.py).

- PlatesController: question at import when the drawing overflows, "Répartir sur plusieurs plateaux…", add, remove
  and display a plate;
- PlateQueueController: compute the G-Code of each plate and put them all in the job queue, each waiting for the
  material to be changed.

    plates = PlatesController(editor, busy=busy_cursor, grbl=grbl, job_offset=...)
    editor.plates = plates                      # import_objects(..., plates=True) then asks
"""
from contextlib import nullcontext

from PyQt6.QtCore import QObject, QTimer

from laser_studio.core.debug_log import get_logger
from laser_studio.gcode.rotary import RotaryConfig
from laser_studio.i18n import tr
from laser_studio.models.layer_modes import MODE_CUT
from laser_studio.vector.nesting_apply import object_polygons
from laser_studio.vector.plates import plan_plates
from laser_studio.vector.serial_apply import object_bounds
from laser_studio.vector.serial_duplicate import union_bounds

log = get_logger()
_EPS = 1e-3


class PlatesController:
    """`editor`: VectorEditorController; `busy()`: wait cursor; `grbl`: GrblConfig (rotary axis: no bed limit), or
    None; `job_offset()`: (X, Y) of "Position du job" (job position) in mm, or None.
    """

    def __init__(self, editor, busy=nullcontext, grbl=None, job_offset=None):
        self.editor = editor
        self.document = editor.document
        self.dialogs = editor.dialogs
        self._busy = busy
        self._grbl = grbl
        self._job_offset = job_offset
        self.spread = False                   # the last import was spread (or arranged) by `lay`

    def commands(self):
        """Commands of the tab (VectorEditorTab.command) handled by this controller.

        Returns:
            Functions by command name.
        """
        return {"plates_split": self.split_drawing, "plate_add": self.add_plate}

    def _room(self):
        """(width, height) in mm left on the bed by the job position."""
        machine = self.editor.machine
        x, y = self._job_offset() if self._job_offset is not None else (0.0, 0.0)
        return machine.bed_w - max(0.0, x), machine.bed_h - max(0.0, y)

    def overflows(self, bounds):
        """True if `bounds` leaves the bed (never with a rotary axis, whose Y goes around the object).

        Args:
            bounds: (x0, y0, x1, y1) in mm.

        Returns:
            True if it overflows.
        """
        if self._grbl is not None and RotaryConfig.from_settings(self._grbl).active:
            return False
        width, height = self._room()
        return bounds[0] < -_EPS or bounds[1] < -_EPS or bounds[2] > width + _EPS or bounds[3] > height + _EPS

    def _plan(self, objects, obstacles=()):
        cut = {layer.id for layer in self.editor.layers.layers if layer.mode == MODE_CUT}
        width, height = self._room()
        boxes = [object_bounds(obj) for obj in objects]
        engraved = any(layer not in cut for obj in objects for layer, _path in obj.engraving_parts()) \
            or any(obj.raster_parts() for obj in objects)
        widest = min(width, max((box[2] - box[0] for box in boxes if box), default=0.0))
        margin = self.editor.overscan_margin(widest) if engraved else 0.0
        with self._busy():
            return plan_plates(objects, width, height, is_cut=lambda obj: obj.layer_id in cut, margin_x=margin,
                               obstacles=[poly for obj in obstacles for poly in object_polygons(obj)] or None)

    def _question(self, plan, bounds, shared):
        """Text of the question: size of the drawing, bed, parts and number of plates."""
        machine = self.editor.machine
        key = "plates.question_one" if len(plan.plates) == 1 else "plates.question"
        text = tr(key).format(w=bounds[2] - bounds[0], h=bounds[3] - bounds[1], bed_w=machine.bed_w,
                              bed_h=machine.bed_h, pieces=plan.pieces, plates=len(plan.plates))
        return text + ("\n\n" + tr("plates.question_shared") if shared else "")

    def _say_oversized(self, plan):
        """A part larger than the bed: no plate can hold it, said with its size."""
        if plan.oversized:
            machine = self.editor.machine
            sizes = ", ".join(f"{w:.0f} × {h:.0f} mm" for w, h in plan.oversized[:5])
            self.dialogs.warning(tr("plates.title"), tr("plates.oversized").format(
                count=len(plan.oversized), sizes=sizes, bed_w=machine.bed_w, bed_h=machine.bed_h))

    def propose(self, objects, bounds, existing):
        """Import that overflows the bed: offer to spread its parts over several plates.

        Args:
            objects: imported objects, already placed.
            bounds: their box in mm.
            existing: objects that stay on the current plate; the parts go around them.

        Returns:
            The lists of objects of each plate (the first: the current plate), None to import as is, or False
            if the user gave up.
        """
        if not self.overflows(bounds):
            return None
        plan = self._plan(objects, existing)
        if not plan.plates:
            self._say_oversized(plan)
            return None
        answer = self.dialogs.choose(tr("plates.title"), self._question(plan, bounds, bool(existing)), [
            ("plates", self._spread_label(plan)), ("keep", tr("plates.keep"))])
        if answer is None:
            return False
        log.info("Plateaux : %d pièce(s) sur %d plateau(x), réponse %s", plan.pieces, len(plan.plates), answer)
        return plan.plates if answer == "plates" else None

    @staticmethod
    def _spread_label(plan):
        return tr("plates.arrange") if len(plan.plates) == 1 else tr("plates.spread").format(plates=len(plan.plates))

    def lay(self, plates, show=True):
        """Lay the plates of `propose` (undo step already taken): the first on the current plate, the others after
        it. If nothing fits on the current one, the next is displayed.

        Args:
            plates: lists of objects.
            show: True to show the editor.

        Returns:
            The items added to the displayed plate.
        """
        self.spread = True
        self.document.insert_plates(plates[1:])
        if not plates[0]:
            self.show_plate(self.document.plate + 1)
            items = self.editor.canvas.items.all()
            if show:
                self.editor.show_editor.emit()
        else:
            items = self.editor.add_objects(plates[0], show, snapshot=False)
        if len(plates) > 1:
            self.editor.status.emit(tr("plates.done").format(plates=len(plates)))
        return items

    # -- commands

    def split_drawing(self):
        """"Répartir sur plusieurs plateaux…" (spread over several plates): the parts of the displayed plate."""
        objects = [obj for obj in self.document.closed_objects() if not obj.is_ignored()]
        bounds = union_bounds([object_bounds(obj) for obj in objects]) if objects else None
        if bounds is None:
            self.dialogs.info(tr("plates.title"), tr("nest.no_objects"))
            return
        if not self.overflows(bounds):
            self.dialogs.info(tr("plates.title"), tr("plates.fits"))
            return
        plan = self._plan(objects)
        if not plan.plates:
            self._say_oversized(plan)
            return
        if self.dialogs.choose(tr("plates.title"), self._question(plan, bounds, False),
                               [("plates", self._spread_label(plan))]) is None:
            return
        self._leave_edits()
        ignored = [obj for obj in self.document.closed_objects() if obj.is_ignored()]
        self.editor.canvas.push_undo_snapshot()
        self.document.clear_plate()
        self.lay([ignored + plan.plates[0], *plan.plates[1:]], show=False)

    def _leave_edits(self):
        """Node and sketch editing are left before the objects are replaced."""
        self.editor.canvas.nodes.exit()
        self.editor.canvas.sketch.exit()

    def show_plate(self, index):
        """Display a plate.

        Args:
            index: plate, from 0.
        """
        self._leave_edits()
        self.document.show_plate(index)
        self.editor.properties_changed.emit(None)

    def add_plate(self):
        """New empty plate after the displayed one, then displayed. Undoable."""
        self._leave_edits()
        self.editor.canvas.push_undo_snapshot()
        self.document.insert_plates([[]])
        self.show_plate(self.document.plate + 1)

    def remove_plate(self):
        """Remove the displayed plate, after confirmation if it is not empty. Undoable."""
        document = self.document
        if document.plate_count < 2:
            return
        if document.objects and not self.dialogs.confirm_default_no(tr("plates.remove_title"), tr(
                "plates.remove_question").format(plate=document.plate + 1, count=len(document.objects))):
            return
        self._leave_edits()
        self.editor.canvas.push_undo_snapshot()
        document.remove_plate()
        self.editor.properties_changed.emit(None)


class PlateQueueController(QObject):
    """"Tout mettre en file d'attente" (put all in the queue): each plate is displayed and computed in turn by the
    JobController, with its usual checks and questions; the queue only receives them if all succeeded. Nothing is
    sent to the engraver.

    `plates`: PlatesController; `job`: JobController; `queue`: JobQueueController; `show_queue()`: shows its tab;
    `progress(title, text, count, cancelled)`: progress window (UserDialogs.progress).
    """

    def __init__(self, plates, job, queue, dialogs, show_queue=lambda: None, parent=None):
        super().__init__(parent)
        self.plates = plates
        self.document = plates.document
        self.job = job
        self.queue = queue
        self.dialogs = dialogs
        self._show_queue = show_queue
        self._todo, self._jobs, self._home, self._replace, self._progress = [], [], 0, False, None
        self._waiting = False                 # the G-Code of a plate is being computed
        job.generated.connect(self._on_generated)
        job.failed.connect(lambda _text: self._abort())
        job.stopped.connect(self._abort)

    @property
    def running(self):
        """True while the plates are being computed."""
        return self._progress is not None

    def start(self):
        """Compute every plate that is not empty, then fill the queue."""
        if self.running:
            return
        if self.job.computing and not self.job.automatic:
            self.dialogs.info(tr("plates.title"), tr("plates.busy"))
            return
        todo = [index for index, count in enumerate(self.document.plate_sizes()) if count]
        if not todo:
            self.dialogs.info(tr("plates.title"), tr("nest.no_objects"))
            return
        self._replace = False
        if self.queue.jobs:
            answer = self.dialogs.choose(tr("plates.title"), tr("plates.queue_not_empty").format(
                count=len(self.queue.jobs)), [("replace", tr("plates.queue_replace")),
                                              ("append", tr("plates.queue_append"))])
            if answer is None:
                return
            self._replace = answer == "replace"
        self.job.cancel()
        self._todo, self._jobs, self._home = todo, [], self.document.plate
        self._progress = self.dialogs.progress(tr("plates.title"), tr("plates.computing"), len(todo), self.cancel)
        self._next()

    def cancel(self):
        """"Annuler" (cancel) of the progress window: the queue does not change."""
        if not self.running:
            return
        self._waiting = False
        self.job.cancel()
        self._end()
        self.plates.show_plate(self._home)

    def _next(self):
        if not self.running:
            return
        self._progress.set_value(len(self._jobs))
        if len(self._jobs) == len(self._todo):
            self._finish()
            return
        plate = self._todo[len(self._jobs)]
        self.plates.show_plate(plate)
        if self.job.generate():
            self._waiting = True
            return
        # Problem or question refused: we stay on this plate, where to solve it.
        problem = self.job.problem[0]
        self._end()
        self.dialogs.warning(tr("plates.title"), tr("plates.failed").format(plate=plate + 1) + (
            "\n\n" + problem if problem else ""))

    def _on_generated(self, gcode, *_stats):
        if not self._waiting:
            return
        self._waiting = False
        QTimer.singleShot(0, lambda: self._keep(gcode))   # the JobController first finishes storing this G-Code

    def _keep(self, gcode):
        """G-Code of the displayed plate, checked now: once another plate is displayed, it would look outdated."""
        if not self.running:
            return
        if not self.queue.accepts(gcode):
            self._end()
            return
        self._jobs.append(gcode)
        self._next()

    def _abort(self):
        if not self._waiting:
            return
        self._waiting = False
        plate = self._todo[len(self._jobs)] + 1
        self._end()
        self.dialogs.warning(tr("plates.title"), tr("plates.failed").format(plate=plate))

    def _end(self):
        progress, self._progress = self._progress, None
        progress.close()

    def _finish(self):
        self._end()
        total = self.document.plate_count
        jobs = [(tr("plates.job_name").format(plate=plate + 1, count=total), gcode)
                for plate, gcode in zip(self._todo, self._jobs)]
        self._jobs = []
        self.plates.show_plate(self._home)
        self.queue.add_plates(jobs, replace=self._replace)
        self._show_queue()
        self.dialogs.info(tr("plates.title"), tr("plates.queued").format(count=len(jobs)))
