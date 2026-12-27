"""Ready made shapes, from the right click: point (drilling mark), screw hole, concentric circles around a circle,
notches on a rectangle. Computation in vector/shape_helpers.py; each action is an undo step and selects what it
creates.

    shapes = ShapeActions(editor)          # editor.shapes
    shapes.add_screw_hole(50.0, 30.0)
"""
from PyQt6.QtCore import QPointF
from PyQt6.QtGui import QPainterPath, QPolygonF

from laser_studio.i18n import tr
from laser_studio.models.vector_objects import ShapeObject
from laser_studio.vector import path_ops, shape_helpers


def _circle(diameter, cx, cy, layer_id):
    return ShapeObject(shape_type="Ellipse", width_mm=diameter, height_mm=diameter, layer_id=layer_id,
                       x_mm=cx - diameter / 2, y_mm=cy - diameter / 2)


class ShapeActions:
    """`editor`: VectorEditorController (layers, document, canvas, dialog boxes)."""

    def __init__(self, editor):
        self.editor = editor
        self._screw = "M3"
        self._rings = (3, 2.0)
        self._notches = (10.0, 3.0)

    def _add(self, objects):
        editor = self.editor
        editor.canvas.push_undo_snapshot()
        for obj in objects:
            editor.document.add(obj)
        editor.canvas.select_objects(objects)
        return objects

    def add_point(self, cx_mm, cy_mm):
        """A point: small circle (shape_helpers.POINT_DIAMETER_MM) on the cutting layer, burnt at once to mark a
        drilling; X makes it a construction point, which only snaps the drawing.

        Args:
            cx_mm: centre X in mm.
            cy_mm: centre Y in mm.

        Returns:
            The circle added, or None without layer.
        """
        if not self.editor.require_layers():
            return None
        layer = self.editor.layers.layer_for_role("cut")
        return self._add([_circle(shape_helpers.POINT_DIAMETER_MM, cx_mm, cy_mm, layer.id)])[0]

    def add_screw_hole(self, cx_mm, cy_mm):
        """Clearance hole of a chosen metric screw (M2 to M8), on the cutting layer.

        Args:
            cx_mm: centre X in mm.
            cy_mm: centre Y in mm.

        Returns:
            The circle added, or None if cancelled or without layer.
        """
        editor = self.editor
        if not editor.require_layers():
            return None
        names = list(shape_helpers.SCREW_HOLES)
        names.remove(self._screw)
        choice = editor.dialogs.choose(tr("vector.screw_hole_title"), tr("vector.screw_hole_text"), [
            (name, f"{name}  (⌀ {shape_helpers.SCREW_HOLES[name]:g} mm)") for name in [self._screw] + names])
        if choice is None:
            return None
        self._screw = choice
        layer = editor.layers.layer_for_role("cut")
        return self._add([_circle(shape_helpers.SCREW_HOLES[choice], cx_mm, cy_mm, layer.id)])[0]

    def concentric_selection(self):
        """Concentric circles (or ellipses) around each chosen circle: count and gap entered.

        Returns:
            The objects added, empty if nothing was done.
        """
        editor = self.editor
        circles = [obj for obj in editor.selected_objects() if getattr(obj, "shape_type", None) == "Ellipse"]
        if not circles:
            editor.status.emit(tr("vector.concentric_hint"))
            return []
        values = editor.dialogs.ask_values(tr("vector.concentric"), [
            (tr("vector.concentric_count"), self._rings[0], 1, 100, 0),
            (tr("vector.concentric_gap"), self._rings[1], -500.0, 500.0, 2)])
        if values is None or not values[1]:
            return []
        self._rings = (int(values[0]), values[1])
        created = []
        for obj in circles:
            box = obj.world_path().boundingRect()
            cx, cy = box.center().x(), box.center().y()
            for w, h in shape_helpers.concentric_sizes(obj.width_mm, obj.height_mm, *self._rings):
                ring = ShapeObject(shape_type="Ellipse", width_mm=w, height_mm=h, layer_id=obj.layer_id,
                                   rotation_deg=obj.rotation_deg)
                ring.x_mm, ring.y_mm = cx, cy
                shift = ring.world_path().boundingRect().center()      # recenters, rotation included
                ring.x_mm += cx - shift.x()
                ring.y_mm += cy - shift.y()
                created.append(ring)
        return self._add(created) if created else []

    def notch_selection(self):
        """Notches on each chosen rectangle (width of the crenels, depth = thickness of the material): the rectangle
        becomes a crenellated path, at its place.

        Returns:
            The paths created, empty if nothing was done.
        """
        editor = self.editor
        rectangles = [obj for obj in editor.selected_objects() if getattr(obj, "shape_type", None) == "Rectangle"]
        if not rectangles:
            editor.status.emit(tr("vector.notches_hint"))
            return []
        values = editor.dialogs.ask_values(tr("vector.notches"), [
            (tr("vector.notches_width"), self._notches[0], 1.0, 500.0, 2),
            (tr("vector.notches_depth"), self._notches[1], 0.1, 50.0, 2)])
        if values is None:
            return []
        self._notches = tuple(values)
        pairs = []
        for obj in rectangles:
            points = shape_helpers.notched_rectangle(obj.width_mm, obj.height_mm, *self._notches)
            local = QPainterPath()      # same frame as ShapeObject.local_path, re-anchored at bottom left
            local.addPolygon(QPolygonF([QPointF(x, y - obj.height_mm) for x, y in points]))
            local.closeSubpath()
            pairs.append((obj, path_ops.world_path_to_svg_object(obj.world_transform().map(local), obj.layer_id,
                                                                 source_tag="path")))
        editor.canvas.push_undo_snapshot()
        for old, new in pairs:
            editor.document.replace([old], [new])
        created = [new for _old, new in pairs]
        editor.canvas.select_objects(created)
        return created
