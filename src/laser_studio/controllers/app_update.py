"""Message "Laser Studio Pro X.Y.Z is available", above the tabs, after the start. Nothing is downloaded or installed:
the button opens the installation page of the site.

The latest version is the one GitHub shows as "Latest": the address releases/latest leads to releases/tag/vX.Y.Z. Only
this address is read. The releases of the design library are never "Latest".
"""
import re
import urllib.error

from PyQt6.QtCore import QObject

from laser_common.https import InsecureAddress, open_url
from laser_studio.core import update_check
from laser_studio.core.debug_log import get_logger
from laser_studio.core.version import APP_VERSION
from laser_studio.i18n import tr
from laser_studio.ui.widgets.quiet_call import QuietCall

log = get_logger()

LATEST_URL = "https://github.com/Jgood3d/laser-studio-pro/releases/latest"
TIMEOUT_S = 8
_TAG = re.compile(r"/releases/tag/v(\d+\.\d+\.\d+)$")


def latest_version(opener=open_url):
    """Ask GitHub for the latest version. Without Qt: called in a thread.

    Args:
        opener: function opening an address, replaceable for tests.

    Returns:
        "3.1.0", or None if no version is published under such a number.
    """
    with opener(LATEST_URL, TIMEOUT_S) as response:
        match = _TAG.search(response.geturl())
    return match.group(1) if match else None


def is_newer(version, current):
    """Compare two version numbers.

    Args:
        version: "3.1.0".
        current: "3.0.9", maybe followed by a suffix.

    Returns:
        True if `version` is readable and above `current`.
    """
    numbers = [re.match(r"(\d+)\.(\d+)\.(\d+)", text) if isinstance(text, str) else None
               for text in (version, current)]
    if None in numbers:
        return False
    new, old = (tuple(int(n) for n in match.groups()) for match in numbers)
    return new > old


class AppUpdateController(QObject):
    """`bar`: NoticeBar of the window; `open_page()`: opens the installation page; `fetch()`: latest version."""

    def __init__(self, bar, open_page, fetch=latest_version, current=APP_VERSION, parent=None):
        super().__init__(parent)
        self._bar = bar
        self._fetch = fetch
        self._current = current
        self._version = None
        self._call = QuietCall(self)
        bar.accepted.connect(open_page)
        bar.closed.connect(lambda: update_check.dismiss(update_check.APP, self._version))

    def start(self):
        """Tell about the version already known, and ask GitHub once a day."""
        if not update_check.allowed():
            return
        self._tell(update_check.last_answer(update_check.APP))
        if update_check.due(update_check.APP):
            self._call.start(self._fetch, self._answered)

    def _answered(self, version, error):
        if error is not None:
            expected = isinstance(error, (OSError, urllib.error.URLError, InsecureAddress))
            log.info("Nouvelle version : recherche impossible (%s: %s)", type(error).__name__, error,
                     exc_info=None if expected else error)
            return
        update_check.remember(update_check.APP, version)
        self._tell(version)

    def _tell(self, version):
        if (update_check.allowed() and is_newer(version, self._current)
                and not update_check.dismissed(update_check.APP, version)):
            self._version = version
            self._bar.show_text(tr("app_update.available").format(version=version, current=self._current))
