"""Settings of the "Gravure en relief" (relief engraving) tab: size and resolution of the engraving, layers, passes,
speed and power of the laser, depth curve. The fields of the tab are bound to them (ui/binding.py); the
generation and the layer map read them here, never from the widgets.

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
    """- width_mm, height_mm: size of the relief on the material (mm);
    - lines_mm: engraving resolution (lines/mm);
    - levels: number of layers (the maximum depth counts as many);
    - passes_per_level: times each layer is engraved in a row;
    - speed (mm/min), power (%): laser settings, the same at each pass;
    - pass_depth_mm: thickness removed by one pass, measured with the test matrix (used to estimate the maximum
      depth; 0: unknown);
    - gamma: depth curve (1 = linear);
    - smoothing_mm: smoothing that softens the steps between layers (mm);
    - invert: light is the deepest (height map of a hollow, of a mould);
    - auto_levels, black_point, white_point: stretch the contrast of the image: grays ≤ black_point become the
      deepest, those ≥ white_point the surface (automatic: 1 % and 99 % of the points of the image);
    - ignore_background, background_margin_mm: only engrave the subject of the image (image.relief.subject_mask)
      and a margin around (mm); the background stays at the surface;
    - measured_depths: depths (mm) measured on the relief test matrix for 1, 2, 3… passes (text, see
      image.relief.parse_depths); if they are valid, the layer map follows this curve, with as many layers as
      measures and one pass per layer (levels, passes_per_level and gamma have no more effect);
    - hatch: direction of the lines of each pass (gcode.relief.HATCH_MODES): by default, the same lines travelled
      in the other direction at each pass;
    - cut: cut around the relief after engraving (speed, power, passes…: those of the cutting layer);
    - cut_shape: shape of the cut, "rect" (rectangle), "ellipse" (circle if the size is square) or "silhouette"
      (contour of the subject of the image);
    - cut_margin_mm: margin between the edge of the relief and the cut (mm).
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
        """Like SettingsModel.update, with the bounds of relief engraving: layers, passes per layer and depth curve
        are brought into their ranges, speed and power remain positive.

        Args:
            **fields: settings to change.

        Returns:
            The changed settings.
        """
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
        """Settings in the format of a saved project: `{"relief": {name: value}}`. The source image is not saved;
        neither are the lines/mm, they follow those of the placement.

        Returns:
            {"relief": {name: value}}.
        """
        return {self.PROJECT_KEY: {name: value for name, value in self._values.items()
                                   if name not in self.NOT_SAVED}}

    def load_project(self, data):
        """Reapply a project; without "relief" key (old project) or for an absent setting, the default value. An
        unreadable setting is ignored (SettingsModel.update). Return what changed.

        Args:
            data: project dictionary.

        Returns:
            The changed settings.
        """
        saved = data.get(self.PROJECT_KEY) if isinstance(data, dict) else None
        saved = saved if isinstance(saved, dict) else {}
        fields = {name: saved.get(name, default) for name, (_cast, default) in self.FIELDS.items()
                  if name not in self.NOT_SAVED}
        return self.update(**fields)

    @property
    def depth_values(self):
        """Valid measured depths (mm, increasing), or None if there are none (empty or unreadable field)."""
        return parse_depths(self.measured_depths)

    @property
    def total_passes(self):
        """Passes at most for these settings: one per layer, repeated passes_per_level times (the real relief has
        fewer if the image does not reach the deepest layer).
        """
        return self.levels * self.passes_per_level

    @property
    def max_depth_mm(self):
        """Estimated maximum depth (mm): the last measure if the curve is measured, otherwise thickness per pass x
        passes; 0 if the thickness is unknown.
        """
        if self.depth_values:
            return self.depth_values[-1]
        return self.pass_depth_mm * self.total_passes
