"""Liste des polices sans fonderie : « Rubik », jamais « Rubik [NONE] » (police embarquée et même police installée
sur le système, comme sous Fedora)."""
import os
import sys
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

try:
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QFont, QFontMetrics
    from PyQt6.QtWidgets import QApplication, QScrollArea, QStyleOptionViewItem, QVBoxLayout, QWidget

    from laser_studio.ui.app.theme import apply_app_theme
    from laser_studio.ui.fonts import TEXT_FONT, load_bundled_fonts
    from laser_studio.ui.widgets.font_combo import MAX_HEIGHT_RATIO, FontComboBox, plain_family
    HAS_QT = True
except ImportError:  # pragma: no cover - sans Qt
    HAS_QT = False


@unittest.skipUnless(HAS_QT, "PyQt6 absent")
class FontComboTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        load_bundled_fonts()

    def test_plain_family(self):
        self.assertEqual(plain_family("Rubik [NONE]"), "Rubik")
        self.assertEqual(plain_family("Nimbus Sans [URW ]"), "Nimbus Sans")
        self.assertEqual(plain_family("Rubik"), "Rubik")

    def test_each_family_once_without_foundry(self):
        combo = FontComboBox()
        names = [combo.itemText(i) for i in range(combo.count())]
        self.assertIn(TEXT_FONT, names)
        self.assertEqual(len(names), len(set(names)))
        self.assertFalse([name for name in names if "[" in name])

    def test_current_font_by_family(self):
        combo = FontComboBox()
        seen = []
        combo.currentFontChanged.connect(lambda font: seen.append(font.family()))
        combo.setCurrentFont(QFont("Rubik [NONE]"))            # nom enregistré par une ancienne version
        self.assertEqual(combo.currentText(), TEXT_FONT)
        self.assertEqual(combo.currentFont().family(), TEXT_FONT)
        self.assertIn(TEXT_FONT, seen)

    def test_unknown_family_takes_the_substitute(self):
        combo = FontComboBox()
        combo.setCurrentFont(QFont("Police introuvable 123"))
        self.assertGreaterEqual(combo.currentIndex(), 0)

    def test_font_given_by_the_delegate_not_by_each_row(self):
        """Pas de QFont par ligne (que Qt remesurait toutes) : le délégué donne la police au dessin, à la taille de
        l'interface, et toutes les lignes ont la même hauteur."""
        combo = FontComboBox()
        self.assertFalse([i for i in range(combo.count()) if combo.itemData(i, Qt.ItemDataRole.FontRole)])
        self.assertTrue(combo.view().uniformItemSizes())
        delegate = combo.itemDelegate()
        index = combo.model().index(combo.findText(TEXT_FONT), 0)
        option = QStyleOptionViewItem()
        option.font = combo.font()
        delegate.initStyleOption(option, index)
        self.assertEqual(option.font.family(), TEXT_FONT)
        self.assertLessEqual(QFontMetrics(option.font).height(),
                             QFontMetrics(combo.font()).height() * MAX_HEIGHT_RATIO + 1)
        plain = QStyleOptionViewItem()
        plain.font = combo.font()
        heights = {delegate.sizeHint(plain, combo.model().index(i, 0)).height() for i in range(combo.count())}
        self.assertEqual(len(heights), 1)

    def test_reparenting_under_the_theme_stays_quick(self):
        """Sous la feuille de style du thème, chaque changement de parent remesurait les 160 polices (70 à 110 ms) ;
        maintenant moins d'une milliseconde. Limite large, pour une machine lente ou chargée."""
        previous = self.app.styleSheet()
        self.addCleanup(self.app.setStyleSheet, previous)
        apply_app_theme(self.app, "new_dusk")
        combo = FontComboBox()
        start = time.perf_counter()
        for _ in range(5):
            host = QWidget()
            QVBoxLayout(host).addWidget(combo)
            scroll = QScrollArea()
            scroll.setWidget(host)
            combo.setParent(None)
            scroll.deleteLater()
        self.assertLess(time.perf_counter() - start, 0.25)


if __name__ == "__main__":
    unittest.main()
