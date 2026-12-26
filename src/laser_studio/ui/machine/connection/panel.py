"""Connection to the engraver: list of ports, refresh, connection."""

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
    """Round dot of the given colour (connection state).

    Args:
        color: colour of the dot, as accepted by QColor.

    Returns:
        The 16 px QIcon.
    """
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
    """Engraver port, connection, machine state and direct console.

    From top to bottom: the list of ports, the speed (baud) and the refresh button, the "Connect GRBL" button,
    the GRBL state (with "Unlock" in alarm), then the GRBL command field and its "Send" button.

    It does not connect: its buttons emit signals, to which the window (later a controller) subscribes. The
    connection state and that of the machine are passed to it:

        panel = ConnectionPanel(ports_model)
        panel.refresh_requested.connect(engraver.refresh_ports)
        panel.help_requested.connect(show_port_help)
        panel.connect_requested.connect(engraver.toggle_connection)
        panel.unlock_requested.connect(engraver.unlock)
        panel.command_submitted.connect(engraver.send_console_command)
        panel.set_connected(False)
        panel.set_state("Idle")

    `ports_model`: model of the list of ports (ports_combo), filled by the window. The "?" button beside asks for
    the "Port not found?" help (help_requested; see help_dialog.port_help_dialog).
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
        """"Disconnect" / green dot if connected, "Connect GRBL" / red dot otherwise. The console is only enabled
        when connected.

        Args:
            connected: True if the engraver is connected.
        """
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
        """The whole text of the button: the "min-width" of the theme prevails over its natural size, and a narrow
        window clipped it.
        """
        button = self.connect_button
        button.ensurePolished()
        width = button.fontMetrics().horizontalAdvance(button.text()) + button.iconSize().width() + 6
        button.setStyleSheet(f"min-width: {width}px")

    def changeEvent(self, event):
        """Fit the connect button again when the style or font changes.

        Args:
            event: Qt change event.
        """
        super().changeEvent(event)
        if event.type() in (QEvent.Type.StyleChange, QEvent.Type.FontChange) and hasattr(self, "connect_button"):
            self._fit_connect_button()              # autre thème, autre police

    def set_ports(self, labels, index=0):
        """Replace the list of ports and select the label `index`.

        Args:
            labels: port labels to list.
            index: position of the label to select, ignored if `labels` is empty.
        """
        self.ports_combo.clear()
        self.ports_combo.addItems(labels)
        if labels:
            self.ports_combo.setCurrentIndex(index)

    def set_busy_ports(self, ports):
        """Grey out the machines `ports` (busy with a follow tab): they can no longer be chosen; if the displayed
        machine is one of them, the first available one replaces it.

        Args:
            ports: machines busy with a follow tab, as port names.
        """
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
        """Show the speed `baudrate` (baud), common or not.

        Args:
            baudrate: serial speed in baud.
        """
        self.baud_combo.setCurrentText(str(baudrate))

    def selected_baudrate(self):
        """Chosen or typed speed (baud); 115200 if the field is empty or out of range.

        Returns:
            The speed in baud, 115200 if the field is unusable.
        """
        text = self.baud_combo.currentText().strip()
        valid = self.baud_combo.validator().validate(text, 0)[0] == QIntValidator.State.Acceptable
        return int(text) if valid else DEFAULT_BAUDRATE

    def selected_port(self):
        """Label of the chosen port ("/dev/ttyUSB0 - USB Serial"), "" if none.

        Returns:
            The label of the chosen port, "" if none.
        """
        return self.ports_combo.currentText()

    def set_state(self, state):
        """GRBL state received from the engraver ("Idle", "Alarm"…), None if disconnected.

        Args:
            state: GRBL state name, or None when disconnected.
        """
        self.state_view.set_state(state)

    # -- construction

    @staticmethod
    def _ports_combo(ports_model):
        """List of ports; the tooltip gives the chosen port."""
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
        """Link speed (baud): the common values, or another typed on the keyboard."""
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
        """Icon only button, label in a tooltip."""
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
        """"?" button: help if the port of the engraver does not appear."""
        icon = palette_icon(
            "help-contextual", self.palette(),
            self.style().standardIcon(QStyle.StandardPixmap.SP_MessageBoxQuestion),
        )
        button = QPushButton(icon, "")
        button.setToolTip(tr("usb.help_title"))
        button.clicked.connect(self.help_requested)
        return button
