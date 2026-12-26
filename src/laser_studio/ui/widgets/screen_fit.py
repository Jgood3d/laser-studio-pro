"""Windows bounded to the screen: on a laptop at 125 % or 150 % (1536 × 816, 1280 × 672 logical pixels), a window
larger than the available area hides its buttons under the edge.

    fit_to_screen(dialog, 1320, 900)      # wanted size, bounded to the screen; minimum bounded likewise
    size = available_size(dialog)          # available area minus the title bar
"""
from PyQt6.QtCore import QSize, Qt

# Barre de titre d'une fenêtre (Windows 11, en pixels logiques), comptée au moins : avant l'affichage, le cadre
# n'est pas connu.
TITLE_BAR = 31


def title_bar_height(window):
    """Height of the title bar of `window` (frame included): the one measured once the window is shown, at least
    TITLE_BAR (before display, the frame is not yet known).

    Args:
        window: top level window.

    Returns:
        The height in pixels, at least TITLE_BAR.
    """
    return max(window.frameGeometry().height() - window.geometry().height(), TITLE_BAR)


def available_size(window):
    """Size that the content of `window` can take: the available area of its screen (task bar removed), minus its
    title bar.

    Args:
        window: top level window.

    Returns:
        The QSize left to its content.
    """
    area = window.screen().availableGeometry()
    return QSize(area.width(), area.height() - title_bar_height(window))


def fit_to_screen(window, width=None, height=None):
    """Opening size (`width` × `height`, by default the current size) and minimum size of `window`, bounded to the
    available area of its screen, title bar included. A minimum imposed by the layout larger than the screen is
    brought back to the screen (the content scrolls or tightens instead of leaving the screen). A window not yet
    placed (neither move nor restoreGeometry) is centred on its parent window, title bar included in the screen:
    Qt does not count a frame it does not know yet.

    Args:
        window: top level window.
        width: wanted width in pixels, None for the current one.
        height: wanted height in pixels, None for the current one.
    """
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
