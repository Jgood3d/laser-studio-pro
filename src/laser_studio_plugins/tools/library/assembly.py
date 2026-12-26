"""Setting common to the assembled models of the library (slots, tenons): the clearance of the slots, without Qt."""

# Jeu des fentes commun aux modèles assemblés (fente = épaisseur du bois + jeu), réglable dans la fiche (« clearance »).
DEFAULT_CLEARANCE = 0.1


def clearance(values):
    """Requested clearance of the slots (mm), DEFAULT_CLEARANCE if missing (old settings, tests).

    Args:
        values: settings of the model.

    Returns:
        The clearance in mm.
    """
    return float(values.get("clearance", DEFAULT_CLEARANCE))
