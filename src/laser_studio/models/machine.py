"""Settings of the machine: bed, laser spot, limits ("Paramètres du graveur" (engraver settings) page)."""
from laser_studio.models.settings import SettingsModel


class MachineConfig(SettingsModel):
    """Physical settings of the engraver, remembered in each machine profile.

    - bed_w, bed_h: width and depth of the bed (mm);
    - focal: size of the laser spot (mm);
    - max_speed: maximum speed (mm/min); accel: acceleration (mm/s²).

    The key names of a saved machine profile (w, h, focal, max_speed, accel) are used by to_profile /
    PROFILE_KEYS.
    """

    LABEL = "Machine"
    FIELDS = {
        "bed_w": (float, 300.0),
        "bed_h": (float, 200.0),
        "focal": (float, 0.10),
        "max_speed": (float, 6000.0),
        "accel": (float, 500.0),
    }
    # Réglage -> clé dans un profil machine enregistré.
    PROFILE_KEYS = {"bed_w": "w", "bed_h": "h", "focal": "focal",
                    "max_speed": "max_speed", "accel": "accel"}

    # Réglage -> clé dans un projet enregistré (le plateau seulement : le reste suit le profil machine).
    PROJECT_KEYS = {"bed_w": "machine_bed_w_mm", "bed_h": "machine_bed_h_mm"}
    # Réglage -> clé des préférences machine (retrouvées au prochain démarrage, sans projet).
    PREFERENCE_KEYS = {**PROJECT_KEYS, "focal": "machine_focal_mm"}

    def to_project(self):
        """Settings in the format of a saved project.

        Returns:
            {project key: value}.
        """
        return {key: self._values[name] for name, key in self.PROJECT_KEYS.items()}

    def load_project(self, data):
        """Reapply the bed of a project; absent (old project): current size kept.

        Args:
            data: project dictionary.

        Returns:
            The changed settings.
        """
        return self.update(**{name: data[key] for name, key in self.PROJECT_KEYS.items() if key in data})

    def to_preferences(self):
        """Settings in the format of the machine preferences.

        Returns:
            {preference key: value}.
        """
        return {key: self._values[name] for name, key in self.PREFERENCE_KEYS.items()}

    def load_preferences(self, get):
        """Take over the preferences read by `get(key)`; absent (None): current value kept, unreadable: ignored (see
        update).

        Args:
            get: function reading a preference by key.

        Returns:
            The changed settings.
        """
        values = {name: get(key) for name, key in self.PREFERENCE_KEYS.items()}
        return self.update(**{name: value for name, value in values.items() if value is not None})

    def to_profile(self):
        """Settings in the format of a saved machine profile.

        Returns:
            {profile key: value}.
        """
        return {key: self._values[name] for name, key in self.PROFILE_KEYS.items()}

    def apply_profile(self, profile):
        """Reapply a saved machine profile. Bed and spot absent: current values kept; speed and acceleration absent:
        default values (profile saved before they were added).

        Args:
            profile: machine profile.

        Returns:
            The changed settings.
        """
        fields = {name: profile[key] for name, key in self.PROFILE_KEYS.items() if key in profile}
        for name in ("max_speed", "accel"):
            fields.setdefault(name, self.FIELDS[name][1])
        return self.update(**fields)
