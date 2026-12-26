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
except ImportError:  # pragma: no cover - sans Qt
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
        section.set_expanded(True)              # même état : pas de signal en double
        self.assertEqual(seen, [True])
        section.set_modified(True)
        section.set_modified(True)              # une seule marque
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
        row = with_slider(spin)                 # gardée : elle porte le champ et le curseur
        slider = row.findChild(QSlider)
        spin.setValue(2.5)
        self.assertEqual(slider.value(), 25)
        slider.setValue(40)
        self.assertAlmostEqual(spin.value(), 4.0)


    def test_font_row_reloads_old_settings_as_they_are(self):
        # Les clés « font », « bold », « italic » des réglages enregistrés par les quatre outils à texte
        row = FontRow({"font": "DejaVu Sans", "bold": False, "italic": True})
        if row.combo.currentFont().family() != "DejaVu Sans":
            self.skipTest("environnement : DejaVu Sans absente")
        self.assertEqual(row.settings(), {"font": "DejaVu Sans", "bold": False, "italic": True})
        self.assertEqual(row.value(), ("DejaVu Sans", False, True))

    def test_font_row_defaults_and_signal(self):
        row = FontRow()                          # réglages d'une ancienne version : rien d'enregistré
        self.assertEqual(row.settings(), {"font": TEXT_FONT, "bold": True, "italic": False})
        seen = []
        row.changed.connect(lambda: seen.append(1))
        row.bold.click()
        row.set_settings({"font": TEXT_FONT})   # un seul signal pour les trois champs
        self.assertEqual(len(seen), 2)
        self.assertTrue(row.bold.isChecked())

    def test_font_row_greys_italic_when_the_font_has_none(self):
        row = FontRow({"font": "Dancing Script", "italic": True})
        if row.combo.currentFont().family() != "Dancing Script":
            self.skipTest("environnement : Dancing Script absente")
        self.assertFalse(row.italic.isEnabled())
        self.assertFalse(row.value()[2])                                # pas de faux italique
        self.assertTrue(row.settings()["italic"])                       # le choix est gardé pour une autre police
        row.combo.setCurrentFont(QFont("DejaVu Sans"))
        if row.combo.currentFont().family() == "DejaVu Sans":
            self.assertTrue(row.italic.isEnabled())
            self.assertTrue(row.value()[2])

    def test_plan_and_3d_tabs_build_3d_only_when_shown(self):
        built = []
        tabs = PlanAnd3DTabs(QLabel("plan"), QLabel("3d"), lambda: built.append(1))
        tabs.invalidate()
        tabs.invalidate()
        self.assertEqual(built, [])                                     # plan affiché : rien de construit
        tabs.setCurrentIndex(1)
        self.assertEqual(built, [1])                                    # à l'ouverture de l'onglet 3D
        tabs.setCurrentIndex(0)
        tabs.setCurrentIndex(1)
        self.assertEqual(built, [1])                                    # rien n'a changé : pas refaite
        tabs.invalidate()
        self.assertEqual(built, [1, 1])                                 # 3D affichée : refaite tout de suite
        self.assertTrue(tabs.showing_3d())


if __name__ == "__main__":
    unittest.main()
