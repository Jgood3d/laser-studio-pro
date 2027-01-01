""""Language and theme" page of the Settings window: language / theme drop-down lists, power
options (sleep) and message about the new versions.

    page = AppearancePage(actions.language_actions, actions.theme_actions,
                          power_controller=power_inhibit_controller, updates=update_check)
"""
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QGroupBox,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from laser_studio.controllers.power_inhibit import (
    MODE_DURING_JOB,
    MODE_NEVER,
    MODE_WHILE_CONNECTED,
)
from laser_studio.i18n import tr


class AppearancePage(QWidget):
    """`language_actions`, `theme_actions`: {code: checkable QAction}, in display order. `power_controller`:
    PowerInhibitController (optional; without it, the power settings are not shown). `updates`: object with enabled()
    and set_enabled(bool), core/update_check.py (optional too).
    """

    def __init__(self, language_actions, theme_actions, power_controller=None, parent=None, updates=None):
        super().__init__(parent)
        self._power = power_controller
        layout = QVBoxLayout(self)

        box = QGroupBox(tr("settings.appearance"))
        form = QFormLayout(box)
        self.language = self._combo(language_actions)
        self.theme = self._combo(theme_actions)
        form.addRow(tr("menu.language"), self.language)
        hint = QLabel(tr("settings.language_hint"))
        hint.setWordWrap(True)
        hint.setEnabled(False)                       # help text, greyed
        form.addRow("", hint)
        form.addRow(tr("menu.theme"), self.theme)
        layout.addWidget(box)

        if power_controller is not None:
            layout.addWidget(self._build_power_box())
        if updates is not None:
            layout.addWidget(self._build_updates_box(updates))

        layout.addStretch()

    def _build_updates_box(self, updates):
        box = QGroupBox(tr("settings.updates"))
        column = QVBoxLayout(box)
        self.updates_check = QCheckBox(tr("settings.updates.check"))
        self.updates_check.setChecked(updates.enabled())
        self.updates_check.toggled.connect(updates.set_enabled)
        column.addWidget(self.updates_check)
        hint = QLabel(tr("settings.updates.hint"))
        hint.setWordWrap(True)
        hint.setEnabled(False)                       # help text, greyed
        column.addWidget(hint)
        return box

    def _build_power_box(self):
        box = QGroupBox(tr("settings.power"))
        form = QFormLayout(box)

        self.inhibit_mode = QComboBox()
        modes = [
            (MODE_DURING_JOB, tr("settings.power.during_job")),
            (MODE_WHILE_CONNECTED, tr("settings.power.while_connected")),
            (MODE_NEVER, tr("settings.power.never")),
        ]
        for code, label in modes:
            self.inhibit_mode.addItem(label, code)
        current = self._power.mode()
        idx = self.inhibit_mode.findData(current)
        if idx >= 0:
            self.inhibit_mode.setCurrentIndex(idx)
        self.inhibit_mode.setToolTip(tr("settings.power.mode_tip"))
        self.inhibit_mode.currentIndexChanged.connect(self._on_mode_changed)
        form.addRow(tr("settings.power.inhibit"), self.inhibit_mode)

        mode_hint = QLabel(tr("settings.power.mode_hint"))
        mode_hint.setWordWrap(True)
        mode_hint.setEnabled(False)
        form.addRow("", mode_hint)

        self.keep_display = QCheckBox(tr("settings.power.keep_display"))
        self.keep_display.setChecked(self._power.keep_display())
        self.keep_display.setToolTip(tr("settings.power.keep_display_tip"))
        self.keep_display.toggled.connect(self._on_display_toggled)
        form.addRow("", self.keep_display)

        return box

    def _on_mode_changed(self, _index):
        if self._power is None:
            return
        self._power.set_mode(self.inhibit_mode.currentData())

    def _on_display_toggled(self, checked):
        if self._power is None:
            return
        self._power.set_keep_display(checked)

    @staticmethod
    def _combo(actions):
        """List of the actions: choosing an entry triggers its action; the action ticked elsewhere (controller) is
        reflected in the list.

        Args:
            actions: dictionary {code: checkable QAction}.

        Returns:
            The QComboBox following and triggering them.
        """
        combo = QComboBox()
        for code, action in actions.items():
            combo.addItem(action.text(), code)
            if action.isChecked():
                combo.setCurrentIndex(combo.count() - 1)

        def follow(code, checked):
            if checked and combo.currentData() != code:
                blocked = combo.blockSignals(True)
                combo.setCurrentIndex(combo.findData(code))
                combo.blockSignals(blocked)

        for code, action in actions.items():
            action.toggled.connect(lambda checked, c=code: follow(c, checked))
        combo.activated.connect(lambda index: actions[combo.itemData(index)].trigger())
        return combo
