"""Zone de réglages à défilement : assez large pour montrer toute la colonne, sans barre horizontale."""
from PyQt6.QtWidgets import QApplication, QScrollArea


def fit_scroll_width(scroll: QScrollArea, max_screen_ratio: float = 0.6) -> None:
    """Fixe la largeur minimale de `scroll` à celle de son contenu (plus la barre verticale), bornée à une part de
    l'écran : la colonne de gauche des générateurs n'est plus coupée à droite."""
    widget = scroll.widget()
    if widget is None:
        return
    width = widget.sizeHint().width() + scroll.verticalScrollBar().sizeHint().width() + 2 * scroll.frameWidth() + 4
    screen = QApplication.primaryScreen()
    if screen is not None:
        width = min(width, int(screen.availableGeometry().width() * max_screen_ratio))
    scroll.setMinimumWidth(width)
