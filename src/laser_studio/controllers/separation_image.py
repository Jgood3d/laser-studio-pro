"""L'image du canevas qui reçoit la tonalité de l'onglet Séparation (verre peint) : créée au premier envoi avec les
réglages du verre (fond noir, négatif, miroir horizontal), puis mise à jour à chaque envoi en gardant sa place et
ses réglages, que l'on change dans ses propriétés comme pour toute image. La Séparation relit son calque noir
(`engraved`) pour la simulation rétro-éclairée et l'export.

    image = SeparationImage(editor, overscan_margin=job.overscan_margin)
    separation.tone_ready.connect(image.show)
    image.engraved()        # tableau uint8 (0 = gravé), tel que reçu par le laser, ou None
"""
from laser_studio.controllers.image import ALGORITHM_SETTING
from laser_studio.controllers.image_object_actions import legacy_image_object
from laser_studio.core.preferences import ui_preferences
from laser_studio.image.dithering import ALGORITHMS, process_image
from laser_studio.image.resolution import focal_to_lmm
from laser_studio.models.image_settings import DEFAULT_ALGORITHM

# Réglages du verre : le laser éclaircit ce qu'il brûle (fond noir, négatif), et l'on grave le dos du verre
# (miroir horizontal).
GLASS_SETTINGS = {"material_bg": "dark", "invert": True, "mirror_h": True}
SEPARATION_IMAGE_NAME = "Séparation"


class SeparationImage:
    """`editor` : VectorEditorController ; `overscan_margin(largeur_mm)` : marge laissée à gauche au surbalayage."""

    def __init__(self, editor, overscan_margin=lambda width_mm: 0.0):
        self.editor = editor
        self._overscan_margin = overscan_margin
        self._obj = None
        self._cache = None

    def current(self):
        """L'image de la Séparation, ou None (pas encore envoyée, ou supprimée du canevas)."""
        obj = self._obj
        return obj if obj is not None and obj in self.editor.document.objects else None

    # Lus par la Séparation (simulation, export) : ceux de l'image, sinon ceux du verre.
    @property
    def mirror_h(self):
        obj = self.current()
        return bool(obj.mirror_h) if obj is not None else GLASS_SETTINGS["mirror_h"]

    @property
    def mirror_v(self):
        obj = self.current()
        return bool(obj.mirror_v) if obj is not None else False

    @property
    def algorithm(self):
        obj = self.current()
        return (obj.algo if obj is not None else "") or self._default_algorithm()

    @staticmethod
    def _default_algorithm():
        remembered = ui_preferences().get(ALGORITHM_SETTING, "")
        return remembered if remembered in ALGORITHMS else DEFAULT_ALGORITHM

    def lines_mm(self):
        """Résolution de gravure de l'image (lignes/mm) ; sans image, celle de la focale du laser."""
        obj = self.current()
        own = obj.lines_mm() if obj is not None else 0.0
        return own or focal_to_lmm(self.editor.machine.focal)

    def show(self, image, w_mm, h_mm):
        """Tonalité `image` (PIL, niveaux de gris) de `w_mm` × `h_mm` : sur le canevas. Renvoie l'objet."""
        import numpy as np   # import ici : seulement quand la Séparation envoie une image

        gray = np.asarray(image.convert("L"), dtype=np.uint8)
        obj = self.current()
        editor = self.editor
        if obj is None:
            values = {**GLASS_SETTINGS, "algorithm": self._default_algorithm()}
            frame = (self._overscan_margin(w_mm), 0.0, w_mm, h_mm)
            obj = legacy_image_object(gray, frame, values, focal_to_lmm(editor.machine.focal),
                                      editor.layers.layer_for_role("engrave").id)
            obj.name = SEPARATION_IMAGE_NAME
            editor.canvas.push_undo_snapshot()
            editor.canvas.add_object(obj)
            self._obj = obj
            return obj
        # Nouvelle tonalité (plaque, cadrage, gain) : même place sur le canevas, mêmes réglages.
        before = obj.world_path().boundingRect()
        obj.set_image(gray)
        obj.settings = {k: v for k, v in obj.settings.items() if k != "crop"}
        obj.width_mm, obj.height_mm = float(w_mm), float(h_mm)
        after = obj.world_path().boundingRect()
        obj.x_mm += before.x() - after.x()
        obj.y_mm += before.y() - after.y()
        editor.document.notify_changed([obj])
        return obj

    def engraved(self):
        """Calque noir de l'image (0 = gravé), à sa résolution, miroirs compris (tel que reçu par le laser), ou
        None sans image. Gardé en cache tant que l'image et ses réglages ne changent pas."""
        from PIL import Image   # import ici : comme show

        obj = self.current()
        if obj is None:
            return None
        lines_mm = self.lines_mm()
        key = (obj.image_b64, repr(sorted(obj.settings.items())), obj.algo, obj.width_mm, obj.height_mm,
               obj.mirror_h, obj.mirror_v, lines_mm)
        if self._cache is None or self._cache[0] != key:
            params = {"w_mm": obj.width_mm, "h_mm": obj.height_mm, "lmm": lines_mm, "bright": 0, "contrast": 0,
                      "gamma": 100, "sharp": 0, "cartoon_r": 0, "cartoon_k": 20, "invert": False,
                      "mirror_h": bool(obj.mirror_h), "mirror_v": bool(obj.mirror_v),
                      "algo": obj.algo or DEFAULT_ALGORITHM, "as_is": bool(obj.settings.get("as_is"))}
            # Réglages photo déjà appliqués par engraving_gray : process_image ne fait plus que la taille, les
            # miroirs et le tramage.
            result = process_image(Image.fromarray(obj.engraving_gray()), params)
            self._cache = (key, None if result is None else result[0])
        return self._cache[1]
