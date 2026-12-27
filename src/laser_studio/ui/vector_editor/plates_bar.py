"""Bar of the plates, above the canvas of "Préparer" (prepare): one button per bed when the drawing is spread over
several (models/vector_document.py), add, remove, and "put all in the job queue". Hidden for an ordinary drawing.

    bar = PlatesBar()
    document.plates_changed.connect(lambda: bar.show_plates(document.plate_count, document.plate))
    bar.plate_chosen.connect(plates.show_plate)
    bar.queue_requested.connect(plate_queue.start)
"""
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea, QToolButton, QWidget

from laser_studio.i18n import tr


class PlatesBar(QWidget):
    """View: emits the requests, shows what `show_plates` gives it."""

    plate_chosen = pyqtSignal(int)        # from 0
    add_requested = pyqtSignal()
    remove_requested = pyqtSignal()
    queue_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("plates_bar")
        self.buttons = []
        row = QHBoxLayout(self)
        row.setContentsMargins(4, 2, 4, 2)
        row.setSpacing(4)
        row.addWidget(QLabel(tr("plates.bar")))
        # Many plates: the row scrolls instead of widening the window.
        holder, area = QWidget(), QScrollArea()
        self._plates = QHBoxLayout(holder)
        self._plates.setContentsMargins(0, 0, 0, 0)
        self._plates.setSpacing(4)
        self._plates.addStretch(1)
        area.setWidget(holder)
        area.setWidgetResizable(True)
        area.setFrameShape(QFrame.Shape.NoFrame)
        area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        area.setMinimumWidth(80)
        self._area = area
        row.addWidget(area, 1)
        self.add_button = self._tool("+", "plates.add_tip", self.add_requested)
        self.remove_button = self._tool("−", "plates.remove_tip", self.remove_requested)
        row.addWidget(self.add_button)
        row.addWidget(self.remove_button)
        self.queue_button = QPushButton(tr("plates.queue_all"))
        self.queue_button.setToolTip(tr("plates.queue_all_tip"))
        self.queue_button.clicked.connect(lambda: self.queue_requested.emit())
        row.addWidget(self.queue_button)
        self.hide()

    @staticmethod
    def _tool(text, tip, signal):
        button = QToolButton()
        button.setText(text)
        button.setToolTip(tr(tip))
        button.setAccessibleName(tr(tip))
        button.clicked.connect(lambda _checked=False: signal.emit())
        return button

    def show_plates(self, count, current):
        """Show one button per plate; the bar is hidden when there is only one.

        Args:
            count: number of plates.
            current: displayed plate, from 0.
        """
        while len(self.buttons) > count:
            button = self.buttons.pop()
            self._plates.removeWidget(button)
            button.deleteLater()
        while len(self.buttons) < count:
            index = len(self.buttons)
            button = QToolButton()
            button.setText(str(index + 1))
            button.setMinimumWidth(32)
            button.setCheckable(True)
            button.setToolTip(tr("plates.show_tip").format(plate=index + 1))
            button.setAccessibleName(button.toolTip())
            button.clicked.connect(lambda _checked=False, i=index: self._choose(i))
            self.buttons.append(button)
            self._plates.insertWidget(index, button)
        self._mark(current)
        self._area.setMaximumHeight(self.queue_button.sizeHint().height() + (
            self._area.horizontalScrollBar().sizeHint().height() if count > 12 else 4))
        self.setVisible(count > 1)

    def _mark(self, current):
        self._current = current
        for index, button in enumerate(self.buttons):
            button.setChecked(index == current)

    def _choose(self, index):
        self._mark(self._current)                     # the click has toggled it: the document decides
        self.plate_chosen.emit(index)
