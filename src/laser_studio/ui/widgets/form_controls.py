"""Briques des fenêtres de réglages (générateurs) : section repliable, choix en boutons côte à côte, curseur lié
à un champ numérique. Prêtées aux plugins par plugin_ui."""
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (QButtonGroup, QFormLayout, QHBoxLayout, QPushButton, QSlider, QSpinBox, QToolButton,
                             QVBoxLayout, QWidget)

SPIN_WIDTH = 104             # champ à droite d'un curseur (px)


class Section(QWidget):
    """Titre cliquable (flèche) au-dessus d'un formulaire `form` ; repliée, seule la ligne du titre reste."""

    toggled = pyqtSignal(bool)                  # True : dépliée

    def __init__(self, title, expanded=True, parent=None):
        super().__init__(parent)
        self.header = QToolButton()
        self.header.setText(title)
        self.header.setAutoRaise(True)
        self.header.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        font = self.header.font()
        font.setBold(True)
        self.header.setFont(font)
        self.body = QWidget()
        self.form = QFormLayout(self.body)
        self.form.setContentsMargins(18, 0, 0, 2)
        self.form.setVerticalSpacing(3)
        col = QVBoxLayout(self)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(0)
        col.addWidget(self.header)
        col.addWidget(self.body)
        self._expanded = None
        self.header.clicked.connect(lambda: self.set_expanded(not self._expanded))
        self.set_expanded(expanded)

    def is_expanded(self) -> bool:
        return self._expanded

    def set_expanded(self, expanded):
        if expanded == self._expanded:
            return
        self._expanded = expanded
        self.header.setArrowType(Qt.ArrowType.DownArrow if expanded else Qt.ArrowType.RightArrow)
        self.body.setVisible(expanded)
        self.toggled.emit(expanded)


class ChoiceButtons(QWidget):
    """Choix exclusif en boutons côte à côte (au lieu d'une liste déroulante), lu comme une QComboBox :
    `addItem(texte, donnée, infobulle)`, `currentData()`, `findData()`, `setCurrentIndex()`, `currentIndexChanged`."""

    currentIndexChanged = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._data = []
        self._group = QButtonGroup(self)
        self._group.idToggled.connect(lambda index, checked: checked and self.currentIndexChanged.emit(index))
        self._row = QHBoxLayout(self)
        self._row.setContentsMargins(0, 0, 0, 0)
        self._row.setSpacing(0)
        self._row.addStretch(1)

    def addItem(self, text, data, tip=""):
        button = QPushButton()                  # QPushButton : le thème colore celui qui est coché
        button.setText(text)
        button.setToolTip(tip)
        button.setCheckable(True)
        self._group.addButton(button, len(self._data))
        self._row.insertWidget(len(self._data), button)
        self._data.append(data)
        if len(self._data) == 1:
            button.setChecked(True)

    def count(self):
        return len(self._data)

    def currentIndex(self):
        return self._group.checkedId()

    def currentData(self):
        index = self.currentIndex()
        return self._data[index] if 0 <= index < len(self._data) else None

    def findData(self, data):
        return self._data.index(data) if data in self._data else -1

    def setCurrentIndex(self, index):
        button = self._group.button(index)
        if button is not None:
            button.setChecked(True)


def with_slider(spin, scale=10):
    """Curseur + champ sur une ligne, pour un réglage qu'on ajuste à l'œil. Le champ reste la valeur lue (le curseur
    le suit et le règle) ; `scale` : crans du curseur par unité du champ (10 pour une décimale)."""
    slider = QSlider(Qt.Orientation.Horizontal)
    slider.setRange(round(spin.minimum() * scale), round(spin.maximum() * scale))
    slider.setValue(round(spin.value() * scale))
    slider.setMinimumWidth(80)
    # Pas de boucle : un setValue à la même valeur n'émet rien. Un QSpinBox (entiers) refuse un float.
    integer = isinstance(spin, QSpinBox)
    slider.valueChanged.connect(lambda v: spin.setValue(round(v / scale) if integer else v / scale))
    spin.valueChanged.connect(lambda v: slider.setValue(round(v * scale)))
    row = QWidget()
    layout = QHBoxLayout(row)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.addWidget(slider, 1)
    layout.addWidget(spin)
    spin.setFixedWidth(SPIN_WIDTH)              # curseurs de même longueur d'une ligne à l'autre
    return row
