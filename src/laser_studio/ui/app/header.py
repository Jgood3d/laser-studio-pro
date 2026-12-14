"""En-tête de la fenêtre : badge « LSP », nom du projet (modifiable sur place) et ce qu'on sait de lui, puis
les étapes du travail en boutons, à la place de la barre d'onglets.

    header = AppHeader()
    header.name_edited.connect(project.set_name)
    header.save_requested.connect(project.save_as)
    header.set_project("Porte-clés atelier", "/chemin/porte-cles.lsp", 410.0, 400.0)
    header.set_steps([(tab, "Préparer", False), (relief, "Gravure en relief", True)], current=tab)

C'est une vue : `step_requested(onglet)` quand on clique une étape, `close_requested(onglet)` sur sa croix
(onglets fermables : relief, vectorisation, séparation, suivi d'une gravure), `name_edited(nom)` quand le
nom est validé (Entrée ou sortie du champ), puis `save_requested` si c'est par Entrée. MainTabs.bind_header
la tient d'accord avec les onglets.
"""
import os

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QButtonGroup, QHBoxLayout, QLabel, QLineEdit, QToolButton, QVBoxLayout, QWidget

from laser_studio.i18n import tr


class AppHeader(QWidget):
    step_requested = pyqtSignal(object)
    close_requested = pyqtSignal(object)
    name_edited = pyqtSignal(str)
    save_requested = pyqtSignal()      # Entrée dans le nom : enregistrer le projet sous ce nom

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("app_header")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)      # fond de la feuille de style
        row = QHBoxLayout(self)
        row.setContentsMargins(12, 8, 12, 8)
        row.setSpacing(10)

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
        self._group = QButtonGroup(self)
        self.buttons = {}                  # onglet -> bouton de l'étape
        self._shown_name = ""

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
        """`steps` : (onglet, titre, fermable) des onglets affichés, dans l'ordre ; `current` : l'onglet affiché."""
        for button in self._group.buttons():
            self._group.removeButton(button)
        while self._steps_row.count():
            widget = self._steps_row.takeAt(0).widget()
            if widget is not None:
                widget.hide()              # tout de suite : deleteLater n'agit qu'au retour dans la boucle d'événements
                widget.deleteLater()
        self.buttons = {}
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
            cell_row.addWidget(button)
            close = QToolButton()
            close.setObjectName("step_close")
            close.setText("×")
            close.setToolTip(tr("header.close_step"))
            close.setAccessibleName(f"{tr('header.close_step')} {title}")
            close.clicked.connect(lambda _checked=False, t=tab: self.close_requested.emit(t))
            cell_row.addWidget(close)
            self._steps_row.addWidget(cell)
