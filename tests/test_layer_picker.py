"""Liste du calque de destination des outils (ui/widgets/layer_picker.py, prêtée par plugin_ui)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from PyQt6.QtWidgets import QApplication
    from laser_studio.models.layer_modes import MODE_CUT, MODE_FILL, MODE_MARK
    from laser_studio.models.layers import LaserLayer, layer_label
    from laser_studio.plugin_ui import LayerPicker
    from job_fakes import memory_preferences
except ImportError:  # PyQt6 manquant
    LayerPicker = None


@unittest.skipIf(LayerPicker is None, "PyQt6 non importable ici")
class LayerPickerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.prefs = memory_preferences(self)["UIConfig"].values
        self.layers = [LaserLayer("Marquage", mode=MODE_MARK), LaserLayer("Découpe", mode=MODE_CUT),
                       LaserLayer("Gravure", mode=MODE_FILL), LaserLayer("Découpe 2", mode=MODE_CUT)]

    def picker(self, role, saved=None):
        picker = LayerPicker(self.layers, role, saved)
        self.addCleanup(picker.deleteLater)
        return picker

    def test_first_layer_of_the_right_mode_and_its_label(self):
        self.assertEqual(self.picker("cut").layer_id(), self.layers[1].id)
        self.assertEqual(self.picker("engrave").layer_id(), self.layers[2].id)
        self.assertEqual(self.picker("cut").itemText(0), layer_label(self.layers[0]))

    def test_choice_by_hand_is_remembered_for_every_tool(self):
        first = self.picker("cut")
        first.setCurrentIndex(3)
        first.activated.emit(3)
        self.assertEqual(self.picker("cut").layer_id(), self.layers[3].id)    # un autre outil le reprend
        self.assertEqual(self.picker("engrave").layer_id(), self.layers[2].id)  # mémoire par rôle

    def test_change_by_the_program_is_not_remembered(self):
        self.picker("cut").setCurrentIndex(3)                     # « Réinitialiser », lecture des réglages…
        self.assertEqual(self.picker("cut").layer_id(), self.layers[1].id)

    def test_layer_kept_by_the_tool_comes_first_and_missing_ones_are_ignored(self):
        self.prefs["generators/layer/cut"] = self.layers[3].id
        self.assertEqual(self.picker("cut", self.layers[0].id).layer_id(), self.layers[0].id)
        self.assertEqual(self.picker("cut", "disparu").layer_id(), self.layers[3].id)
        for bad in ("disparu", 3, ["x"]):                          # calque d'un autre projet, valeur illisible
            self.prefs["generators/layer/cut"] = bad
            self.assertEqual(self.picker("cut").layer_id(), self.layers[1].id)

    def test_no_layer(self):
        picker = LayerPicker([], "cut")
        self.addCleanup(picker.deleteLater)
        self.assertIsNone(picker.layer_id())


if __name__ == "__main__":
    unittest.main()
