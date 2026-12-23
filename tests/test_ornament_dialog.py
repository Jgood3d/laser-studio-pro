"""Page de la boule de Noël dans la fenêtre des générateurs : contrat de page (état, erreur, « Réinitialiser »)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

try:
    from PyQt6.QtWidgets import QApplication
except ImportError:  # PyQt6 manquant
    QApplication = None


@unittest.skipIf(QApplication is None, "PyQt6 non importable ici")
class OrnamentPageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        from laser_studio.plugin_loader import tool_plugins
        tool_plugins()                                           # textes des outils
        from laser_studio.models.layer_modes import MODE_CUT, MODE_FILL
        from laser_studio.models.layers import LaserLayer
        cls.layers = [LaserLayer("Découpe", mode=MODE_CUT), LaserLayer("Gravure", mode=MODE_FILL)]
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

    def setUp(self):
        from job_fakes import memory_preferences
        memory_preferences(self)                                 # les listes de calques lisent le calque retenu

    def make(self, saved=None):
        from laser_studio_plugins.tools.ornament.dialog import OrnamentGeneratorDialog
        dialog = OrnamentGeneratorDialog(None, self.layers, saved, (300.0, 200.0))
        self.addCleanup(dialog.deleteLater)
        return dialog

    def test_an_error_greys_import_and_goes_to_the_footer(self):
        dialog = self.make()
        self.assertTrue(dialog.page_state.ready)
        dialog.spin_d.setValue(30)
        dialog.spin_ring.setValue(20)                            # plus du quart du diamètre
        dialog._update_preview()
        self.assertEqual((dialog.page_state.ready, dialog.page_state.level), (False, "error"))
        self.assertTrue(dialog.page_state.status)
        dialog.spin_ring.setValue(4)
        dialog._update_preview()
        self.assertEqual((dialog.page_state.ready, dialog.page_state.status), (True, ""))

    def test_defaults_are_those_of_a_new_bauble_and_reset_brings_them_back(self):
        from laser_studio_plugins.tools.ornament.dialog import DEFAULTS
        fresh = self.make().settings()
        self.assertEqual({key: fresh[key] for key in DEFAULTS}, DEFAULTS)
        dialog = self.make({"name": "Lou\nMax", "diameter": 120.0, "motif": "Sapins", "hanger": "Capuchon",
                            "fill": "Rayures", "name_mode": "Gravé", "name_size": 18.0, "bold": False})
        dialog.reset_settings()
        settings = dialog.settings()
        self.assertEqual({key: settings[key] for key in DEFAULTS}, DEFAULTS)
        self.assertEqual((settings["name"], settings["bold"]), ("Lou\nMax", False))     # prénoms et police restent


if __name__ == "__main__":
    unittest.main()
