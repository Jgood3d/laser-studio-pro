"""Liste des polices sans fonderie : « Rubik », jamais « Rubik [NONE] » (police embarquée et même police installée
sur le système, comme sous Fedora)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

try:
    from PyQt6.QtGui import QFont
    from PyQt6.QtWidgets import QApplication

    from laser_studio.ui.fonts import TEXT_FONT, load_bundled_fonts
    from laser_studio.ui.widgets.font_combo import FontComboBox, plain_family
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


if __name__ == "__main__":
    unittest.main()
