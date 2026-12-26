"""Printing of the camera calibration sheets, at real scale.

    print_sheets(self, tr("camera.print.board_title"), build_pages, landscape=True)

`build_pages(width_mm, height_mm)` receives the size of the printable area of the chosen printer and returns the
pages (camera/print_layout.py). The patterns are drawn as vectors, in millimetres: no scaling, provided one
prints at 100 % (real size). "Print to a PDF file" is offered by the print box of the system.
"""
from __future__ import annotations

from collections.abc import Callable

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QBrush, QColor, QFont, QPageLayout, QPageSize, QPainter, QPen
from PyQt6.QtWidgets import QDialog, QFileDialog, QMessageBox
from PyQt6.QtPrintSupport import QPrintDialog, QPrinter

from laser_studio.camera.print_layout import Page
from laser_studio.i18n import tr


def _new_printer(title: str, landscape: bool) -> QPrinter:
    printer = QPrinter(QPrinter.PrinterMode.HighResolution)
    printer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
    printer.setPageOrientation(
        QPageLayout.Orientation.Landscape if landscape else QPageLayout.Orientation.Portrait
    )
    printer.setDocName(title)
    return printer


def print_sheets(
    parent,
    title: str,
    build_pages: Callable[[float, float], list[Page]],
    landscape: bool = False,
) -> bool:
    """Open the print box then print the pages. Return True if printing was launched.

    Args:
        parent: parent widget of the dialogs.
        title: title of the print dialog and of the document.
        build_pages: function (printable width, height) in mm returning the pages.
        landscape: True for a landscape sheet.

    Returns:
        True if printing was launched, False if cancelled or failed.
    """
    printer = _new_printer(title, landscape)
    dialog = QPrintDialog(printer, parent)
    dialog.setWindowTitle(title)
    if dialog.exec() != QDialog.DialogCode.Accepted:
        return False
    return _render(parent, title, printer, build_pages)


def save_sheets_pdf(
    parent,
    title: str,
    build_pages: Callable[[float, float], list[Page]],
    default_name: str,
    landscape: bool = False,
) -> bool:
    """Save the pages into an A4 PDF at real scale (to print later at 100 %). Return True if the file was written.

    Args:
        parent: parent widget of the dialogs.
        title: title of the dialogs and of the document.
        build_pages: function (printable width, height) in mm returning the pages.
        default_name: file name first proposed.
        landscape: True for a landscape sheet.

    Returns:
        True if the file was written, False if cancelled or failed.
    """
    path, _ = QFileDialog.getSaveFileName(parent, title, default_name, "PDF (*.pdf)")
    if not path:
        return False
    printer = _new_printer(title, landscape)
    printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
    printer.setOutputFileName(path)
    if not _render(parent, title, printer, build_pages):
        return False
    QMessageBox.information(parent, title, tr("camera.print.pdf_saved").format(path=path))
    return True


def _render(parent, title: str, printer: QPrinter, build_pages) -> bool:
    """Draw the pages on `printer` (printer or PDF file)."""
    # Zone imprimable de l'imprimante choisie (papier et marges ont pu changer).
    area = printer.pageRect(QPrinter.Unit.Millimeter)
    try:
        pages = build_pages(area.width(), area.height())
    except ValueError as error:
        QMessageBox.warning(parent, title, str(error))
        return False
    if not pages:
        return False

    painter = QPainter()
    if not painter.begin(printer):
        QMessageBox.warning(parent, title, tr("camera.print.error"))
        return False
    try:
        px_per_mm = printer.resolution() / 25.4
        for index, page in enumerate(pages):
            if index:
                printer.newPage()
            _draw_page(painter, page, px_per_mm)
    finally:
        painter.end()
    return True


def _draw_page(painter: QPainter, page: Page, px_per_mm: float) -> None:
    """Draw the elements of a page (mm → printer pixels)."""
    def px(value):
        return value * px_per_mm

    painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
    for item in page.items:
        kind = item[0]
        if kind == "rect":
            _, x, y, w, h = item
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(QColor("black")))
            painter.drawRect(QRectF(px(x), px(y), px(w), px(h)))
        elif kind == "frame":
            _, x, y, w, h = item
            pen = QPen(QColor(110, 110, 110), max(1.0, px(0.15)), Qt.PenStyle.DashLine)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(QRectF(px(x), px(y), px(w), px(h)))
        elif kind == "line":
            _, x1, y1, x2, y2 = item
            painter.setPen(QPen(QColor("black"), max(1.0, px(0.2))))
            painter.drawLine(int(px(x1)), int(px(y1)), int(px(x2)), int(px(y2)))
        elif kind == "text":
            _, x, y, w, text, size_pt = item
            painter.setPen(QPen(QColor("black")))
            font = QFont(painter.font())
            font.setPointSizeF(size_pt)
            painter.setFont(font)
            painter.drawText(
                QRectF(px(x), px(y), px(w), px(14.0)),
                int(Qt.AlignmentFlag.AlignHCenter) | int(Qt.AlignmentFlag.AlignTop) | int(Qt.TextFlag.TextWordWrap),
                text,
            )
