""""Port not found?" help of the Connection panel."""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QMessageBox

from laser_studio.i18n import tr


def port_help_dialog(parent=None):
    """Help box about the USB drivers of the engraver (CH340, CP210x, FTDI) and the "dialout" group under Linux. The
    links open in the browser.

        port_help_dialog(window).exec()

    Args:
        parent: parent widget, or None.

    Returns:
        The QMessageBox, to be run with exec().
    """
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Icon.Information)
    box.setWindowTitle(tr("usb.help_title"))
    box.setTextFormat(Qt.TextFormat.RichText)
    box.setText(tr("usb.driver_hint"))
    box.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
    box.setStandardButtons(QMessageBox.StandardButton.Ok)
    return box
