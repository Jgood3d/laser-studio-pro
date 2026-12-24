"""Documentation en ligne : ouvre une page du site (DOC_URL) dans le navigateur du système."""

from urllib.parse import urljoin

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import QMessageBox

from laser_studio.core.constants import DOC_URL, HELP_HOME
from laser_studio.i18n import tr

__all__ = ["doc_url", "open_documentation"]


def doc_url(page=HELP_HOME):
    """Adresse complète de `page`, lien relatif au site (« aide/outil-boite/ »)."""
    return urljoin(DOC_URL, page)


def open_documentation(page=HELP_HOME, parent=None):
    """Ouvre `page` du site dans le navigateur ; s'il ne s'ouvre pas, donne l'adresse à recopier."""
    url = doc_url(page)
    if QDesktopServices.openUrl(QUrl(url)):
        return True
    box = QMessageBox(QMessageBox.Icon.Warning, tr("menu.help.documentation"),
                      tr("help.open_failed").format(url=f'<a href="{url}">{url}</a>'), parent=parent)
    box.setTextFormat(Qt.TextFormat.RichText)
    box.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
    box.exec()
    return False
