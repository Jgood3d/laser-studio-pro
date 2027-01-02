"""Sheet laid on the bed: the size of the canvas of "Préparer" (prepare), chosen among the usual ones or typed.

    sheet = SheetConfig()
    sheet.update(width=297.0, height=210.0)      # A4; 0 × 0: the whole bed of the machine
    sheet.size(machine)                          # (297.0, 210.0)

The bed (models/machine.py) stays what the checks before engraving look at: a sheet only changes what is drawn on.
"""
from laser_studio.models.settings import SettingsModel

# (name, width, height) in mm, landscape; without a name: called by its size in cm.
STANDARD_SHEETS = (("A5", 210.0, 148.0), ("A4", 297.0, 210.0), ("A3", 420.0, 297.0),
                   ("", 200.0, 200.0), ("", 300.0, 200.0), ("", 300.0, 300.0), ("", 400.0, 300.0))
MIN_SIDE_MM, MAX_SIDE_MM = 10.0, 3000.0
_TOL_MM = 0.01


def sheet_name(width, height):
    """Short name of a sheet: "A4" in both directions, "30 × 20 cm" for a usual panel, otherwise its size in mm.

    Args:
        width: width in mm.
        height: height in mm.

    Returns:
        The name, the same in every language.
    """
    for name, w, h in STANDARD_SHEETS:
        if (width, height) in ((w, h), (h, w)):
            return name or f"{width / 10:g} × {height / 10:g} cm"
    return f"{width:g} × {height:g} mm"


def exceeds_bed(width, height, machine):
    """True if the sheet does not fit on the bed in this direction.

    Args:
        width: width in mm.
        height: height in mm.
        machine: MachineConfig giving the bed.

    Returns:
        True if it is larger than the bed.
    """
    return width > machine.bed_w + _TOL_MM or height > machine.bed_h + _TOL_MM


class SheetConfig(SettingsModel):
    """Chosen sheet, its lower left corner on the origin of the bed; `width` and `height` in mm, both 0 for the whole
    bed. Saved in the project.
    """

    LABEL = "Feuille"
    FIELDS = {"width": (float, 0.0), "height": (float, 0.0)}
    PROJECT_KEYS = {"width": "sheet_w_mm", "height": "sheet_h_mm"}

    @property
    def is_bed(self):
        """True when the canvas is the whole bed of the machine."""
        return not (self.width and self.height)

    def size(self, machine):
        """Size of the canvas.

        Args:
            machine: MachineConfig giving the bed.

        Returns:
            (width, height) in mm: the sheet, or the bed without a sheet.
        """
        return (machine.bed_w, machine.bed_h) if self.is_bed else (self.width, self.height)

    def room(self, machine):
        """Part of the sheet that the machine reaches, where an imported image must fit.

        Args:
            machine: MachineConfig giving the bed.

        Returns:
            (width, height) in mm.
        """
        width, height = self.size(machine)
        return min(width, machine.bed_w), min(height, machine.bed_h)

    def choose(self, width, height):
        """Take a sheet of this size; an unusable size (damaged project) gives the whole bed.

        Args:
            width: width in mm, 0 for the bed.
            height: height in mm, 0 for the bed.

        Returns:
            What changed.
        """
        try:
            width, height = float(width), float(height)
        except (TypeError, ValueError):
            width = height = 0.0
        if not all(MIN_SIDE_MM <= side <= MAX_SIDE_MM for side in (width, height)):
            width = height = 0.0
        return self.update(width=width, height=height)

    def to_project(self):
        """Settings in the format of a saved project.

        Returns:
            {project key: value}.
        """
        return {key: self._values[name] for name, key in self.PROJECT_KEYS.items()}

    def load_project(self, data):
        """Take the sheet of a project; an old project has none: the whole bed.

        Args:
            data: project dictionary.

        Returns:
            What changed.
        """
        return self.choose(data.get("sheet_w_mm", 0.0), data.get("sheet_h_mm", 0.0))
