"""Diagnostic log window ("Journal de diagnostic") (Help menu): the installation (version, system, folders) then the
last messages of the launch and of the connection to the engraver, as text to copy for the support. It is a view:
it receives `load_text`, a function which returns the text of the log (core.debug_log.journal_text).
"""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFontDatabase, QKeySequence, QShortcut, QTextCursor
from PyQt6.QtWidgets import QApplication, QDialog, QHBoxLayout, QLabel, QPlainTextEdit, QPushButton, QVBoxLayout

from laser_studio.i18n import tr
from laser_studio.ui.help import open_documentation


class DiagnosticLogDialog(QDialog):
    """Diagnostic log window."""
    HELP_PAGE = "aide/journal-de-diagnostic/"

    def __init__(self, load_text, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("diagnostic.title"))
        QShortcut(QKeySequence(Qt.Key.Key_F1), self, activated=lambda: open_documentation(self.HELP_PAGE, self))
        self.resize(900, 560)
        self.load_text = load_text
        intro = QLabel(tr("diagnostic.intro"))
        intro.setWordWrap(True)
        self.text = QPlainTextEdit()
        self.text.setReadOnly(True)
        self.text.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.text.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        self.status = QLabel()
        refresh = QPushButton(tr("diagnostic.refresh"))
        refresh.clicked.connect(self.refresh)
        copy = QPushButton(tr("diagnostic.copy"))
        copy.setDefault(True)
        copy.clicked.connect(self.copy)
        close = QPushButton(tr("diagnostic.close"))
        close.clicked.connect(self.close)
        row = QHBoxLayout()
        row.addWidget(self.status, 1)
        row.addWidget(refresh)
        row.addWidget(copy)
        row.addWidget(close)
        layout = QVBoxLayout(self)
        layout.addWidget(intro)
        layout.addWidget(self.text, 1)
        layout.addLayout(row)
        self.refresh()

    def refresh(self):
        """Read the log again and show its end."""
        self.text.setPlainText(self.load_text())
        # Dernières lignes visibles, lues depuis leur début (pas depuis la fin de la plus longue).
        cursor = self.text.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        cursor.movePosition(QTextCursor.MoveOperation.StartOfBlock)
        self.text.setTextCursor(cursor)
        self.status.clear()

    def copy(self):
        """Copy the log to the clipboard."""
        QApplication.clipboard().setText(self.text.toPlainText())
        self.status.setText(tr("diagnostic.copied"))
