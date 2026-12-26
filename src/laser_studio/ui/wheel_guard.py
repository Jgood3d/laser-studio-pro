"""The wheel does not change a value by accident: over a numeric field, a list or a slider which does not have the
focus (one scrolls a settings panel and the mouse passes over it), it scrolls the area which contains it instead
of changing the power or the speed unnoticed. After a click in the field, the wheel sets it normally.

    install_wheel_guard(QApplication.instance())     # once for the whole application
"""
import atexit

from PyQt6.QtCore import QEvent, QObject, Qt
from PyQt6.QtWidgets import (QAbstractScrollArea, QAbstractSlider, QAbstractSpinBox, QApplication, QComboBox,
                             QScrollBar)

GUARDED = (QAbstractSpinBox, QComboBox, QAbstractSlider)


def _scroll_area(widget):
    """Scrollable area which contains `widget` (settings panel, tab), or None."""
    parent = widget.parentWidget()
    while parent is not None:
        if isinstance(parent, QAbstractScrollArea):
            return parent
        parent = parent.parentWidget()
    return None


class WheelGuard(QObject):
    """Event filter of the application (see install_wheel_guard)."""

    def eventFilter(self, watched, event):
        """Redirect the wheel of an unfocused field to the scrollable area.

        Args:
            watched: object that receives the event.
            event: Qt event.

        Returns:
            True if the wheel event was taken from an unfocused field.
        """
        # Une barre de défilement est un curseur, mais c'est elle qui fait défiler la zone : jamais filtrée.
        if event.type() != QEvent.Type.Wheel or not isinstance(watched, GUARDED) or isinstance(watched, QScrollBar):
            return False
        if watched.focusPolicy() == Qt.FocusPolicy.WheelFocus:
            watched.setFocusPolicy(Qt.FocusPolicy.StrongFocus)     # la molette ne lui donne plus le focus
        if watched.hasFocus():
            return False                                            # champ choisi : la molette le règle
        area = _scroll_area(watched)
        if area is not None:
            QApplication.sendEvent(area.viewport(), event)          # la zone défile
        return True


def install_wheel_guard(app):
    """Install the filter on the whole application, only once (it belongs to the application). It is removed just
    before Python ends: a Python filter left on the application would still be called by Qt while Python is
    ending, and would make it crash. Returns the filter.

    Args:
        app: the QApplication.

    Returns:
        The installed filter.
    """
    guard = app.findChild(WheelGuard)
    if guard is None:
        guard = WheelGuard(app)
        app.installEventFilter(guard)
        atexit.register(_remove, app, guard)
    return guard


def _remove(app, guard):
    try:
        app.removeEventFilter(guard)
    except RuntimeError:                       # application déjà détruite
        pass
