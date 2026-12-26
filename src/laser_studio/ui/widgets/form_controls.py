"""Briques des fenêtres de réglages (générateurs) : section repliable, choix en boutons côte à côte, curseur lié
à un champ numérique, alerte sous une rubrique, ligne police + Gras + Italique, onglets Plan / 3D. Prêtées aux
plugins par plugin_ui."""
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QFontDatabase
from PyQt6.QtWidgets import (QButtonGroup, QCheckBox, QFormLayout, QFrame, QGridLayout, QHBoxLayout, QLabel,
                             QPushButton, QSlider, QSpinBox, QTabWidget, QToolButton, QVBoxLayout, QWidget)

from laser_studio.i18n import tr
from laser_studio.ui.fonts import TEXT_FONT
from laser_studio.ui.widgets.font_combo import FontComboBox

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
    `addItem(texte, donnée, infobulle)`, `currentData()`, `findData()`, `setCurrentIndex()`, `currentIndexChanged`.
    `columns` : boutons en grille de cette largeur, qui occupent toute la ligne (couvercles de la boîte) ; 0 : une
    seule rangée, à gauche."""

    currentIndexChanged = pyqtSignal(int)

    def __init__(self, parent=None, columns=0):
        super().__init__(parent)
        self._data = []
        self._columns = columns
        self._group = QButtonGroup(self)
        self._group.idToggled.connect(lambda index, checked: checked and self.currentIndexChanged.emit(index))
        if columns:
            self._row = QGridLayout(self)
            self._row.setSpacing(4)
        else:
            self._row = QHBoxLayout(self)
            self._row.setSpacing(0)
            self._row.addStretch(1)
        self._row.setContentsMargins(0, 0, 0, 0)

    def addItem(self, text, data, tip=""):
        button = QPushButton()                  # QPushButton : le thème colore celui qui est coché
        button.setText(text)
        button.setToolTip(tip)
        button.setCheckable(True)
        self._group.addButton(button, len(self._data))
        if self._columns:
            self._row.addWidget(button, len(self._data) // self._columns, len(self._data) % self._columns)
        else:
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

    def button(self, index):
        """Le bouton n° `index` (infobulle, nom accessible…), ou None."""
        return self._group.button(index)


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


class Alert(QFrame):
    """Alerte sous une rubrique : ce qui ne va pas (ambre du thème) et, quand la correction est simple, le bouton qui
    la fait. Ligne pleine largeur du formulaire `form`, cachée sans alerte."""

    def __init__(self, form):
        super().__init__()
        self.setFrameShape(QFrame.Shape.StyledPanel)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 4, 6, 4)
        self.label = QLabel()
        self.label.setWordWrap(True)
        self.label.setProperty("warning", True)
        self.button = QPushButton()
        self._fix = None
        self.button.clicked.connect(lambda: self._fix and self._fix())
        layout.addWidget(self.label)
        layout.addWidget(self.button, 0, Qt.AlignmentFlag.AlignRight)
        self._form = form
        form.addRow(self)
        self.show_alert([])

    def show_alert(self, lines, fix=None):
        """`lines` : textes de l'alerte ([] : cachée) ; `fix` : (texte du bouton, fonction) ou None."""
        self.label.setText("\n".join(lines))
        self._fix = fix[1] if fix else None
        self.button.setText(fix[0] if fix else "")
        self.button.setVisible(fix is not None)
        self._form.setRowVisible(self, bool(lines))


def has_italic(family):
    """Vrai si la police a un style italique (ou oblique) : sinon Qt pencherait les lettres à la main."""
    return any("italic" in style.lower() or "oblique" in style.lower() for style in QFontDatabase.styles(family))


class FontRow(QWidget):
    """Police + « Gras » + « Italique » sur une ligne de formulaire. Réglages gardés sous les clés « font », « bold »
    et « italic » (`settings()`, `set_settings()`). « Italique » est grisé quand la police n'a pas d'italique : il
    reste coché dans les réglages, mais `value()` ne le donne plus. `changed` : l'un des trois a changé."""

    changed = pyqtSignal()

    def __init__(self, saved=None, parent=None):
        super().__init__(parent)
        self.combo = FontComboBox()
        self.bold = QCheckBox(tr("vector.dlg.bold"))
        self.italic = QCheckBox(tr("vector.dlg.italic"))
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.combo, 1)
        row.addWidget(self.bold)
        row.addWidget(self.italic)
        self.set_settings(saved or {})
        self.combo.currentFontChanged.connect(self._update_italic)
        self.combo.currentFontChanged.connect(self.changed)
        self.bold.toggled.connect(self.changed)
        self.italic.toggled.connect(self.changed)

    def value(self):
        """(famille, gras, italique) pour dessiner le texte."""
        return (self.combo.currentFont().family(), self.bold.isChecked(),
                self.italic.isChecked() and self.italic.isEnabled())

    def settings(self):
        return {"font": self.combo.currentFont().family(), "bold": self.bold.isChecked(),
                "italic": self.italic.isChecked()}

    def set_settings(self, saved):
        """Recopie les réglages (clés absentes : police du projet, gras, pas d'italique), sans émettre `changed` à
        chaque champ : un seul `changed` à la fin."""
        for widget in (self.combo, self.bold, self.italic):
            widget.blockSignals(True)
        self.combo.setCurrentFont(QFont(saved.get("font") or TEXT_FONT))
        self.bold.setChecked(bool(saved.get("bold", True)))
        self.italic.setChecked(bool(saved.get("italic", False)))
        for widget in (self.combo, self.bold, self.italic):
            widget.blockSignals(False)
        self._update_italic()
        self.changed.emit()

    def _update_italic(self, *_args):
        available = has_italic(self.combo.currentFont().family())
        self.italic.setEnabled(available)
        self.italic.setToolTip("" if available else tr("vector.dlg.italic_none"))


class PlanAnd3DTabs(QTabWidget):
    """Onglets « Plan » et « 3D » d'un aperçu. La vue 3D n'est construite (`build_3d()`) que quand son onglet est
    affiché : après `invalidate()` (le plan a changé), elle est refaite tout de suite si on la regarde, sinon à
    l'ouverture de l'onglet. D'autres onglets peuvent suivre (`addTab`)."""

    def __init__(self, plan, view_3d, build_3d, parent=None):
        super().__init__(parent)
        self.plan, self.view_3d = plan, view_3d
        self._build_3d = build_3d
        self._dirty = True
        self.addTab(plan, tr("plate3d.tab_plan"))
        self.addTab(view_3d, tr("plate3d.tab_3d"))
        self.currentChanged.connect(self._build_if_needed)

    def showing_3d(self):
        return self.currentWidget() is self.view_3d

    def invalidate(self):
        self._dirty = True
        self._build_if_needed()

    def _build_if_needed(self, *_args):
        if self._dirty and self.showing_3d():
            self._dirty = False
            self._build_3d()
