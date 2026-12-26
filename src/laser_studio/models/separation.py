"""Settings of the "Séparation couleur / verre" (color / glass separation) tab: glass plate and its framing, black
layer (dot gain), color layer (support, saturation, lightness, print resolution) and backlighting simulation. The
fields of the tab are bound to them (ui/binding.py); they are kept in the preferences
(SeparationController.keep_settings), not in the project.
"""
from laser_studio.image.separation import tient_sur_a4
from laser_studio.models.settings import SettingsModel

FRAMING_CROP, FRAMING_STRETCH = 0, 1
SUPPORT_FILM, SUPPORT_TRACING, SUPPORT_CUSTOM = 0, 1, 2
# Préréglages du calque couleur par support : (saturation %, clarté %, diffusion en 1/100 mm), à calibrer à l'œil.
SUPPORT_PRESETS = {SUPPORT_FILM: (140, 100, 15), SUPPORT_TRACING: (170, 90, 60)}
PRESET_FIELDS = ("saturation", "lightness", "diffusion")


class SeparationSettings(SettingsModel):
    """- keep_ratio: the plate keeps the proportions of the image (the height follows the width);
    - plate_w, plate_h: size of the glass plate (mm);
    - framing: FRAMING_CROP (crop) or FRAMING_STRETCH (stretch), only without kept proportions;
    - crop_zoom, crop_x, crop_y: cropping (%, 100 = the whole image; position, 50 = centred);
    - gain: dot gain of the black layer (0 to 20, in %);
    - support: preset of the color layer (SUPPORT_PRESETS), SUPPORT_CUSTOM when set by hand;
    - saturation, lightness: color layer (%, 100 = unchanged);
    - print_dpi: resolution of the printed color layer;
    - mirror_print: color layer printed mirrored;
    - diffusion, intensity: backlighting simulation (light diffusion in hundredths of mm, intensity in %);
    - collapsed: collapsed sections of the tab (keys separated by commas).
    """

    LABEL = "Séparation"
    FIELDS = {
        "keep_ratio": (bool, True),
        "plate_w": (float, 150.0),
        "plate_h": (float, 100.0),
        "framing": (int, FRAMING_CROP),
        "crop_zoom": (int, 100),
        "crop_x": (int, 50),
        "crop_y": (int, 50),
        "gain": (int, 0),
        "support": (int, SUPPORT_FILM),
        "saturation": (int, 140),
        "lightness": (int, 100),
        "print_dpi": (int, 300),
        "mirror_print": (bool, False),
        "diffusion": (int, 15),
        "intensity": (int, 100),
        "collapsed": (str, "crop"),
    }
    CHOICES = {"framing": (FRAMING_CROP, FRAMING_STRETCH), "support": (SUPPORT_FILM, SUPPORT_TRACING, SUPPORT_CUSTOM)}
    # Gardé par « Réinitialiser » : l'état des rubriques n'est pas un réglage.
    NOT_RESET = ("collapsed",)

    @classmethod
    def defaults(cls):
        """Default values of the settings that "Réinitialiser" (reset) restores.

        Returns:
            {setting: default value}.
        """
        return {name: default for name, (_cast, default) in cls.FIELDS.items() if name not in cls.NOT_RESET}

    def crop_active(self):
        """Cropping (zoom, position) applies: free proportions and "Recadrer" (crop) framing.

        Returns:
            True if cropping applies.
        """
        return not self.keep_ratio and self.framing == FRAMING_CROP

    def frame_args(self):
        """(framing, zoom, ox, oy) really applied. Image proportions kept, or "Étirer" (stretch): zoom and position
        ignored.

        Returns:
            (framing, zoom, ox, oy).
        """
        if self.keep_ratio:
            return (FRAMING_CROP, 1.0, 0.5, 0.5)
        if self.framing != FRAMING_CROP:
            return (self.framing, 1.0, 0.5, 0.5)
        return (FRAMING_CROP, self.crop_zoom / 100.0, self.crop_x / 100.0, self.crop_y / 100.0)

    def preset_changes(self, changes):
        """Settings to change after `changes`: the preset of the chosen support, or "Personnalisé" (custom) when one
        of its settings was moved by hand. {}: nothing to do.

        Args:
            changes: settings just changed.

        Returns:
            The settings to change.
        """
        if "support" in changes:
            preset = SUPPORT_PRESETS.get(self.support)
            return dict(zip(PRESET_FIELDS, preset)) if preset else {}
        moved = self.support != SUPPORT_CUSTOM and set(changes) & set(PRESET_FIELDS)
        if moved and tuple(self.get(name) for name in PRESET_FIELDS) != SUPPORT_PRESETS[self.support]:
            return {"support": SUPPORT_CUSTOM}
        return {}

    def fits_a4(self):
        """The plate fits on an A4 sheet: the print PDF will be created.

        Returns:
            True if it fits.
        """
        return tient_sur_a4(self.plate_w, self.plate_h)

    def collapsed_sections(self):
        """Keys of the collapsed sections.

        Returns:
            Set of keys.
        """
        return {key for key in self.collapsed.split(",") if key}
