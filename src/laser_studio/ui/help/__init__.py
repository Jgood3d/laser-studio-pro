"""Documentation en ligne : ouvre une page du site (DOC_URL) dans le navigateur du système."""

from urllib.parse import urljoin

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import QMessageBox

from laser_studio.core.constants import DOC_LANGUAGES, DOC_URL, HELP_HOME
from laser_studio.i18n import get_current_language, tr

__all__ = ["doc_url", "open_documentation"]


def doc_url(page=HELP_HOME, language=None):
    """Adresse complète de `page`, lien relatif au site (« aide/outil-boite/ »), dans la langue de l'interface
    (`language` : celle-là plutôt) : le site français est à la racine, chaque traduction dans son dossier."""
    language = language or get_current_language()
    folder = f"{language}/" if language in DOC_LANGUAGES else ""
    return urljoin(DOC_URL + folder, page)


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
