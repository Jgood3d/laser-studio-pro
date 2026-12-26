"""Retouching of a whole path, from right click > Path (and Ctrl+L): simplify, smooth, reverse the direction, close
the gaps, stroke outline, offset in several copies, outline grown or shrunk from the keyboard (Ctrl+) and
Ctrl+(), stencil bridges. Computation in vector/path_cleanup.py, vector/path_ops.py and vector/boolean_ops.py;
each retouch is an undo step and replaces the retouched object with a path.

    paths = PathActions(editor)                # editor.paths
    paths.simplify_selection()
"""
import time

from PyQt6.QtGui import QPainterPath

from laser_studio.i18n import tr
from laser_studio.models.vector_objects import RasterObject, TextObject
from laser_studio.vector import boolean_ops, image_outline, path_cleanup, path_ops
from laser_studio.vector.nudge import NUDGE_UNDO_WINDOW_S

STROKE_WIDTH_MM = 1.0
STENCIL_BRIDGE_MM = 1.5
# Step of Ctrl+) and Ctrl+(: the contour grows or shrinks by this much at each press.
OUTLINE_STEP_MM = 1.0
# "Découper autour…" (cut around): starting margin (mm) and shape chosen for an image.
CUT_AROUND_MARGIN_MM = 2.0
CUT_SILHOUETTE, CUT_RECTANGLE = "silhouette", "rectangle"


class PathActions:
    """`editor`: VectorEditorController (selection, document, canvas, dialog boxes, status signal)."""

    def __init__(self, editor):
        self.editor = editor
        self._stroke_mm = STROKE_WIDTH_MM
        self._gap_mm = path_cleanup.CLOSE_GAP_MM
        self._offset = (2.0, 1)
        self._bridge_mm = STENCIL_BRIDGE_MM
        self._cut_margin = CUT_AROUND_MARGIN_MM
        self._cut_shape = CUT_SILHOUETTE
        self._last_outline_time = -1e9        # close presses on Ctrl+): a single undo step

    def _targets(self):
        return [obj for obj in self.editor.selected_objects() if path_ops.can_retouch(obj)]

    def _replace(self, pairs):
        """Replace each object with its retouched path at its rank in the stack, in one undo step, and select the
        paths."""
        pairs = [(old, new) for old, new in pairs if new is not None]
        if not pairs:
            return []
        self.editor.canvas.push_undo_snapshot()
        for old, new in pairs:
            self.editor.document.replace_in_place(old, new)
        created = [new for _old, new in pairs]
        self.editor.canvas.select_objects(created)
        return created

    def _each_subpath(self, change):
        return self._replace([(obj, path_ops.subpaths_object([change(sub) for sub in path_ops.world_subpaths(obj)],
                                                             obj)) for obj in self._targets()])

    def simplify_selection(self):
        """Fewer nodes, within path_cleanup.SIMPLIFY_MM (Ctrl+L, as in Inkscape; to be repeated).

        Returns:
            The resulting objects, empty if nothing was done.
        """
        return self._each_subpath(path_cleanup.simplify)

    def smooth_selection(self):
        """Smooth the chosen paths.

        Returns:
            The resulting objects, empty if nothing was done.
        """
        return self._each_subpath(path_cleanup.smooth)

    def reverse_selection(self):
        """Reverse the direction of the chosen paths.

        Returns:
            The resulting objects, empty if nothing was done.
        """
        return self._each_subpath(path_cleanup.reverse)

    def close_gaps_selection(self):
        """Join the almost joined ends of the chosen paths (even if they are separate objects, like a DXF imported
        stroke by stroke): a single path, on the layer of the first one. Says how many gaps are closed.

        Returns:
            A list with the new path, empty if nothing was done.
        """
        objects = self._targets()
        if not objects:
            return []
        gap = self.editor.dialogs.ask_number(tr("vector.close_gaps"), tr("vector.close_gaps_label"),
                                             self._gap_mm, 0.01, 50.0, 2)
        if gap is None:
            return []
        self._gap_mm = gap
        subpaths = [sub for obj in objects for sub in path_ops.world_subpaths(obj)]
        joined, fixed = path_cleanup.close_gaps(subpaths, gap)
        if not fixed:
            self.editor.status.emit(tr("vector.close_gaps_none"))
            return []
        new = path_ops.subpaths_object(joined, objects[0])
        self.editor.canvas.push_undo_snapshot()
        self.editor.document.replace(objects, [new])
        self.editor.canvas.select_objects([new])
        self.editor.status.emit(tr("vector.close_gaps_done").format(count=fixed))
        return [new]

    def stroke_outline_selection(self):
        """"Contour du trait" (stroke outline): a stroke (open or closed) becomes the surface of its width.

        Returns:
            The resulting objects, empty if nothing was done.
        """
        objects = self._targets()
        if not objects:
            return []
        width = self.editor.dialogs.ask_number(tr("vector.stroke_outline"), tr("vector.stroke_outline_label"),
                                               self._stroke_mm, 0.01, 100.0, 2)
        if not width:
            return []
        self._stroke_mm = width
        return self._replace([(obj, path_ops.stroke_outline(obj, width)) for obj in objects])

    def stencil_bridges_selection(self):
        """"Ponts de pochoir" (stencil bridges): the inside of closed letters (O, A, B…) and of any shape with a
        hole stays linked to the stencil by a bar of material. A text becomes a path; an object without island
        does not change.

        Returns:
            The resulting objects, empty if nothing was done.
        """
        objects = [obj for obj in self.editor.selected_objects() if path_ops.can_offset(obj)]
        if not objects:
            return []
        width = self.editor.dialogs.ask_number(tr("vector.stencil_bridges"), tr("vector.stencil_bridges_label"),
                                               self._bridge_mm, 0.1, 50.0, 2)
        if not width:
            return []
        self._bridge_mm = width
        pairs = []
        for obj in objects:
            bridged = boolean_ops.stencil_bridges(obj.world_path(), width)
            if bridged is not None:
                pairs.append((obj, path_ops.world_path_to_svg_object(bridged, obj.layer_id, source_tag="path")))
        if not pairs:
            self.editor.status.emit(tr("vector.stencil_bridges_none"))
        return self._replace(pairs)

    def offset_selection(self):
        """"Décaler le contour…" (offset the outline): each chosen outline receives `copies` offset outlines, at
        `distance`, 2 × `distance`… (positive: outwards, negative: inwards), on the same layer. The original
        remains; a single undo step; the new outlines are selected.

        Returns:
            The outlines created, empty if nothing was done.
        """
        objects = [obj for obj in self.editor.selected_objects() if path_ops.can_offset(obj)]
        if not objects:
            self.editor.dialogs.info(tr("vector.selection_title"), tr("vector.offset_nothing"))
            return []
        values = self.editor.dialogs.ask_values(tr("vector.offset_title"), [
            (tr("vector.offset_label"), self._offset[0], -500.0, 500.0, 2),
            (tr("vector.copies_label"), self._offset[1], 1, 50, 0)])
        if values is None or values[0] == 0:
            return []
        distance, copies = values[0], int(values[1])
        self._offset = (distance, copies)
        created = []
        for obj in objects:
            # A text gets a base, like a keychain: a single contour around the letters, holes filled.
            outer = isinstance(obj, TextObject) and distance > 0
            for k in range(1, copies + 1):
                shifted = path_ops.offset_object(obj, distance * k, outer)
                if shifted is not None:
                    created.append(shifted)
        if not created:
            self.editor.dialogs.warning(tr("vector.offset_title"), tr("vector.offset_failed"))
            return []
        self.editor.add_objects(created, select=True)
        return created

    def cut_around_selection(self):
        """"Découper autour…" (cut around): for each chosen object, a closed outline at `marge` mm from its edge, on
        the cutting layer (the object remains, on its layer). A vector object is surrounded by its shape, holes
        filled (like the base of a keychain); an image, by its silhouette or a rectangle with square corners. A
        single undo step; the created outlines are selected.

        Returns:
            The outlines created, empty if nothing was done.
        """
        editor = self.editor
        objects = [obj for obj in editor.selected_objects() if path_ops.can_cut_around(obj)]
        if not objects:
            editor.dialogs.info(tr("vector.selection_title"), tr("vector.cut_around_nothing"))
            return []
        values = editor.dialogs.ask_values(tr("vector.cut_around_title"), [
            (tr("vector.cut_around_label"), self._cut_margin, 0.0, 100.0, 2)])
        if values is None:
            return []
        margin = float(values[0])
        shape = self._cut_shape
        if any(isinstance(obj, RasterObject) for obj in objects):
            choices = [(CUT_SILHOUETTE, tr("vector.cut_around_silhouette")),
                       (CUT_RECTANGLE, tr("vector.cut_around_rectangle"))]
            choices.sort(key=lambda choice: choice[0] != self._cut_shape)        # the last shape first
            shape = editor.dialogs.choose(tr("vector.cut_around_title"), tr("vector.cut_around_shape"), choices)
            if shape is None:
                return []
            self._cut_shape = shape
        self._cut_margin = margin
        cut_layer = editor.layers.layer_for_role("cut") if editor.layers.layers else None
        created, no_subject = [], False
        for obj in objects:
            path, found = self._surrounding_path(obj, margin, shape)
            no_subject = no_subject or not found
            if path is not None and not path.isEmpty():
                created.append(path_ops.world_path_to_svg_object(
                    path, cut_layer.id if cut_layer is not None else obj.layer_id, source_tag="path"))
        if not created:
            editor.dialogs.warning(tr("vector.cut_around_title"), tr("vector.cut_around_failed"))
            return []
        editor.add_objects(created, select=True)
        if no_subject:
            editor.status.emit(tr("vector.cut_around_no_subject"))
        return created

    @staticmethod
    def _surrounding_path(obj, margin, shape):
        """(world outline at `margin` mm around `obj`, True); for an image with no spotted subject, the rectangle
        and False.

        Args:
            obj: object to surround.
            margin: distance in mm.
            shape: chosen shape for images.

        Returns:
            The pair (outline, False only for a silhouette that was not found).
        """
        if not isinstance(obj, RasterObject):
            return path_ops.offset_path(obj.world_path(), margin, outer=True), True
        silhouette = image_outline.silhouette_local(obj) if shape == CUT_SILHOUETTE else None
        if silhouette is not None:
            return path_ops.offset_path(obj.world_transform().map(silhouette), margin, outer=True), True
        frame = obj.local_path().boundingRect().adjusted(-margin, -margin, margin, margin)       # sharp corners
        rectangle = QPainterPath()
        rectangle.addRect(frame)
        return obj.world_transform().map(rectangle), shape != CUT_SILHOUETTE

    def to_path_selection(self):
        """"Convertir en tracé" (convert to path, Ctrl+Shift+C): each chosen text, shape or sketch becomes a path
        with editable nodes, at the same place (position, rotation, mirrors, layer, name); the holes of the letters
        remain holes. In a group, its objects are converted and the group stays. Paths and images are skipped.
        One undo step.

        Returns:
            The converted objects, empty if nothing was converted.
        """
        self.editor.canvas.nodes.exit()
        self.editor.canvas.sketch.exit()                  # a sketch converted while open would stay edited
        return self._replace([(obj, path_ops.converted_to_path(obj)) for obj in self.editor.selected_objects()])

    def outline_step(self, step):
        """Ctrl+) (`step` > 0) and Ctrl+(: the outline of each chosen object grows or shrinks by `step` mm. The
        first press creates it under the object, like the base of a keychain (`outline_of`: the original object,
        `outline_mm`: the total offset); the next ones, the object or its outline chosen, recompute it from the
        original object, without accumulating roundings. At 0, the outline disappears; a shrink which leaves
        nothing is refused. Presses close together make only one undo step.

        Args:
            step: growth of the outline in mm, negative to shrink.

        Returns:
            The outlines shown.
        """
        editor, document = self.editor, self.editor.document
        pairs, seen = [], set()
        for obj in editor.selected_objects():
            source = document.object_by_id(getattr(obj, "outline_of", None))
            contour = obj if source is not None else None
            if source is None:
                source = obj
                contour = next((o for o in document.objects if getattr(o, "outline_of", None) == obj.id), None)
            if source.id not in seen and path_ops.can_offset(source):
                seen.add(source.id)
                pairs.append((source, contour))
        if not pairs:
            editor.status.emit(tr("vector.offset_nothing"))
            return []
        now = time.monotonic()
        if now - self._last_outline_time > NUDGE_UNDO_WINDOW_S:
            editor.canvas.push_undo_snapshot()
        self._last_outline_time = now
        shown, changed = [], []
        for source, contour in pairs:
            distance = round((contour.outline_mm if contour is not None else 0.0) + step, 6)
            if not distance:
                document.remove(contour)
                shown.append(source)
                continue
            shape = path_ops.offset_object(source, distance, outer=distance > 0)
            if shape is None:
                editor.status.emit(tr("vector.offset_failed"))
                shown.append(contour or source)
                continue
            shape.outline_of, shape.outline_mm = source.id, distance
            if contour is None:
                document.add(shape)
                while document.objects.index(shape) > document.objects.index(source) and document.move([shape], -1):
                    pass                                  # under the object: it stays clickable
                contour = shape
            else:                                         # same object: its name, layer, settings remain
                contour.__dict__.update({name: value for name, value in shape.__dict__.items()
                                         if name not in ("id", "name", "layer_id")})
                changed.append(contour)
            shown.append(contour)
            editor.status.emit(tr("vector.outline_status").format(distance=f"{distance:+g}"))
        document.notify_changed(changed)
        editor.canvas.select_objects(shown)
        return shown
