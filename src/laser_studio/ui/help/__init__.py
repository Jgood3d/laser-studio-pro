"""Web pages opened in the browser of the system: online documentation (DOC_URL), videos, online test generator."""

from urllib.parse import urljoin

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import QMessageBox

from laser_studio.core.constants import (
    DOC_LANGUAGES, DOC_URL, HELP_HOME, TEST_GENERATOR_BETA_URL, TEST_GENERATOR_URL, YOUTUBE_URL,
)
from laser_studio.i18n import get_current_language, tr

__all__ = ["doc_url", "open_documentation", "open_test_generator", "open_videos"]


def doc_url(page=HELP_HOME, language=None):
    """Complete address of `page`, link relative to the site ("aide/outil-boite/"), in the language of the interface
    (`language`: that one instead): the French site is at the root, each translation in its folder.

    Args:
        page: page as a link relative to the site, such as "aide/outil-boite/".
        language: language code, None for that of the interface.

    Returns:
        The absolute URL.
    """
    language = language or get_current_language()
    folder = f"{language}/" if language in DOC_LANGUAGES else ""
    return urljoin(DOC_URL + folder, page)


def open_documentation(page=HELP_HOME, parent=None):
    """Open `page` of the site in the browser; if it does not open, give the address to copy.

    Args:
        page: page as a link relative to the site.
        parent: parent of the message box.

    Returns:
        True if the browser opened, False after showing the address to copy.
    """
    return _open_in_browser(doc_url(page), tr("menu.help.documentation"), "help.open_failed", parent)


def open_videos(parent=None):
    """Open the YouTube channel of the project in the browser; if it does not open, give the address to copy.

    Args:
        parent: parent of the message box.

    Returns:
        True if the browser opened, False after showing the address to copy.
    """
    return _open_in_browser(YOUTUBE_URL, tr("menu.help.videos"), "help.videos_open_failed", parent)


def open_test_generator(parent=None, beta=False):
    """Open the online test generator (MGL, by Kpc29Laser) in the browser; if it does not open, give the address to
    copy.

    Args:
        parent: parent of the message box.
        beta: True for the beta version of the generator.

    Returns:
        True if the browser opened, False after showing the address to copy.
    """
    return _open_in_browser(TEST_GENERATOR_BETA_URL if beta else TEST_GENERATOR_URL, tr("tab.test_matrix"),
                            "matrix.online_open_failed", parent)


def _open_in_browser(url, title, failed_key, parent):
    """Open `url` in the browser; if it does not open, show the message `failed_key` with the address to copy.

    Args:
        url: web address.
        title: title of the message box.
        failed_key: translation key of the message, with an {url} field.
        parent: parent of the message box.

    Returns:
        True if the browser opened, False after showing the address to copy.
    """
    if QDesktopServices.openUrl(QUrl(url)):
        return True
    box = QMessageBox(QMessageBox.Icon.Warning, title,
                      tr(failed_key).format(url=f'<a href="{url}">{url}</a>'), parent=parent)
    box.setTextFormat(Qt.TextFormat.RichText)
    box.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
    box.exec()
    return False
