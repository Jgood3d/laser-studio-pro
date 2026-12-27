""""Buy me a coffee" button: opens the ko-fi page of the project."""

from PyQt6.QtCore import QSize, Qt, QUrl
from PyQt6.QtGui import QDesktopServices, QIcon
from PyQt6.QtWidgets import QPushButton

from laser_studio.core.constants import KOFI_URL
from laser_studio.core.paths import find_resource
from laser_studio.i18n import tr

ICON_FILENAME = "buy_me_a_coffee.png"


class BuyMeACoffeeButton(QPushButton):
    """Round flat button, with the cup icon, which opens the ko-fi page.

    Without the image (missing resource), it shows "☕":

        toolbar.addWidget(BuyMeACoffeeButton(icon_size=24))
    """

    def __init__(self, icon_size=40, parent=None):
        super().__init__(parent)
        button_size = icon_size + 4
        self.setFlat(True)
        self.setFixedSize(button_size, button_size)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(tr("ui.support_button_tooltip"))
        self.setStyleSheet(
            f"QPushButton {{ border: none; border-radius: {button_size // 2}px; "
            "background-color: transparent; }"
            "QPushButton:hover { background-color: rgba(255, 221, 0, 45); }"
        )
        icon_path = find_resource(ICON_FILENAME)
        if icon_path:
            self.setIcon(QIcon(icon_path))
            self.setIconSize(QSize(icon_size, icon_size))
        else:
            self.setText("☕")
        self.clicked.connect(self.open_kofi_page)

    @staticmethod
    def open_kofi_page():
        """Open the ko-fi page in the browser."""
        QDesktopServices.openUrl(QUrl(KOFI_URL))
