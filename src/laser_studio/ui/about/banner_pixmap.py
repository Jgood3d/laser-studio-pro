"""Banner of the application, shown in "About"."""

from PyQt6.QtGui import QPixmap

from laser_studio.core.constants import BANNER_FILENAME
from laser_studio.core.paths import find_resource, resource_candidates
from laser_studio.i18n import tr
from laser_studio.ui.utils import scaled_to_width_hidpi


class AboutBannerPixmap(QPixmap):
    """Banner of the application, reduced to `width` logical pixels.

    The image is looked for in resources/ beside the executable, then in the PyInstaller bundle (see
    find_resource). `ratio` is the scale of the screen, so that it stays sharp in high resolution.
    """

    FILENAME = BANNER_FILENAME

    def __init__(self, width, ratio):
        path = find_resource(self.FILENAME)
        super().__init__(path or "")
        self.path = path
        if not self.isNull():
            self.swap(scaled_to_width_hidpi(self, width, ratio))

    def error_message(self):
        """Error message instead of the banner, or None if loaded.

        Returns:
            The translated message (file missing or unreadable) to show instead of the banner, or None if it
            loaded.
        """
        if self.path is None:
            return tr("ui.banner_missing").format(
                paths="\n".join(resource_candidates(self.FILENAME))
            )
        if self.isNull():
            return tr("ui.banner_unreadable").format(path=self.path)
        return None
