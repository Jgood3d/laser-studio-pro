"""Liste des polices, sans la fonderie dans les noms.

Quand une famille existe deux fois (police embarquée et même police installée sur le système : le Rubik du paquet
google-rubik-fonts de Fedora), Qt l'écrit avec sa fonderie : « Rubik [NONE] », « Rubik [UKWN] », et QFontComboBox
affiche ces noms. Ici, chaque famille n'apparaît qu'une fois, sous son nom ; Qt choisit la police au dessin (les
nôtres sont chargées avant tout affichage).

Chaque nom est écrit dans sa police par un délégué, au moment de dessiner la ligne, et non par une QFont posée sur
chaque ligne (FontRole) : avec elle, sous la feuille de style du thème, Qt remesurait toutes les lignes (plus de 160
polices) à chaque changement de parent de la liste, 70 à 110 ms à chaque fois, et la feuille de style écrasait ces
polices de toute façon.
"""
import re

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QFontDatabase, QFontInfo, QFontMetrics
from PyQt6.QtWidgets import QComboBox, QStyledItemDelegate

_FOUNDRY = re.compile(r"\s*\[[^\]]*\]$")


def plain_family(name: str) -> str:
    """« Rubik [NONE] » -> « Rubik »."""
    return _FOUNDRY.sub("", name)


def font_families() -> list[str]:
    """Familles installées et embarquées, chacune une fois, dans l'ordre de Qt."""
    return list(dict.fromkeys(plain_family(name) for name in QFontDatabase.families()))


# Hauteur des glyphes au plus, par rapport à la police de l'interface : une police plus haute est réduite au dessin,
# car toutes les lignes ont la hauteur de la police de l'interface.
MAX_HEIGHT_RATIO = 1.3


class FamilyDelegate(QStyledItemDelegate):
    """Écrit chaque nom dans sa police, à la taille de la police de l'interface, au dessin de la ligne seulement."""

    _measuring = False

    def initStyleOption(self, option, index):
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
        """Taille mesurée dans la police de l'interface : même hauteur pour toutes les lignes."""
        self._measuring = True
        try:
            return super().sizeHint(option, index)
        finally:
            self._measuring = False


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
        self.addItems(font_families())
        self.view().setUniformItemSizes(True)     # la hauteur d'une ligne vaut pour toutes : rien d'autre à mesurer
        self.setItemDelegate(FamilyDelegate(self))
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
