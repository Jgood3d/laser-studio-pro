""""Queue" tab."""

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from laser_studio.i18n import tr


class JobQueueTab(QWidget):
    """Queue of jobs. The sent G-Code is followed in the machine panel (SentGcodeLog), under the tabs.

    It does not manage the queue: its buttons and drag and drop emit signals, to which the window (later a
    controller) subscribes:

        tab = JobQueueTab()
        tab.run_requested.connect(queue.run)
        tab.reordered.connect(queue.on_reordered)

    Its state is set by methods: list of jobs (add_job, remove_job, set_jobs...), status text, "Run" button. The
    elements stay accessible (queue_list, run_button, status_label).
    """

    add_current_requested = pyqtSignal()
    remove_selected_requested = pyqtSignal()
    clear_requested = pyqtSignal()
    run_requested = pyqtSignal()
    # Les jobs ont été réordonnés par glisser-déposer dans la liste.
    reordered = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.addWidget(self._queue_panel())

    # -- construction

    def _queue_panel(self):
        """List of jobs, reorderable, and its buttons."""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)

        self.queue_list = QListWidget()
        self.queue_list.setDragDropMode(QListWidget.DragDropMode.InternalMove)
        self.queue_list.model().rowsMoved.connect(self.reordered)
        layout.addWidget(self.queue_list)

        buttons = QHBoxLayout()
        for key, signal in (
            ("ui.queue_add_current", self.add_current_requested),
            ("ui.queue_remove_selected", self.remove_selected_requested),
            ("ui.queue_clear", self.clear_requested),
        ):
            button = QPushButton(tr(key))
            button.clicked.connect(signal)
            buttons.addWidget(button)
        layout.addLayout(buttons)

        self.run_button = QPushButton(tr("ui.queue_run"))
        self.run_button.setStyleSheet(
            "background-color: #8e44ad; color: white; "
            "font-weight: bold; padding: 6px;"
        )
        self.run_button.clicked.connect(self.run_requested)
        layout.addWidget(self.run_button)

        self.status_label = QLabel(tr("ui.queue_empty"))
        layout.addWidget(self.status_label)
        return panel

    # -- liste des jobs

    def add_job(self, name):
        """Add a job at the end of the list.

        Args:
            name: name of the job.
        """
        self.queue_list.addItem(name)

    def remove_job(self, row):
        """Remove the job of this row.

        Args:
            row: row of the job, from 0.
        """
        self.queue_list.takeItem(row)

    def set_jobs(self, names):
        """Replace the list with these names, in this order.

        Args:
            names: job names, in order.
        """
        self.queue_list.clear()
        for name in names:
            self.queue_list.addItem(name)

    def job_names(self):
        """Names of the jobs, in the displayed order.

        Returns:
            The list of names, in the displayed order.
        """
        return [
            self.queue_list.item(row).text()
            for row in range(self.queue_list.count())
        ]

    def selected_row(self):
        """Selected row, or -1.

        Returns:
            The selected row from 0, or -1.
        """
        return self.queue_list.currentRow()

    def select_job(self, row):
        """Select the job of this row.

        Args:
            row: row of the job, from 0.
        """
        self.queue_list.setCurrentRow(row)

    # -- état

    def set_status(self, text):
        """Set the status text.

        Args:
            text: translated status.
        """
        self.status_label.setText(text)

    def set_run_enabled(self, enabled):
        """Enable or disable the "Run" button.

        Args:
            enabled: True to enable "Run".
        """
        self.run_button.setEnabled(enabled)
