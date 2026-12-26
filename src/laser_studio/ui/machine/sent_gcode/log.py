"""Follow-up of the G-Code sent to the engraver (machine panel, on the left)."""

from PyQt6.QtWidgets import QGroupBox, QPlainTextEdit, QVBoxLayout

from laser_studio.i18n import tr

# Lignes gardées : les plus anciennes disparaissent au-delà.
MAX_LINES = 20000


class SentGcodeLog(QGroupBox):
    """Each G-Code line is added here when it is sent to the machine, for the queue as for "Send to laser", with
    marks of beginning and end of sending. The text stays accessible (`text_edit`).
    """

    def __init__(self, parent=None):
        super().__init__(tr("queue.sent_log_title"), parent)
        layout = QVBoxLayout(self)
        self.text_edit = QPlainTextEdit()
        self.text_edit.setReadOnly(True)
        self.text_edit.setMaximumBlockCount(MAX_LINES)
        self.text_edit.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.text_edit.setStyleSheet("font-family: monospace;")
        self.text_edit.setPlaceholderText(tr("queue.sent_log_placeholder"))
        layout.addWidget(self.text_edit)

    def clear_lines(self):
        """Clear the log."""
        self.text_edit.clear()

    def append_lines(self, lines):
        """Add lines (sent G-Code, or marks).

        Args:
            lines: list of lines to add, ignored if empty.
        """
        if lines:
            self.text_edit.appendPlainText("\n".join(lines))

    def mark_end(self, clean_finish):
        """Mark of end of sending: finished, or interrupted.

        Args:
            clean_finish: True if the sending finished, False if interrupted.
        """
        key = (
            "queue.sent_log_done" if clean_finish else "queue.sent_log_stopped"
        )
        self.append_lines([tr(key)])
