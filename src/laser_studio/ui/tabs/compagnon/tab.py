""""Compagnon" tab of the bottom panel: choice of the Compagnon, files present (thumbnail, name, date, dimensions,
lines, estimated duration) with "Send the current G-Code", "Engrave on" one of its machines, "Rename" (or double
click) and "Delete", then the history of its engravings with "Resume" for an interrupted engraving. It is a view:
it emits signals, the controller (controllers/compagnon_files.py) does the work and sends it back the results.
"""
import datetime

from PyQt6.QtCore import QBuffer, QByteArray, QIODevice, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtWidgets import (
    QAbstractItemView, QComboBox, QHBoxLayout, QHeaderView, QLabel, QPushButton, QSplitter, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget,
)

from laser_studio.i18n import tr
from laser_studio.i18n.durations import duration_text

FILE_COLUMNS = ("compagnon.tab.col_preview", "compagnon.tab.col_name", "compagnon.tab.col_date",
                "compagnon.tab.col_size",
                "compagnon.tab.col_lines", "compagnon.tab.col_duration")
JOB_COLUMNS = ("compagnon.tab.col_date", "compagnon.tab.col_name", "compagnon.tab.col_machine",
               "compagnon.tab.col_status", "compagnon.tab.col_duration")
THUMBNAIL_SIZE = QSize(96, 72)        # colonne « Aperçu » : miniature de l'aperçu 2D envoyée avec le fichier


def local_time(iso):
    """ISO 8601 date of the Compagnon (UTC) -> "01/12/2026 21:05" in local time.

    Args:
        iso: ISO 8601 date sent by the Compagnon.

    Returns:
        "dd/mm/yyyy HH:MM" in local time, "" if unreadable.
    """
    try:
        return datetime.datetime.fromisoformat(iso).astimezone().strftime("%d/%m/%Y %H:%M")
    except (TypeError, ValueError):
        return ""


def size_text(bounds):
    """Dimensions read in the G-Code: "40,0 × 20,0 mm".

    Args:
        bounds: dictionary with xmin, xmax, ymin, ymax in mm, or None.

    Returns:
        The size such as "40,0 × 20,0 mm", "" without bounds.
    """
    if not bounds:
        return ""
    width, height = bounds["xmax"] - bounds["xmin"], bounds["ymax"] - bounds["ymin"]
    return f"{width:.1f} × {height:.1f} mm".replace(".", ",")


def preview_thumbnail(preview_tab, size=256):
    """PNG thumbnail of the 2D preview (Preview2DTab) when it shows a G-Code, otherwise None.

    Args:
        preview_tab: Preview2DTab to capture.
        size: largest side in pixels.

    Returns:
        The PNG bytes, or None if no G-Code is shown.
    """
    widget = getattr(preview_tab, "plot_widget", None)
    if widget is None or not getattr(preview_tab, "_showing_gcode", False):
        return None
    pixmap = widget.grab().scaled(size, size, Qt.AspectRatioMode.KeepAspectRatio,
                                  Qt.TransformationMode.SmoothTransformation)
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    pixmap.save(buffer, "PNG")
    return bytes(data)


def _item(text, data=None):
    item = QTableWidgetItem(text)
    if data is not None:
        item.setData(Qt.ItemDataRole.UserRole, data)
    return item


def _table(columns):
    table = QTableWidget(0, len(columns))
    table.setHorizontalHeaderLabels([tr(key) for key in columns])
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    table.verticalHeader().setVisible(False)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
    table.horizontalHeader().setStretchLastSection(True)
    return table


class CompagnonTab(QWidget):
    """Tab of the files and engravings of a Compagnon."""

    compagnon_selected = pyqtSignal(str)                   # id du Compagnon (relu aussitôt)
    start_requested = pyqtSignal(str, dict, dict)          # Compagnon, machine, fichier
    delete_requested = pyqtSignal(str, dict)               # Compagnon, fichier
    rename_requested = pyqtSignal(str, dict)               # Compagnon, fichier
    resume_requested = pyqtSignal(str, dict, dict)         # Compagnon, machine, gravure interrompue
    thumbnail_needed = pyqtSignal(str, str)                # Compagnon, fichier
    upload_requested = pyqtSignal(str)                     # Compagnon : y envoyer le G-Code actuel

    def __init__(self, parent=None):
        super().__init__(parent)
        self._compagnon_id = None
        self._files, self._machines, self._jobs = [], [], []
        self.compagnon_combo = QComboBox()
        self.compagnon_combo.currentIndexChanged.connect(self._compagnon_changed)
        self.refresh_button = QPushButton(tr("compagnon.tab.refresh"))
        self.refresh_button.clicked.connect(lambda: self._compagnon_changed())
        self.message_label = QLabel()
        self.message_label.setWordWrap(True)
        top = QHBoxLayout()
        top.addWidget(QLabel(tr("compagnon.tab.compagnon")))
        top.addWidget(self.compagnon_combo, 1)
        top.addWidget(self.refresh_button)

        self.files_table = _table(FILE_COLUMNS)
        self.files_table.setIconSize(THUMBNAIL_SIZE)
        header = self.files_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        self.files_table.setColumnWidth(0, THUMBNAIL_SIZE.width() + 8)
        self.files_table.itemSelectionChanged.connect(self._update_buttons)
        self.files_table.itemDoubleClicked.connect(lambda _item: self._rename())
        self.machine_combo = QComboBox()
        self.start_button = QPushButton(tr("compagnon.tab.start"))
        self.start_button.clicked.connect(self._start)
        self.rename_button = QPushButton(tr("compagnon.tab.rename"))
        self.rename_button.clicked.connect(self._rename)
        self.delete_button = QPushButton(tr("compagnon.tab.delete"))
        self.delete_button.clicked.connect(self._delete)
        file_actions = QHBoxLayout()
        file_actions.addWidget(QLabel(tr("compagnon.tab.on_machine")))
        file_actions.addWidget(self.machine_combo, 1)
        file_actions.addWidget(self.start_button)
        file_actions.addWidget(self.rename_button)
        file_actions.addWidget(self.delete_button)
        files_box = QWidget()
        files_layout = QVBoxLayout(files_box)
        files_layout.setContentsMargins(0, 0, 0, 0)
        self.upload_button = QPushButton(tr("compagnon.tab.upload"))
        self.upload_button.setToolTip(tr("compagnon.tab.upload_tip"))
        self.upload_button.clicked.connect(self._upload)
        files_header = QHBoxLayout()
        files_header.addWidget(QLabel(tr("compagnon.tab.files")), 1)
        files_header.addWidget(self.upload_button)
        files_layout.addLayout(files_header)
        files_layout.addWidget(self.files_table, 1)
        files_layout.addLayout(file_actions)

        self.jobs_table = _table(JOB_COLUMNS)
        self.jobs_table.itemSelectionChanged.connect(self._update_buttons)
        self.resume_button = QPushButton(tr("compagnon.tab.resume"))
        self.resume_button.clicked.connect(self._resume)
        jobs_box = QWidget()
        jobs_layout = QVBoxLayout(jobs_box)
        jobs_layout.setContentsMargins(0, 0, 0, 0)
        jobs_layout.addWidget(QLabel(tr("compagnon.tab.history")))
        jobs_layout.addWidget(self.jobs_table, 1)
        jobs_layout.addWidget(self.resume_button, alignment=Qt.AlignmentFlag.AlignRight)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(files_box)
        splitter.addWidget(jobs_box)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)
        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(splitter, 1)
        layout.addWidget(self.message_label)
        self.set_compagnons([])

    # --- ce que le contrôleur affiche

    def set_compagnons(self, compagnons):
        """Fill the list of Compagnons, keeping the selection.

        Args:
            compagnons: paired Compagnons, dictionaries with "id" and "name".
        """
        current = self._compagnon_id
        self.compagnon_combo.blockSignals(True)
        self.compagnon_combo.clear()
        for compagnon in compagnons:
            self.compagnon_combo.addItem(compagnon["name"], compagnon["id"])
        index = self.compagnon_combo.findData(current)
        self.compagnon_combo.setCurrentIndex(max(index, 0))
        self.compagnon_combo.blockSignals(False)
        self.message_label.setText("" if compagnons else tr("compagnon.tab.none"))
        self.refresh_button.setEnabled(bool(compagnons))
        self.upload_button.setEnabled(bool(compagnons))
        if not compagnons:
            self._compagnon_id = None
            self.set_content(None, [], [], [])
        elif self.compagnon_combo.currentData() != current:
            self._compagnon_changed()

    def set_content(self, compagnon_id, files, machines, jobs):
        """Show the files, machines and engravings of the displayed Compagnon.

        Args:
            compagnon_id: identifier of the Compagnon that answered, ignored if not displayed.
            files: file records.
            machines: machine records.
            jobs: engraving records.
        """
        if compagnon_id != self._compagnon_id:
            return                                        # réponse pour un Compagnon qui n'est plus affiché
        self._files, self._machines, self._jobs = files, machines, jobs
        self.files_table.setRowCount(0)
        for row, record in enumerate(files):
            self.files_table.insertRow(row)
            duration = record.get("estimated_seconds")
            self.files_table.setItem(row, 0, _item("", record["id"]))          # miniature, posée à son arrivée
            for column, text in enumerate((record["name"], local_time(record["created"]), size_text(record["bounds"]),
                                           str(record["lines"]), duration_text(duration) if duration else ""), 1):
                self.files_table.setItem(row, column, _item(text))
            if record.get("has_thumbnail"):
                self.thumbnail_needed.emit(compagnon_id, record["id"])
        names = {m["id"]: m["name"] for m in machines}
        self.jobs_table.setRowCount(0)
        for row, job in enumerate(jobs):
            self.jobs_table.insertRow(row)
            duration = job.get("duration_s")
            status = tr(f"compagnon.tab.status_{job['status']}")
            for column, text in enumerate((local_time(job["started"]), job["name"], names.get(job["machine_id"],
                                           job["machine_id"]), status, duration_text(duration) if duration else "")):
                self.jobs_table.setItem(row, column, _item(text))
        selected = self.machine_combo.currentData()
        self.machine_combo.clear()
        for machine in machines:
            self.machine_combo.addItem(machine["name"], machine["id"])
        index = self.machine_combo.findData(selected)
        if index >= 0:
            self.machine_combo.setCurrentIndex(index)
        self._update_buttons()

    def set_thumbnail(self, compagnon_id, file_id, png):
        """Show the thumbnail of a file.

        Args:
            compagnon_id: identifier of the Compagnon, ignored if not displayed.
            file_id: identifier of the file.
            png: PNG bytes.
        """
        if compagnon_id != self._compagnon_id:
            return
        pixmap = QPixmap()
        if not pixmap.loadFromData(png):
            return
        for row in range(self.files_table.rowCount()):
            item = self.files_table.item(row, 0)
            if item.data(Qt.ItemDataRole.UserRole) == file_id:
                item.setIcon(QIcon(pixmap))
                self.files_table.setRowHeight(row, THUMBNAIL_SIZE.height() + 4)

    def show_message(self, text):
        """Show a message.

        Args:
            text: translated message.
        """
        self.message_label.setText(text)

    # --- actions de l'utilisateur

    def _compagnon_changed(self, *_args):
        self._compagnon_id = self.compagnon_combo.currentData()
        if self._compagnon_id:
            self.message_label.clear()
            self.compagnon_selected.emit(self._compagnon_id)

    def _selected(self, table, records):
        rows = table.selectionModel().selectedRows() if table.selectionModel() else []
        return records[rows[0].row()] if rows and rows[0].row() < len(records) else None

    def _machine(self, machine_id=None):
        wanted = machine_id or self.machine_combo.currentData()
        return next((m for m in self._machines if m["id"] == wanted), None)

    def _upload(self):
        if self._compagnon_id:
            self.upload_requested.emit(self._compagnon_id)

    def _start(self):
        record, machine = self._selected(self.files_table, self._files), self._machine()
        if record and machine:
            self.start_requested.emit(self._compagnon_id, machine, record)

    def _rename(self):
        record = self._selected(self.files_table, self._files)
        if record:
            self.rename_requested.emit(self._compagnon_id, record)

    def _delete(self):
        record = self._selected(self.files_table, self._files)
        if record:
            self.delete_requested.emit(self._compagnon_id, record)

    def _resume(self):
        job = self._selected(self.jobs_table, self._jobs)
        machine = self._machine(job["machine_id"]) if job else None
        if job and machine and job["status"] == "interrupted":
            self.resume_requested.emit(self._compagnon_id, machine, job)

    def _update_buttons(self):
        has_file = self._selected(self.files_table, self._files) is not None
        self.start_button.setEnabled(has_file and self.machine_combo.count() > 0)
        self.rename_button.setEnabled(has_file)
        self.delete_button.setEnabled(has_file)
        job = self._selected(self.jobs_table, self._jobs)
        self.resume_button.setEnabled(bool(job) and job["status"] == "interrupted")
