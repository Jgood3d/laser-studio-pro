""""Engraving history" window: one row per sent job, from the newest to the oldest (date, outcome, real and
estimated duration, gap, engraved distance, lines, machine profile), CSV export and clearing. It follows the
model (JobHistory.changed): an engraving which ends appears at once. It is a view: "Export" and "Clear" emit
export_requested and clear_requested, which the controller handles (controllers/job_history.py).
"""
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QAbstractItemView, QDialog, QHBoxLayout, QHeaderView, QLabel, QPushButton, QTableWidget, QTableWidgetItem,
    QVBoxLayout,
)

from laser_studio.i18n import tr
from laser_studio.i18n.durations import duration_text

COLUMNS = ("history.col_date", "history.col_result", "history.col_duration", "history.col_estimate",
           "history.col_gap", "history.col_burn", "history.col_lines", "history.col_profile")


def gap_text(entry):
    """Gap between the estimated and real duration, in % of the real one ("+12 %": estimate too long), for a
    finished engraving; "" otherwise (stopped on the way, or a duration is missing).

    Args:
        entry: job history entry (dictionary with "result", "duration_s", "estimated_s").

    Returns:
        The signed percentage, or "" if the engraving did not finish or a duration is missing.
    """
    real, estimate = entry.get("duration_s"), entry.get("estimated_s")
    if entry.get("result") != "done" or not real or estimate is None:
        return ""
    return f"{(estimate - real) / real * 100:+.0f} %"


class JobHistoryDialog(QDialog):
    """Window of the engraving history."""

    export_requested = pyqtSignal()
    clear_requested = pyqtSignal()

    def __init__(self, history, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("history.title"))
        self.setModal(False)                      # consultée à côté de la fenêtre principale
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.resize(980, 520)
        self.history = history
        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels([tr(key) for key in COLUMNS])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.summary = QLabel()
        export = QPushButton(tr("history.export"))
        export.clicked.connect(lambda: self.export_requested.emit())
        clear = QPushButton(tr("history.clear"))
        clear.clicked.connect(lambda: self.clear_requested.emit())
        close = QPushButton(tr("history.close"))
        close.clicked.connect(self.close)
        row = QHBoxLayout()
        row.addWidget(self.summary, 1)
        row.addWidget(export)
        row.addWidget(clear)
        row.addWidget(close)
        layout = QVBoxLayout(self)
        intro = QLabel(tr("history.intro"))
        intro.setWordWrap(True)
        layout.addWidget(intro)
        layout.addWidget(self.table, 1)
        layout.addLayout(row)
        history.changed.connect(self.refresh)
        self.refresh()

    def refresh(self):
        """Fill the table with the entries of the history."""
        entries = list(reversed(self.history.entries()))
        self.table.setRowCount(len(entries))
        for row, entry in enumerate(entries):
            estimate = entry.get("estimated_s")
            burn = entry.get("burn_mm")
            result = tr(f"history.result.{entry.get('result', 'interrupted')}")
            if entry.get("resumed_from_line"):
                result += " " + tr("history.resumed").format(line=entry["resumed_from_line"])
            values = (entry.get("started_at", ""), result,
                      duration_text(entry.get("duration_s") or 0),
                      duration_text(estimate) if estimate is not None else "—", gap_text(entry),
                      f"{burn / 1000:.2f} m" if burn else "", str(entry.get("lines") or ""), _machine_text(entry))
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column in (2, 3, 4, 5, 6):
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(row, column, item)
        total = sum(e.get("duration_s") or 0 for e in entries if e.get("result") == "done")
        self.summary.setText(tr("history.summary").format(count=len(entries), total=duration_text(total)))



def _machine_text(entry):
    """Machine profile; "simulation ×20" for an engraving on the simulated engraver."""
    profile = entry.get("profile") or ""
    speed = entry.get("simulation")
    if not speed:
        return profile
    simulated = tr("history.simulated").format(speed=f"{speed:g}")
    return f"{profile} ({simulated})" if profile else simulated
