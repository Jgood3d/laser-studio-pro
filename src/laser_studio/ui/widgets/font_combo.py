"""Liste des polices, sans la fonderie dans les noms.

Quand une famille existe deux fois (police embarquée et même police installée sur le système : le Rubik du paquet
google-rubik-fonts de Fedora), Qt l'écrit avec sa fonderie : « Rubik [NONE] », « Rubik [UKWN] », et QFontComboBox
affiche ces noms. Ici, chaque famille n'apparaît qu'une fois, sous son nom ; Qt choisit la police au dessin (les
nôtres sont chargées avant tout affichage).
"""
import re

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QFontDatabase, QFontInfo, QFontMetrics
from PyQt6.QtWidgets import QComboBox

_FOUNDRY = re.compile(r"\s*\[[^\]]*\]$")


def plain_family(name: str) -> str:
    """« Rubik [NONE] » -> « Rubik »."""
    return _FOUNDRY.sub("", name)


def font_families() -> list[str]:
    """Familles installées et embarquées, chacune une fois, dans l'ordre de Qt."""
    return list(dict.fromkeys(plain_family(name) for name in QFontDatabase.families()))


class FontComboBox(QComboBox):
    """Remplace QFontComboBox, avec la même interface : `currentFont()`, `setCurrentFont()`, `currentFontChanged`.
    Chaque nom est écrit dans sa police."""

    currentFontChanged = pyqtSignal(QFont)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setEditable(True)
        self.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        # Largeur raisonnable : ni la plus longue famille installée, ni plus large que QFontComboBox
        self.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.setMinimumContentsLength(10)
        for name in font_families():
            self.addItem(name)
            self.setItemData(self.count() - 1, QFont(name), Qt.ItemDataRole.FontRole)
        self.setCurrentFont(QFont())               # police de l'application, comme QFontComboBox
        self.currentIndexChanged.connect(lambda _index: self.currentFontChanged.emit(self.currentFont()))

    def sizeHint(self):
        size = super().sizeHint()
        size.setWidth(QFontMetrics(self.font()).horizontalAdvance("m") * 14)     # comme QFontComboBox
        return size

    def currentFont(self) -> QFont:
        index = self.currentIndex()
        return QFont(self.itemText(index)) if index >= 0 else QFont()

    def setCurrentFont(self, font: QFont):
        """Choisit la famille de `font` ; absente (projet venu d'un autre poste), celle que Qt prend à sa place."""
        for name in (font.family(), QFontInfo(font).family()):
            index = self.findText(plain_family(name), Qt.MatchFlag.MatchFixedString)
            if index >= 0:
                self.setCurrentIndex(index)
                return
