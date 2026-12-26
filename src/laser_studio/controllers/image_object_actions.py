"""Actions on a canvas image (RasterObject): the same settings and buttons as the "Graver une image" (engrave an
image) tab, but specific to each image. Each action is one undo step of the canvas; a dragged slider makes only
one.

    images = ImageObjectActions(editor)            # editor.images
    images.set_properties(brightness=20)           # names of models/image_settings.ImageSettings
    images.mirror("h"); images.crop((10, 0, 200, 150)); images.reset()
"""
from PIL import Image
from PyQt6.QtCore import QPointF

from laser_studio.core.preferences import ui_preferences
from laser_studio.i18n import tr
from laser_studio.image.dithering import ALGORITHMS, comparison_thumbnails, is_binary
from laser_studio.models.image_materials import project_material_fields
from laser_studio.models.image_settings import DEFAULT_ALGORITHM, ImageSettings, processing_params
from laser_studio.models.vector_objects import GroupObject, RasterObject

# Clé de UIConfig : dernier algorithme de tramage choisi par l'utilisateur.
ALGORITHM_SETTING = "image_algorithm"

# Réglages d'une image : ceux de ImageSettings, plus sa résolution propre (0 : celle du job).
DEFAULTS = {name: default for name, (_cast, default) in ImageSettings.FIELDS.items()}
EXTRA_FIELDS = {"lines_mm": 0.0}
# Nom de l'image reprise d'un ancien projet (onglet « Graver une image »).
LEGACY_IMAGE_NAME = "Image"
# Gardés par « Réinitialiser » : le cadre et la résolution ne sont pas des réglages photo.
KEPT_BY_RESET = ("crop", "lines_mm")


def remembered_algorithm():
    """Last dithering algorithm chosen by the user (list or comparison), if it still exists; otherwise the default
    one. It is that of the images imported or made by a tool.

    Returns:
        The name of the algorithm.
    """
    algorithm = ui_preferences().get(ALGORITHM_SETTING, "")
    return algorithm if algorithm in ALGORITHMS else DEFAULT_ALGORITHM


def legacy_image_object(gray, frame, values, lines_mm, layer_id, encoded=None):
    """Image of the former "Graver une image" (engrave an image) tab of a project (uint8 array) as a canvas object:
    at its frame `frame` (x, y, width, height in mm, canvas coordinates), with its settings `values`
    (ImageSettings: to_dict), its resolution `lines_mm`, on the layer `layer_id`. Its mirrors become those of the
    object. `encoded`: encode_image(gray) already done (in a separate thread).

    Args:
        gray: grayscale image as a uint8 array.
        frame: (x, y, width, height) in mm.
        values: settings of the image.
        lines_mm: resolution in lines per mm.
        layer_id: identifier of the layer.
        encoded: image already encoded, or None.

    Returns:
        The image object.
    """
    from laser_studio.gcode.raster_objects import encode_image   # import ici : comme RasterObject.set_image
    x, y, width, height = frame
    settings = {k: v for k, v in values.items()
                if k in DEFAULTS and k not in ("algorithm", "mirror_h", "mirror_v") and v != DEFAULTS[k]}
    if lines_mm:
        settings["lines_mm"] = float(lines_mm)
    obj = RasterObject(image_b64=encoded or encode_image(gray), width_mm=width, height_mm=height,
                       algo=values.get("algorithm") or DEFAULT_ALGORITHM, name=LEGACY_IMAGE_NAME,
                       settings=settings, layer_id=layer_id, x_mm=x, y_mm=y,
                       mirror_h=bool(values.get("mirror_h")), mirror_v=bool(values.get("mirror_v")))
    box = obj.world_path().boundingRect()            # un miroir retourne l'objet autour de son origine
    obj.x_mm += x - box.x()
    obj.y_mm += y - box.y()
    return obj


class ImageObjectActions:
    """`editor`: VectorEditorController (document, canvas, selection, undo steps)."""

    def __init__(self, editor):
        self.editor = editor
        self.material = ""          # préréglage proposé par le matériau du projet (follow_material)

    def selected(self):
        """The image selected alone, or None.

        Returns:
            The image object, or None.
        """
        objects = self.editor.selected_objects()
        return objects[0] if len(objects) == 1 and isinstance(objects[0], RasterObject) else None

    def _image_or_only_one(self):
        """The selected image, otherwise the only image of the drawing; None if there is none (or several, none
        chosen).

        Returns:
            The image object, or None.
        """
        image = self.selected()
        if image is None:
            images = [obj for obj in self.editor.document.objects if isinstance(obj, RasterObject)]
            image = images[0] if len(images) == 1 else None
        return image

    def frame(self):
        """(x, y, width, height) in mm, on the canvas, of the selected image, otherwise of the only image of the
        drawing; None if there is none (or several, none chosen). Used to fit the puzzle on the image.

        Returns:
            The tuple (x, y, width, height) in mm, or None.
        """
        image = self._image_or_only_one()
        if image is None:
            return None
        box = image.world_path().boundingRect()
        return box.x(), box.y(), box.width(), box.height()

    def picture(self, max_px=1024):
        """Copy of the image of `frame()`, laid as on the canvas (rotated, mirrored) in this frame: the top of the
        QImage is the top of the frame, at most `max_px` px per side, transparent outside the image (mask,
        corners of a rotated image). Stored pixels, without the photo settings. None if there is no image.

        Args:
            max_px: maximum size per side in pixels.

        Returns:
            The `QImage`, or None.
        """
        image = self._image_or_only_one()
        if image is None:
            return None
        # Importés ici : numpy et QtGui ne servent qu'à cette copie (outil puzzle, aperçu sur l'image)
        import numpy as np
        from PyQt6.QtCore import Qt
        from PyQt6.QtGui import QImage, QPainter, QTransform
        gray, alpha = image.cropped_arrays()
        rows, cols = gray.shape
        bgra = np.ascontiguousarray(np.dstack([gray, gray, gray, alpha]).astype(np.uint8))
        source = QImage(bgra.data, cols, rows, 4 * cols, QImage.Format.Format_ARGB32).copy()
        box = image.world_path().boundingRect()
        # px par mm : au plus max_px sur le grand côté, jamais plus fin que l'image enregistrée
        k = min(max_px / max(box.width(), box.height(), 1e-6), cols / max(image.width_mm, 1e-6))
        out = QImage(max(1, round(box.width() * k)), max(1, round(box.height() * k)),
                     QImage.Format.Format_ARGB32_Premultiplied)
        out.fill(Qt.GlobalColor.transparent)
        to_world = QTransform(image.width_mm / cols, 0, 0, image.height_mm / rows, 0, -image.height_mm) \
            * image.world_transform()
        to_out = QTransform(k, 0, 0, -k, -box.left() * k, box.bottom() * k)     # Y du canevas vers le haut
        painter = QPainter(out)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.setTransform(to_world * to_out)
        painter.drawImage(0, 0, source)
        painter.end()
        return out

    @staticmethod
    def values(obj):
        """Settings of `obj` with the names of ImageSettings (plus `lines_mm`), default values included.

        Args:
            obj: image object.

        Returns:
            Values by setting name.
        """
        values = {**DEFAULTS, **EXTRA_FIELDS,
                  **{k: v for k, v in obj.settings.items() if k in DEFAULTS or k in EXTRA_FIELDS}}
        values.update(algorithm=obj.algo or remembered_algorithm(), mirror_h=bool(obj.mirror_h),
                      mirror_v=bool(obj.mirror_v))
        return values

    def set_properties(self, **values):
        """Settings of the selected image, entered in the properties panel (names of ImageSettings; `algorithm` is
        its dithering, the mirrors those of the object). Return the modified image, or None.

        Args:
            values: settings to change, by name.

        Returns:
            The modified image, or None.
        """
        obj = self.selected()
        if obj is None:
            return None
        current = self.values(obj)
        changes = {k: v for k, v in values.items() if k in current and current[k] != v}
        if not changes:
            return None
        self.editor.undo_step(obj, changes)
        self._apply(obj, changes)
        self.editor.document.notify_changed([obj])
        if changes.get("as_is"):
            self.warn_if_not_binary(obj)
        return obj

    def warn_if_not_binary(self, obj):
        """An image to engrave as is ("already dithered") that is not black and white: it will be thresholded, which
        the status bar says.

        Args:
            obj: image object.
        """
        gray, _alpha = obj.cropped_arrays()
        if not is_binary(Image.fromarray(gray)):
            self.editor.status.emit(tr("image.as_is_not_binary"))

    def _apply(self, obj, changes):
        settings = dict(obj.settings)
        for key, value in changes.items():
            if key == "algorithm":
                obj.algo = value
            elif key in ("mirror_h", "mirror_v"):
                self._flip(obj, key, bool(value))
            elif value == {**DEFAULTS, **EXTRA_FIELDS}[key]:
                settings.pop(key, None)                  # valeur neutre : rien d'enregistré
            else:
                settings[key] = value
        obj.settings = settings

    @staticmethod
    def _flip(obj, attribute, value):
        """Mirror the object, in place: its frame does not move on the bed."""
        before = obj.world_path().boundingRect().center()
        setattr(obj, attribute, value)
        after = obj.world_path().boundingRect().center()
        obj.x_mm += before.x() - after.x()
        obj.y_mm += before.y() - after.y()

    def mirror(self, axis):
        """Buttons "Miroir horizontal" (horizontal mirror, `axis` "h") and "Miroir vertical" (vertical mirror, "v").

        Args:
            axis: "h" or "v".
        """
        obj = self.selected()
        if obj is None:
            return
        key = f"mirror_{axis}"
        with self.editor.changing([obj]):
            self._flip(obj, key, not getattr(obj, key))

    def rotate(self, clockwise):
        """Rotate left / right by a quarter turn, in place.

        Args:
            clockwise: True to turn clockwise.
        """
        obj = self.selected()
        if obj is None:
            return
        with self.editor.changing([obj]):
            before = obj.world_path().boundingRect().center()
            obj.rotation_deg = (obj.rotation_deg + (-90.0 if clockwise else 90.0)) % 360.0
            after = obj.world_path().boundingRect().center()
            obj.x_mm += before.x() - after.x()
            obj.y_mm += before.y() - after.y()

    def reset(self):
        """"Réinitialiser" (reset): default photo settings, material and mirrors; the dithering, the frame and the
        resolution remain.
        """
        obj = self.selected()
        if obj is None:
            return
        kept = {k: v for k, v in obj.settings.items() if k in KEPT_BY_RESET}
        if kept == obj.settings and not obj.mirror_h and not obj.mirror_v:
            return
        with self.editor.changing([obj]):
            obj.settings = kept
            for key in ("mirror_h", "mirror_v"):
                self._flip(obj, key, False)

    # -- matériau du projet : le profil matériau choisi propose un préréglage d'image (controllers/materials.py)

    def _rasters(self, objects=None):
        """All the images of the drawing, those of the groups included."""
        for obj in self.editor.document.objects if objects is None else objects:
            if isinstance(obj, RasterObject):
                yield obj
            elif isinstance(obj, GroupObject):
                yield from self._rasters(obj.children)

    def follows_material(self, obj, key):
        """True if the image `obj` has not been adjusted by hand since the material `key` was given to it: its
        material settings are exactly those of `key` (or the neutral ones).

        Args:
            obj: image object.
            key: key of the preset, empty for none.

        Returns:
            True if it was not adjusted by hand.
        """
        values = self.values(obj)
        return all(values[name] == value for name, value in project_material_fields(key).items())

    def follow_material(self, key, retune=True):
        """The material of the project now offers the preset `key` ("": none), given to imported images. `retune`:
        choice of the user, the images never retouched go from the old preset to this one; otherwise (project
        opened, machine profile), the preset is only remembered. Return the changed images.

        Args:
            key: key of the preset, empty for none.
            retune: False to only remember it.

        Returns:
            The changed images.
        """
        old, self.material = self.material, key
        return self.apply_project_material(old, key) if retune and old != key else []

    def apply_project_material(self, old, new):
        """Project material changed from `old` to `new`: the images that followed `old` (never adjusted by hand)
        take `new`; the others keep their settings. No undo step: the material itself cannot be undone. Return
        the changed images.

        Args:
            old: previous preset.
            new: new preset.

        Returns:
            The changed images.
        """
        changed = [obj for obj in self._rasters() if self.follows_material(obj, old)]
        fields = project_material_fields(new)
        for obj in changed:
            self._apply(obj, {name: value for name, value in fields.items() if self.values(obj)[name] != value})
        if changed:
            self.editor.document.notify_changed(changed)
        return changed

    # -- recadrage

    def crop_source(self):
        """(whole image as PIL, current frame or None, mm per pixel) for the crop window, or None.

        Returns:
            The tuple (PIL image, frame or None, mm per pixel), or None.
        """
        obj = self.selected()
        if obj is None:
            return None
        gray, _alpha = obj.image_arrays()
        kept, _ = obj.cropped_arrays()
        crop = obj.settings.get("crop")
        return Image.fromarray(gray), tuple(crop) if crop else None, obj.width_mm / max(kept.shape[1], 1)

    def open_crop(self):
        """"Recadrer" (crop) button: crop window on the whole image; once validated, crop()."""
        source = self.crop_source()
        if source is not None:
            obj = self.selected()
            self.editor.forms.crop_image(*source, on_accept=lambda box: self._crop_object(obj, box))

    def _crop_object(self, obj, box):
        """Validated crop: applied to the image opened in the window, even if the selection changed."""
        if obj in self.editor.document.objects:
            self.editor.canvas.select_objects([obj])
            self.crop(box)

    def crop(self, box):
        """Crop the selected image to `box` (left, top, right, bottom, in pixels of the whole image), or restore it
        whole (None). The kept pixels stay at their place on the bed, at the same scale.

        Args:
            box: (left, top, right, bottom) in pixels, None for the whole image.
        """
        obj = self.selected()
        if obj is None:
            return
        gray, _alpha = obj.image_arrays()
        height, width = gray.shape
        if box is not None:
            left, top, right, bottom = (int(round(v)) for v in box)
            left, right = max(0, min(left, right)), min(width, max(left, right))
            top, bottom = max(0, min(top, bottom)), min(height, max(top, bottom))
            box = (left, top, right, bottom) if right - left >= 1 and bottom - top >= 1 else None
        if box == (0, 0, width, height):
            box = None
        old = tuple(obj.settings.get("crop") or (0, 0, width, height))
        new = box or (0, 0, width, height)
        if new == old:
            return
        mm_per_px = obj.width_mm / max(old[2] - old[0], 1)
        # Repère local : X vers la droite, Y vers le bas, le bas de l'image en Y = 0.
        origin = obj.world_transform().map(QPointF((new[0] - old[0]) * mm_per_px, (new[3] - old[3]) * mm_per_px))
        with self.editor.changing([obj]):
            settings = {k: v for k, v in obj.settings.items() if k != "crop"}
            if box is not None:
                settings["crop"] = list(box)
            obj.settings = settings
            obj.width_mm = (new[2] - new[0]) * mm_per_px
            obj.height_mm = (new[3] - new[1]) * mm_per_px
            obj.x_mm, obj.y_mm = origin.x(), origin.y()

    # -- tramage

    def comparison(self):
        """[(algorithm, dithered array)] of the selected image with its settings, or None.

        Returns:
            The pairs (algorithm, dithered array), or None.
        """
        obj = self.selected()
        if obj is None:
            return None
        gray, _alpha = obj.cropped_arrays()
        v = self.values(obj)
        return comparison_thumbnails(Image.fromarray(gray), v["brightness"], v["contrast"], v["gamma"],
                                     v["sharpness"], v["invert"],
                                     cartoon=(v["cartoon_radius"], v["cartoon_black"], obj.width_mm),
                                     charcoal=(v["charcoal_radius"], v["charcoal_black"], v["charcoal_smudge"],
                                               obj.width_mm))

    def compare(self):
        """"Comparer les algorithmes" (compare algorithms) button: one thumbnail per dithering; a click chooses the
        algorithm.
        """
        thumbnails = self.comparison()
        if thumbnails is not None:
            self.editor.forms.dither_comparison(thumbnails, self._choose_from_comparison)

    def _choose_from_comparison(self, algorithm):
        """Thumbnail clicked: the algorithm is applied, and the panel shows it (its list did not change by itself)."""
        obj = self.choose_algorithm(algorithm)
        if obj is not None:
            self.editor.properties_changed.emit(obj)

    def commands(self):
        """Commands of the image buttons (VectorEditorTab.command).

        Returns:
            Functions by command name.
        """
        return {"image_crop": self.open_crop, "image_rotate_left": lambda: self.rotate(False),
                "image_rotate_right": lambda: self.rotate(True), "image_mirror_h": lambda: self.mirror("h"),
                "image_mirror_v": lambda: self.mirror("v"), "image_reset": self.reset,
                "image_compare": self.compare}

    def choose_algorithm(self, algorithm):
        """Algorithm chosen by the user (list or comparison): applied and remembered for later.

        Args:
            algorithm: name of the algorithm.

        Returns:
            The modified image, or None.
        """
        obj = self.set_properties(algorithm=algorithm)
        if algorithm:
            ui_preferences().set(ALGORITHM_SETTING, algorithm)
        return obj

    # -- matrice de test à partir d'une image

    def matrix_image(self):
        """(cropped image as PIL, width in mm) of the selected image, otherwise of the only image of the drawing; or
        None.

        Returns:
            The pair (PIL image, width in mm), or None.
        """
        obj = self._image_or_only_one()
        if obj is None:
            return None
        gray, _alpha = obj.cropped_arrays()
        return Image.fromarray(gray), obj.width_mm

    def matrix_settings(self):
        """Settings of this same image in the format of ImageProcessingWorker; without image, the neutral settings
        and the remembered algorithm.

        Returns:
            The processing parameters.
        """
        obj = self._image_or_only_one()
        values = self.values(obj) if obj is not None else {**DEFAULTS, "algorithm": remembered_algorithm()}
        return processing_params(values)

    def pixel_resolution(self):
        """Lines/mm which make one pixel of the image one engraving line (image engraved as is), or None.

        Returns:
            The resolution, or None.
        """
        obj = self.selected()
        if obj is None or obj.width_mm <= 0:
            return None
        gray, _alpha = obj.cropped_arrays()
        return gray.shape[1] / obj.width_mm
