"""Page de la guirlande : bornes justes des champs (écart entre lettres, semis ajouré), « Italique » grisé quand la
police n'en a pas, anciens réglages toujours chargés."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

try:
    from PyQt6.QtGui import QFont
    from PyQt6.QtWidgets import QApplication
except ImportError:  # PyQt6 manquant
    QApplication = None


@unittest.skipIf(QApplication is None, "PyQt6 non importable ici")
class GarlandPageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        from laser_studio.ui.fonts import load_bundled_fonts
        load_bundled_fonts()
        from laser_studio.plugin_loader import tool_plugins
        tool_plugins()                                           # textes des outils
        from laser_studio.models.layer_modes import MODE_CUT, MODE_FILL
        from laser_studio.models.layers import LaserLayer
        cls.layers = [LaserLayer("Découpe", mode=MODE_CUT), LaserLayer("Gravure", mode=MODE_FILL)]
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

    def setUp(self):
        from job_fakes import memory_preferences
        memory_preferences(self)

    def make(self, saved=None):
        from laser_studio_plugins.tools.garland.dialog import GarlandGeneratorDialog
        dialog = GarlandGeneratorDialog(None, self.layers, saved)
        self.addCleanup(dialog.deleteLater)
        return dialog

    def test_old_settings_still_load_within_the_new_limits(self):
        # Réglages enregistrés avant : écart 0 en guirlande, semis ajouré à 0,5 mm.
        dialog = self.make({"letter_gap_mm": 0.0, "decor": "dots", "decor_layout": "pattern", "decor_mode": "cut",
                            "decor_gap_mm": 0.5, "italic": True, "font": "Dancing Script"})
        self.assertEqual(dialog.spin_letter_gap.value(), 1.0)
        self.assertEqual(dialog.spin_decor_gap.value(), 1.6)
        self.assertTrue(dialog.page_state.ready, dialog.page_state.status)

    def test_letter_gap_minimum_follows_the_type(self):
        dialog = self.make()
        self.assertEqual(dialog.spin_letter_gap.minimum(), 1.0)
        dialog.combo_mode.setCurrentIndex(dialog.combo_mode.findData("stand"))
        self.assertEqual(dialog.spin_letter_gap.minimum(), 0.0)          # prénom : lettres jointives permises

    def test_decor_gap_minimum_follows_engrave_or_cut(self):
        dialog = self.make({"decor": "dots", "decor_layout": "pattern"})
        dialog.combo_decor_mode.setCurrentIndex(dialog.combo_decor_mode.findData("engrave"))
        self.assertEqual(dialog.spin_decor_gap.minimum(), 0.5)
        dialog.combo_decor_mode.setCurrentIndex(dialog.combo_decor_mode.findData("cut"))
        self.assertEqual(dialog.spin_decor_gap.minimum(), 1.6)

    def test_italic_is_greyed_when_the_font_has_none(self):
        dialog = self.make({"italic": True, "font": "Dancing Script"})
        if dialog.combo_font.currentFont().family() != "Dancing Script":
            self.skipTest("environnement : Dancing Script absente")
        self.assertFalse(dialog.chk_italic.isEnabled())
        self.assertFalse(dialog.font_options()[2])                       # pas de faux italique
        self.assertTrue(dialog.settings()["italic"])                     # le choix est gardé pour une autre police
        dialog.combo_font.setCurrentFont(QFont("DejaVu Sans"))
        if dialog.combo_font.currentFont().family() == "DejaVu Sans":
            self.assertTrue(dialog.chk_italic.isEnabled())


if __name__ == "__main__":
    unittest.main()
