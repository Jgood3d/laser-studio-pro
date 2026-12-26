"""Briques des fenêtres de réglages prêtées aux plugins par plugin_ui : section repliable, choix en boutons,
curseur lié à un champ, ligne police + Gras + Italique, onglets Plan / 3D."""
import unittest

import support  # noqa: F401

try:
    from PyQt6.QtGui import QFont
    from PyQt6.QtWidgets import QDoubleSpinBox, QLabel, QSlider

    from laser_studio.plugin_ui import TEXT_FONT, ChoiceButtons, FontRow, PlanAnd3DTabs, Section, with_slider
    from laser_studio.ui.fonts import load_bundled_fonts
    HAS_QT = True
except ImportError:  # pragma: no cover - without Qt
    HAS_QT = False


@unittest.skipUnless(HAS_QT, "PyQt6 absent")
class FormControlsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()
        load_bundled_fonts()

    def test_section_folds_and_signals(self):
        section = Section("Texte", expanded=False)
        seen = []
        section.toggled.connect(seen.append)
        self.assertFalse(section.is_expanded())
        self.assertTrue(section.body.isHidden())
        section.header.click()
        self.assertTrue(section.is_expanded())
        self.assertFalse(section.body.isHidden())
        section.set_expanded(True)              # same state: no duplicate signal
        self.assertEqual(seen, [True])
        section.set_modified(True)
        section.set_modified(True)              # a single mark
        self.assertEqual(section.header.text(), "Texte  \u2022")
        section.set_modified(False)
        self.assertEqual(section.header.text(), "Texte")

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
        row = with_slider(spin)                 # kept: it holds the field and the slider
        slider = row.findChild(QSlider)
        spin.setValue(2.5)
        self.assertEqual(slider.value(), 25)
        slider.setValue(40)
        self.assertAlmostEqual(spin.value(), 4.0)


    def test_font_row_reloads_old_settings_as_they_are(self):
        # The "font", "bold", "italic" keys of the settings saved by the four text tools
        row = FontRow({"font": "DejaVu Sans", "bold": False, "italic": True})
        if row.combo.currentFont().family() != "DejaVu Sans":
            self.skipTest("environnement : DejaVu Sans absente")
        self.assertEqual(row.settings(), {"font": "DejaVu Sans", "bold": False, "italic": True})
        self.assertEqual(row.value(), ("DejaVu Sans", False, True))

    def test_font_row_defaults_and_signal(self):
        row = FontRow()                          # settings of an old version: nothing recorded
        self.assertEqual(row.settings(), {"font": TEXT_FONT, "bold": True, "italic": False})
        seen = []
        row.changed.connect(lambda: seen.append(1))
        row.bold.click()
        row.set_settings({"font": TEXT_FONT})   # a single signal for the three fields
        self.assertEqual(len(seen), 2)
        self.assertTrue(row.bold.isChecked())

    def test_font_row_greys_italic_when_the_font_has_none(self):
        row = FontRow({"font": "Dancing Script", "italic": True})
        if row.combo.currentFont().family() != "Dancing Script":
            self.skipTest("environnement : Dancing Script absente")
        self.assertFalse(row.italic.isEnabled())
        self.assertFalse(row.value()[2])                                # no fake italic
        self.assertTrue(row.settings()["italic"])                       # the choice is kept for another font
        row.combo.setCurrentFont(QFont("DejaVu Sans"))
        if row.combo.currentFont().family() == "DejaVu Sans":
            self.assertTrue(row.italic.isEnabled())
            self.assertTrue(row.value()[2])

    def test_plan_and_3d_tabs_build_3d_only_when_shown(self):
        built = []
        tabs = PlanAnd3DTabs(QLabel("plan"), QLabel("3d"), lambda: built.append(1))
        tabs.invalidate()
        tabs.invalidate()
        self.assertEqual(built, [])                                     # plan shown: nothing built
        tabs.setCurrentIndex(1)
        self.assertEqual(built, [1])                                    # when the 3D tab is opened
        tabs.setCurrentIndex(0)
        tabs.setCurrentIndex(1)
        self.assertEqual(built, [1])                                    # nothing changed: not redone
        tabs.invalidate()
        self.assertEqual(built, [1, 1])                                 # 3D shown: redone right away
        self.assertTrue(tabs.showing_3d())


if __name__ == "__main__":
    unittest.main()
