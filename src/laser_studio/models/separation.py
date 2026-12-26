"""Réglages de l'onglet « Séparation couleur / verre » : plaque de verre et son cadrage, calque noir
(engraissement du point), calque couleur (support, saturation, clarté, résolution d'impression) et simulation
du rétroéclairage. Les champs de l'onglet y sont liés (ui/binding.py) ; ils sont gardés dans les préférences
(SeparationController.keep_settings), pas dans le projet."""
from laser_studio.image.separation import tient_sur_a4
from laser_studio.models.settings import SettingsModel

FRAMING_CROP, FRAMING_STRETCH = 0, 1
SUPPORT_FILM, SUPPORT_TRACING, SUPPORT_CUSTOM = 0, 1, 2
# Préréglages du calque couleur par support : (saturation %, clarté %, diffusion en 1/100 mm), à calibrer à l'œil.
SUPPORT_PRESETS = {SUPPORT_FILM: (140, 100, 15), SUPPORT_TRACING: (170, 90, 60)}
PRESET_FIELDS = ("saturation", "lightness", "diffusion")


class SeparationSettings(SettingsModel):
    """- keep_ratio : la plaque garde les proportions de l'image (la hauteur suit la largeur) ;
    - plate_w, plate_h : taille de la plaque de verre (mm) ;
    - framing : FRAMING_CROP (recadrer) ou FRAMING_STRETCH (étirer), seulement sans proportions gardées ;
    - crop_zoom, crop_x, crop_y : recadrage (%, 100 = toute l'image ; position, 50 = centré) ;
    - gain : engraissement du point du calque noir (0 à 20, en %) ;
    - support : préréglage du calque couleur (SUPPORT_PRESETS), SUPPORT_CUSTOM quand on règle à la main ;
    - saturation, lightness : calque couleur (%, 100 = inchangé) ;
    - print_dpi : résolution du calque couleur imprimé ;
    - mirror_print : calque couleur imprimé en miroir ;
    - diffusion, intensity : simulation du rétroéclairage (diffusion de la lumière en centièmes de mm,
      intensité en %) ;
    - collapsed : rubriques repliées de l'onglet (clés séparées par des virgules).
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
        """Valeurs par défaut des réglages que « Réinitialiser » remet."""
        return {name: default for name, (_cast, default) in cls.FIELDS.items() if name not in cls.NOT_RESET}

    def crop_active(self):
        """Le recadrage (zoom, position) s'applique : proportions libres et cadrage « Recadrer »."""
        return not self.keep_ratio and self.framing == FRAMING_CROP

    def frame_args(self):
        """(cadrage, zoom, ox, oy) réellement appliqués. Proportions de l'image gardées, ou « Étirer » : zoom et
        position ignorés."""
        if self.keep_ratio:
            return (FRAMING_CROP, 1.0, 0.5, 0.5)
        if self.framing != FRAMING_CROP:
            return (self.framing, 1.0, 0.5, 0.5)
        return (FRAMING_CROP, self.crop_zoom / 100.0, self.crop_x / 100.0, self.crop_y / 100.0)

    def preset_changes(self, changes):
        """Réglages à changer après `changes` : le préréglage du support choisi, ou « Personnalisé » quand un de
        ses réglages a bougé à la main. {} : rien à faire."""
        if "support" in changes:
            preset = SUPPORT_PRESETS.get(self.support)
            return dict(zip(PRESET_FIELDS, preset)) if preset else {}
        moved = self.support != SUPPORT_CUSTOM and set(changes) & set(PRESET_FIELDS)
        if moved and tuple(self.get(name) for name in PRESET_FIELDS) != SUPPORT_PRESETS[self.support]:
            return {"support": SUPPORT_CUSTOM}
        return {}

    def fits_a4(self):
        """La plaque tient sur une feuille A4 : le PDF d'impression sera créé."""
        return tient_sur_a4(self.plate_w, self.plate_h)

    def collapsed_sections(self):
        return {key for key in self.collapsed.split(",") if key}
