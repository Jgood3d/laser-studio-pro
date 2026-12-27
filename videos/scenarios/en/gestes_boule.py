"""Gesture of the English Christmas bauble video (05-outil-boule-de-noel.md): in English, the fill drop-down list
and a pattern button both show "None", and a click by label would hit the button."""
from PyQt6.QtWidgets import QComboBox

import gestes


def liste_remplissage(g):
    """Click the fill drop-down list (displayed value "None"), not the "None" pattern button."""
    liste = next(w for w in g.visibles(QComboBox) if gestes.texte(w) == "None")
    yield from g.clique(gestes.Cible(liste))
