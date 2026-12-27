"""Window comparing the dithering algorithms."""

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QImage, QPixmap
from PyQt6.QtWidgets import (
    QDialog,
    QGridLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from laser_studio.i18n import tr
from laser_studio.image.dithering import algorithm_label

# Thumbnails per row.
COLUMNS = 5


class DitherComparisonDialog(QDialog):
    """Grid of thumbnails, one per dithering algorithm.

    It computes nothing: it receives the already dithered thumbnails (grayscale numpy arrays, uint8) and emits
    `algorithm_chosen` with the name of the clicked algorithm, then closes:

        dialog = DitherComparisonDialog(self, [("Stucki", array), ...])
        dialog.algorithm_chosen.connect(images.choose_algorithm)
        dialog.exec()
    """

    # Identifier of the chosen algorithm (original name from ALGORITHMS, not the displayed name).
    algorithm_chosen = pyqtSignal(str)

    def __init__(self, parent, thumbnails):
        super().__init__(parent)
        self.setWindowTitle(tr("image.compare_dialog_title"))
        grid = QGridLayout(self)
        for index, (algorithm, array) in enumerate(thumbnails):
            grid.addWidget(
                self._cell(algorithm, array),
                index // COLUMNS,
                index % COLUMNS,
            )

    def _cell(self, algorithm, array):
        """Dithered thumbnail, and the button which chooses this algorithm."""
        cell = QWidget()
        layout = QVBoxLayout(cell)
        height, width = array.shape
        image = QImage(
            array.tobytes(),
            width,
            height,
            width,
            QImage.Format.Format_Grayscale8,
        )
        thumbnail = QLabel()
        thumbnail.setPixmap(QPixmap.fromImage(image))
        thumbnail.setStyleSheet("border: 1px solid #555;")
        button = QPushButton(algorithm_label(algorithm).replace("&", "&&"))   # lone "&": keyboard shortcut
        button.clicked.connect(lambda _checked: self._choose(algorithm))
        layout.addWidget(thumbnail)
        layout.addWidget(button)
        return cell

    def _choose(self, algorithm):
        self.algorithm_chosen.emit(algorithm)
        self.accept()
