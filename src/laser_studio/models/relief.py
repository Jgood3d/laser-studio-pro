"""Réglages de l'onglet « Gravure en relief » : taille et résolution de la gravure, couches, passes, vitesse et
puissance du laser, courbe de profondeur. Les champs de l'onglet y sont liés (ui/binding.py) ; la génération et
la carte des couches les lisent ici, jamais dans les widgets.

    settings = ReliefSettings()
    settings.update(levels=12, power=70)
    levels = to_levels(image, settings.levels, gamma=settings.gamma)
"""
from laser_studio.image.relief import GAMMA_RANGE, LEVELS_RANGE
from laser_studio.gcode.relief import CUT_MARGIN_RANGE, CUT_RECT, CUT_SHAPES, PASSES_PER_LEVEL_RANGE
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
    - cut : découper autour du relief après la gravure (vitesse, puissance, passes… : ceux du calque de découpe) ;
    - cut_shape : forme de la découpe, « rect » (rectangle) ou « ellipse » (cercle si la taille est carrée) ;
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
        "cut": (bool, False),
        "cut_shape": (str, CUT_RECT),
        "cut_margin_mm": (float, 2.0),
    }
    CHOICES = {"cut_shape": CUT_SHAPES}

    def update(self, **fields):
        """Comme SettingsModel.update, avec les bornes de la gravure en relief : couches, passes par couche et
        courbe de profondeur sont ramenées dans leurs plages, vitesse et puissance restent positives."""
        bounds = {"levels": LEVELS_RANGE, "passes_per_level": PASSES_PER_LEVEL_RANGE, "gamma": GAMMA_RANGE,
                  "power": (0.0, 100.0), "speed": (1.0, 100000.0), "lines_mm": (0.5, 50.0),
                  "smoothing_mm": (0.0, 5.0), "pass_depth_mm": (0.0, 10.0),
                  "cut_margin_mm": CUT_MARGIN_RANGE}
        for name, (low, high) in bounds.items():
            if name in fields:
                try:
                    fields[name] = min(max(float(fields[name]), low), high)
                except (TypeError, ValueError):
                    del fields[name]          # valeur illisible : SettingsModel la signalerait de la même façon
        return super().update(**fields)

    @property
    def total_passes(self):
        """Passes au plus pour ces réglages : une par couche, répétée passes_per_level fois (le relief réel en
        a moins si l'image n'atteint pas la couche la plus profonde)."""
        return self.levels * self.passes_per_level

    @property
    def max_depth_mm(self):
        """Profondeur maximale estimée (mm) : épaisseur par passe x passes ; 0 si l'épaisseur n'est pas connue."""
        return self.pass_depth_mm * self.total_passes
