"""En-tête de la fenêtre : badge « LSP », nom du projet (modifiable sur place) et ce qu'on sait de lui, puis
les étapes du travail en boutons, à la place de la barre d'onglets.

    header = AppHeader()
    header.name_edited.connect(project.set_name)
    header.save_requested.connect(project.save_as)
    header.set_project("Porte-clés atelier", "/chemin/porte-cles.lsp", 410.0, 400.0)
    header.set_steps([(tab, "Préparer", False), (relief, "Gravure en relief", True), (suivi, "Phecda — 42 %",
                      ENGRAVING)], current=tab)

C'est une vue : `step_requested(onglet)` quand on clique une étape, `close_requested(onglet)` sur sa croix
(onglets fermables : relief, vectorisation, séparation, suivi d'une gravure), `name_edited(nom)` quand le
nom est validé (Entrée ou sortie du champ), puis `save_requested` si c'est par Entrée. Dès qu'il y a plus d'un
onglet de gravure (ENGRAVING), ils sont regroupés derrière un seul bouton « Gravures (N) ▾ » dont le menu les
liste (titre et avancement) ; de même pour les outils ouverts depuis le menu Outils, sous « Outils (N) ▾ » ; la
croix à côté ferme celui qui est affiché. MainTabs.bind_header
la tient d'accord avec les onglets. `set_emergency_stop(action)` ajoute à droite le bouton rouge de l'arrêt
d'urgence (l'action F9), visible tant que l'action est active. À sa gauche, la pastille d'état du graveur :
`set_engraver_badge((sorte, pourcentage, infobulle))` ou None pour la cacher (controllers/engraver_badge.py),
`badge_clicked` au clic. Sur un petit écran, `set_app_menus(actions)` montre à gauche du badge un bouton ☰ qui
ouvre les menus de la fenêtre. Entre les deux, `set_pause_action(action)` montre « Pause » ou « Reprendre » pendant les
gravures (`pause_clicked` au clic, controllers/pause_all.py) : un clic suffit, quelle que soit la page.
"""
import os

from PyQt6.QtCore import QEvent, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QIcon, QPainter, QPixmap
from PyQt6.QtWidgets import (QButtonGroup, QHBoxLayout, QLabel, QLineEdit, QMenu, QPushButton, QSizePolicy,
                             QToolButton, QVBoxLayout, QWidget)

from laser_studio.i18n import tr
from laser_studio.models import engraver_badge as eb
from laser_studio.models import launch_step as ls
from laser_studio.ui.machine.status.state import STATE_COLORS, UNRESPONSIVE_STATE

# Couleur du point de chaque sorte de pastille : celles des états GRBL du panneau du graveur. Le texte dit l'état,
# la couleur n'est qu'un repère.
BADGE_COLORS = {eb.CONNECTED: STATE_COLORS["Idle"], eb.ENGRAVING: STATE_COLORS["Run"],
                eb.PAUSED: STATE_COLORS["Hold"], eb.ALARM: STATE_COLORS["Alarm"],
                eb.UNRESPONSIVE: STATE_COLORS[UNRESPONSIVE_STATE], eb.RECONNECTING: STATE_COLORS[UNRESPONSIVE_STATE],
                eb.HOMING: STATE_COLORS["Home"], eb.BUSY: STATE_COLORS["Jog"]}

# Largeur maximale du titre d'un onglet fermable (suivi d'une gravure, relief…), en pixels.
CLOSABLE_STEP_WIDTH = 190
# Étape « fermable » d'un onglet de gravure (set_steps) : regroupés dès qu'il y en a plus d'un.
ENGRAVING = "engraving"


def badge_text(kind, percent=None):
    """Texte de la pastille : « En gravure 42 % » quand l'avancement est connu."""
    if kind == eb.ENGRAVING and percent is not None:
        return tr("badge.engraving_percent").format(percent=percent)
    return tr(f"badge.{kind}")


def _dot(color):
    pixmap = QPixmap(12, 12)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(QColor(color))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawEllipse(1, 1, 10, 10)
    painter.end()
    return QIcon(pixmap)


class _EmergencyButton(QPushButton):
    """Bouton d'arrêt d'urgence, jamais plus étroit que sa taille. Le thème impose aux boutons un minimum de 44 px,
    qui laisse la rangée rogner un bouton « Fixed » ; et il lui donne ses marges après coup, donc la taille juste
    n'est connue qu'à la mise en forme : le minimum se recale à chaque changement de style ou de police."""

    def event(self, event):
        result = super().event(event)
        if event.type() in (QEvent.Type.Polish, QEvent.Type.StyleChange, QEvent.Type.FontChange):
            self.setMinimumWidth(0)
            self.setMinimumWidth(self.sizeHint().width())
            self.updateGeometry()
        return result


class AppHeader(QWidget):
    step_requested = pyqtSignal(object)
    close_requested = pyqtSignal(object)
    name_edited = pyqtSignal(str)
    save_requested = pyqtSignal()      # Entrée dans le nom : enregistrer le projet sous ce nom
    badge_clicked = pyqtSignal()       # pastille d'état du graveur
    pause_clicked = pyqtSignal()       # bouton Pause / Reprendre de toutes les gravures

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("app_header")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)      # fond de la feuille de style
        row = QHBoxLayout(self)
        row.setContentsMargins(12, 8, 12, 8)
        row.setSpacing(10)

        # Petit écran : les menus (Fichier, Job, Outils, Aide) derrière ce bouton, à gauche du badge, la barre de
        # menus repliée (set_app_menus). Caché sinon.
        self.menu_button = QToolButton()
        self.menu_button.setObjectName("header_menu")
        self.menu_button.setText("☰")
        self.menu_button.setToolTip(tr("header.menu_tip"))
        self.menu_button.setAccessibleName(tr("header.menu"))
        self.menu_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.menu_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.menu_button.hide()
        row.addWidget(self.menu_button)

        badge = QLabel("LSP")
        badge.setObjectName("app_badge")
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setToolTip(tr("ui.window_title"))
        row.addWidget(badge)

        names = QVBoxLayout()
        names.setSpacing(0)
        self.name_edit = QLineEdit()
        self.name_edit.setObjectName("project_name")
        self.name_edit.setPlaceholderText(tr("header.untitled"))
        self.name_edit.setToolTip(tr("header.rename_tip"))
        self.name_edit.setFrame(False)
        self.name_edit.editingFinished.connect(self._name_finished)
        self.name_edit.returnPressed.connect(self._name_entered)
        names.addWidget(self.name_edit)
        self.subtitle = QLabel()
        self.subtitle.setObjectName("project_subtitle")
        names.addWidget(self.subtitle)
        row.addLayout(names)

        row.addStretch(1)
        self.steps = QWidget()
        self.steps.setObjectName("step_bar")
        self.steps.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._steps_row = QHBoxLayout(self.steps)
        self._steps_row.setContentsMargins(3, 3, 3, 3)
        self._steps_row.setSpacing(2)
        row.addWidget(self.steps)
        row.addStretch(1)
        self._row = row
        self.engraver_badge = QPushButton()
        self.engraver_badge.setObjectName("engraver_badge")
        self.engraver_badge.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.engraver_badge.clicked.connect(self.badge_clicked)
        # Largeur du plus long texte : les étapes du centre ne bougent pas quand l'état change.
        metrics = self.engraver_badge.fontMetrics()
        widest = max(metrics.horizontalAdvance(badge_text(kind, 100)) for kind in eb.KINDS)
        self.engraver_badge.setFixedWidth(widest + 12 + 40)          # point, marges du bouton
        self.engraver_badge.hide()
        row.addWidget(self.engraver_badge)
        self.pause_button = QPushButton()
        self.pause_button.setObjectName("header_pause")
        self.pause_button.setToolTip(tr("header.pause_tip"))
        self.pause_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)    # Espace / Entrée restent au champ en cours
        self.pause_button.clicked.connect(self.pause_clicked)
        self.pause_button.hide()
        row.addWidget(self.pause_button)
        self.emergency_button = None
        self._group = QButtonGroup(self)
        self.buttons = {}                  # onglet -> bouton de l'étape
        self.engravings_button = None      # « Gravures (N) ▾ », s'il y a plus d'un onglet de gravure
        self.tools_button = None           # « Outils (N) ▾ », s'il y a plus d'un outil ouvert (menu Outils)
        self._shown_name = ""

    def set_app_menus(self, menus):
        """Petit écran : bouton ☰ à gauche du badge, qui ouvre les menus `menus` (actions de la barre de menus,
        AppMenuBar.fold)."""
        menu = QMenu(self.menu_button)
        menu.addActions(menus)
        self.menu_button.setMenu(menu)
        self.menu_button.show()

    def set_emergency_stop(self, action):
        """Bouton rouge de l'arrêt d'urgence, à droite : il déclenche `action` (F9, le même chemin que le clavier,
        qui arrête aussi les gravures des onglets de suivi), et se montre tant qu'elle est active (un graveur
        connecté ou une gravure suivie). Dans l'en-tête, qu'on ne peut pas masquer, contrairement à la barre
        d'outils."""
        button = _EmergencyButton(tr("menu.job.emergency_stop_button"))
        button.setObjectName("header_emergency_stop")
        button.setProperty("role", "danger")              # rouge dans tous les thèmes (theme.py)
        button.setToolTip(tr("menu.job.emergency_stop_tip"))
        button.setAccessibleName(tr("menu.job.emergency_stop"))
        button.setFocusPolicy(Qt.FocusPolicy.NoFocus)     # Espace / Entrée restent au champ en cours de saisie
        button.clicked.connect(action.trigger)
        # Toujours entier, quelle que soit la largeur de la fenêtre : jamais rogné par les étapes. La politique
        # Fixed suffit (taille = sizeHint, thème et police compris) : un minimum posé ici avec le sizeHint d'avant
        # le thème resterait trop petit et laisserait l'en-tête écraser le bouton.
        button.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        action.changed.connect(lambda: button.setVisible(action.isEnabled()))
        button.setVisible(action.isEnabled())
        self._row.addWidget(button)
        self.emergency_button = button

    def set_pause_action(self, step):
        """Bouton « Pause » ou « Reprendre » à gauche de l'arrêt d'urgence, sur toutes les pages, pour toutes les
        gravures (controllers/pause_all.py) : ls.PAUSE, ls.RESUME, ou None (caché, aucune gravure en cours)."""
        shown = step in (ls.PAUSE, ls.RESUME)
        self.pause_button.setVisible(shown)
        if shown:
            self.pause_button.setText(tr(f"launch.{step}"))
            self.pause_button.setAccessibleName(tr(f"launch.{step}"))

    def set_engraver_badge(self, badge):
        """Pastille d'état du graveur : (sorte, pourcentage ou None, infobulle), ou None pour la cacher."""
        self.engraver_badge.setVisible(badge is not None)
        if badge is None:
            return
        kind, percent, tooltip = badge
        text = badge_text(kind, percent)
        self.engraver_badge.setText(text)
        self.engraver_badge.setIcon(_dot(BADGE_COLORS[kind]))
        self.engraver_badge.setToolTip(tooltip)
        self.engraver_badge.setAccessibleName(tr("badge.accessible").format(state=text))

    # -- nom du projet

    def set_project(self, name, path, bed_w, bed_h):
        """Nom du projet (vide : « Sans titre » en grisé) ; dessous, son fichier (`path`, "" : pas encore
        enregistré) et la taille du plateau en mm."""
        self._shown_name = name
        if not self.name_edit.hasFocus():
            self.name_edit.setText(name)
        saved = os.path.basename(path) if path else tr("header.not_saved")
        self.subtitle.setText(f"{saved} · {tr('header.bed').format(w=bed_w, h=bed_h)}")
        self.subtitle.setToolTip(path)

    def _name_finished(self):
        name = self.name_edit.text().strip()
        if name != self._shown_name:
            self._shown_name = name
            self.name_edited.emit(name)

    def _name_entered(self):
        # Le nom d'abord (returnPressed passe avant editingFinished), pour qu'il soit proposé dans la boîte.
        self._name_finished()
        self.save_requested.emit()

    # -- étapes

    def set_steps(self, steps, current):
        """`steps` : (onglet, titre, fermable) des onglets affichés, dans l'ordre ; `current` : l'onglet affiché.
        Fermable : False (étape), True, ou ENGRAVING (onglet de gravure)."""
        menu = next((group.menu() for group in (self.engravings_button, self.tools_button)
                     if group is not None and group.menu().isVisible()), None)
        if menu is not None:
            # Menu d'un groupe ouvert : seuls les titres (avancements) changent, sans le refermer sous la souris.
            titles = {tab: title for tab, title, _closable in steps}
            for item in menu.actions():
                if item.data() in titles:
                    item.setText(titles[item.data()])
            return
        for button in self._group.buttons():
            self._group.removeButton(button)
        while self._steps_row.count():
            widget = self._steps_row.takeAt(0).widget()
            if widget is not None:
                widget.hide()              # tout de suite : deleteLater n'agit qu'au retour dans la boucle d'événements
                widget.deleteLater()
        self.buttons = {}
        self.engravings_button = None
        self.tools_button = None
        # Plus d'un outil ouvert (menu Outils) ou plus d'un onglet de gravure : un bouton à menu par sorte, pour que
        # l'en-tête, et l'arrêt d'urgence avec lui, tienne dans la largeur d'un petit écran.
        groups = [(key, items) for key, items in (
            ("tools_button", [(tab, title) for tab, title, closable in steps if closable is True]),
            ("engravings_button", [(tab, title) for tab, title, closable in steps if closable == ENGRAVING]))
            if len(items) > 1]
        grouped = {tab for _key, items in groups for tab, _title in items}
        steps = [step for step in steps if step[0] not in grouped]
        for tab, title, closable in steps:
            button = QToolButton()
            button.setObjectName("step_button")
            button.setText(title)
            button.setCheckable(True)
            button.setChecked(tab is current)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda _checked=False, t=tab: self.step_requested.emit(t))
            self._group.addButton(button)
            self.buttons[tab] = button
            if not closable:
                self._steps_row.addWidget(button)
                continue
            # Onglet ouvert depuis le menu Outils : le bouton et sa croix, collés.
            cell = QWidget()
            cell_row = QHBoxLayout(cell)
            cell_row.setContentsMargins(0, 0, 0, 0)
            cell_row.setSpacing(0)
            button.setProperty("closable", True)
            # Onglet de suivi au nom technique du port : raccourci au milieu (l'avancement, à la fin, reste lisible),
            # pour que la pastille, Pause et l'arrêt d'urgence tiennent à 1366 px.
            button.setText(button.fontMetrics().elidedText(title, Qt.TextElideMode.ElideMiddle, CLOSABLE_STEP_WIDTH))
            button.setToolTip(title)
            cell_row.addWidget(button)
            close = QToolButton()
            close.setObjectName("step_close")
            close.setText("×")
            close.setToolTip(tr("header.close_step"))
            close.setAccessibleName(f"{tr('header.close_step')} {title}")
            close.clicked.connect(lambda _checked=False, t=tab: self.close_requested.emit(t))
            cell_row.addWidget(close)
            self._steps_row.addWidget(cell)
        for key, items in groups:
            self._add_group(key, items, current)

    def _add_group(self, key, items, current):
        """Plusieurs onglets d'une sorte (`key` : "engravings_button" ou "tools_button", l'attribut qui garde le
        bouton) : un seul bouton « Gravures (N) ▾ » ou « Outils (N) ▾ », dont le menu les liste (titre, avec
        l'avancement d'une gravure) et ouvre celui choisi ; coché quand l'un d'eux est affiché, avec la croix qui
        le ferme."""
        button = QToolButton()
        button.setObjectName("step_button")
        button.setProperty("closable", True)
        if key == "tools_button":
            text, tip = tr("header.tools").format(count=len(items)), tr("header.tools_tip")
        else:
            text, tip = tr("header.engravings").format(count=len(items)), tr("header.engravings_tip")
        button.setText(f"{text} ▾")
        button.setToolTip(tip)
        button.setCheckable(True)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        button.setStyleSheet("QToolButton::menu-indicator { image: none; width: 0px; }")    # le ▾ du texte suffit
        menu = QMenu(button)
        for tab, title in items:
            item = menu.addAction(title)
            item.setData(tab)
            item.setCheckable(True)
            item.setChecked(tab is current)
            item.triggered.connect(lambda _checked=False, t=tab: self.step_requested.emit(t))
        button.setMenu(menu)
        self._group.addButton(button)
        shown = next(((tab, title) for tab, title in items if tab is current), None)
        button.setChecked(shown is not None)
        setattr(self, key, button)
        for tab, _title in items:
            self.buttons[tab] = button
        cell = QWidget()
        cell_row = QHBoxLayout(cell)
        cell_row.setContentsMargins(0, 0, 0, 0)
        cell_row.setSpacing(0)
        cell_row.addWidget(button)
        if shown is not None:
            close = QToolButton()
            close.setObjectName("step_close")
            close.setText("×")
            close.setToolTip(f"{tr('header.close_step')} {shown[1]}")
            close.setAccessibleName(f"{tr('header.close_step')} {shown[1]}")
            close.clicked.connect(lambda _checked=False, t=shown[0]: self.close_requested.emit(t))
            cell_row.addWidget(close)
        self._steps_row.addWidget(cell)
