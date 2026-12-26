"""Main toolbar, on the header row.

The list of buttons is customizable (issue #190): configuration loaded from the preferences, rebuilt on the fly;
beyond VISIBLE_ACTIONS icons, the rest goes into a "…" menu. Always present, aligned on the right: full screen
and the ko-fi support button. "Generate the G-Code" is no longer there: "Graver" computes by itself (Job menu,
F5, search F3).
"""

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import (
    QMenu,
    QSizePolicy,
    QToolBar,
    QToolButton,
    QWidget,
)

from laser_studio.i18n import tr
from laser_studio.ui.app.menu.toolbar_config import (
    SEPARATOR,
    action_for_id,
    load_toolbar_actions,
    save_toolbar_actions,
)
from laser_studio.ui.buy_me_a_coffee import BuyMeACoffeeButton

# Icônes montrées dans la barre ; les suivantes vont dans son menu « … ».
VISIBLE_ACTIONS = 5


class AppToolBar(QToolBar):
    """Toolbar: shortcuts of the menu, image and G-code.

    It takes up the actions of AppActions (same icon, label, shortcut and state as in the menu) and adds, at the
    far right, full screen and the ko-fi support button. The connection to the engraver is in the machine panel
    (ConnectionPanel).
    """

    # Demande d'ouverture de la page de personnalisation (Paramètres).
    customize_requested = pyqtSignal()

    def __init__(self, actions, parent=None):
        super().__init__(tr("toolbar.main"), parent)
        self.setObjectName("main_toolbar")
        self.setMovable(False)
        # Icônes seules, libellé en infobulle (une entrée sans icône hors
        # Linux affiche son libellé).
        self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        self._actions = actions
        # Identifiant de chaque action ajoutée à la barre (pour le menu contextuel).
        self._action_ids = {}  # QAction -> id
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._on_context_menu)

        self.rebuild()

    # -- construction / reconstruction

    def rebuild(self, action_ids=None):
        """Empty the bar and rebuild it from `action_ids` (or the preferences).

        Args:
            action_ids: identifiers of actions and separators, None to read the preferences.
        """
        if action_ids is None:
            action_ids = load_toolbar_actions()
        self.clear()
        self._action_ids.clear()

        # La barre partage la rangée de l'en-tête : au-delà de VISIBLE_ACTIONS icônes, la suite va dans « … ».
        more = None
        shown = 0
        for action_id in action_ids:
            if action_id == SEPARATOR:
                if more is None:
                    self.addSeparator()
                else:
                    more.addSeparator()
                continue
            action = action_for_id(self._actions, action_id)
            if action is None:
                continue
            if shown == VISIBLE_ACTIONS:
                more = self._more_menu()
            (self if more is None else more).addAction(action)
            self._action_ids[action] = action_id
            shown += 1

        # Plein écran + soutien du projet, alignés à droite.
        # Si fullscreen est déjà dans la liste personnalisée, on ne le double pas.
        has_fullscreen = "fullscreen" in action_ids
        self.addWidget(self._spacer())
        if not has_fullscreen:
            self.addAction(self._actions.fullscreen)
            self._action_ids[self._actions.fullscreen] = "fullscreen"
        self.addWidget(BuyMeACoffeeButton(self.iconSize().height()))

    def apply_and_save(self, action_ids):
        """Save the configuration and rebuild the bar immediately.

        Args:
            action_ids: identifiers of actions and separators chosen by the user.

        Returns:
            The list actually saved, unknown identifiers removed.
        """
        cleaned = save_toolbar_actions(action_ids)
        self.rebuild(cleaned)
        return cleaned

    # -- widgets fixes

    def _more_menu(self):
        """"…" button at the end of the bar and its menu, for the icons which do not fit in the row."""
        button = QToolButton()
        button.setText("…")
        button.setToolTip(tr("toolbar.more"))
        button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = QMenu(button)
        button.setMenu(menu)
        self.addWidget(button)
        return menu

    @staticmethod
    def _spacer():
        """Expanding spacer: pushes the following widgets to the right."""
        spacer = QWidget()
        spacer.setObjectName("toolbar_spacer")         # fond de la barre, pas celui des fenêtres (theme.py)
        spacer.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
        )
        return spacer

    # -- menu contextuel

    def _on_context_menu(self, pos):
        menu = QMenu(self)
        customize = menu.addAction(tr("toolbar.customize"))
        customize.triggered.connect(self.customize_requested.emit)

        # Clic sur un bouton d'action → proposer de le retirer.
        child = self.childAt(pos)
        action = None
        if child is not None:
            # QToolButton sous-jacent porte l'action via defaultAction().
            default = getattr(child, "defaultAction", lambda: None)()
            if isinstance(default, QAction) and default in self._action_ids:
                action = default
        if action is not None:
            action_id = self._action_ids[action]
            remove = menu.addAction(tr("toolbar.remove_action"))
            remove.triggered.connect(lambda: self._remove_action(action_id))

        menu.exec(self.mapToGlobal(pos))

    def _remove_action(self, action_id):
        ids = [i for i in load_toolbar_actions() if i != action_id]
        # Évite une barre vide de boutons personnalisables.
        if not any(i != SEPARATOR for i in ids):
            return
        self.apply_and_save(ids)
