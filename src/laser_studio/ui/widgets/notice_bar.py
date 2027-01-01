"""Message on one line above a page, which never blocks: a text, a button and a cross.

    bar = NoticeBar(tr("app_update.open"))
    bar.accepted.connect(...)        # the button; the message stays
    bar.closed.connect(...)          # the cross; the message is already hidden
    bar.show_text("…")
"""
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QToolButton

from laser_studio.i18n import tr


class NoticeBar(QFrame):
    """Hidden until `show_text`."""

    accepted = pyqtSignal()
    closed = pyqtSignal()

    def __init__(self, action, parent=None):
        super().__init__(parent)
        self.setObjectName("notice_bar")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet("#notice_bar { background: palette(alternate-base); border: 1px solid palette(highlight);"
                           " border-radius: 6px; }")
        row = QHBoxLayout(self)
        row.setContentsMargins(12, 6, 6, 6)
        self.label = QLabel()
        self.label.setWordWrap(True)
        row.addWidget(self.label, 1)
        self.action_button = QPushButton(action)
        self.action_button.setAutoDefault(False)            # Enter stays for the page
        self.action_button.clicked.connect(self.accepted)
        row.addWidget(self.action_button)
        self.close_button = QToolButton()
        self.close_button.setAutoRaise(True)
        self.close_button.setText("✕")
        self.close_button.setToolTip(tr("app_update.close_tip"))
        self.close_button.setAccessibleName(tr("app_update.close_tip"))
        self.close_button.clicked.connect(self._close)
        row.addWidget(self.close_button)
        self.hide()

    def show_text(self, text):
        """Show the message.

        Args:
            text: sentence to display.
        """
        self.label.setText(text)
        self.show()

    def _close(self):
        self.hide()
        self.closed.emit()
