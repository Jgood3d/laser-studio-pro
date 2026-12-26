""""Laser Studio Compagnon" page of the Settings window: paired Compagnons ("Forget", "Restart…", "Shut down…"),
then pairing of a new Compagnon in three steps: choose it in the list found on the network or type its address,
check the fingerprint of its certificate, type the 6 digit code. It is a view: it emits signals, the controller
(controllers/compagnon.py) does the work and sends it back the results.

    page = CompagnonPage(compagnon_controller)
"""
from PyQt6.QtCore import QRegularExpression, Qt, pyqtSignal
from PyQt6.QtGui import QFontDatabase, QRegularExpressionValidator
from PyQt6.QtWidgets import (
    QFormLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QPushButton,
    QVBoxLayout, QWidget,
)

from laser_studio.i18n import tr


def fingerprint_lines(fingerprint):
    """SHA-256 fingerprint on two lines of 16 bytes: readable and comparable by eye, without being cut by the
    window.

    Args:
        fingerprint: SHA-256 fingerprint, bytes separated by ":".

    Returns:
        The fingerprint cut in two lines.
    """
    groups = fingerprint.split(":")
    half = (len(groups) + 1) // 2
    return ":".join(groups[:half]) + ("\n" + ":".join(groups[half:]) if len(groups) > half else "")


class CompagnonPage(QWidget):
    """`controller`: CompagnonController, or None (page alone, for the tests). The search on the network starts
    again at each display of the page.
    """

    refresh_requested = pyqtSignal()
    check_requested = pyqtSignal(str)                      # adresse saisie ou choisie
    pair_requested = pyqtSignal(str, int, str, str)        # hôte, port, empreinte vérifiée, code
    forget_requested = pyqtSignal(str)                     # identifiant du Compagnon
    power_requested = pyqtSignal(str, str)                 # identifiant du Compagnon, « reboot » ou « poweroff »

    def __init__(self, controller=None, parent=None):
        super().__init__(parent)
        self._target = None                                # (hôte, port, empreinte) vérifiés
        self._discovery = False                            # recherche sur le réseau possible

        intro = QLabel(tr("compagnon.intro"))
        intro.setWordWrap(True)

        known_box = QGroupBox(tr("compagnon.known_box"))
        self.known_list = QListWidget()
        self.known_list.setMaximumHeight(110)        # la place va à l'aide de l'appairage
        self.forget_button = QPushButton(tr("compagnon.forget"))
        self.forget_button.clicked.connect(self._forget_selected)
        self.reboot_button = QPushButton(tr("compagnon.reboot"))
        self.reboot_button.clicked.connect(lambda: self._power_selected("reboot"))
        self.poweroff_button = QPushButton(tr("compagnon.poweroff"))
        self.poweroff_button.clicked.connect(lambda: self._power_selected("poweroff"))
        known_buttons = QHBoxLayout()
        known_buttons.addStretch(1)
        for button in (self.reboot_button, self.poweroff_button, self.forget_button):
            known_buttons.addWidget(button)
        known_layout = QVBoxLayout(known_box)
        known_layout.addWidget(self.known_list)
        known_layout.addLayout(known_buttons)

        add_box = QGroupBox(tr("compagnon.add_box"))
        self.discovery_label = QLabel(tr("compagnon.discovered"))
        self.discovery_label.setWordWrap(True)
        self.discovered_list = QListWidget()
        self.discovered_list.setMaximumHeight(110)
        self.discovered_list.itemClicked.connect(self._choose_discovered)
        self.refresh_button = QPushButton(tr("compagnon.refresh"))
        self.refresh_button.clicked.connect(lambda: self.refresh_requested.emit())
        self.address_edit = QLineEdit()
        self.address_edit.setPlaceholderText(tr("compagnon.address_hint"))
        self.address_edit.returnPressed.connect(self._check)
        self.check_button = QPushButton(tr("compagnon.check"))
        self.check_button.clicked.connect(self._check)
        address_row = QHBoxLayout()
        address_row.addWidget(self.address_edit, 1)
        address_row.addWidget(self.check_button)
        self.fingerprint_label = QLabel()
        self.fingerprint_label.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        self.fingerprint_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.fingerprint_label.setWordWrap(True)
        self.fingerprint_help = QLabel(tr("compagnon.fingerprint_help"))
        self.fingerprint_help.setWordWrap(True)
        self.code_edit = QLineEdit()
        self.code_edit.setValidator(QRegularExpressionValidator(QRegularExpression(r"\d{0,6}")))
        self.code_edit.setMaxLength(6)
        self.code_edit.textChanged.connect(self._update_pair_button)
        self.code_edit.returnPressed.connect(self._pair)
        self.pair_button = QPushButton(tr("compagnon.pair"))
        self.pair_button.clicked.connect(self._pair)
        form = QFormLayout()
        form.addRow(tr("compagnon.address"), address_row)
        form.addRow(tr("compagnon.fingerprint"), self.fingerprint_label)
        form.addRow("", self.fingerprint_help)
        form.addRow(tr("compagnon.code"), self.code_edit)
        refresh_row = QHBoxLayout()
        refresh_row.addWidget(self.discovery_label, 1)
        refresh_row.addWidget(self.refresh_button)
        add_layout = QVBoxLayout(add_box)
        add_layout.addLayout(refresh_row)
        add_layout.addWidget(self.discovered_list)
        add_layout.addLayout(form)
        add_layout.addWidget(self.pair_button, alignment=Qt.AlignmentFlag.AlignRight)

        self.status_label = QLabel()
        self.status_label.setWordWrap(True)

        layout = QVBoxLayout(self)
        layout.addWidget(intro)
        layout.addWidget(known_box)
        layout.addWidget(add_box)
        layout.addWidget(self.status_label)
        layout.addStretch(1)
        self._show_target(None)
        if controller is not None:
            self._connect(controller)

    def _connect(self, controller):
        """The page lives as long as the main window: the connections are never cut."""
        self.set_known(controller.known())
        self.refresh_requested.connect(lambda: (self.show_searching(), controller.refresh()))
        self.check_requested.connect(controller.check)
        self.pair_requested.connect(controller.pair)
        self.forget_requested.connect(controller.forget)
        self.power_requested.connect(controller.power)
        controller.power_sent.connect(self.status_label.setText)
        controller.known_changed.connect(self.set_known)
        controller.discovered.connect(self.set_discovered)
        controller.fingerprint_ready.connect(self.show_fingerprint)
        controller.paired.connect(self.show_paired)
        controller.failed.connect(self.show_error)
        self._discovery = controller.discovery_available()
        if not self._discovery:
            self.set_discovery_unavailable()

    def showEvent(self, event):
        """Page shown: new search of the Compagnons of the network (unless a search is in progress).

        Args:
            event: Qt show event.
        """
        super().showEvent(event)
        if self._discovery and self.refresh_button.isEnabled():
            self.refresh_requested.emit()

    # --- ce que le contrôleur affiche

    def set_known(self, compagnons):
        """Fill the list of paired Compagnons.

        Args:
            compagnons: paired Compagnons, dictionaries with "id", "name", "host" and "port".
        """
        self.known_list.clear()
        for compagnon in compagnons:
            item = QListWidgetItem(f"{compagnon['name']}  —  {compagnon['host']}:{compagnon['port']}")
            item.setData(Qt.ItemDataRole.UserRole, compagnon["id"])
            self.known_list.addItem(item)
        if not compagnons:
            placeholder = QListWidgetItem(tr("compagnon.none"))
            placeholder.setFlags(Qt.ItemFlag.NoItemFlags)
            self.known_list.addItem(placeholder)
        for button in (self.forget_button, self.reboot_button, self.poweroff_button):
            button.setEnabled(bool(compagnons))

    def show_searching(self):
        """Show that a search is in progress."""
        self.discovery_label.setText(tr("compagnon.searching"))
        self.refresh_button.setEnabled(False)

    def set_discovered(self, compagnons):
        """Fill the list of Compagnons found on the network.

        Args:
            compagnons: Compagnons found, dictionaries with "name", "host" and "port".
        """
        self.refresh_button.setEnabled(True)
        self.discovery_label.setText(tr("compagnon.discovered") if compagnons else tr("compagnon.nothing_found"))
        self.discovered_list.clear()
        for compagnon in compagnons:
            item = QListWidgetItem(f"{compagnon['name']}  —  {compagnon['host']}:{compagnon['port']}")
            item.setData(Qt.ItemDataRole.UserRole, f"{compagnon['host']}:{compagnon['port']}")
            self.discovered_list.addItem(item)

    def set_discovery_unavailable(self):
        """Say that the search on the network is not available."""
        self.discovery_label.setText(tr("compagnon.no_discovery"))
        self.refresh_button.setEnabled(False)
        self.discovered_list.setVisible(False)

    def show_fingerprint(self, host, port, fingerprint):
        """Show the certificate fingerprint to check, and move to the code field.

        Args:
            host: address of the Compagnon.
            port: HTTPS port.
            fingerprint: certificate fingerprint to check.
        """
        self.status_label.clear()
        self._show_target((host, port, fingerprint))
        self.code_edit.setFocus()

    def show_error(self, text):
        """Show an error message.

        Args:
            text: translated error message.
        """
        self.status_label.setText(text)
        self._set_busy(False)

    def show_paired(self, name):
        """Confirm the pairing and reset the form.

        Args:
            name: name of the paired Compagnon.
        """
        self.status_label.setText(tr("compagnon.paired").format(name=name))
        self.address_edit.clear()
        self._show_target(None)

    # --- actions de l'utilisateur

    def _choose_discovered(self, item):
        self.address_edit.setText(item.data(Qt.ItemDataRole.UserRole))
        self._check()

    def _check(self):
        self._show_target(None)
        self._set_busy(True)
        self.check_requested.emit(self.address_edit.text())

    def _pair(self):
        if self._target is None or len(self.code_edit.text()) != 6:
            return
        host, port, fingerprint = self._target
        self._set_busy(True)
        self.pair_requested.emit(host, port, fingerprint, self.code_edit.text())

    def _selected_known(self):
        item = self.known_list.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def _forget_selected(self):
        compagnon_id = self._selected_known()
        if compagnon_id:
            self.forget_requested.emit(compagnon_id)

    def _power_selected(self, action):
        compagnon_id = self._selected_known()
        if compagnon_id:
            self.power_requested.emit(compagnon_id, action)

    # --- état des champs

    def _show_target(self, target):
        """Fingerprint and code only appear once the certificate has been read: one does not type a code for a
        Compagnon whose fingerprint has not been seen.

        Args:
            target: (host, port, fingerprint), or None to disable the code field.
        """
        self._target = target
        self._set_busy(False)
        self.fingerprint_label.setText(fingerprint_lines(target[2]) if target else "—")
        for widget in (self.fingerprint_help, self.code_edit):
            widget.setEnabled(target is not None)
        self.code_edit.clear()
        self._update_pair_button()

    def _set_busy(self, busy):
        if busy:
            self.status_label.setText(tr("compagnon.working"))
        self.check_button.setEnabled(not busy)
        self.pair_button.setEnabled(not busy and self._target is not None and len(self.code_edit.text()) == 6)

    def _update_pair_button(self, *_args):
        self.pair_button.setEnabled(self._target is not None and len(self.code_edit.text()) == 6)
