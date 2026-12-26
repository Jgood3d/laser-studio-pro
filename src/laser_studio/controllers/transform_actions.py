"""Numeric transformations of the selection: "Transformer…" (transform) window (Ctrl+Shift+M: move, scale, rotation,
skew, in several copies) and scaling from a measure (Measure tool); typed guides (position and angle).
Computation in vector/group_transform.py and vector/guide_lines.py; each transformation is an undo step.

    transforms = TransformActions(editor)        # editor.transforms
    transforms.transform_dialog()
"""
from laser_studio.i18n import tr
from laser_studio.models.vector_document import clone_object
from laser_studio.vector import group_transform, guide_lines


class TransformActions:
    """`editor`: VectorEditorController (transformable selection, document, canvas, dialog boxes)."""

    def __init__(self, editor):
        self.editor = editor
        self._last = [0.0, 0.0, 100.0, 0.0, 0.0, 0]    # last values of "Transformer…" (transform)

    def apply(self, objects, dx, dy, scale_pct, angle_deg, skew_deg):
        """`objects` scaled, skewed and rotated around their centre, then moved. Return the resulting objects (a
        skew turns objects into paths).

        Args:
            objects: objects to transform.
            dx: move along X in mm.
            dy: move along Y in mm.
            scale_pct: scale in percent.
            angle_deg: rotation in degrees.
            skew_deg: horizontal skew in degrees.

        Returns:
            The resulting objects.
        """
        center = group_transform.group_center(objects)
        if scale_pct != 100.0:
            factor = scale_pct / 100.0
            group_transform.scale_group(objects, factor, factor, center)
        if skew_deg:
            skewed = [obj for obj in group_transform.skewed_objects(objects, skew_deg, 0.0, center) if obj]
            self.editor.document.replace(objects, skewed)
            objects = skewed
        if angle_deg:
            group_transform.rotate_group(objects, angle_deg, center)
        for obj in objects:
            obj.x_mm += dx
            obj.y_mm += dy
        return objects

    def transform_dialog(self):
        """"Transformer…": the entered values apply to the selection; with copies, each copy receives the
        transformation of the previous one (a row which turns, shrinks…), the original remains.

        Returns:
            The resulting objects, empty if cancelled or without selection.
        """
        editor = self.editor
        objects = editor.transformable()
        if not objects:
            editor.status.emit(tr("vector.no_selection"))
            return []
        values = editor.dialogs.ask_values(tr("vector.transform_title"), [
            (tr("vector.transform_dx"), self._last[0], -5000.0, 5000.0, 2),
            (tr("vector.transform_dy"), self._last[1], -5000.0, 5000.0, 2),
            (tr("vector.transform_scale"), self._last[2], 1.0, 10000.0, 2),
            (tr("vector.transform_angle"), self._last[3], -360.0, 360.0, 2),
            (tr("vector.transform_skew"), self._last[4], -80.0, 80.0, 2),
            (tr("vector.transform_copies"), self._last[5], 0, 500, 0)])
        if values is None:
            return []
        self._last = list(values)
        dx, dy, scale_pct, angle, skew, copies = values
        editor.canvas.push_undo_snapshot()
        if not copies:
            result = self.apply(objects, dx, dy, scale_pct, angle, skew)
        else:
            result, current = [], objects
            for _ in range(int(copies)):
                current = [editor.document.add(clone_object(obj, 0.0)) for obj in current]
                current = self.apply(current, dx, dy, scale_pct, angle, skew)
                result += current
        editor.document.notify_changed(result)
        editor.canvas.select_objects(result)
        return result

    def edit_guide(self, index, x_mm, y_mm):
        """Typed guide: `index` -1 adds one through the clicked point (x, y); otherwise the guide `index` (double
        click on it) is adjusted. Angle 0: horizontal, 90: vertical, in between: tilted.

        Args:
            index: index of the guide, -1 to add one.
            x_mm: clicked X in mm.
            y_mm: clicked Y in mm.
        """
        document = self.editor.document
        x, y, angle = (x_mm, y_mm, 0.0) if index < 0 else guide_lines.as_angle(document.guides[index])
        if index >= 0 and document.guides[index][0] != "a":
            x, y = (x_mm, y) if document.guides[index][0] == "h" else (x, y_mm)
        values = self.editor.dialogs.ask_values(tr("vector.guide_title"), [
            (tr("vector.guide_x"), x, -10000.0, 10000.0, 2), (tr("vector.guide_y"), y, -10000.0, 10000.0, 2),
            (tr("vector.guide_angle"), angle, -180.0, 180.0, 2)])
        if values is not None:
            document.set_guide(index, guide_lines.from_angle(*values))

    def scale_by_measure(self):
        """"Mettre à l'échelle d'après la mesure…" (scale from the measure): the last measure (Measure tool) taken
        on an imported object is worth, in reality, the entered length; the selection is enlarged or reduced
        accordingly, around its centre (a plan at the wrong scale brought back to the right size).

        Returns:
            True if the selection was scaled.
        """
        editor = self.editor
        measured = editor.canvas.measure.last_length
        objects = editor.transformable()
        if not measured or not objects:
            editor.status.emit(tr("vector.scale_measure_hint"))
            return False
        real = editor.dialogs.ask_number(tr("vector.scale_measure"), tr("vector.scale_measure_label").format(
            measured=f"{measured:.2f}"), measured, 0.01, 100000.0, 2)
        if not real or abs(real - measured) < 1e-9:
            return False
        factor = real / measured
        with editor.changing(objects):
            group_transform.scale_group(objects, factor, factor, group_transform.group_center(objects))
        editor.canvas.measure.clear_labels()      # the measure no longer matches the drawing
        return True
