"""Online documentation: open a page of the site (DOC_URL) in the browser of the system."""

from urllib.parse import urljoin

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import QMessageBox

from laser_studio.core.constants import DOC_LANGUAGES, DOC_URL, HELP_HOME
from laser_studio.i18n import get_current_language, tr

__all__ = ["doc_url", "open_documentation"]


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
    url = doc_url(page)
    if QDesktopServices.openUrl(QUrl(url)):
        return True
    box = QMessageBox(QMessageBox.Icon.Warning, tr("menu.help.documentation"),
                      tr("help.open_failed").format(url=f'<a href="{url}">{url}</a>'), parent=parent)
    box.setTextFormat(Qt.TextFormat.RichText)
    box.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
    box.exec()
    return False
