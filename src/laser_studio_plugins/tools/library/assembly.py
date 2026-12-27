"""Setting common to the assembled models of the library (slots, tenons): the clearance of the slots, without Qt."""

# Slot clearance shared by the assembled models (slot = wood thickness + clearance), set in the sheet ("clearance").
DEFAULT_CLEARANCE = 0.1


def clearance(values):
    """Requested clearance of the slots (mm), DEFAULT_CLEARANCE if missing (old settings, tests).

    Args:
        values: settings of the model.

    Returns:
        The clearance in mm.
    """
    return float(values.get("clearance", DEFAULT_CLEARANCE))
