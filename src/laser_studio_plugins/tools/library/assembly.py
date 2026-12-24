"""Réglage commun aux modèles assemblés de la bibliothèque (fentes, tenons) : le jeu des fentes, sans Qt."""

# Jeu des fentes commun aux modèles assemblés (fente = épaisseur du bois + jeu), réglable dans la fiche (« clearance »).
DEFAULT_CLEARANCE = 0.1


def clearance(values):
    """Jeu des fentes demandé (mm), DEFAULT_CLEARANCE s'il manque (anciens réglages, tests)."""
    return float(values.get("clearance", DEFAULT_CLEARANCE))
