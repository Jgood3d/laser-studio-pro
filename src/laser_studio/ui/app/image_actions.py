"""Actions of the toolbar on the image of the displayed tab.

    image_actions = ImageToolbarActions(app_actions, current_tab=tabs.currentWidget, dialogs=dialogs)
    image_actions.add(separation_tab, has_image=separation.has_image,
                      rotate=..., clear=separation.clear)
    tabs.currentChanged.connect(image_actions.update_state)

"Rotate" and "Delete" are shared by the toolbar and the floating bars of the image tabs of the Tools menu
(Separation, PNG ⇒ SVG, Relief): they act on the image of the displayed tab, and are greyed out when this tab has
no image.
"""
from dataclasses import dataclass
from collections.abc import Callable

from PyQt6.QtCore import QObject

from laser_studio.i18n import tr


@dataclass
class ImageTarget:
    """What the actions do with the image of a tab.

    has_image(): an image is loaded; rotate(clockwise): rotates it by a quarter turn; clear(): removes it.
    `confirm_clear`: ask for confirmation before clear() (False if clear() asks itself).
    """
    has_image: Callable[[], bool]
    rotate: Callable[[bool], None]
    clear: Callable[[], None]
    confirm_clear: bool = True


class ImageToolbarActions(QObject):
    """`actions`: AppActions; current_tab(): displayed tab; `dialogs`: UserDialogs (confirmation of the deletion)."""

    def __init__(self, actions, *, current_tab, dialogs, parent=None):
        super().__init__(parent)
        self.actions = actions
        self._current_tab = current_tab
        self.dialogs = dialogs
        self._targets = {}

    def add(self, tab, **target):
        """Tab `tab` whose actions transform the image (see ImageTarget).

        Args:
            tab: tab widget that shows an image.
            target: keyword arguments of ImageTarget.
        """
        self._targets[tab] = ImageTarget(**target)

    def current(self):
        """ImageTarget of the displayed tab, or None for a tab without image.

        Returns:
            The ImageTarget of the displayed tab, or None.
        """
        return self._targets.get(self._current_tab())

    def update_state(self, *_args):
        """Actions enabled only if the displayed tab has a loaded image. Called on tab change, on loading and on
        deleting an image.

        Args:
            _args: ignored arguments of the connected signals.
        """
        target = self.current()
        self.actions.set_image_actions_enabled(bool(target and target.has_image()))

    def rotate(self, clockwise):
        """Rotate the image of the displayed tab by a quarter turn.

        Args:
            clockwise: True to rotate a quarter turn clockwise, False for the other way.
        """
        target = self.current()
        if target is not None:
            target.rotate(clockwise)

    def delete(self):
        """Remove the image of the displayed tab, after confirmation."""
        target = self.current()
        if target is None:
            return
        if target.confirm_clear and not self.dialogs.confirm_yes_no(tr("image.delete_title"),
                                                                    tr("image.delete_question")):
            return
        target.clear()
