"""Non modal error window: says what happened, copies the report for the support, opens the diagnostic log."""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QMessageBox

from laser_studio.i18n import tr


def show_error_report(parent, text, report, open_log=None):
    """Show the error window without blocking the application; the report is also in its details.

    Args:
        parent: parent window, or None.
        text: message for the user.
        report: report copied by "Copier le rapport" (Copy report).
        open_log: function opening the diagnostic log, or None for no button.

    Returns:
        The window, deleted once closed.
    """
    box = QMessageBox(QMessageBox.Icon.Warning, tr("error_report.title"), text, parent=parent)
    box.setWindowModality(Qt.WindowModality.NonModal)
    box.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
    box.setDetailedText(report)
    copy = box.addButton(tr("error_report.copy"), QMessageBox.ButtonRole.ActionRole)
    copy.clicked.connect(lambda: QApplication.clipboard().setText(report))
    if open_log is not None:
        box.addButton(tr("menu.help.diagnostic"), QMessageBox.ButtonRole.HelpRole).clicked.connect(open_log)
    box.addButton(tr("diagnostic.close"), QMessageBox.ButtonRole.RejectRole)
    box.show()
    return box
