"""Import of a drawing into the vector editor: chosen or dropped SVG or DXF, image (an image object of the canvas,
with its own settings), Stencil Studio export (objects stored into the layers according to their original layer).
The reading is in vector/ (svg_tree_import, dxf, importers), the placement of the drawing done by
VectorEditorController.import_objects.

    importer = VectorImporter(editor)        # editor.importer
    importer.open_dialog()                   # "Import SVG / DXF"
    importer.import_file(path)               # drag and drop
    importer.open_dialog(OPEN)               # "Ouvrir un fichier" (open a file): replaces the drawing
    importer.reload_last()                   # "Recharger le dernier fichier" (reload the last file)
    importer.stencil_objects(path)           # Stencil Studio export, read for the "stencil" tool
"""
import io
import os
from collections import Counter

import numpy as np
from PyQt6.QtCore import QPointF

from laser_studio.core.preferences import ui_preferences
from laser_studio.image.size import content_box, open_grayscale_image
from laser_studio.controllers.file_reload import ImportTrace
from laser_studio.controllers.image_object_actions import remembered_algorithm
from laser_studio.controllers.stencil_import import (
    neutral_plate_strokes, route_objects, route_tree, svg_layer_colors,
)
from laser_studio.gcode.raster_objects import encode_image
from laser_studio.i18n import tr
from laser_studio.image.resolution import focal_to_lmm
from laser_studio.image.size import MM_PER_INCH, natural_size_mm
from laser_studio.models.image_materials import NEUTRAL, project_material_fields
from laser_studio.models.vector_objects import RasterObject
from laser_studio.vector import dxf as dxf_import, placement
from laser_studio.vector.importers import dxf_to_objects
from laser_studio.vector.svg_tree_import import import_svg_tree, svg_tree_counts

# Images opened as canvas image object (the other files: SVG or DXF).
IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".bmp", ".webp", ".tif", ".tiff")
# Imported files kept in the File menu.
MAX_RECENT_FILES = 10
RECENT_FILES_KEY = "recent_imported_files"
# What an import does with the objects already there: ask with every answer, replace them, or keep them (ask where).
ASK, OPEN, ADD = "ask", "open", "add"
# Answers offered by ADD: none removes an object.
ADD_MODES = (placement.ADD, placement.RIGHT, placement.ABOVE)


def _box_size(gray, box):
    """(width, height) in pixels of the part `box` of the image, or of the whole image (None)."""
    return gray.size if box is None else (box[2] - box[0], box[3] - box[1])


class VectorImporter:
    """`editor`: VectorEditorController (layers, machine, dialog boxes, placement, status bar)."""

    def __init__(self, editor):
        self.editor = editor
        # show_recent_files(paths): updates the File menu (set by the window). None: nothing is remembered.
        self.show_recent_files = None
        self._mode = ASK
        self._trace = None          # last imported file and what came from it (file_reload.ImportTrace)
        self._reloading = None      # its objects still on the canvas, while the new version is read

    def open_dialog(self, mode=ASK):
        """Import an SVG or a DXF chosen by the user. The drawing arrives grouped (one object, or one per DXF
        layer): it is handled as one block; right click › Ungroup to separate the paths.

        Args:
            mode: ASK, OPEN or ADD.
        """
        editor = self.editor
        if not editor.require_layers():
            return
        path = editor.dialogs.open_file(tr("vector.import_title"), tr("vector.import_filter"))
        if path:
            self.import_file(path, mode)

    def add_dialog(self):
        """"Ajouter un fichier" (add a file): import next to the objects already there."""
        self.open_dialog(ADD)

    def import_file(self, path, mode=ASK):
        """Import the SVG, DXF or image file `path` (also called by drag and drop and by the recent files menu). Once
        on the canvas, it joins the recent files.

        Args:
            path: path of the file.
            mode: ASK, OPEN (the displayed plate is replaced, after a confirmation) or ADD.
        """
        count = len(self.editor.document.objects)
        if mode == OPEN and count and not self.editor.dialogs.confirm(
                tr("vector.open_file_title"), tr("vector.open_file_question").format(count=count)):
            return
        before = {obj.id for obj in self.editor.document.objects}
        self._mode = mode
        try:
            self._import_file(path)
        finally:
            self._mode = ASK
        if {obj.id for obj in self.editor.document.objects} - before:
            self._add_to_recent_files(path)

    def reload_last(self):
        """"Recharger le dernier fichier" (reload the last file): its current version takes the place of the one on
        the canvas, in a single undo step, keeping what was set there (file_reload). Nothing left of it on the
        displayed plate (deleted, ungrouped, or LSP restarted): it is imported as an added file, with the usual
        question.
        """
        path = self._trace.path if self._trace else next(iter(self._recent_files()), "")
        if not path:
            return
        if not os.path.exists(path):
            self.editor.dialogs.error(tr("vector.import_title"), tr("vector.reload_missing").format(path=path))
            return
        old = self._trace.present(self.editor.document.objects) if self._trace else []
        if not old:
            self.import_file(path)
            return
        if not self.editor.require_layers():
            return
        self._reloading = old
        try:
            if path.lower().endswith(IMAGE_EXTENSIONS):
                self._reload_image(path, old[0])
            else:
                self._import_file(path)
        finally:
            self._reloading = None

    def _reload_image(self, path, obj):
        """New version of an image in the object `obj`: settings, layer and place kept, at the same scale. Margins
        removed at the import are removed again, around the new drawing.

        Args:
            path: path of the image.
            obj: its `RasterObject`.
        """
        editor, trace = self.editor, self._trace
        try:
            gray, dpi = open_grayscale_image(path)
        except Exception as e:
            editor.dialogs.error(tr("image.error_title"), tr("image.load_error").format(error=e))
            return
        height, width = obj.image_arrays()[0].shape
        old = tuple(obj.settings.get("crop") or (0, 0, width, height))
        box = None
        if trace.box is not None and old == tuple(trace.box):
            box = content_box(gray)
        elif obj.settings.get("crop") and gray.size == (width, height):
            box = old                                             # frame drawn by the user
        new = box or (0, 0, *gray.size)
        scale = MM_PER_INCH / natural_size_mm(*gray.size, dpi)[2]
        # Enlargement given on the canvas (or by the reduction to the bed), then shift of the kept part in the page.
        fx = obj.width_mm / max(old[2] - old[0], 1) / trace.mm_per_px
        fy = obj.height_mm / max(old[3] - old[1], 1) / trace.mm_per_px
        corner = obj.world_transform().map(QPointF((new[0] * scale - old[0] * trace.mm_per_px) * fx,
                                                   (new[3] * scale - old[3] * trace.mm_per_px) * fy))
        with editor.changing([obj]):
            obj.set_image(np.asarray(gray, dtype=np.uint8))
            settings = {k: v for k, v in obj.settings.items() if k != "crop"}
            obj.settings = {**settings, "crop": list(box)} if box else settings
            obj.width_mm, obj.height_mm = (new[2] - new[0]) * scale * fx, (new[3] - new[1]) * scale * fy
            obj.x_mm, obj.y_mm = corner.x(), corner.y()
        trimmed = box if trace.box is not None and old == tuple(trace.box) else None
        self._trace = ImportTrace(path, [(0.0, 0.0)], [obj], mm_per_px=scale, box=trimmed)
        editor.status.emit(tr("vector.reloaded").format(name=os.path.basename(path)))

    def _lay(self, path, objects, file_origin=(0.0, 0.0), **image):
        """Lay the objects read in `path` on the canvas: placed among the others according to the mode, or in the
        place of the previous version (reload_last).

        Args:
            path: path of the file.
            objects: objects read.
            file_origin: see `ImportTrace`.
            image: `mm_per_px` and `box` of an image, see `ImportTrace`.

        Returns:
            True if the objects are on the canvas.
        """
        editor = self.editor
        if self._reloading:
            old, document = self._reloading, editor.document
            trace = self._trace.carry_over(old, objects, file_origin)
            leaving = {id(obj) for obj in old}
            rest = [obj for obj in document.objects if id(obj) not in leaving]
            index = sum(1 for obj in document.objects[:document.objects.index(old[0])] if id(obj) not in leaving)
            editor.canvas.push_undo_snapshot()
            document.replace(old, objects)
            document.restore_order(rest[:index] + objects + rest[index:])      # same rank in the list
            self._trace = trace
            editor.status.emit(tr("vector.reloaded").format(name=os.path.basename(path)))
            return True
        raw = [(obj.x_mm, obj.y_mm) for obj in objects]
        choices = {OPEN: (placement.REPLACE,), ADD: ADD_MODES}.get(self._mode, placement.MODES)
        if not editor.import_objects(objects, plates=not image, modes=choices):
            return False
        self._trace = ImportTrace(os.path.abspath(path), raw, objects, file_origin, **image)
        return True

    def _recent_files(self):
        return ui_preferences().get_list(RECENT_FILES_KEY) if self.show_recent_files is not None else []

    def _add_to_recent_files(self, path):
        if self.show_recent_files is None:
            return
        path = os.path.abspath(path)
        recents = [path, *(p for p in self._recent_files() if p != path)]
        ui_preferences().set(RECENT_FILES_KEY, recents[:MAX_RECENT_FILES])
        self.refresh_recent_files()

    def refresh_recent_files(self):
        """Show in the menu the recent imported files still present on disk."""
        if self.show_recent_files is not None:
            self.show_recent_files([p for p in self._recent_files() if os.path.exists(p)])

    def _import_file(self, path):
        editor = self.editor
        if not editor.require_layers():
            return
        if path.lower().endswith(IMAGE_EXTENSIONS):
            self.import_image(path)
            return
        layers = editor.layers
        default_layer = layers.default_svg_layer()
        if path.lower().endswith(".dxf"):
            self._import_dxf(path, default_layer)
            return
        skipped = Counter()
        try:
            # Layers and groups of the file kept; layer of each object according to its color; what is
            # hidden in the file arrives on the "Ignoré" (ignored) layer (vector/svg_tree_import.py).
            objects = import_svg_tree(path, lambda role: layers.layer_for_role(role).id if role
                                      else default_layer.id, editor.machine.bed_h, skipped=skipped)
        except Exception as e:
            editor.dialogs.error(tr("vector.svg_error_title"), tr("vector.svg_error").format(error=e))
            return
        left_out = ", ".join(tr(f"vector.svg_skip.{kind}").format(n=n) for kind, n in sorted(skipped.items()) if n)
        warning = tr("vector.svg_skipped").format(skipped=left_out) if left_out else ""
        if not objects or all(obj.is_ignored() for obj in objects):
            editor.dialogs.info(tr("vector.svg_empty_title"), "\n\n".join(filter(None, (tr("vector.svg_empty"),
                                                                                       warning))))
            return
        if not self._lay(path, objects):
            return
        if self._reloading:
            if warning:
                editor.dialogs.warning(tr("vector.svg_empty_title"), warning)
            return
        counts = svg_tree_counts(objects, layers)
        message = tr("vector.svg_tree_success").format(**counts)
        if counts["hidden"]:
            message += "\n" + tr("vector.svg_tree_hidden").format(**counts)
        editor.dialogs.notify(message)
        if warning:
            # Part of the drawing is missing: a window, not just the status bar.
            editor.dialogs.warning(tr("vector.svg_empty_title"), warning)

    def import_image(self, path):
        """Image `path` as an image object of the canvas: at its original size (according to its resolution, 96 DPI
        by default), reduced to fit on the bed, on the engraving layer, neutral photo settings. If it has blank
        margins, the user chooses to remove them (crop, which stays editable) or to keep the whole page. Return
        the object, or None (unreadable file, or question or placement cancelled).

        Args:
            path: path of the image.

        Returns:
            The image object, or None.
        """
        editor = self.editor
        try:
            gray, dpi = open_grayscale_image(path)
        except Exception as e:
            editor.dialogs.error(tr("image.error_title"), tr("image.load_error").format(error=e))
            return None
        box = content_box(gray)
        if box is not None:
            answer = self._ask_margins(gray, dpi, box)
            if answer is None:
                return None
            box = box if answer == "trim" else None
        obj, used_dpi, shrunk = self._image_object(gray, dpi, os.path.basename(path), box,
                                                 editor.sheet.room(editor.machine))
        w_mm, h_mm = obj.width_mm, obj.height_mm
        if not self._lay(path, [obj], mm_per_px=MM_PER_INCH / used_dpi, box=box):
            return None
        # Status bar: file name, original size (and whether it was reduced to the bed).
        if shrunk:
            full_w, full_h, _, _ = natural_size_mm(*_box_size(gray, box), dpi)
            size = tr("image.natural_size_fit").format(w=w_mm, h=h_mm, ow=full_w, oh=full_h, dpi=used_dpi)
        else:
            size = tr("image.natural_size").format(w=w_mm, h=h_mm, dpi=used_dpi)
        editor.status.emit(f"{tr('image.loaded').format(path=os.path.basename(path))} — {size}")
        return obj

    def _ask_margins(self, gray, dpi, box):
        """Question on the blank margins of an image, each answer with the size it gives.

        Args:
            gray: whole PIL image.
            dpi: resolution of the file, or None.
            box: part without the margins (image.size.content_box).

        Returns:
            "trim", "keep", or None if cancelled.
        """
        machine, choices = self.editor.machine, []
        for key, kept in (("trim", box), ("keep", None)):
            w_mm, h_mm, _dpi, shrunk = natural_size_mm(*_box_size(gray, kept), dpi, *self.editor.sheet.room(machine))
            label = tr(f"image.margins_{key}").format(w=w_mm, h=h_mm)
            choices.append((key, f"{label} {tr('image.margins_reduced')}" if shrunk else label))
        return self.editor.dialogs.choose(tr("image.margins_title"), tr("image.margins_question"), choices)

    def image_file_object(self, path):
        """Image object of the file `path`, made as import_image but not laid yet (a tool lays it with its parts:
        ToolContext.image_object). None if the file is unreadable (the error is shown).

        Args:
            path: path of the image.

        Returns:
            The image object, or None.
        """
        try:
            gray, dpi = open_grayscale_image(path)
        except Exception as e:
            self.editor.dialogs.error(tr("image.error_title"), tr("image.load_error").format(error=e))
            return None
        return self._image_object(gray, dpi, os.path.basename(path))[0]

    def _image_object(self, gray, dpi, name, box=None, room=None):
        """Image object of a grayscale image (PIL): original size reduced to the bed, engraving layer, last chosen
        algorithm, resolution fitted on the focal, preset offered by the material of the project
        (ImageObjectActions.material). Return (object, dpi, reduced).

        Args:
            gray: PIL image in grayscale.
            dpi: resolution of the file.
            name: name of the object.
            box: part to keep (left, top, right, bottom) in pixels: the saved image stays whole, cropped; None
                for the whole image.
            room: (width, height) in mm where it must fit, None for the bed.

        Returns:
            The tuple (object, dpi used, True if reduced to the bed).
        """
        editor = self.editor
        w_mm, h_mm, used_dpi, shrunk = natural_size_mm(*_box_size(gray, box), dpi,
                                                       *(room or (editor.machine.bed_w, editor.machine.bed_h)))
        fields = project_material_fields(editor.images.material)
        settings = {name: value for name, value in fields.items() if name in NEUTRAL and value != NEUTRAL[name]}
        if box is not None:
            settings["crop"] = list(box)
        obj = RasterObject(image_b64=encode_image(np.asarray(gray, dtype=np.uint8)), width_mm=w_mm,
                           height_mm=h_mm, algo=fields.get("algorithm") or remembered_algorithm(),
                           name=name, settings={"lines_mm": focal_to_lmm(editor.machine.focal), **settings},
                           layer_id=editor.layers.layer_for_role("engrave").id, x_mm=0.0, y_mm=0.0)
        return obj, used_dpi, shrunk

    def paste_image(self, data, center_mm):
        """Ctrl+V of an image copied elsewhere (screenshot, browser…): `data`, its bytes (PNG), becomes an image
        object centred on `center_mm`, without placement question. Return the object, or None.

        Args:
            data: bytes of the image.
            center_mm: (x, y) of the centre in mm.

        Returns:
            The image object, or None.
        """
        editor = self.editor
        try:
            gray, dpi = open_grayscale_image(io.BytesIO(data))
        except Exception as e:
            editor.dialogs.error(tr("image.error_title"), tr("image.load_error").format(error=e))
            return None
        obj, used_dpi, shrunk = self._image_object(gray, dpi, tr("vector.pasted_image"),
                                                 room=editor.sheet.room(editor.machine))
        obj.x_mm = center_mm[0] - obj.width_mm / 2
        obj.y_mm = center_mm[1] - obj.height_mm / 2
        editor.add_objects([obj], select=True)
        if shrunk:
            full_w, full_h, _, _ = natural_size_mm(*gray.size, dpi)
            editor.status.emit(tr("image.natural_size_fit").format(w=obj.width_mm, h=obj.height_mm, ow=full_w,
                                                                   oh=full_h, dpi=used_dpi))
        else:
            editor.status.emit(tr("image.natural_size").format(w=obj.width_mm, h=obj.height_mm, dpi=used_dpi))
        return obj

    def stencil_objects(self, path):
        """SVG or DXF exported by Stencil Studio: (objects, statistics of route_objects), objects stored into the
        layers according to their original layer (LAYER_n layers created if needed), not laid yet. Raises an
        error if the file is unreadable or empty. Used by the Stencil Studio tool
        (plugin_api.stencil_export_objects).

        Args:
            path: SVG or DXF file of Stencil Studio.

        Returns:
            The pair (objects, routing statistics).
        """
        editor = self.editor
        default_layer = editor.layers.default_svg_layer()
        if path.lower().endswith(".dxf"):
            objects = dxf_to_objects(dxf_import.read_dxf(path), default_layer.id)
            route = route_objects
        else:
            # Same reading as "Importer" (import); the export groups (CUT, ENGRAVE…) are kept. The plates
            # are read with a neutral stroke: their color only serves their layer (neutral_plate_strokes).
            neutral = neutral_plate_strokes(path)
            try:
                objects = import_svg_tree(neutral or path, lambda _role: default_layer.id, editor.machine.bed_h)
            finally:
                if neutral:
                    os.remove(neutral)
            route = route_tree
        if not objects:
            raise ValueError(tr("vector.svg_empty"))
        colors = {} if route is route_objects else svg_layer_colors(path)
        return objects, route(objects, editor.layers, default_layer.id, focal=editor.machine.focal, colors=colors)

    def _import_dxf(self, path, default_layer):
        """Import of a DXF (ASCII text): paths grouped by DXF layer, default LSP layer."""
        dialogs = self.editor.dialogs
        try:
            drawing = dxf_import.read_dxf(path)
        except dxf_import.DxfError as e:
            key = f"vector.dxf_err.{e.code}"
            text = tr(key)
            if text == key:
                text = tr("vector.dxf_error").format(error=e)
            else:
                text = text.format(**e.info) if e.info else text
            dialogs.error(tr("vector.dxf_title"), text)
            return
        except Exception as e:
            dialogs.error(tr("vector.dxf_title"), tr("vector.dxf_error").format(error=e))
            return
        skipped = ", ".join(f"{kind} x{count}" for kind, count in sorted(drawing.skipped.items()))
        objects = dxf_to_objects(drawing, default_layer.id)
        if not objects:
            message = tr("vector.dxf_empty")
            if skipped:
                message += "\n\n" + tr("vector.dxf_skipped").format(skipped=skipped)
            dialogs.info(tr("vector.dxf_title"), message)
            return
        if not self._lay(path, objects, drawing.bounds()[:2]) or self._reloading:
            return
        message = tr("vector.dxf_success").format(
            count=len(objects), layer=default_layer.name, unit=dxf_import.units_label(drawing))
        if skipped:
            message += "\n\n" + tr("vector.dxf_skipped").format(skipped=skipped)
        dialogs.notify(message)
