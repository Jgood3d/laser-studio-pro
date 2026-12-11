"""Réglages de l'onglet « Gravure en relief » : taille et résolution de la gravure, couches, passes, vitesse et
puissance du laser, courbe de profondeur. Les champs de l'onglet y sont liés (ui/binding.py) ; la génération et
la carte des couches les lisent ici, jamais dans les widgets.

    settings = ReliefSettings()
    settings.update(levels=12, power=70)
    levels = to_levels(image, settings.levels, gamma=settings.gamma)
"""
from laser_studio.image.relief import GAMMA_RANGE, LEVELS_RANGE, parse_depths
from laser_studio.gcode.relief import (
    CUT_MARGIN_RANGE, CUT_RECT, CUT_SHAPES, HATCH_MODES, HATCH_REVERSE, PASSES_PER_LEVEL_RANGE,
)
from laser_studio.models.settings import SettingsModel


class ReliefSettings(SettingsModel):
    """- width_mm, height_mm : taille du relief sur la matière (mm) ;
    - lines_mm : résolution de la gravure (lignes/mm) ;
    - levels : nombre de couches (la profondeur maximale en compte autant) ;
    - passes_per_level : fois où chaque couche est gravée de suite ;
    - speed (mm/min), power (%) : réglages du laser, les mêmes à chaque passe ;
    - pass_depth_mm : épaisseur retirée par une passe, mesurée avec la matrice de test (sert à estimer la
      profondeur maximale ; 0 : inconnue) ;
    - gamma : courbe de profondeur (1 = linéaire) ;
    - smoothing_mm : lissage qui adoucit les marches entre couches (mm) ;
    - invert : le clair est le plus profond (carte de hauteur d'un creux, d'un moule) ;
    - auto_levels, black_point, white_point : étirer le contraste de l'image : les gris ≤ black_point deviennent le
      plus profond, ceux ≥ white_point la surface (automatiques : 1 % et 99 % des points de l'image) ;
    - ignore_background, background_margin_mm : ne graver que le sujet de l'image (image.relief.subject_mask) et une
      marge autour (mm) ; le fond reste à la surface ;
    - measured_depths : profondeurs (mm) mesurées sur la matrice de test en relief pour 1, 2, 3… passes (texte, voir
      image.relief.parse_depths) ; si elles sont valides, la carte des couches suit cette courbe, avec autant de
      couches que de mesures et une passe par couche (levels, passes_per_level et gamma n'ont plus d'effet) ;
    - hatch : sens des lignes de chaque passe (gcode.relief.HATCH_MODES) : par défaut, les mêmes lignes parcourues
      dans l'autre sens à chaque passe ;
    - cut : découper autour du relief après la gravure (vitesse, puissance, passes… : ceux du calque de découpe) ;
    - cut_shape : forme de la découpe, « rect » (rectangle), « ellipse » (cercle si la taille est carrée) ou
      « silhouette » (contour du sujet de l'image) ;
    - cut_margin_mm : marge entre le bord du relief et la découpe (mm).
    """

    LABEL = "Gravure en relief"
    FIELDS = {
        "width_mm": (float, 100.0),
        "height_mm": (float, 100.0),
        "lines_mm": (float, 10.0),
        "levels": (int, 8),
        "passes_per_level": (int, 1),
        "speed": (float, 3000.0),
        "power": (float, 80.0),
        "pass_depth_mm": (float, 0.0),
        "gamma": (float, 1.0),
        "smoothing_mm": (float, 0.0),
        "invert": (bool, False),
        "auto_levels": (bool, False),
        "black_point": (int, 0),
        "white_point": (int, 255),
        "ignore_background": (bool, False),
        "background_margin_mm": (float, 0.0),
        "measured_depths": (str, ""),
        "hatch": (str, HATCH_REVERSE),
        "cut": (bool, False),
        "cut_shape": (str, CUT_RECT),
        "cut_margin_mm": (float, 2.0),
    }
    CHOICES = {"cut_shape": CUT_SHAPES, "hatch": tuple(HATCH_MODES)}
    TYPED_FIELDS = ("measured_depths",)

    def update(self, **fields):
        """Comme SettingsModel.update, avec les bornes de la gravure en relief : couches, passes par couche et
        courbe de profondeur sont ramenées dans leurs plages, vitesse et puissance restent positives."""
        bounds = {"levels": LEVELS_RANGE, "passes_per_level": PASSES_PER_LEVEL_RANGE, "gamma": GAMMA_RANGE,
                  "power": (0.0, 100.0), "speed": (1.0, 100000.0), "lines_mm": (0.5, 50.0),
                  "smoothing_mm": (0.0, 5.0), "pass_depth_mm": (0.0, 10.0),
                  "cut_margin_mm": CUT_MARGIN_RANGE, "black_point": (0, 254), "white_point": (1, 255),
                  "background_margin_mm": (-10.0, 20.0)}
        for name, (low, high) in bounds.items():
            if name in fields:
                try:
                    fields[name] = min(max(float(fields[name]), low), high)
                except (TypeError, ValueError):
                    del fields[name]          # valeur illisible : SettingsModel la signalerait de la même façon
        for name in ("black_point", "white_point"):
            if name in fields:
                fields[name] = int(round(fields[name]))
        changes = super().update(**fields)
        if self.white_point <= self.black_point:            # le point blanc reste au-dessus du point noir
            if "white_point" in fields and "black_point" not in fields:
                changes.update(super().update(black_point=self.white_point - 1))
            else:
                changes.update(super().update(white_point=self.black_point + 1))
        depths = self.depth_values
        if depths and (self.levels != len(depths) or self.passes_per_level != 1):
            # Une courbe mesurée donne elle-même les couches : une par mesure, une passe chacune.
            changes.update(super().update(levels=len(depths), passes_per_level=1))
        return changes

    # Clé du projet enregistré : tous les réglages du relief sont rangés sous elle, pour ne jamais se mêler à ceux
    # des autres modèles (vitesse, puissance, taille…).
    PROJECT_KEY = "relief"
    # Réglage non enregistré : les lignes/mm sont celles du placement du job (reprises à chaque changement).
    NOT_SAVED = ("lines_mm",)

    def to_project(self):
        """Réglages au format d'un projet enregistré : {\"relief\": {nom: valeur}}. L'image source n'est pas
        enregistrée ; les lignes/mm non plus, elles suivent celles du placement."""
        return {self.PROJECT_KEY: {name: value for name, value in self._values.items()
                                   if name not in self.NOT_SAVED}}

    def load_project(self, data):
        """Réapplique un projet ; sans clé « relief » (ancien projet) ou pour un réglage absent, la valeur par
        défaut. Un réglage illisible est ignoré (SettingsModel.update). Renvoie ce qui a changé."""
        saved = data.get(self.PROJECT_KEY) if isinstance(data, dict) else None
        saved = saved if isinstance(saved, dict) else {}
        fields = {name: saved.get(name, default) for name, (_cast, default) in self.FIELDS.items()
                  if name not in self.NOT_SAVED}
        return self.update(**fields)

    @property
    def depth_values(self):
        """Profondeurs mesurées valides (mm, croissantes), ou None s'il n'y en a pas (champ vide ou illisible)."""
        return parse_depths(self.measured_depths)

    @property
    def total_passes(self):
        """Passes au plus pour ces réglages : une par couche, répétée passes_per_level fois (le relief réel en
        a moins si l'image n'atteint pas la couche la plus profonde)."""
        return self.levels * self.passes_per_level

    @property
    def max_depth_mm(self):
        """Profondeur maximale estimée (mm) : la dernière mesure si la courbe est mesurée, sinon épaisseur par passe
        x passes ; 0 si l'épaisseur n'est pas connue."""
        if self.depth_values:
            return self.depth_values[-1]
        return self.pass_depth_mm * self.total_passes
