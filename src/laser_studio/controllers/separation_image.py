"""The canvas image which receives the tone of the Separation tab (painted glass): created at the first sending with
the glass settings (black background, negative, horizontal mirror), then updated at each sending keeping its
place and settings, which are changed in its properties as for any image. Separation reads its black layer back
(`engraved`) for the backlit simulation and the export.

    image = SeparationImage(editor, overscan_margin=job.overscan_margin)
    separation.tone_ready.connect(image.show)
    image.engraved_changed.connect(separation.engraved_changed)      # image or settings changed on the canvas
    image.resolution_changed.connect(separation.resolution_changed)  # its resolution: tone to be redone
    image.engraved()        # uint8 array (0 = engraved), as received by the laser, or None
    image.engraved_task()   # the same to compute in a thread (on a copy of the image), or None
"""
from PyQt6.QtCore import QObject, pyqtSignal

from laser_studio.controllers.image_object_actions import DEFAULTS, legacy_image_object, remembered_algorithm
from laser_studio.i18n import tr
from laser_studio.image.dithering import process_image
from laser_studio.image.resolution import focal_to_lmm
from laser_studio.models.image_settings import processing_params
from laser_studio.models.vector_objects import RasterObject

# Réglages du verre : le laser éclaircit ce qu'il brûle (fond noir, négatif), et l'on grave le dos du verre
# (miroir horizontal).
GLASS_SETTINGS = {"material_bg": "dark", "invert": True, "mirror_h": True}
# Marque interne de l'image (attribut enregistré avec l'objet) : son nom, traduit, peut changer.
SEPARATION_MARK = "separation"
# Nom des images d'avant la marque (en français dans toutes les langues) : celles des anciens projets.
LEGACY_SEPARATION_NAME = "Séparation"


def is_separation_image(obj):
    """The object is the Separation image: marked, or named as in old projects.

    Args:
        obj: object of the canvas.

    Returns:
        True for the Separation image.
    """
    return isinstance(obj, RasterObject) and (getattr(obj, "tool_mark", "") == SEPARATION_MARK
                                              or obj.name == LEGACY_SEPARATION_NAME)


class SeparationImage(QObject):
    """`editor`: VectorEditorController; `overscan_margin(width_mm)`: margin left on the left for overscan. Signals:
    engraved_changed (the image or its settings changed: black layer and previews to redo), resolution_changed
    (its resolution changed: the density of the tone too).
    """

    engraved_changed = pyqtSignal()
    resolution_changed = pyqtSignal()

    def __init__(self, editor, overscan_margin=lambda width_mm: 0.0, parent=None):
        super().__init__(parent)
        self.editor = editor
        self._overscan_margin = overscan_margin
        self._obj = None
        self._cache = None
        self._lines_mm = self.lines_mm()
        editor.document.objects_changed.connect(self._canvas_changed)
        editor.document.object_added.connect(lambda obj: self._canvas_changed([obj]))

    def _canvas_changed(self, objects):
        obj = self.current()
        if obj is None or obj not in objects:
            return
        lines_mm = self.lines_mm()
        if lines_mm != self._lines_mm:
            self._lines_mm = lines_mm
            self.resolution_changed.emit()
        self.engraved_changed.emit()

    def current(self):
        """The Separation image, or None (not sent yet, or deleted from the canvas). Undo / redo recreates the
        objects of the canvas: it is then found again by its mark (or, from an old project, by its name).

        Returns:
            The image object, or None.
        """
        objects = self.editor.document.objects
        if self._obj is None or self._obj not in objects:
            found = [obj for obj in objects if is_separation_image(obj)]
            self._obj = found[-1] if found else None
        return self._obj

    # Lus par la Séparation (simulation, export) : ceux de l'image, sinon ceux du verre.
    @property
    def mirror_h(self):
        """Horizontal mirror of the image; without image, that of the glass settings."""
        obj = self.current()
        return bool(obj.mirror_h) if obj is not None else GLASS_SETTINGS["mirror_h"]

    @property
    def mirror_v(self):
        """Vertical mirror of the image; False without image."""
        obj = self.current()
        return bool(obj.mirror_v) if obj is not None else False

    @property
    def algorithm(self):
        """Dithering algorithm of the image, otherwise the remembered one."""
        obj = self.current()
        return (obj.algo if obj is not None else "") or remembered_algorithm()

    def lines_mm(self):
        """Engraving resolution of the image (lines/mm); without image, that of the focal of the laser.

        Returns:
            The resolution in lines per mm.
        """
        obj = self.current()
        own = obj.lines_mm() if obj is not None else 0.0
        return own or focal_to_lmm(self.editor.machine.focal)

    def show(self, image, w_mm, h_mm, encoded=None):
        """Tone `image` (PIL, grayscale) of `w_mm` × `h_mm`: on the canvas. `encoded`: its PNG (encode_image),
        already done in a separate thread. Return the object.

        Args:
            image: PIL image in grayscale.
            w_mm: width in mm.
            h_mm: height in mm.
            encoded: PNG of the image already encoded, or None.

        Returns:
            The image object.
        """
        import numpy as np   # import ici : seulement quand la Séparation envoie une image

        gray = np.asarray(image.convert("L"), dtype=np.uint8)
        obj = self.current()
        editor = self.editor
        if obj is None:
            values = {**GLASS_SETTINGS, "algorithm": remembered_algorithm()}
            frame = (self._overscan_margin(w_mm), 0.0, w_mm, h_mm)
            obj = legacy_image_object(gray, frame, values, focal_to_lmm(editor.machine.focal),
                                      editor.layers.layer_for_role("engrave").id, encoded=encoded)
            if encoded:
                obj.set_image(gray, encoded=encoded)     # tableaux gardés : le canevas ne relit pas le PNG
            obj.name = tr("sep.image_name")
            obj.tool_mark = SEPARATION_MARK
            self._obj = obj                          # avant l'ajout : object_added la reconnaît
            editor.canvas.push_undo_snapshot()
            editor.canvas.add_object(obj)
            return obj
        # Nouvelle tonalité (plaque, cadrage, gain) : même place sur le canevas, mêmes réglages. Des envois
        # rapprochés (un curseur glissé dans la Séparation) ne font qu'une étape d'annulation.
        editor.undo_step(obj, {"separation_tone"})
        obj.tool_mark = SEPARATION_MARK                  # image d'un ancien projet : marquée à son premier envoi
        before = obj.world_path().boundingRect()
        obj.set_image(gray, encoded=encoded)
        obj.settings = {k: v for k, v in obj.settings.items() if k != "crop"}
        obj.width_mm, obj.height_mm = float(w_mm), float(h_mm)
        after = obj.world_path().boundingRect()
        obj.x_mm += before.x() - after.x()
        obj.y_mm += before.y() - after.y()
        editor.document.notify_changed([obj])
        return obj

    def engraved(self):
        """Black layer of the image (0 = engraved), at its resolution, mirrors included (as received by the laser),
        or None without image. Cached as long as the image and its settings do not change.

        Returns:
            The black layer as an array, or None.
        """
        task = self.engraved_task()
        return None if task is None else task()

    def engraved_task(self):
        """Function without argument which returns the black layer (like engraved), to be called in a separate
        thread: it only reads a copy of the image, taken here, in the interface thread. None without image.

        Returns:
            The function, or None.
        """
        from PIL import Image   # import ici : comme show

        obj = self.current()
        if obj is None:
            return None
        lines_mm = self.lines_mm()
        key = (obj.image_b64, repr(sorted(obj.settings.items())), obj.algo, obj.width_mm, obj.height_mm,
               obj.mirror_h, obj.mirror_v, lines_mm)
        cache = self._cache
        if cache is not None and cache[0] == key:
            return lambda: cache[1]
        copy = RasterObject.from_dict(obj.to_dict())
        algorithm = obj.algo or remembered_algorithm()

        def compute():
            # Réglages photo déjà appliqués par engraving_gray : réglages neutres, process_image ne fait plus que
            # la taille, les miroirs et le tramage.
            params = {**processing_params({**DEFAULTS, "mirror_h": bool(copy.mirror_h),
                                           "mirror_v": bool(copy.mirror_v), "algorithm": algorithm}),
                      "w_mm": copy.width_mm, "h_mm": copy.height_mm, "lmm": lines_mm,
                      "as_is": bool(copy.settings.get("as_is"))}
            result = process_image(Image.fromarray(copy.engraving_gray()), params)
            engraved = None if result is None else result[0]
            # Écrit depuis le fil : une seule affectation, et la clé est vérifiée à chaque lecture.
            self._cache = (key, engraved)
            return engraved
        return compute
