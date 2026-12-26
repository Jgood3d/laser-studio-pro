"""Actions sur une image du canevas (RasterObject) : les mêmes réglages et boutons que l'onglet « Graver une
image », mais propres à chaque image. Chaque action est une étape d'annulation du canevas ; un curseur glissé
n'en fait qu'une.

    images = ImageObjectActions(editor)            # editor.images
    images.set_properties(brightness=20)           # noms de models/image_settings.ImageSettings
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
    """Dernier algorithme de tramage choisi par l'utilisateur (liste ou comparaison), s'il existe encore ; sinon
    celui par défaut. C'est celui des images importées ou fabriquées par un outil."""
    algorithm = ui_preferences().get(ALGORITHM_SETTING, "")
    return algorithm if algorithm in ALGORITHMS else DEFAULT_ALGORITHM


def legacy_image_object(gray, frame, values, lines_mm, layer_id, encoded=None):
    """Image de l'ancien onglet « Graver une image » d'un projet (tableau uint8) en objet du canevas : à son
    cadre `frame` (x, y, largeur, hauteur en mm, repère du canevas), avec ses réglages `values` (ImageSettings :
    to_dict), sa résolution `lines_mm`, sur le calque `layer_id`. Ses miroirs deviennent ceux de l'objet.
    `encoded` : encode_image(gray) déjà fait (dans un fil à part)."""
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
    """`editor` : VectorEditorController (document, canevas, sélection, étapes d'annulation)."""

    def __init__(self, editor):
        self.editor = editor
        self.material = ""          # préréglage proposé par le matériau du projet (follow_material)

    def selected(self):
        """L'image sélectionnée seule, ou None."""
        objects = self.editor.selected_objects()
        return objects[0] if len(objects) == 1 and isinstance(objects[0], RasterObject) else None

    def _image_or_only_one(self):
        """L'image sélectionnée, sinon la seule image du dessin ; None s'il n'y en a pas (ou plusieurs, aucune
        choisie)."""
        image = self.selected()
        if image is None:
            images = [obj for obj in self.editor.document.objects if isinstance(obj, RasterObject)]
            image = images[0] if len(images) == 1 else None
        return image

    def frame(self):
        """(x, y, largeur, hauteur) en mm, sur le canevas, de l'image sélectionnée, sinon de la seule image du
        dessin ; None s'il n'y en a pas (ou plusieurs, aucune choisie). Sert à caler le puzzle sur l'image."""
        image = self._image_or_only_one()
        if image is None:
            return None
        box = image.world_path().boundingRect()
        return box.x(), box.y(), box.width(), box.height()

    def picture(self, max_px=1024):
        """Copie de l'image de `frame()`, posée comme sur le canevas (tournée, retournée) dans ce cadre : le haut
        de la QImage est le haut du cadre, au plus `max_px` px de côté, transparente hors de l'image (masque, coins
        d'une image tournée). Pixels enregistrés, sans les réglages photo. None s'il n'y a pas d'image."""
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
        """Réglages de `obj` aux noms de ImageSettings (plus `lines_mm`), valeurs par défaut comprises."""
        values = {**DEFAULTS, **EXTRA_FIELDS,
                  **{k: v for k, v in obj.settings.items() if k in DEFAULTS or k in EXTRA_FIELDS}}
        values.update(algorithm=obj.algo or remembered_algorithm(), mirror_h=bool(obj.mirror_h),
                      mirror_v=bool(obj.mirror_v))
        return values

    def set_properties(self, **values):
        """Réglages de l'image sélectionnée, saisis dans le panneau des propriétés (noms de ImageSettings ;
        `algorithm` est son tramage, les miroirs ceux de l'objet). Renvoie l'image modifiée, ou None."""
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
        """Image à graver telle quelle (« déjà tramée ») qui n'est pas en noir et blanc : elle sera seuillée, ce que
        dit la barre d'état."""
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
        """Miroir de l'objet, sur place : son cadre ne bouge pas sur le plateau."""
        before = obj.world_path().boundingRect().center()
        setattr(obj, attribute, value)
        after = obj.world_path().boundingRect().center()
        obj.x_mm += before.x() - after.x()
        obj.y_mm += before.y() - after.y()

    def mirror(self, axis):
        """Boutons « Miroir horizontal » (`axis` "h") et « Miroir vertical » ("v")."""
        obj = self.selected()
        if obj is None:
            return
        key = f"mirror_{axis}"
        with self.editor.changing([obj]):
            self._flip(obj, key, not getattr(obj, key))

    def rotate(self, clockwise):
        """Pivoter à gauche / à droite d'un quart de tour, sur place."""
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
        """« Réinitialiser » : réglages photo, matière et miroirs par défaut ; le tramage, le cadre et la
        résolution restent."""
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
        """Toutes les images du dessin, celles des groupes comprises."""
        for obj in self.editor.document.objects if objects is None else objects:
            if isinstance(obj, RasterObject):
                yield obj
            elif isinstance(obj, GroupObject):
                yield from self._rasters(obj.children)

    def follows_material(self, obj, key):
        """Vrai si l'image `obj` n'a pas été réglée à la main depuis que le matériau `key` lui a été donné : ses
        réglages de matière sont exactement ceux de `key` (ou les neutres)."""
        values = self.values(obj)
        return all(values[name] == value for name, value in project_material_fields(key).items())

    def follow_material(self, key, retune=True):
        """Le matériau du projet propose désormais le préréglage `key` ("" : aucun), donné aux images importées.
        `retune` : choix de l'utilisateur, les images jamais retouchées passent de l'ancien préréglage à celui-ci ;
        sinon (projet ouvert, profil machine), le préréglage est seulement retenu. Renvoie les images changées."""
        old, self.material = self.material, key
        return self.apply_project_material(old, key) if retune and old != key else []

    def apply_project_material(self, old, new):
        """Matériau du projet passé de `old` à `new` : les images qui suivaient `old` (jamais réglées à la main)
        prennent `new` ; les autres gardent leurs réglages. Pas d'étape d'annulation : le matériau lui-même ne
        s'annule pas. Renvoie les images changées."""
        changed = [obj for obj in self._rasters() if self.follows_material(obj, old)]
        fields = project_material_fields(new)
        for obj in changed:
            self._apply(obj, {name: value for name, value in fields.items() if self.values(obj)[name] != value})
        if changed:
            self.editor.document.notify_changed(changed)
        return changed

    # -- recadrage

    def crop_source(self):
        """(image entière en PIL, cadre actuel ou None, mm par pixel) pour la fenêtre de recadrage, ou None."""
        obj = self.selected()
        if obj is None:
            return None
        gray, _alpha = obj.image_arrays()
        kept, _ = obj.cropped_arrays()
        crop = obj.settings.get("crop")
        return Image.fromarray(gray), tuple(crop) if crop else None, obj.width_mm / max(kept.shape[1], 1)

    def open_crop(self):
        """Bouton « Recadrer » : fenêtre de recadrage sur l'image entière ; validée, crop()."""
        source = self.crop_source()
        if source is not None:
            obj = self.selected()
            self.editor.forms.crop_image(*source, on_accept=lambda box: self._crop_object(obj, box))

    def _crop_object(self, obj, box):
        """Recadrage validé : appliqué à l'image ouverte dans la fenêtre, même si la sélection a changé."""
        if obj in self.editor.document.objects:
            self.editor.canvas.select_objects([obj])
            self.crop(box)

    def crop(self, box):
        """Recadre l'image sélectionnée sur `box` (gauche, haut, droite, bas, en pixels de l'image entière), ou la
        remet entière (None). Les pixels gardés restent à leur place sur le plateau, à la même échelle."""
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
        """[(algorithme, tableau tramé)] de l'image sélectionnée avec ses réglages, ou None."""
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
        """Bouton « Comparer les algorithmes » : une vignette par tramage ; un clic choisit l'algorithme."""
        thumbnails = self.comparison()
        if thumbnails is not None:
            self.editor.forms.dither_comparison(thumbnails, self._choose_from_comparison)

    def _choose_from_comparison(self, algorithm):
        """Vignette cliquée : l'algorithme est appliqué, et le panneau le montre (sa liste n'a pas changé seule)."""
        obj = self.choose_algorithm(algorithm)
        if obj is not None:
            self.editor.properties_changed.emit(obj)

    def commands(self):
        """Commandes des boutons de l'image (VectorEditorTab.command)."""
        return {"image_crop": self.open_crop, "image_rotate_left": lambda: self.rotate(False),
                "image_rotate_right": lambda: self.rotate(True), "image_mirror_h": lambda: self.mirror("h"),
                "image_mirror_v": lambda: self.mirror("v"), "image_reset": self.reset,
                "image_compare": self.compare}

    def choose_algorithm(self, algorithm):
        """Algorithme choisi par l'utilisateur (liste ou comparaison) : appliqué et mémorisé pour la suite."""
        obj = self.set_properties(algorithm=algorithm)
        if algorithm:
            ui_preferences().set(ALGORITHM_SETTING, algorithm)
        return obj

    # -- matrice de test à partir d'une image

    def matrix_image(self):
        """(image recadrée en PIL, largeur en mm) de l'image sélectionnée, sinon de la seule image du dessin ;
        ou None."""
        obj = self._image_or_only_one()
        if obj is None:
            return None
        gray, _alpha = obj.cropped_arrays()
        return Image.fromarray(gray), obj.width_mm

    def matrix_settings(self):
        """Réglages de cette même image au format de ImageProcessingWorker ; sans image, les réglages neutres
        et l'algorithme mémorisé."""
        obj = self._image_or_only_one()
        values = self.values(obj) if obj is not None else {**DEFAULTS, "algorithm": remembered_algorithm()}
        return processing_params(values)

    def pixel_resolution(self):
        """Lignes/mm qui font d'un pixel de l'image une ligne de gravure (image gravée telle quelle), ou None."""
        obj = self.selected()
        if obj is None or obj.width_mm <= 0:
            return None
        gray, _alpha = obj.cropped_arrays()
        return gray.shape[1] / obj.width_mm
