"""Connexion au graveur : liste des ports, actualisation, connexion."""

from PyQt6.QtCore import QEvent, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QIcon, QIntValidator, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import (
    QComboBox,
    QGroupBox,
    QHBoxLayout,
    QPushButton,
    QSizePolicy,
    QStyle,
    QVBoxLayout,
)

from laser_common.grbl.ports import COMMON_BAUDRATES, DEFAULT_BAUDRATE, port_of
from laser_studio.i18n import tr
from laser_studio.ui.machine.console import DirectConsolePanel
from laser_studio.ui.machine.status import MachineStateView
from laser_studio.ui.utils import palette_icon

CONNECTED_COLOR = "#27ae60"
DISCONNECTED_COLOR = "#e74c3c"


def status_dot_icon(color):
    """Pastille ronde de la couleur donnée (état de la connexion)."""
    pixmap = QPixmap(16, 16)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(QColor(color).darker(140), 1))
    painter.setBrush(QColor(color))
    painter.drawEllipse(2, 2, 12, 12)
    painter.end()
    return QIcon(pixmap)


class ConnectionPanel(QGroupBox):
    """Port du graveur, connexion, état de la machine et console directe.

    De haut en bas : la liste des ports, la vitesse (bauds) et le bouton d'actualisation, le
    bouton « Connecter GRBL », l'état GRBL (avec « Déverrouiller » en
    alarme), puis le champ de commande GRBL et son bouton « Envoyer ».

    Il ne se connecte pas : ses boutons émettent des signaux, auxquels la
    fenêtre (plus tard un contrôleur) s'abonne. L'état de la connexion et
    celui de la machine lui sont transmis :

        panel = ConnectionPanel(ports_model)
        panel.refresh_requested.connect(engraver.refresh_ports)
        panel.help_requested.connect(show_port_help)
        panel.connect_requested.connect(engraver.toggle_connection)
        panel.unlock_requested.connect(engraver.unlock)
        panel.command_submitted.connect(engraver.send_console_command)
        panel.set_connected(False)
        panel.set_state("Idle")

    `ports_model` : modèle de la liste des ports (ports_combo), rempli par
    la fenêtre. Le bouton « ? » à côté demande l'aide « Port introuvable ? »
    (help_requested ; voir help_dialog.port_help_dialog).
    """

    refresh_requested = pyqtSignal()
    help_requested = pyqtSignal()
    connect_requested = pyqtSignal()
    unlock_requested = pyqtSignal()
    command_submitted = pyqtSignal(str)  # commande GRBL tapée à la main

    def __init__(self, ports_model, parent=None):
        super().__init__(tr("ui.connection_box"), parent)
        self.ports_combo = self._ports_combo(ports_model)
        self.baud_combo = self._baud_combo()
        self.refresh_button = self._refresh_button()
        self.connect_button = QPushButton()
        self.connect_button.clicked.connect(self.connect_requested)
        self.state_view = MachineStateView()
        self.state_view.unlock_requested.connect(self.unlock_requested)
        self.console = DirectConsolePanel()
        self.console.command_submitted.connect(self.command_submitted)

        ports_row = QHBoxLayout()
        ports_row.addWidget(self.ports_combo, 1)
        ports_row.addWidget(self.baud_combo)
        ports_row.addWidget(self.refresh_button)
        self.help_button = self._help_button()
        ports_row.addWidget(self.help_button)
        # « Connecter » sur la ligne du port : une ligne de moins dans le panneau du bas ; jamais rogné.
        self.connect_button.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)
        ports_row.addWidget(self.connect_button)
        layout = QVBoxLayout(self)
        layout.addLayout(ports_row)
        layout.addWidget(self.state_view)
        layout.addWidget(self.console)
        layout.addStretch()
        self.set_connected(False)

    # -- état reçu de la fenêtre / du contrôleur

    def set_connected(self, connected):
        """« Déconnecter » / pastille verte si connecté, « Connecter GRBL »
        / pastille rouge sinon. La console n'est active que connectée."""
        self.console.set_connected(connected)
        self.connect_button.setText(
            tr("laser.disconnect") if connected else tr("laser.connect")
        )
        self.connect_button.setIcon(
            status_dot_icon(
                CONNECTED_COLOR if connected else DISCONNECTED_COLOR
            )
        )
        self._fit_connect_button()

    def _fit_connect_button(self):
        """Le texte entier du bouton : le « min-width » du thème l'emporte sur sa taille naturelle, et une fenêtre
        étroite le rognait."""
        button = self.connect_button
        button.ensurePolished()
        width = button.fontMetrics().horizontalAdvance(button.text()) + button.iconSize().width() + 6
        button.setStyleSheet(f"min-width: {width}px")

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() in (QEvent.Type.StyleChange, QEvent.Type.FontChange) and hasattr(self, "connect_button"):
            self._fit_connect_button()              # autre thème, autre police

    def set_ports(self, labels, index=0):
        """Remplace la liste des ports et sélectionne le libellé `index`."""
        self.ports_combo.clear()
        self.ports_combo.addItems(labels)
        if labels:
            self.ports_combo.setCurrentIndex(index)

    def set_busy_ports(self, ports):
        """Grise les machines `ports` (occupées par un onglet de suivi) : elles ne peuvent plus être choisies ;
        si la machine affichée en fait partie, la première disponible la remplace."""
        model, busy = self.ports_combo.model(), set(ports)
        for row in range(model.rowCount()):
            item = model.item(row)
            free = port_of(item.text()) not in busy
            item.setEnabled(free)
            item.setToolTip("" if free else tr("follow.port_busy"))
        current = model.item(self.ports_combo.currentIndex()) if self.ports_combo.currentIndex() >= 0 else None
        if current is not None and not current.isEnabled():
            free_rows = [row for row in range(model.rowCount()) if model.item(row).isEnabled()]
            self.ports_combo.setCurrentIndex(free_rows[0] if free_rows else -1)

    def set_baudrate(self, baudrate):
        """Affiche la vitesse `baudrate` (bauds), courante ou non."""
        self.baud_combo.setCurrentText(str(baudrate))

    def selected_baudrate(self):
        """Vitesse choisie ou tapée (bauds) ; 115200 si le champ est vide ou hors limites."""
        text = self.baud_combo.currentText().strip()
        valid = self.baud_combo.validator().validate(text, 0)[0] == QIntValidator.State.Acceptable
        return int(text) if valid else DEFAULT_BAUDRATE

    def selected_port(self):
        """Libellé du port choisi (« /dev/ttyUSB0 - USB Serial »), "" si aucun."""
        return self.ports_combo.currentText()

    def set_state(self, state):
        """État GRBL reçu du graveur (« Idle », « Alarm »…), None si
        déconnecté."""
        self.state_view.set_state(state)

    # -- construction

    @staticmethod
    def _ports_combo(ports_model):
        """Liste des ports ; l'infobulle donne le port choisi."""
        combo = QComboBox()
        combo.setModel(ports_model)
        combo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        combo.setMinimumContentsLength(10)          # le port complet est dans l'infobulle
        # Fenêtre étroite : il cède avant les boutons, mais garde de quoi lire un port (« COM12 », « ttyUSB0 »).
        combo.setMinimumWidth(combo.fontMetrics().horizontalAdvance("ttyUSB0") + 40)
        combo.setToolTip(tr("usb.port"))
        combo.currentTextChanged.connect(
            lambda text: combo.setToolTip(text or tr("usb.port"))
        )
        return combo

    @staticmethod
    def _baud_combo():
        """Vitesse de liaison (bauds) : les valeurs courantes, ou une autre tapée au clavier."""
        combo = QComboBox()
        combo.setEditable(True)
        combo.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        combo.addItems([str(value) for value in COMMON_BAUDRATES])
        combo.setValidator(QIntValidator(300, 4000000, combo))
        combo.setCurrentText(str(DEFAULT_BAUDRATE))
        combo.setMinimumContentsLength(7)
        combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        # Largeur fixe : un champ modifiable s'étire, et la liste des ports, plus utile, en serait rognée.
        combo.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        combo.setToolTip(tr("usb.baudrate_tip"))
        return combo

    def _refresh_button(self):
        """Bouton icône seule, libellé en infobulle."""
        icon = QIcon.fromTheme(QIcon.ThemeIcon.ViewRefresh)
        if icon.isNull():
            icon = self.style().standardIcon(
                QStyle.StandardPixmap.SP_BrowserReload
            )
        button = QPushButton(icon, "")
        button.setToolTip(tr("usb.refresh_ports"))
        button.clicked.connect(self.refresh_requested)
        return button

    def _help_button(self):
        """Bouton « ? » : aide si le port du graveur n'apparaît pas."""
        icon = palette_icon(
            "help-contextual", self.palette(),
            self.style().standardIcon(QStyle.StandardPixmap.SP_MessageBoxQuestion),
        )
        button = QPushButton(icon, "")
        button.setToolTip(tr("usb.help_title"))
        button.clicked.connect(self.help_requested)
        return button
