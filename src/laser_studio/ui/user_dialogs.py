"""Dialog boxes put to the user by the controllers: messages, confirmations, file choices.

The controllers do not create QMessageBox / QFileDialog themselves: they receive a UserDialogs. In the tests,
they are given an object which has the same methods and answers instead of the user.

    dialogs = UserDialogs(window)
    if dialogs.confirm(tr("gen.confirm_title"), text):
        ...
    dialogs.notify(tr("project.save_success"))     # success: status bar, no window to close
"""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (QColorDialog, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QInputDialog, QLabel,
                             QLineEdit, QMessageBox, QProgressDialog, QPushButton, QVBoxLayout)

from laser_studio.i18n import tr
from laser_studio.ui.widgets.spin_boxes import double_spin, int_spin

_YES = QMessageBox.StandardButton.Yes
_NO = QMessageBox.StandardButton.No
_CANCEL = QMessageBox.StandardButton.Cancel


def material_change_box(parent, name, on_closed):
    """"Change the material" before the job `name` of a queue: window that blocks nothing (the emergency stop of
    another engraver stays reachable). "Plus tard" (later) is the default button: Enter by mistake never starts the
    laser.

    Args:
        parent: parent widget, or None.
        name: name of the next job.
        on_closed: called with True for "Matière en place : continuer", False for "Plus tard" or Esc.

    Returns:
        The box, already shown.
    """
    box = QMessageBox(QMessageBox.Icon.Warning, tr("follow.material_title"),
                      tr("follow.material_text").format(name=name), parent=parent)
    ready = box.addButton(tr("follow.material_ready"), QMessageBox.ButtonRole.AcceptRole)
    later = box.addButton(tr("follow.material_later"), QMessageBox.ButtonRole.RejectRole)
    box.setDefaultButton(later)
    box.setEscapeButton(later)
    box.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
    box.setModal(False)
    box.finished.connect(lambda _result: on_closed(box.clickedButton() is ready))
    box.show()
    return box


class UserDialogs:
    """Modal dialog boxes, centred on `parent`."""

    def __init__(self, parent=None):
        self.parent = parent

    def info(self, title, text):
        """Show an information box.

        Args:
            title: box title.
            text: message.
        """
        QMessageBox.information(self.parent, title, text)

    def notify(self, text):
        """A success (project saved, import, export…): message in the status bar of the window, the full text as a
        tooltip, without a window to close. Without a status bar (separate window), a box.

        Args:
            text: success message.
        """
        window = self.parent.window() if self.parent is not None else None
        status_bar = getattr(window, "statusBar", None)
        bar = status_bar() if callable(status_bar) else None
        if bar is not None and hasattr(bar, "show_log"):
            bar.show_log(text)
        else:
            QMessageBox.information(self.parent, "", text)

    def countdown(self, seconds):
        """Countdown before engraving (ui/dialogs/countdown): True at the end, False if cancelled. Nothing to wait
        for if `seconds` is 0.

        Args:
            seconds: duration of the countdown, 0 or less for none.

        Returns:
            True when it ends, False if cancelled.
        """
        if seconds <= 0:
            return True
        from laser_studio.ui.dialogs.countdown import CountdownDialog   # loaded on the first countdown
        return CountdownDialog(seconds, self.parent).exec() == QDialog.DialogCode.Accepted

    def progress(self, title, text, count, cancelled):
        """Progress window of `count` steps, which blocks the main window until close().

        Args:
            title: window title.
            text: what is being done.
            count: number of steps.
            cancelled: function called by "Cancel".

        Returns:
            An object with set_value(done) and close().
        """
        return _Progress(self.parent, title, text, count, cancelled)

    def warning(self, title, text):
        """Show a warning box.

        Args:
            title: box title.
            text: message.
        """
        QMessageBox.warning(self.parent, title, text)

    def error(self, title, text):
        """Show an error box.

        Args:
            title: box title.
            text: message.
        """
        QMessageBox.critical(self.parent, title, text)

    def confirm(self, title, text):
        """Yes / Cancel question, Yes by default. True if Yes.

        Args:
            title: box title.
            text: question.

        Returns:
            True for Yes, False if cancelled.
        """
        return QMessageBox.question(self.parent, title, text, _YES | _CANCEL, _YES) == _YES

    def confirm_default_no(self, title, text):
        """Yes / No question, No by default (risky action: run a job, write the configuration of the engraver). True
        if Yes.

        Args:
            title: box title.
            text: question.

        Returns:
            True for Yes, False for No or Esc.
        """
        return QMessageBox.question(self.parent, title, text, _YES | _NO, _NO) == _YES

    def confirm_yes_no(self, title, text):
        """Yes / No question, default button chosen by Qt (deletion of an element). True if Yes.

        Args:
            title: box title.
            text: question.

        Returns:
            True for Yes.
        """
        return QMessageBox.question(self.parent, title, text, _YES | _NO) == _YES

    def ask_yes_no(self, title, text):
        """Yes / No warning, without default button. True if Yes.

        Args:
            title: box title.
            text: warning and question.

        Returns:
            True for Yes.
        """
        return QMessageBox.warning(self.parent, title, text, _YES | _NO) == _YES

    def ask_save(self, title, text):
        """Yes / No / Cancel question before leaving a modified project, Yes by default: True (save), False
        (discard) or None (cancelled).

        Args:
            title: box title.
            text: question.

        Returns:
            True to save, False to discard, None if cancelled.
        """
        answer = QMessageBox.question(self.parent, title, text, _YES | _NO | _CANCEL, _YES)
        return {_YES: True, _NO: False}.get(answer)

    def save_file(self, title, default_name, file_filter):
        """Path chosen to save, or "" if cancelled.

        Args:
            title: dialog title.
            default_name: file name first proposed.
            file_filter: Qt file filter, such as "PDF (*.pdf)".

        Returns:
            The chosen path, "" if cancelled.
        """
        path, _ = QFileDialog.getSaveFileName(self.parent, title, default_name, file_filter)
        return path

    def open_file(self, title, file_filter):
        """File chosen to open, or "" if cancelled.

        Args:
            title: dialog title.
            file_filter: Qt file filter.

        Returns:
            The chosen path, "" if cancelled.
        """
        path, _ = QFileDialog.getOpenFileName(self.parent, title, "", file_filter)
        return path

    def open_folder(self, title):
        """Chosen folder, or "" if cancelled.

        Args:
            title: dialog title.

        Returns:
            The chosen folder, "" if cancelled.
        """
        return QFileDialog.getExistingDirectory(self.parent, title)

    def ask_text(self, title, label, text=""):
        """Typed text (not cleaned), or None if cancelled; `text`: text proposed at first.

        Args:
            title: box title.
            label: label of the field.
            text: text proposed at first.

        Returns:
            The typed text as is, or None if cancelled.
        """
        args = (self.parent, title, label)
        answer, ok = QInputDialog.getText(*args, text=text) if text else QInputDialog.getText(*args)
        return answer if ok else None

    def ask_lines(self, title, label, text=""):
        """Text of several lines (sketch parameters), or None if cancelled.

        Args:
            title: box title.
            label: label of the field.
            text: text proposed at first.

        Returns:
            The typed lines, or None if cancelled.
        """
        answer, ok = QInputDialog.getMultiLineText(self.parent, title, label, text)
        return answer if ok else None

    def ask_number(self, title, label, value, minimum, maximum, decimals=1):
        """Typed number (between `minimum` and `maximum`), or None if cancelled.

        Args:
            title: box title.
            label: label of the field.
            value: number proposed at first.
            minimum: smallest accepted value.
            maximum: largest accepted value.
            decimals: number of decimals.

        Returns:
            The number, or None if cancelled.
        """
        number, ok = QInputDialog.getDouble(self.parent, title, label, value, minimum, maximum, decimals)
        return number if ok else None

    def ask_values(self, title, fields):
        """Several numbers in one window. `fields`: [(label, value, minimum, maximum, decimals)]; 0 decimals gives a
        whole number. Returns the list of values, or None if cancelled.

        Args:
            title: box title.
            fields: list of (label, value, minimum, maximum, decimals), 0 decimals meaning a whole number.

        Returns:
            The list of numbers in field order, or None if cancelled.
        """
        return ValuesDialog(title, fields, self.parent).values()

    def ask_camera_background(self, tag_height_mm, thickness_mm, offset_mm, presets):
        """"Réglages du fond caméra" (camera background settings): thickness, X / Y offset and table of presets per
        thickness ({whole mm: (x, y)}). Returns (thickness, x, y, presets), or None if cancelled.

        Args:
            tag_height_mm: height of the AprilTags in mm.
            thickness_mm: current material thickness in mm.
            offset_mm: current (x, y) correction in mm.
            presets: dictionary {whole thickness in mm: (x, y) offset in mm}.

        Returns:
            The tuple (thickness, x, y, presets), or None if cancelled.
        """
        from laser_studio.ui.dialogs.camera.background_settings import CameraBackgroundDialog
        return CameraBackgroundDialog(tag_height_mm, thickness_mm, offset_mm, presets, self.parent).answer()

    def ask_material(self, title, label, material_color, burn_color):
        """New material profile: (name, colour of the material, colour of the engraving), colours as "#rrggbb" (at
        first `material_color` and `burn_color`); None if cancelled.

        Args:
            title: box title.
            label: label of the name field.
            material_color: "#rrggbb" colour of the material proposed.
            burn_color: "#rrggbb" colour of the engraving proposed.

        Returns:
            The tuple (name, material colour, engraving colour), or None if cancelled.
        """
        return MaterialDialog(title, label, material_color, burn_color, self.parent).answer()

    def ask_material_colors(self, title, material_color, burn_color, reset_colors):
        """Colours of a material profile: (colour of the material, colour of the engraving) as "#rrggbb", at first
        `material_color` and `burn_color`; "Restore" puts `reset_colors` back (the two original colours). None if
        cancelled.

        Args:
            title: box title.
            material_color: "#rrggbb" current colour of the material.
            burn_color: "#rrggbb" current colour of the engraving.
            reset_colors: (material, engraving) colours put back by "Restore".

        Returns:
            The pair (material colour, engraving colour), or None if cancelled.
        """
        answer = MaterialDialog(title, None, material_color, burn_color, self.parent, reset_colors).answer()
        return None if answer is None else answer[1:]

    def ask_material_change(self, name, on_answer):
        """Queue: the material must be changed before the job `name`. Unlike the other questions, the box blocks
        nothing (see material_change_box): `on_answer` receives the answer later.

        Args:
            name: name of the next job.
            on_answer: called with True for "Matière en place : continuer", False for "Plus tard" or Esc.

        Returns:
            The box, already shown.
        """
        return material_change_box(self.parent, name, on_answer)

    def choose(self, title, text, choices):
        """Choice between several answers, plus Cancel. `choices`: list of (key, label), the first being the default
        button. Returns the chosen key, or None if cancelled (button or Esc).

        Args:
            title: box title.
            text: question.
            choices: list of (key, label), the first being the default button.

        Returns:
            The chosen key, or None if cancelled.
        """
        return ChoiceDialog(title, text, choices, self.parent).choose()


class _Progress:
    """Progress window of UserDialogs.progress."""

    def __init__(self, parent, title, text, count, cancelled):
        self._box = QProgressDialog(text, tr("common.cancel"), 0, count, parent)
        self._box.setWindowTitle(title)
        self._box.setWindowModality(Qt.WindowModality.WindowModal)
        self._box.setMinimumDuration(0)
        self._box.setAutoClose(False)
        self._box.setAutoReset(False)
        self._box.canceled.connect(cancelled)
        self._box.setValue(0)

    def set_value(self, done):
        """Show the progress.

        Args:
            done: number of finished steps.
        """
        self._box.setValue(done)

    def close(self):
        """Close the window, without calling `cancelled`."""
        self._box.blockSignals(True)
        self._box.close()
        self._box.deleteLater()


class ChoiceDialog(QDialog):
    """Question and one answer per button, stacked over the whole width in the given order (the labels stay readable
    in full, whatever the desktop style), then Cancel.
    """

    def __init__(self, title, text, choices, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.key = None
        layout = QVBoxLayout(self)
        label = QLabel(text)
        label.setWordWrap(True)
        layout.addWidget(label)
        self.buttons = {}
        for index, (key, choice) in enumerate(choices):
            button = QPushButton(choice)
            button.setAutoDefault(index == 0)
            button.setDefault(index == 0)
            button.clicked.connect(lambda _checked=False, k=key: self._pick(k))
            layout.addWidget(button)
            self.buttons[key] = button
        cancel = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        cancel.button(QDialogButtonBox.StandardButton.Cancel).setText(tr("common.cancel"))
        cancel.rejected.connect(self.reject)
        layout.addWidget(cancel)
        self.setMinimumWidth(380)

    def _pick(self, key):
        self.key = key
        self.accept()

    def choose(self):
        """Run the box; chosen key, or None if cancelled.

        Returns:
            The chosen key, or None if cancelled.
        """
        return self.key if self.exec() == QDialog.DialogCode.Accepted else None


class ValuesDialog(QDialog):
    """One numeric field per line (label on the left), OK and Cancel; the first field has the focus, its value
    selected, to type directly.
    """

    def __init__(self, title, fields, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        form = QFormLayout(self)
        self.spins = []
        for label, value, minimum, maximum, decimals in fields:
            spin = (int_spin(int(minimum), int(maximum), value) if decimals == 0
                    else double_spin(minimum, maximum, value, decimals))
            form.addRow(label, spin)
            self.spins.append(spin)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(tr("common.cancel"))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)
        if self.spins:
            self.spins[0].setFocus()
            self.spins[0].selectAll()

    def values(self):
        """Run the box; list of the values, or None if cancelled.

        Returns:
            The list of numbers, or None if cancelled.
        """
        if self.exec() != QDialog.DialogCode.Accepted:
            return None
        return [spin.value() for spin in self.spins]


class MaterialDialog(QDialog):
    """Name of a new material profile and its two colours for the "Engrave" preview: the material, and what the
    burnt material becomes. Each colour is a button which shows it and opens the colour chooser. Without `label`,
    no name (colours of an existing profile); with `reset_colors` (material, engraving), a "Restore" button puts
    these colours back.
    """

    def __init__(self, title, label, material_color, burn_color, parent=None, reset_colors=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        form = QFormLayout(self)
        self.name_edit = QLineEdit()
        if label is not None:
            form.addRow(label, self.name_edit)
        self.colors = {}
        for key, color, text, tip in (("material_color", material_color, "material.color_material",
                                       "material.color_material_tip"),
                                      ("burn_color", burn_color, "material.color_burn", "material.color_burn_tip")):
            button = QPushButton()
            button.setToolTip(tr(tip))
            button.setAccessibleName(tr(text))
            button.clicked.connect(lambda _checked=False, k=key: self._pick(k))
            form.addRow(tr(text), button)
            self.colors[key] = button
            self._show(key, color)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(tr("common.cancel"))
        if reset_colors is not None:
            reset = buttons.addButton(QDialogButtonBox.StandardButton.RestoreDefaults)
            reset.setText(tr("material.colors_reset"))
            reset.setToolTip(tr("material.colors_reset_tip"))
            reset.clicked.connect(lambda: [self._show(key, color) for key, color in zip(self.colors, reset_colors)])
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)
        self.setMinimumWidth(380)

    def _show(self, key, color):
        """The button takes the colour `color` and writes it (readable on all themes)."""
        button = self.colors[key]
        button.setProperty("color", color)
        text = "#000000" if QColor(color).lightness() > 128 else "#ffffff"
        button.setText(color)
        button.setStyleSheet(f"background-color: {color}; color: {text};")

    def _pick(self, key):
        color = QColorDialog.getColor(QColor(self.colors[key].property("color")), self, self.windowTitle())
        if color.isValid():
            self._show(key, color.name())

    def answer(self):
        """Run the box; (name, material colour, engraving colour), or None if cancelled.

        Returns:
            The tuple (name, material colour, engraving colour), or None if cancelled.
        """
        if self.exec() != QDialog.DialogCode.Accepted:
            return None
        return (self.name_edit.text(), self.colors["material_color"].property("color"),
                self.colors["burn_color"].property("color"))
