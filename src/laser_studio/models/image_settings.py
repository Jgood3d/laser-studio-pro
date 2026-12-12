"""Réglages de tramage de l'onglet « Graver une image » : luminosité,
contraste, gamma, netteté, effet bande dessinée, négatif, matière, miroirs, algorithme ; et leur
historique d'annulation propre à l'onglet (Ctrl+Z / Ctrl+Y).

    settings = ImageSettings(window)
    history = ImageSettingsHistory(settings)
    settings.update(brightness=20)      # signal changed({"brightness": 20})
    history.undo()                      # luminosité revenue à 0

Les champs de l'onglet y sont liés par ui/binding.py ; la logique (tramage,
génération, projets, séparation) lit le modèle, plus les widgets.
"""
import time

from laser_studio.models.settings import SettingsModel

DEFAULT_ALGORITHM = "Floyd-Steinberg"

# Réglage du modèle -> clé dans un projet enregistré et dans les paramètres
# du traitement (ImageProcessingWorker).
PROJECT_KEYS = {
    "brightness": "bright",
    "contrast": "contrast",
    "gamma": "gamma",
    "sharpness": "sharp",
    "cartoon_radius": "cartoon_r",
    "cartoon_black": "cartoon_k",
    "invert": "invert",
    "material_bg": "material_bg",
    "material": "material",
    "mirror_h": "mirror_h",
    "mirror_v": "mirror_v",
    "algorithm": "algo",
    "as_is": "as_is",
}



def processing_params(values):
    """Réglages `values` (noms de ImageSettings) au format des paramètres de ImageProcessingWorker
    (bright, contrast, gamma, sharp, cartoon_r, cartoon_k, invert, mirror_h, mirror_v, algo)."""
    return {key: values[name] for name, key in PROJECT_KEYS.items() if name not in ("material_bg", "material")}

class ImageSettings(SettingsModel):
    """Réglages du tramage.

    - brightness, contrast : -100 à 100 ; gamma : × 100 (100 = 1,0) ;
      sharpness : 0 à 100 ;
    - cartoon_radius : rayon du masque de l'effet bande dessinée, en dixièmes
      de mm (0 = pas d'effet, 50 = 5 mm) ; cartoon_black : pourcentage de noir
      (0 à 100) ;
    - invert : négatif ; material_bg : "dark" (fond noir) ou "light" (fond
      clair) ; choisir une matière coche ou décoche le négatif (voir
      choose_material), qui reste modifiable à part ;
    - material : matière choisie dans la liste — clé d'une matière fournie ou « user:<nom> »
      (models/image_materials.py), "" tant qu'aucune n'est choisie ; elle ne fait que s'afficher, les
      réglages qu'elle a posés restent modifiables à part. Un changement de fond venu d'ailleurs (Séparation)
      la remet à "" ;
    - mirror_h, mirror_v : miroirs ;
    - algorithm : nom de l'algorithme de tramage (liste de l'onglet) ;
    - as_is : image déjà tramée (Image-R…), gravée telle quelle : tons, netteté et tramage sont ignorés.
    """

    LABEL = "Image"
    FIELDS = {
        "brightness": (int, 0),
        "contrast": (int, 0),
        "gamma": (int, 100),
        "sharpness": (int, 0),
        "cartoon_radius": (int, 0),
        "cartoon_black": (int, 20),
        "invert": (bool, False),
        "material_bg": (str, "light"),
        "material": (str, ""),
        "mirror_h": (bool, False),
        "mirror_v": (bool, False),
        "algorithm": (str, DEFAULT_ALGORITHM),
        "as_is": (bool, False),
    }
    CHOICES = {"material_bg": ("dark", "light")}

    # Réglages posés par une matière (models/image_materials.PRESET_FIELDS) ; le miroir n'en fait pas partie.
    MATERIAL_FIELDS = ("material_bg", "invert", "brightness", "contrast", "gamma", "sharpness", "algorithm")

    def update(self, **fields):
        """Comme SettingsModel.update ; un nouveau fond posé seul (Séparation, ancien code) efface la matière
        affichée, sinon la liste montrerait une matière qui n'est plus la bonne. « dark » / « light » (anciennes
        entrées de la liste, retirées) ne sont plus des matières : ils valent « aucune »."""
        if fields.get("material") in ("dark", "light"):
            fields["material"] = ""
        if "material_bg" in fields and "material" not in fields:
            bg = fields["material_bg"]
            if bg in self.CHOICES["material_bg"] and bg != self._values["material_bg"] and self._values["material"]:
                fields["material"] = ""
        return super().update(**fields)

    def choose_material(self, material, preset=None):
        """Matière choisie par l'utilisateur dans la liste.

        Avec `preset` (réglages d'une matière fournie ou de l'utilisateur) : fond, négatif, luminosité,
        contraste, gamma, netteté et algorithme, en un seul changement (une seule étape d'annulation). Le
        miroir n'est pas touché. Sans `preset` : « dark » / « light » règlent seulement le fond et le négatif
        (fond noir -> négatif activé, le laser éclaircit ce qu'il brûle ; fond clair -> désactivé), sans
        matière affichée ; une clé inconnue (matière de l'utilisateur disparue) ne change rien d'autre."""
        if not preset:
            if material in self.CHOICES["material_bg"]:
                return self.update(material="", material_bg=material, invert=(material == "dark"))
            return self.update(material=material)
        fields = {name: preset[name] for name in self.MATERIAL_FIELDS if name in preset}
        if "material_bg" in fields and "invert" not in fields:
            fields["invert"] = fields["material_bg"] == "dark"
        return self.update(material=material, **fields)

    def material_preset(self):
        """Réglages actuels au format d'une matière, pour les enregistrer comme matière de l'utilisateur."""
        return {name: self._values[name] for name in self.MATERIAL_FIELDS}

    def reset(self, keep_algorithm=True):
        """Réglages par défaut (bouton « Réinitialiser ») ; l'algorithme est
        gardé, sauf si `keep_algorithm` est faux."""
        defaults = {name: default for name, (_cast, default) in self.FIELDS.items()}
        if keep_algorithm:
            defaults.pop("algorithm")
        return self.update(**defaults)

    def processing_params(self):
        """Réglages au format des paramètres de ImageProcessingWorker (voir processing_params)."""
        return processing_params(self._values)

    def to_project(self):
        """Réglages au format d'un projet enregistré."""
        return {key: self._values[name] for name, key in PROJECT_KEYS.items()}

    def load_project(self, data):
        """Réapplique les réglages d'un projet ; une clé absente (ancien
        projet) prend sa valeur par défaut. Sans « material_bg », la matière
        est déduite du négatif enregistré."""
        fields = {name: data.get(key, self.FIELDS[name][1]) for name, key in PROJECT_KEYS.items()}
        if "material_bg" not in data:
            fields["material_bg"] = "dark" if data.get("invert", False) else "light"
        return self.update(**fields)


class ImageSettingsHistory:
    """Annuler / refaire les réglages de tramage.

    Chaque changement du modèle empile l'état d'avant. Les changements
    rapprochés (moins de GROUP_DELAY_S : glissement continu d'un curseur)
    forment une seule étape, sinon défaire un glissement demanderait des
    dizaines de Ctrl+Z. MAX_STEPS étapes au plus de chaque côté.
    """

    GROUP_DELAY_S = 0.6
    MAX_STEPS = 30

    def __init__(self, settings, clock=time.monotonic):
        self._settings = settings
        self._clock = clock
        self._undo = []
        self._redo = []
        self._last = settings.to_dict()
        self._last_push = None
        self._applying = False
        settings.changed.connect(self._on_changed)

    def can_undo(self):
        return bool(self._undo)

    def can_redo(self):
        return bool(self._redo)

    def _on_changed(self, _changes):
        current = self._settings.to_dict()
        if not self._applying and current != self._last:
            now = self._clock()
            if self._last_push is None or now - self._last_push > self.GROUP_DELAY_S or not self._undo:
                self._push(self._undo, self._last)
                self._redo.clear()
            self._last_push = now
        self._last = current

    def _push(self, stack, state):
        stack.append(state)
        if len(stack) > self.MAX_STEPS:
            stack.pop(0)

    def _apply(self, state):
        self._applying = True
        try:
            self._settings.update(**state)
        finally:
            self._applying = False
        self._last = self._settings.to_dict()
        self._last_push = None

    def undo(self):
        """Revient à l'état d'avant le dernier changement. Faux si rien à annuler."""
        if not self._undo:
            return False
        self._push(self._redo, self._settings.to_dict())
        self._apply(self._undo.pop())
        return True

    def redo(self):
        """Refait le dernier changement annulé. Faux si rien à refaire."""
        if not self._redo:
            return False
        self._push(self._undo, self._settings.to_dict())
        self._apply(self._redo.pop())
        return True
