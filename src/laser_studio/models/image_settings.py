"""Dithering settings of an image: brightness, contrast, gamma, sharpness, comic and charcoal effects, negative,
material, mirrors, algorithm. A canvas image keeps them in `RasterObject.settings`; this model shows them in the
properties panel (ui/binding.py), which sends the changes back to the selected image.

    settings = ImageSettings(parent)
    settings.update(brightness=20)      # signal changed({"brightness": 20})
    project_values(data)                # settings of an old project ("Graver une image" (engrave an image) tab)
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
    """Settings `values` (names of ImageSettings) in the format of the parameters of ImageProcessingWorker (bright,
    contrast, gamma, sharp, cartoon_r, cartoon_k, charcoal_r, charcoal_k, charcoal_s, invert, mirror_h, mirror_v,
    algo).

    Args:
        values: {ImageSettings name: value}.

    Returns:
        The worker parameters.
    """
    return {key: values[name] for name, key in PROJECT_KEYS.items() if name not in ("material_bg", "material")}

class ImageSettings(SettingsModel):
    """Settings of the dithering.

    - brightness, contrast: -100 to 100; gamma: × 100 (100 = 1.0); sharpness: 0 to 100;
    - cartoon_radius: radius of the mask of the comic effect, in tenths of mm (0 = no effect, 50 = 5 mm);
      cartoon_black: percentage of black (0 to 100);
    - charcoal_radius: radius of the stroke of the charcoal effect, in tenths of mm (0 = no effect);
      charcoal_black: blackness of the stroke (0 to 100); charcoal_smudge: smudging, share of the photo tones
      kept (0 to 100). A single filter at a time: that of the "Appliquer un filtre" (apply a filter) list;
    - invert: negative; material_bg: "dark" (black background) or "light" (light background); choosing a material
      ticks or unticks the negative (see choose_material), which remains separately modifiable;
    - material: material chosen in the list — key of a supplied material or "user:<name>"
      (models/image_materials.py), "" as long as none is chosen; it is only displayed, the settings it set remain
      separately modifiable. A background change coming from elsewhere (Separation) resets it to "";
    - mirror_h, mirror_v: mirrors;
    - algorithm: name of the dithering algorithm (list of the tab);
    - as_is: already dithered image (Image-R…), engraved as is: tones, sharpness and dithering are ignored.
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
        """Like SettingsModel.update; a new background set alone (Separation, old code) erases the displayed
        material, otherwise the list would show a material that is no longer the right one. "dark" / "light" (old
        entries of the list, removed) are no longer materials: they are worth "none".

        Args:
            **fields: settings to change.

        Returns:
            The changed settings.
        """
        if fields.get("material") in ("dark", "light"):
            fields["material"] = ""
        if "material_bg" in fields and "material" not in fields:
            bg = fields["material_bg"]
            if bg in self.CHOICES["material_bg"] and bg != self._values["material_bg"] and self._values["material"]:
                fields["material"] = ""
        return super().update(**fields)

    def choose_material(self, material, preset=None):
        """Material chosen by the user in the list.

        With `preset` (settings of a supplied or user material): background, negative, brightness, contrast,
        gamma, sharpness and algorithm, in a single change (a single undo step). The mirror is not touched.
        Without `preset`: "dark" / "light" only set the background and the negative (black background -> negative
        enabled, the laser lightens what it burns; light background -> disabled), without displayed material; an
        unknown key (user material gone) changes nothing else.

        Args:
            material: material key, "dark", "light" or "".
            preset: settings of the material, or None.

        Returns:
            The changed settings.
        """
        if not preset:
            if material in self.CHOICES["material_bg"]:
                return self.update(material="", material_bg=material, invert=(material == "dark"))
            return self.update(material=material)
        fields = {name: preset[name] for name in self.MATERIAL_FIELDS if name in preset}
        if "material_bg" in fields and "invert" not in fields:
            fields["invert"] = fields["material_bg"] == "dark"
        return self.update(material=material, **fields)

    def material_preset(self):
        """Current settings in the format of a material, to save them as a user material.

        Returns:
            {setting: value}.
        """
        return {name: self._values[name] for name in self.MATERIAL_FIELDS}

    def processing_params(self):
        """Settings in the format of the parameters of ImageProcessingWorker (see processing_params).

        Returns:
            The worker parameters.
        """
        return processing_params(self._values)


def project_values(data):
    """Image settings of an old project ("Graver une image" (engrave an image) tab), with the names of
    ImageSettings; an absent key takes its default value. Without "material_bg", the material is deduced from the
    saved negative.

    Args:
        data: image tab of an old project.

    Returns:
        {ImageSettings name: value}.
    """
    values = {name: data.get(key, ImageSettings.FIELDS[name][1]) for name, key in PROJECT_KEYS.items()}
    if "material_bg" not in data:
        values["material_bg"] = "dark" if data.get("invert", False) else "light"
    return values
