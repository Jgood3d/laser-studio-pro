"""GRBL configuration: laser command, maximum power, homing, overscan, back and forth shift, start and end G-Code,
$$ settings ("Configuration GRBL" page).
"""
from laser_studio.models.settings import SettingsModel

LASER_COMMANDS = ("M4", "M3")          # dans l'ordre de la liste de la page
OVERSCAN_FIXED, OVERSCAN_PERCENT = 0, 1
ROTARY_AXES = ("Y", "A")               # axe du rotatif : Y (à la place de Y) ou A (axe dédié, en degrés)
ROTARY_DRIVES = ("chuck", "roller")    # mandrin ou rouleaux

DEFAULT_START_GCODE = "G21 ; Unités mm\nG90 ; Absolu"
DEFAULT_END_GCODE = "M5 ; Extinction Laser\nG0 X0 Y0 ; Retour origine"


class GrblConfig(SettingsModel):
    """Settings of the engraver control, remembered in each machine profile (the mechanical settings: homing,
    overscan, shift, continuously; the rest when the profile is updated).

    - laser_cmd: "M4" (dynamic power) or "M3" (constant);
    - smax: S value of the maximum power ($30);
    - homing_enabled: "Inclure $H" (include $H) at the start of the job;
    - overscan_enabled, overscan_mode (OVERSCAN_FIXED / OVERSCAN_PERCENT), overscan_dist_mm, overscan_pct:
      overscan;
    - scan_offset_mm: shift of the return lines;
    - safe_cut_order: cutting of inner shapes first;
    - piece_by_piece: vector layers part by part (each part engraved then cut before the next), saved in the
      project;
    - merge_edges: an edge common to two cutting contours is cut only once (vector/merge_edges.py), saved in the
      project;
    - countdown_s: countdown before engraving, in seconds (0: none), to put on one's goggles;
    - rotary_enabled, rotary_axis, rotary_drive, rotary_object_mm, rotary_roller_mm, rotary_mm_per_turn: rotary
      axis (see gcode/rotary.py); `rotary_enabled` is NOT saved in the profiles: it stays unchecked at each
      start, so as never to launch a flat job with the rotary by mistake;
    - start_gcode, end_gcode: G-Code added at the start and end of the job;
    - grbl_settings: text of the full GRBL settings ($$).
    """

    LABEL = "GRBL"
    FIELDS = {
        "laser_cmd": (str, "M4"),
        "smax": (int, 1000),
        "homing_enabled": (bool, True),
        "overscan_enabled": (bool, True),
        "overscan_mode": (int, OVERSCAN_FIXED),
        "overscan_dist_mm": (float, 2.5),
        "overscan_pct": (float, 5.0),
        "scan_offset_mm": (float, 0.0),
        # Puissance du laser pendant le cadrage, en % du S-Max : assez pour voir le point sans marquer. Certaines
        # diodes ne s'allument qu'à partir de 1 ou 2 % ; 0 : cadrage laser éteint.
        "frame_power_pct": (float, 0.5),
        "safe_cut_order": (bool, True),
        "piece_by_piece": (bool, False),
        "merge_edges": (bool, False),
        # Secondes de compte à rebours avant la gravure (le temps de mettre ses lunettes) ; 0 : aucun.
        "countdown_s": (int, 5),
        "start_gcode": (str, DEFAULT_START_GCODE),
        "end_gcode": (str, DEFAULT_END_GCODE),
        "grbl_settings": (str, ""),
        "rotary_enabled": (bool, False),
        "rotary_axis": (str, "Y"),
        "rotary_drive": (str, "chuck"),
        "rotary_object_mm": (float, 60.0),
        "rotary_roller_mm": (float, 20.0),
        "rotary_mm_per_turn": (float, 360.0),
    }
    TYPED_FIELDS = ("start_gcode", "end_gcode", "grbl_settings")
    CHOICES = {
        "laser_cmd": LASER_COMMANDS,
        "overscan_mode": (OVERSCAN_FIXED, OVERSCAN_PERCENT),
        "rotary_axis": ROTARY_AXES,
        "rotary_drive": ROTARY_DRIVES,
    }

    # Réglages propres à la mécanique de la machine, mémorisés EN CONTINU
    # dans son profil (voir MachineProfilesController.store_memory). Le mode
    # du surbalayage est enregistré par son code (0 = distance fixe,
    # 1 = pourcentage).
    MECHANICAL_FIELDS = ("homing_enabled", "scan_offset_mm", "overscan_enabled",
                         "overscan_mode", "overscan_dist_mm", "overscan_pct", "frame_power_pct", "countdown_s",
                         "rotary_axis", "rotary_drive", "rotary_object_mm", "rotary_roller_mm",
                         "rotary_mm_per_turn")
    # Enregistrés quand le profil est mis à jour (« Mettre à jour »).
    PROFILE_FIELDS = ("start_gcode", "end_gcode", "grbl_settings") + MECHANICAL_FIELDS

    def to_project(self):
        """Settings saved in a project: safe cutting order, part by part work and single cut of common edges (the
        rest follows the machine profile).

        Returns:
            {setting: value}.
        """
        return {"safe_cut_order": self.safe_cut_order, "piece_by_piece": self.piece_by_piece,
                "merge_edges": self.merge_edges}

    def load_project(self, data):
        """Reapply the settings of a project; absent (old project): safe order, all engraving before cutting (the
        default values).

        Args:
            data: project dictionary.

        Returns:
            The changed settings.
        """
        return self.update(safe_cut_order=data.get("safe_cut_order", True),
                           piece_by_piece=data.get("piece_by_piece", False),
                           merge_edges=data.get("merge_edges", False))

    def mechanical_values(self):
        """Mechanical settings, in the format of a machine profile.

        Returns:
            {setting: value}.
        """
        return {name: self._values[name] for name in self.MECHANICAL_FIELDS}

    def to_profile(self):
        """Settings saved in a machine profile: start and end G-Code, full GRBL settings ($$) and mechanical
        settings.

        Returns:
            {setting: value}.
        """
        return {name: self._values[name] for name in self.PROFILE_FIELDS}

    def apply_profile(self, profile):
        """Reapply a saved machine profile. An absent setting (profile saved before it was added) keeps its value,
        except the back and forth shift which returns to 0; an unreadable value is ignored (an unreadable shift
        returns to 0). The GRBL settings are never sent to the machine here. Return what changed.

        Args:
            profile: machine profile.

        Returns:
            The changed settings.
        """
        fields = {name: profile[name] for name in self.PROFILE_FIELDS
                  if name in profile and name not in ("overscan_mode", "scan_offset_mm")}
        if profile.get("overscan_mode") in self.CHOICES["overscan_mode"]:
            fields["overscan_mode"] = profile["overscan_mode"]
        try:
            fields["scan_offset_mm"] = float(profile.get("scan_offset_mm", 0.0))
        except (TypeError, ValueError):
            fields["scan_offset_mm"] = 0.0
        return self.update(**fields)
