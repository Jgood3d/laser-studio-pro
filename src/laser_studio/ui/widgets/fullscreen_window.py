""""Full screen" window which hosts the content of a tab."""

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QDialog, QPushButton, QVBoxLayout


class FullscreenWindow(QDialog):
    """Separate window, maximized, which hosts the content of a tab.

    A red button at the top closes it, like the cross or Esc. On closing, it gives back the content (without
    parent) and emits `content_released`: it is up to the main window to put it back in its tabs.

        window = FullscreenWindow(self, tab, title, close_text)
        window.content_released.connect(put_tab_back)
        window.show_maximized()
    """

    # The content is out of the window, ready to go back into the tabs.
    content_released = pyqtSignal()

    def __init__(self, parent, content, title, close_text):
        super().__init__(parent)
        # A fully independent window (not a mere dialog
        # box): system minimise / maximise / close buttons and
        # true full screen behaviour.
        self.setWindowFlags(Qt.WindowType.Window)
        self.setWindowTitle(title)
        self._content = content
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(4, 4, 4, 4)
        self._layout.addWidget(self._close_button(close_text))
        self._layout.addWidget(content)
        content.setVisible(True)
        self.finished.connect(self._release_content)

    def _close_button(self, text):
        button = QPushButton(text)
        button.setProperty("role", "primary")       # theme colours (theme.py)
        button.clicked.connect(self.close)
        return button

    def show_maximized(self):
        """Show the window maximized."""
        self.show()
        self.setWindowState(Qt.WindowState.WindowMaximized)

    def _release_content(self, _result=None):
        self._layout.removeWidget(self._content)
        self._content.setParent(None)
        self.content_released.emit()
