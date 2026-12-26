"""Réglages de tramage d'une image : luminosité, contraste, gamma, netteté, effets bande dessinée et fusain, négatif,
matière, miroirs, algorithme. Une image du canevas les garde dans `RasterObject.settings` ; ce modèle les montre
dans le panneau des propriétés (ui/binding.py), qui renvoie les changements à l'image sélectionnée.

    settings = ImageSettings(parent)
    settings.update(brightness=20)      # signal changed({"brightness": 20})
    project_values(data)                # réglages d'un ancien projet (onglet « Graver une image »)
"""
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
    "charcoal_radius": "charcoal_r",
    "charcoal_black": "charcoal_k",
    "charcoal_smudge": "charcoal_s",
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
    (bright, contrast, gamma, sharp, cartoon_r, cartoon_k, charcoal_r, charcoal_k, charcoal_s, invert, mirror_h,
    mirror_v, algo)."""
    return {key: values[name] for name, key in PROJECT_KEYS.items() if name not in ("material_bg", "material")}

class ImageSettings(SettingsModel):
    """Réglages du tramage.

    - brightness, contrast : -100 à 100 ; gamma : × 100 (100 = 1,0) ;
      sharpness : 0 à 100 ;
    - cartoon_radius : rayon du masque de l'effet bande dessinée, en dixièmes
      de mm (0 = pas d'effet, 50 = 5 mm) ; cartoon_black : pourcentage de noir
      (0 à 100) ;
    - charcoal_radius : rayon du trait de l'effet fusain, en dixièmes de mm (0 = pas d'effet) ; charcoal_black :
      noirceur du trait (0 à 100) ; charcoal_smudge : estompage, part des tons de la photo gardée (0 à 100).
      Un seul filtre à la fois : celui de la liste « Appliquer un filtre » ;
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
        "charcoal_radius": (int, 0),
        "charcoal_black": (int, 60),
        "charcoal_smudge": (int, 30),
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

    def processing_params(self):
        """Réglages au format des paramètres de ImageProcessingWorker (voir processing_params)."""
        return processing_params(self._values)


def project_values(data):
    """Réglages de l'image d'un ancien projet (onglet « Graver une image »), aux noms de ImageSettings ; une clé
    absente prend sa valeur par défaut. Sans « material_bg », la matière est déduite du négatif enregistré."""
    values = {name: data.get(key, ImageSettings.FIELDS[name][1]) for name, key in PROJECT_KEYS.items()}
    if "material_bg" not in data:
        values["material_bg"] = "dark" if data.get("invert", False) else "light"
    return values
