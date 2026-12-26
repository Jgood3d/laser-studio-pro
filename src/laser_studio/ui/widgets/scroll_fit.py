"""Scrolling settings area: wide enough to show the whole column, without horizontal bar."""
from PyQt6.QtWidgets import QApplication, QScrollArea


def fit_scroll_width(scroll: QScrollArea, max_screen_ratio: float = 0.6) -> None:
    """Set the minimum width of `scroll` to that of its content (plus the vertical bar), bounded to a share of the
    screen: the left column of the generators is no longer cut on the right.

    Args:
        scroll: scroll area with its content.
        max_screen_ratio: largest share of the screen width.
    """
    widget = scroll.widget()
    if widget is None:
        return
    width = widget.sizeHint().width() + scroll.verticalScrollBar().sizeHint().width() + 2 * scroll.frameWidth() + 4
    screen = QApplication.primaryScreen()
    if screen is not None:
        width = min(width, int(screen.availableGeometry().width() * max_screen_ratio))
    scroll.setMinimumWidth(width)
