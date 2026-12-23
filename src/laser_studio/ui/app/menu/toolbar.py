"""Barre d'outils principale, sur la rangée de l'en-tête.

La liste des boutons est personnalisable (issue #190) : configuration
chargée depuis les préférences, reconstruite à la volée ; au-delà de
VISIBLE_ACTIONS icônes, la suite va dans un menu « … ». Restent toujours
présents, alignés à droite : le plein écran et le bouton de soutien ko-fi.
« Générer le G-Code » n'y est plus : « Graver » calcule tout seul (menu Job, F5, recherche F3).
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
    """Barre d'outils : raccourcis du menu, image et G-code.

    Elle reprend les actions de AppActions (mêmes icône, libellé, raccourci
    et état que dans le menu) et y ajoute, tout à droite, le plein écran et
    le bouton de soutien ko-fi.
    La connexion au graveur est dans le panneau machine (ConnectionPanel).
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
        """Vide la barre et la reconstruit depuis `action_ids` (ou les préférences)."""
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
        """Enregistre la configuration et reconstruit la barre immédiatement."""
        cleaned = save_toolbar_actions(action_ids)
        self.rebuild(cleaned)
        return cleaned

    def current_action_ids(self):
        """Identifiants actuellement affichés (hors widgets fixes)."""
        return load_toolbar_actions()

    # -- widgets fixes

    def _more_menu(self):
        """Bouton « … » en fin de barre et son menu, pour les icônes qui ne tiennent pas dans la rangée."""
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
        """Espace extensible : pousse les widgets suivants à droite."""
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
