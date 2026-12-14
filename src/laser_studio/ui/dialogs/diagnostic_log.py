"""Fenêtre « Journal de diagnostic » (menu Aide) : l'installation (version, système, dossiers) puis les
derniers messages du lancement et de la connexion au graveur, en texte à copier pour le support. C'est une
vue : elle reçoit `load_text`, une fonction qui renvoie le texte du journal (core.debug_log.journal_text)."""
from PyQt6.QtGui import QFontDatabase, QTextCursor
from PyQt6.QtWidgets import QApplication, QDialog, QHBoxLayout, QLabel, QPlainTextEdit, QPushButton, QVBoxLayout

from laser_studio.i18n import tr


class DiagnosticLogDialog(QDialog):
    def __init__(self, load_text, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("diagnostic.title"))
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
        self.text.setPlainText(self.load_text())
        # Dernières lignes visibles, lues depuis leur début (pas depuis la fin de la plus longue).
        cursor = self.text.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        cursor.movePosition(QTextCursor.MoveOperation.StartOfBlock)
        self.text.setTextCursor(cursor)
        self.status.clear()

    def copy(self):
        QApplication.clipboard().setText(self.text.toPlainText())
        self.status.setText(tr("diagnostic.copied"))
