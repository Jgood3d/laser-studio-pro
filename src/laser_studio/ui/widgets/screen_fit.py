"""Fenêtres bornées à l'écran : sur un portable à 125 % ou 150 % (1536 × 816, 1280 × 672 pixels logiques), une
fenêtre plus grande que la surface disponible cache ses boutons sous le bord.

    fit_to_screen(dialog, 1320, 900)      # taille voulue, bornée à l'écran ; minimum borné de même
    size = available_size(dialog)          # surface disponible moins la barre de titre
"""
from PyQt6.QtCore import QSize, Qt

# Barre de titre d'une fenêtre (Windows 11, en pixels logiques), comptée au moins : avant l'affichage, le cadre
# n'est pas connu.
TITLE_BAR = 31


def title_bar_height(window):
    """Hauteur de la barre de titre de `window` (cadre compris) : celle mesurée une fois la fenêtre montrée, au
    moins TITLE_BAR (avant l'affichage, le cadre n'est pas encore connu)."""
    return max(window.frameGeometry().height() - window.geometry().height(), TITLE_BAR)


def available_size(window):
    """Taille que peut prendre le contenu de `window` : la surface disponible de son écran (barre des tâches ôtée),
    moins sa barre de titre."""
    area = window.screen().availableGeometry()
    return QSize(area.width(), area.height() - title_bar_height(window))


def fit_to_screen(window, width=None, height=None):
    """Taille d'ouverture (`width` × `height`, par défaut la taille actuelle) et taille minimale de `window`, bornées
    à la surface disponible de son écran, barre de titre comprise. Un minimum imposé par la mise en page plus
    grand que l'écran est ramené à l'écran (le contenu défile ou se resserre au lieu de sortir de l'écran). Une
    fenêtre pas encore placée (ni move ni restoreGeometry) est centrée sur sa fenêtre parente, barre de titre
    comprise dans l'écran : Qt ne compte pas un cadre qu'il ne connaît pas encore."""
    available = available_size(window)
    minimum = window.minimumSizeHint().expandedTo(window.minimumSize())
    if minimum.width() > available.width() or minimum.height() > available.height():
        window.setMinimumSize(minimum.boundedTo(available))
    wanted = QSize(width if width is not None else window.width(), height if height is not None else window.height())
    window.resize(wanted.boundedTo(available))
    parent = window.parentWidget()
    if parent is None or window.testAttribute(Qt.WidgetAttribute.WA_Moved):
        return
    area = window.screen().availableGeometry()
    width, height = window.width(), window.height() + title_bar_height(window)
    center = parent.window().frameGeometry().center()
    x = min(max(center.x() - width // 2, area.left()), area.right() + 1 - width)
    y = min(max(center.y() - height // 2, area.top()), area.bottom() + 1 - height)
    window.move(max(x, area.left()), max(y, area.top()))
