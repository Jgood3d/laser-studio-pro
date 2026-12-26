"""Placement of the job on the bed: image size, offset, coordinate origin, engraving resolution and reordering of
the paths. The interface fields are bound to it (ui/binding.py); generation, framing, projects and machine
profiles read it here, never from the widgets.

    placement = JobPlacement()
    placement.update(offset_x=5.0)
    params = JobParams(**placement.geometry(), ...)
"""
from laser_studio.core.constants import ORIGIN_BOTTOM_LEFT, ORIGIN_CENTER
from laser_studio.i18n import TRANSLATIONS
from laser_studio.image.resolution import focal_to_lmm
from laser_studio.models.settings import SettingsModel

# Libellé enregistré par une ancienne version (texte affiché, dans n'importe quelle langue) -> code de l'origine.
_ORIGIN_LABEL_KEYS = {ORIGIN_BOTTOM_LEFT: "ui.origin_bottom_left", ORIGIN_CENTER: "ui.origin_center"}


def normalize_origin(value):
    """Origin code (ORIGIN_BOTTOM_LEFT or ORIGIN_CENTER) for a code or an old translated label; None if the value is
    not recognized.

    Args:
        value: origin code or old translated label.

    Returns:
        The code, or None.
    """
    for code, key in _ORIGIN_LABEL_KEYS.items():
        if value == code or value in TRANSLATIONS[key].values():
            return code
    return None


class JobPlacement(SettingsModel):
    """Where and how the job is placed on the bed.

    - width_mm, height_mm: size of the image to engrave (mm);
    - origin: coordinate origin, ORIGIN_BOTTOM_LEFT or ORIGIN_CENTER;
    - offset_x, offset_y: offset of the job relative to the origin (mm);
    - lines_mm: default resolution of images (lines/mm), that of the laser focal (follow_focal);
    - optimize_path: reorder the vector paths to reduce idle moves.
    """

    LABEL = "Placement du job"
    FIELDS = {
        "width_mm": (float, 100.0),
        "height_mm": (float, 100.0),
        "origin": (str, ORIGIN_BOTTOM_LEFT),
        "offset_x": (float, 0.0),
        "offset_y": (float, 0.0),
        "lines_mm": (float, 10.0),
        "optimize_path": (bool, True),
    }
    CHOICES = {"origin": (ORIGIN_BOTTOM_LEFT, ORIGIN_CENTER)}
    # Réglage -> clé dans un projet enregistré.
    PROJECT_KEYS = {"width_mm": "w_mm", "height_mm": "h_mm", "origin": "origin_pos",
                    "offset_x": "offset_x", "offset_y": "offset_y", "lines_mm": "lmm"}

    def geometry(self):
        """Size and position of the job, in the format of JobParams.

        Returns:
            Dictionary of the size, origin and offsets.
        """
        v = self._values
        return {"width_mm": v["width_mm"], "height_mm": v["height_mm"], "origin_pos": v["origin"],
                "offset_x": v["offset_x"], "offset_y": v["offset_y"]}

    def reset_position(self, profile):
        """"Nouveau" (new): offsets at zero and origin of the machine profile (`profile`, dict or None); the default
        one if the profile has none.

        Args:
            profile: machine profile dictionary, or None.

        Returns:
            The changed settings.
        """
        origin = normalize_origin((profile or {}).get("origin")) or self.FIELDS["origin"][1]
        return self.update(origin=origin, offset_x=self.FIELDS["offset_x"][1], offset_y=self.FIELDS["offset_y"][1])

    def follow_focal(self, focal):
        """Default resolution of images matched to the laser focal (`focal` in mm): one line per spot width.

        Args:
            focal: laser spot in mm.

        Returns:
            The changed settings.
        """
        return self.update(lines_mm=focal_to_lmm(focal))

    def to_project(self):
        """Settings in the format of a saved project.

        Returns:
            {project key: value}.
        """
        return {key: self._values[name] for name, key in self.PROJECT_KEYS.items()}

    def load_project(self, data):
        """Reapply a project; an absent key (old project) takes its default value, an unreadable origin keeps the
        current value.

        Args:
            data: project dictionary.

        Returns:
            The changed settings.
        """
        fields = {name: data.get(key, self.FIELDS[name][1]) for name, key in self.PROJECT_KEYS.items()}
        fields["origin"] = normalize_origin(fields["origin"]) or self.origin
        return self.update(**fields)

    def to_profile(self):
        """Coordinate origin, saved in a machine profile.

        Returns:
            {"origin": code}.
        """
        return {"origin": self.origin}

    def apply_profile(self, profile):
        """Reapply the origin of a profile, if it is recognized.

        Args:
            profile: machine profile.

        Returns:
            The changed settings.
        """
        origin = normalize_origin(profile.get("origin"))
        return self.update(origin=origin) if origin else {}
