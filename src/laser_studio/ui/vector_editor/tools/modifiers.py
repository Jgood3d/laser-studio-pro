"""Touches de modification, les mêmes pour tous les outils (comme Inkscape, Illustrator, Figma) :

- Maj contraint : carré, cercle, angle par pas de ANGLE_STEP, déplacement sur un seul axe ;
- Alt part du centre (rectangle, ellipse) ou d'un bord (cercle, polygone), et duplique en déplaçant ;
- Ctrl coupe l'accroche (extrémités et grille) le temps du geste ; Ctrl ou Maj + clic ajoute à la sélection.

Elles sont relues à chaque mouvement de la souris : appuyer ou relâcher pendant un geste change l'aperçu."""
import math

from PyQt6.QtCore import QPointF, Qt

# shortcut: pas fixe ; à mettre dans les préférences de l'éditeur si on le demande.
ANGLE_STEP = 15.0


def shift(event):
    return bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier)


def alt(event):
    return bool(event.modifiers() & Qt.KeyboardModifier.AltModifier)


def ctrl(event):
    return bool(event.modifiers() & Qt.KeyboardModifier.ControlModifier)


def snap_angle(start, end, step_deg=ANGLE_STEP):
    """`end` tourné autour de `start` jusqu'au multiple de `step_deg` le plus proche, à la même distance."""
    dx, dy = end.x() - start.x(), end.y() - start.y()
    length = math.hypot(dx, dy)
    if length == 0:
        return QPointF(end)
    step = math.radians(step_deg)
    angle = round(math.atan2(dy, dx) / step) * step
    return QPointF(start.x() + length * math.cos(angle), start.y() + length * math.sin(angle))


def along_axis(dx, dy):
    """Déplacement (dx, dy) ramené sur l'axe où il est le plus grand (Maj pendant un déplacement)."""
    return (dx, 0.0) if abs(dx) >= abs(dy) else (0.0, dy)
