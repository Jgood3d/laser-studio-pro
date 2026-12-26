"""List of fonts, without the foundry in the names.

When a family exists twice (bundled font and same font installed on the system: the Rubik of Fedora's
google-rubik-fonts package), Qt writes it with its foundry: "Rubik [NONE]", "Rubik [UKWN]", and QFontComboBox
shows these names. Here, each family appears only once, under its name; Qt chooses the font when drawing (ours
are loaded before any display).

Each name is written in its font by a delegate, when drawing the row, and not by a QFont set on each row
(FontRole): with it, under the style sheet of the theme, Qt measured all rows again (more than 160 fonts) at each
change of parent of the list, 70 to 110 ms each time, and the style sheet overwrote these fonts anyway.
"""
import re

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QFontDatabase, QFontInfo, QFontMetrics
from PyQt6.QtWidgets import QComboBox, QStyledItemDelegate

_FOUNDRY = re.compile(r"\s*\[[^\]]*\]$")


def plain_family(name: str) -> str:
    """"Rubik [NONE]" -> "Rubik".

    Args:
        name: family name, possibly followed by the foundry in brackets.

    Returns:
        The name without foundry.
    """
    return _FOUNDRY.sub("", name)


def font_families() -> list[str]:
    """Installed and bundled families, each once, in Qt's order.

    Returns:
        The family names, without duplicates.
    """
    return list(dict.fromkeys(plain_family(name) for name in QFontDatabase.families()))


# Hauteur des glyphes au plus, par rapport à la police de l'interface : une police plus haute est réduite au dessin,
# car toutes les lignes ont la hauteur de la police de l'interface.
MAX_HEIGHT_RATIO = 1.3


class FamilyDelegate(QStyledItemDelegate):
    """Write each name in its font, at the size of the interface font, only when drawing the row."""

    _measuring = False

    def initStyleOption(self, option, index):
        """Use the font of the row when drawing it.

        Args:
            option: style option filled in place.
            index: model index of the row.
        """
        super().initStyleOption(option, index)
        if self._measuring:
            return
        font = QFont(index.data())
        font.setPointSizeF(option.font.pointSizeF())
        limit = QFontMetrics(option.font).height() * MAX_HEIGHT_RATIO
        height = QFontMetrics(font).height()
        if height > limit:                       # police très haute : réduite pour ne pas être rognée
            font.setPointSizeF(font.pointSizeF() * limit / height)
        option.font = font
        option.displayAlignment = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter

    def sizeHint(self, option, index):
        """Size measured in the interface font: same height for all rows.

        Args:
            option: style option of the row.
            index: model index of the row.

        Returns:
            The size of the row.
        """
        self._measuring = True
        try:
            return super().sizeHint(option, index)
        finally:
            self._measuring = False


class FontComboBox(QComboBox):
    """Replaces QFontComboBox, with the same interface: `currentFont()`, `setCurrentFont()`, `currentFontChanged`.
    Each name is written in its font.
    """

    currentFontChanged = pyqtSignal(QFont)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setEditable(True)
        self.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        # Largeur raisonnable : ni la plus longue famille installée, ni plus large que QFontComboBox
        self.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.setMinimumContentsLength(10)
        self.addItems(font_families())
        self.view().setUniformItemSizes(True)     # la hauteur d'une ligne vaut pour toutes : rien d'autre à mesurer
        self.setItemDelegate(FamilyDelegate(self))
        self.setCurrentFont(QFont())               # police de l'application, comme QFontComboBox
        self.currentIndexChanged.connect(lambda _index: self.currentFontChanged.emit(self.currentFont()))

    def sizeHint(self):
        """Same width as QFontComboBox.

        Returns:
            The preferred size.
        """
        size = super().sizeHint()
        size.setWidth(QFontMetrics(self.font()).horizontalAdvance("m") * 14)     # comme QFontComboBox
        return size

    def currentFont(self) -> QFont:
        """Font of the selected family.

        Returns:
            The QFont of the selected family, default font without selection.
        """
        index = self.currentIndex()
        return QFont(self.itemText(index)) if index >= 0 else QFont()

    def setCurrentFont(self, font: QFont):
        """Choose the family of `font`; if absent (project coming from another computer), the one Qt takes instead.

        Args:
            font: font whose family is to be selected.
        """
        for name in (font.family(), QFontInfo(font).family()):
            index = self.findText(plain_family(name), Qt.MatchFlag.MatchFixedString)
            if index >= 0:
                self.setCurrentIndex(index)
                return
