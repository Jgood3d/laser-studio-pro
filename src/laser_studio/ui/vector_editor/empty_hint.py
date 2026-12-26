"""Welcome of the empty canvas, in the centre: start (import a file, draw, start from a model) or resume a recent
project; hidden as soon as an object is on the canvas, or by "Dessiner" (draw) to draw by hand (shared card:
ui/widgets/start_hint.py).

    hint = EmptyCanvasHint(canvas)
    hint.command.connect(tab.command)            # "import", "library", "box"… ("Start from a model" menu)
    hint.set_recent_projects(paths)              # recent projects, from newest to oldest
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

# (name, label key, Breeze icon) of the three ways to start.
BUTTONS = (
    ("import", "vector.empty_import", "document-import"),
    ("draw", "vector.empty_draw", "draw-freehand"),
    ("model", "vector.empty_model", "document-new-from-template"),
)
# Recent projects shown on the welcome screen (the File menu keeps them all).
RECENT_SHOWN = 4


def _without_emoji(label):
    """Label without its leading emoji (📦, 🧩), which would duplicate the icon."""
    return label.split(" ", 1)[-1] if label and not label[0].isalnum() else label


def relative_date(mtime, now=None):
    """"today", "yesterday", "3 days ago", "2 months ago": date of a file, in calendar days.

    Args:
        mtime: modification time of the file, in seconds since the epoch.
        now: reference time in seconds since the epoch, None for today.

    Returns:
        The translated relative date, in calendar days.
    """
    today = datetime.date.today() if now is None else datetime.date.fromtimestamp(now)
    days = (today - datetime.date.fromtimestamp(mtime)).days
    if days <= 0:
        return tr("vector.empty_recent_today")
    if days == 1:
        return tr("vector.empty_recent_yesterday")
    if days < 60:                       # "il y a 1 mois" (1 month ago): not before 2 months, without singular agreement
        return tr("vector.empty_recent_days").format(n=days)
    return tr("vector.empty_recent_months").format(n=days // 30)


class EmptyCanvasHint(StartHint):
    """Placed in the centre of `canvas` (VectorCanvasView), visible as long as its document is empty."""

    recent_requested = pyqtSignal(str)        # path of a recent project
    open_requested = pyqtSignal()             # "Ouvrir un autre projet…" (open another project)

    def __init__(self, canvas):
        self.canvas = canvas
        document = canvas.document
        # "Dessiner" (draw): the welcome screen fades until the next added object (an emptied canvas shows it again).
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
        draw.clicked.disconnect()                   # not a command of the tab: the welcome screen fades, that is all
        draw.clicked.connect(self.dismiss)
        for i in range(RECENT_SHOWN):
            button = self.buttons[f"recent{i}"]
            button.clicked.disconnect()
            button.clicked.connect(lambda _checked=False, i=i: self.recent_requested.emit(self._recent[i]))
        self.buttons["open_project"].clicked.disconnect()
        self.buttons["open_project"].clicked.connect(self.open_requested)
        self._model_menu()
        self.set_recent_projects([])
        for signal in (document.object_added, document.objects_reset):     # an opened project counts too
            signal.connect(self._forget_dismiss)
        for signal in (document.object_added, document.object_removed, document.objects_reset):
            signal.connect(self.refresh)

    def _model_menu(self):
        """"Partir d'un modèle" (start from a model): a menu, the library first, then one generator per tool of the
        registry.
        """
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
        """The first RECENT_SHOWN projects of `paths`: name and relative date; the row keeps "Open another project…"
        even without recent project.

        Args:
            paths: paths of the recent project files, most recent first.
        """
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
        """"Dessiner" (draw) button: the welcome disappears to let one draw."""
        self.dismissed = True
        self.refresh()

    def _forget_dismiss(self, *_args):
        if self.canvas.document.objects:
            self.dismissed = False
