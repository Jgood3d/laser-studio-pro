"""Settings pages gathered in one window, like the settings of VS Code: the list of categories on the left, the
chosen page on the right, each in its scrollable area.

    categories = SettingsCategories([("machine_params", "Paramètres du graveur", page), ("grbl", "GRBL", page2)])
    categories.show_page("grbl")
"""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QKeySequence, QShortcut
from PyQt6.QtWidgets import QHBoxLayout, QListWidget, QScrollArea, QStackedWidget, QWidget

from laser_studio.core.constants import HELP_HOME
from laser_studio.ui.help import open_documentation

LIST_WIDTH = 200
# Taille minimale de la fenêtre « Paramètres » : l'éditeur des macros (liste et détail côte à côte) y tient,
# les pages Caméra et Compagnon s'y affichent sans ascenseur.
MIN_WIDTH, MIN_HEIGHT = 1180, 720


class SettingsCategories(QWidget):
    """`pages`: (key, title, already built page); the pages remain the same objects, the code which reads their
    widgets keeps working.
    """

    scrolls_itself = True       # SettingsWindow ne l'enveloppe pas dans une seconde zone défilante

    def __init__(self, pages, parent=None):
        super().__init__(parent)
        self.keys = [key for key, _title, _page in pages]
        self._pages = [page for _key, _title, page in pages]
        self.list = QListWidget()
        self.list.setFixedWidth(LIST_WIDTH)
        self.list.setStyleSheet("QListWidget::item { padding: 6px 10px; }")
        self.list.setProperty("role", "sidebar")          # liste des catégories : panneau latéral
        self.stack = QStackedWidget()
        for _key, title, page in pages:
            self.list.addItem(title)
            if not isinstance(page, QScrollArea):
                scroll = QScrollArea()
                scroll.setWidgetResizable(True)
                scroll.setWidget(page)
                page = scroll
            self.stack.addWidget(page)
        self.list.currentRowChanged.connect(self.stack.setCurrentIndex)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.list)
        layout.addWidget(self.stack, 1)
        self.list.setCurrentRow(0)
        self.setMinimumSize(MIN_WIDTH, MIN_HEIGHT)
        QShortcut(QKeySequence(Qt.Key.Key_F1), self, activated=self._show_help)

    def _show_help(self):
        # La page d'aide de la catégorie choisie, sinon l'accueil de l'aide.
        open_documentation(getattr(self._pages[self.list.currentRow()], "HELP_PAGE", HELP_HOME), self)

    def show_page(self, key):
        """Show the page `key` (and select it in the list).

        Args:
            key: key of a page of `keys`.
        """
        self.list.setCurrentRow(self.keys.index(key))

    def current_key(self):
        """Key of the displayed page.

        Returns:
            The key of the displayed page.
        """
        return self.keys[self.list.currentRow()]
