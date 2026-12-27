"""Import of a list of first names from a CSV file (mail merge): choice of the file, of the column, of the header,
preview. `add_csv_button(form, edit)` adds the button under a "one first name per line" area.
"""
from PyQt6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QLabel, QPlainTextEdit,
    QPushButton, QVBoxLayout,
)

from laser_studio.i18n import tr
from laser_studio.vector import csv_names


class CsvImportDialog(QDialog):
    """Read: `names()` (the list to import) once accepted."""

    def __init__(self, parent, rows, limit=csv_names.MAX_NAMES):
        super().__init__(parent)
        self._rows, self._limit = rows, limit
        self.setWindowTitle(tr("csv.title"))
        self.setMinimumWidth(420)
        form = QFormLayout()
        self.check_header = QCheckBox(tr("csv.has_header"))
        self.check_header.setChecked(csv_names.looks_like_header(rows))
        self.combo_column = QComboBox()
        self.check_unique = QCheckBox(tr("csv.unique"))
        self.check_unique.setChecked(True)
        self.preview = QPlainTextEdit()
        self.preview.setReadOnly(True)
        self.preview.setMaximumHeight(140)
        self.info = QLabel()
        self.info.setWordWrap(True)
        form.addRow(self.check_header)
        form.addRow(tr("csv.column"), self.combo_column)
        form.addRow(self.check_unique)
        form.addRow(self.preview)
        form.addRow(self.info)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        self.buttons = buttons
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)
        self._fill_columns()
        self.check_header.toggled.connect(self._fill_columns)
        self.combo_column.currentIndexChanged.connect(self._refresh)
        self.check_unique.toggled.connect(self._refresh)

    def _fill_columns(self, *_):
        header = self.check_header.isChecked()
        self.combo_column.blockSignals(True)
        self.combo_column.clear()
        for i, label in enumerate(csv_names.column_labels(self._rows, header)):
            self.combo_column.addItem(label, i)
        self.combo_column.setCurrentIndex(csv_names.default_column(self._rows, header))
        self.combo_column.blockSignals(False)
        self._refresh()

    def _extract(self):
        column = self.combo_column.currentData()
        return csv_names.extract_names(self._rows, 0 if column is None else column, self.check_header.isChecked(),
                                       self.check_unique.isChecked(), self._limit)

    def _refresh(self, *_):
        names, dropped, duplicates = self._extract()
        self.preview.setPlainText("\n".join(names[:50]) + ("\n…" if len(names) > 50 else ""))
        text = tr("csv.count").format(count=len(names))
        if duplicates:
            text += " " + tr("csv.duplicates").format(count=duplicates)
        if dropped:
            text += "\n" + tr("csv.too_many").format(limit=self._limit, count=dropped)
        self.info.setText(text)
        self.buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(bool(names))

    def names(self):
        """The chosen list of names.

        Returns:
            The list of names of the chosen column.
        """
        return self._extract()[0]


def import_names(parent, limit=csv_names.MAX_NAMES):
    """Ask for a file, then the column: the list of names, or None (cancelled, empty or unreadable file).

    Args:
        parent: parent widget.
        limit: largest number of names kept.

    Returns:
        The list of names, or None if cancelled, empty or unreadable.
    """
    path, _ = QFileDialog.getOpenFileName(parent, tr("csv.open"), "", tr("csv.filter"))
    if not path:
        return None
    try:
        with open(path, "rb") as handle:
            rows = csv_names.parse_table(csv_names.decode_bytes(handle.read()))
    except OSError as e:
        from PyQt6.QtWidgets import QMessageBox
        QMessageBox.warning(parent, tr("csv.title"), tr("csv.read_error").format(error=e))
        return None
    if not rows:
        from PyQt6.QtWidgets import QMessageBox
        QMessageBox.information(parent, tr("csv.title"), tr("csv.empty"))
        return None
    dialog = CsvImportDialog(parent, rows, limit)
    return dialog.names() if dialog.exec() == QDialog.DialogCode.Accepted else None


def add_csv_button(form, edit, limit=csv_names.MAX_NAMES):
    """Add to `form` (QFormLayout) an "Import a CSV…" button which replaces the content of `edit` (QPlainTextEdit
    "one first name per line") with the chosen list. Returns the button.

    Args:
        form: QFormLayout that receives the button.
        edit: QPlainTextEdit whose text the list replaces.
        limit: largest number of names kept.

    Returns:
        The button.
    """
    button = QPushButton(tr("csv.button"))
    button.setToolTip(tr("csv.button_tip"))

    def run():
        names = import_names(edit.window(), limit)
        if names:
            edit.setPlainText("\n".join(names))
    button.clicked.connect(run)
    form.addRow("", button)
    return button
