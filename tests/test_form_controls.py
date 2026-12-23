"""Briques des fenêtres de réglages prêtées aux plugins par plugin_ui : section repliable, choix en boutons,
curseur lié à un champ."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

try:
    from PyQt6.QtWidgets import QApplication, QDoubleSpinBox, QSlider

    from laser_studio.plugin_ui import ChoiceButtons, Section, with_slider
    HAS_QT = True
except ImportError:  # pragma: no cover - sans Qt
    HAS_QT = False


@unittest.skipUnless(HAS_QT, "PyQt6 absent")
class FormControlsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_section_folds_and_signals(self):
        section = Section("Texte", expanded=False)
        seen = []
        section.toggled.connect(seen.append)
        self.assertFalse(section.is_expanded())
        self.assertTrue(section.body.isHidden())
        section.header.click()
        self.assertTrue(section.is_expanded())
        self.assertFalse(section.body.isHidden())
        section.set_expanded(True)              # même état : pas de signal en double
        self.assertEqual(seen, [True])

    def test_choice_buttons_read_like_combo(self):
        choice = ChoiceButtons()
        seen = []
        choice.currentIndexChanged.connect(seen.append)
        choice.addItem("Gauche", "left")
        choice.addItem("Droite", "right", "infobulle")
        self.assertEqual((choice.count(), choice.currentIndex(), choice.currentData()), (2, 0, "left"))
        self.assertEqual((choice.findData("right"), choice.findData("absent")), (1, -1))
        choice.setCurrentIndex(1)
        self.assertEqual((choice.currentData(), seen[-1]), ("right", 1))

    def test_slider_follows_spin(self):
        spin = QDoubleSpinBox()
        spin.setRange(0.0, 10.0)
        spin.setDecimals(1)
        spin.setValue(1.0)
        row = with_slider(spin)                 # gardée : elle porte le champ et le curseur
        slider = row.findChild(QSlider)
        spin.setValue(2.5)
        self.assertEqual(slider.value(), 25)
        slider.setValue(40)
        self.assertAlmostEqual(spin.value(), 4.0)


if __name__ == "__main__":
    unittest.main()
