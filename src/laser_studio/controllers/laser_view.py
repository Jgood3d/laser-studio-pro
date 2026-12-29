"""Laser view of the vector editor: compute what the machine will do with the drawing and give it to the canvas
(ui/vector_editor/laser_view.py), computed again shortly after each change while the view is shown.

- cutting order and direction, compensated kerf and holding tabs: the same computations as the G-Code
  (gcode/vector.contour_preview, on vector/layer_data.extract_vector_layer_data);
- geometry problems per object (vector/geometry_check.py): off the bed, open path on a fill, duplicate, crossed
  cutting outlines.

    laser = LaserViewController(editor, grbl)      # editor: VectorEditorController; grbl: GrblConfig or None
    laser.set_enabled(True)
"""
from PyQt6.QtCore import QObject, QTimer

from laser_studio.gcode.vector import contour_preview
from laser_studio.i18n import tr
from laser_studio.vector import geometry_check, path_ops
from laser_studio.vector.layer_data import extract_vector_layer_data
from laser_studio.vector.object_order import object_steps

REFRESH_DELAY_MS = 200       # after a burst of changes (drag, typing), a single computation


class LaserViewController(QObject):
    """Computation and display of the laser view of the vector editor."""

    def __init__(self, editor, grbl, parent=None):
        super().__init__(parent)
        self.editor = editor
        self.grbl = grbl
        self.enabled = False
        self.issues = []             # [(object, code)] of the last computation
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(REFRESH_DELAY_MS)
        self._timer.timeout.connect(self.refresh)

    @property
    def view(self):
        """Laser view of the canvas of the editor."""
        return self.editor.canvas.laser_view

    def set_enabled(self, on):
        """"Vue laser" (laser view) box of the tab.

        Args:
            on: state of the box.
        """
        self.enabled = bool(on)
        if self.enabled:
            self.refresh()
        else:
            self._timer.stop()
            self.view.clear()

    def schedule(self, *_args):
        """The drawing, a layer or the bed changed: computation again soon (if the view is shown).

        Args:
            _args: arguments of the signal, ignored.
        """
        if self.enabled:
            self._timer.start()

    def _entries(self, objects):
        layers = self.editor.layers
        entries = []
        for obj in objects:
            layer = layers.get(obj.layer_id)
            try:
                polylines = [[(p.x(), p.y()) for p in line] for line in path_ops.path_to_polylines(obj.world_path())]
            except Exception:   # object without path (image without frame): nothing to check
                polylines = []
            points = [p for line in polylines for p in line]
            box = (min(x for x, _y in points), min(y for _x, y in points),
                   max(x for x, _y in points), max(y for _x, y in points)) if points else None
            entries.append({"mode": layer.mode if layer is not None else None, "polylines": polylines, "box": box})
        return entries

    def refresh(self):
        """Compute and redraw the laser view; say how many problems it shows."""
        if not self.enabled:
            return
        editor = self.editor
        # A hidden object is engraved anyway (hiding only affects the display); an ignored or construction object
        # is not.
        objects = [obj for obj in editor.document.closed_objects() if not (obj.is_ignored() or obj.is_construction())]
        by_object = getattr(self.grbl, "object_order", False)
        layers_data = extract_vector_layer_data(objects, editor.layers, by_object=by_object)
        steps = [step.layers_data for step in object_steps(layers_data)] if by_object else [layers_data]
        preview = [entry for step in steps for entry in contour_preview(
            step, safe_cut_order=getattr(self.grbl, "safe_cut_order", True),
            merge_edges=getattr(self.grbl, "merge_edges", False) and not by_object)]
        paths = [path for _layer, layer_paths in preview for path in layer_paths]
        found = geometry_check.object_issues(self._entries(objects), editor.machine.bed_w, editor.machine.bed_h,
                                             spot=editor.machine.focal)
        self.issues = [(objects[i], code) for i, code in found]
        self.view.show(paths, [(obj.world_path(), code) for obj, code in self.issues])
        editor.status.emit(tr("check.summary").format(count=len(self.issues)) if self.issues
                           else tr("check.none"))
