"""Gesture of the English Christmas bauble video (05-outil-boule-de-noel.md): in English, the fill drop-down list
and a hanger button both show "None", and a click by label would hit the button."""
from PyQt6.QtWidgets import QComboBox, QScrollArea

import gestes


def liste_remplissage(g):
    """Click the fill drop-down list (displayed value "None"), not the "None" hanger button."""
    liste = next(w for w in g.visibles(QComboBox) if gestes.texte(w) == "None")
    zone = liste.parentWidget()
    while zone is not None and not isinstance(zone, QScrollArea):
        zone = zone.parentWidget()
    if zone is not None:                     # below the visible part of the panel: scroll first, as trouver() does
        zone.ensureWidgetVisible(liste)
        yield 300
    yield from g.clique(gestes.Cible(liste))
