"""Accueil du canevas vide, au centre : commencer (importer un fichier, dessiner, partir d'un modèle) ou reprendre
un projet récent ; masqué dès qu'un objet est sur le canevas, ou par « Dessiner » pour dessiner à la main (carte
commune : ui/widgets/start_hint.py).

    hint = EmptyCanvasHint(canvas)
    hint.command.connect(tab.command)            # « import », « library », « box »… (menu « Partir d'un modèle »)
    hint.set_recent_projects(paths)              # projets récents, du plus récent au plus ancien
    hint.recent_requested.connect(project.open_path)
    hint.open_requested.connect(project.open)
"""
import datetime
import os

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QMenu, QToolButton

from laser_studio.i18n import tr
from laser_studio.plugin_loader import tool_plugins
from laser_studio.ui.utils import palette_icon
from laser_studio.ui.widgets.start_hint import StartHint

# (nom, clé du libellé, icône Breeze) des trois façons de commencer.
BUTTONS = (
    ("import", "vector.empty_import", "document-import"),
    ("draw", "vector.empty_draw", "draw-freehand"),
    ("model", "vector.empty_model", "document-new-from-template"),
)
# Projets récents montrés dans l'accueil (le menu Fichier les garde tous).
RECENT_SHOWN = 4


def _without_emoji(label):
    """Libellé sans son emoji de tête (📦, 🧩), qui ferait doublon avec l'icône."""
    return label.split(" ", 1)[-1] if label and not label[0].isalnum() else label


def relative_date(mtime, now=None):
    """« aujourd'hui », « hier », « il y a 3 jours », « il y a 2 mois » : date d'un fichier, en jours de calendrier."""
    today = datetime.date.today() if now is None else datetime.date.fromtimestamp(now)
    days = (today - datetime.date.fromtimestamp(mtime)).days
    if days <= 0:
        return tr("vector.empty_recent_today")
    if days == 1:
        return tr("vector.empty_recent_yesterday")
    if days < 60:                       # « il y a 1 mois » : pas avant 2 mois, sans accord singulier
        return tr("vector.empty_recent_days").format(n=days)
    return tr("vector.empty_recent_months").format(n=days // 30)


class EmptyCanvasHint(StartHint):
    """Posé au centre de `canvas` (VectorCanvasView), visible tant que son document est vide."""

    recent_requested = pyqtSignal(str)        # chemin d'un projet récent
    open_requested = pyqtSignal()             # « Ouvrir un autre projet… »

    def __init__(self, canvas):
        self.canvas = canvas
        document = canvas.document
        # « Dessiner » : l'accueil s'efface jusqu'au prochain objet ajouté (un canevas vidé le remontre).
        self.dismissed = False
        self._recent = []
        recent = [(f"recent{i}", "", "document-open-recent") for i in range(RECENT_SHOWN)]
        super().__init__(canvas, tr("vector.empty_title"), [
            (None, [(name, tr(key), icon) for name, key, icon in BUTTONS], 40),
            (tr("vector.empty_resume"),
             recent + [("open_project", tr("vector.empty_open_other"), "document-open")], 22),
        ], is_empty=lambda: not document.objects and not self.dismissed)
        self.layout().addWidget(self._label(tr("vector.empty_drop"), ""))
        draw = self.buttons["draw"]
        draw.clicked.disconnect()                   # pas une commande de l'onglet : l'accueil s'efface, c'est tout
        draw.clicked.connect(self.dismiss)
        for i in range(RECENT_SHOWN):
            button = self.buttons[f"recent{i}"]
            button.clicked.disconnect()
            button.clicked.connect(lambda _checked=False, i=i: self.recent_requested.emit(self._recent[i]))
        self.buttons["open_project"].clicked.disconnect()
        self.buttons["open_project"].clicked.connect(self.open_requested)
        self._model_menu()
        self.set_recent_projects([])
        for signal in (document.object_added, document.objects_reset):     # un projet ouvert compte aussi
            signal.connect(self._forget_dismiss)
        for signal in (document.object_added, document.object_removed, document.objects_reset):
            signal.connect(self.refresh)

    def _model_menu(self):
        """« Partir d'un modèle » : un menu, la bibliothèque d'abord, puis un générateur par outil du registre."""
        button = self.buttons["model"]
        button.clicked.disconnect()
        menu = QMenu(button)
        tools = tool_plugins()
        for group in ([tool for tool in tools if tool.start], [tool for tool in tools if not tool.start]):
            if group and not menu.isEmpty():
                menu.addSeparator()
            for tool in group:
                action = menu.addAction(palette_icon(tool.icon, self.palette()),
                                        _without_emoji(tr(tool.start or tool.title)))
                action.triggered.connect(lambda _checked=False, key=tool.key: self.command.emit(key))
        button.setMenu(menu)
        button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)

    def set_recent_projects(self, paths):
        """Les RECENT_SHOWN premiers projets de `paths` : nom et date relative ; la rangée garde « Ouvrir un autre
        projet… » même sans projet récent."""
        self._recent = list(paths)[:RECENT_SHOWN]
        for i in range(RECENT_SHOWN):
            button = self.buttons[f"recent{i}"]
            if i < len(self._recent):
                path = self._recent[i]
                try:
                    when = relative_date(os.path.getmtime(path))
                except OSError:
                    when = ""
                button.setText(f"{os.path.splitext(os.path.basename(path))[0]}\n{when}".strip())
                button.setToolTip(path)
            button.setVisible(i < len(self._recent))
        self.refresh()

    def dismiss(self):
        """Bouton « Dessiner » : l'accueil s'efface pour laisser dessiner."""
        self.dismissed = True
        self.refresh()

    def _forget_dismiss(self, *_args):
        if self.canvas.document.objects:
            self.dismissed = False
