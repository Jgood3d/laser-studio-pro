""""Image vectorization" tab (PNG / JPEG -> SVG)."""

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QVBoxLayout, QWidget

from laser_studio.ui.tabs.png2svg.widget import PngToSvgWidget


class Png2SvgTab(QWidget):
    """Toolbar (full screen) above the conversion widget.

    The conversion widget (`converter`) converts the image in memory; the tab relays its requests:

        tab = Png2SvgTab()
        tab.send_to_vector_requested.connect(png2svg.send_to_vector_editor)
        tab.export_requested.connect(png2svg.export_svg)
        tab.image_changed.connect(image_actions.update_state)
    """

    # Text of the generated SVG, to add to the vector editor.
    send_to_vector_requested = pyqtSignal(str)
    # Text of the generated SVG, to save to a file.
    export_requested = pyqtSignal(str)
    # An image was loaded or removed.
    image_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.converter = PngToSvgWidget()
        self.converter.sendToVectorEditor.connect(
            self.send_to_vector_requested
        )
        self.converter.imageChanged.connect(self.image_changed)
        self.converter.exportRequested.connect(self.export_requested)
        layout.addWidget(self.converter)
