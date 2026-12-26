"""Mémoire des calques par machine (controllers/layer_memory), sans Qt."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

try:
    from laser_studio.controllers.layer_memory import (
        apply_saved_layers,
        settings_from,
    )
    from laser_studio.models.layers import LaserLayer, LayersModel
except ImportError:  # PyQt6 manquant
    LayersModel = None


@unittest.skipIf(LayersModel is None, "PyQt6 non importable ici")
class LayerMemoryTests(unittest.TestCase):
    def test_settings_from_keeps_only_validated_values_or_defaults(self):
        layer = LaserLayer()
        layer.power = 42.0
        self.assertEqual(settings_from({"power": "abc", "speed": "1200"}), {"speed": 1200})
        self.assertEqual(settings_from({"power": "abc"}, layer), {"power": 42.0})

    def test_without_saved_layers_nothing_changes(self):
        manager = LayersModel()
        before = manager.to_list()
        self.assertFalse(apply_saved_layers(manager, None))
        self.assertFalse(apply_saved_layers(manager, ["pas un dict"]))
        self.assertEqual(manager.to_list(), before)

    def test_settings_follow_layers_by_identifier(self):
        manager = LayersModel()
        first = manager.layers[0]
        saved = [{"id": first.id, "speed": 777}]
        self.assertTrue(apply_saved_layers(manager, saved, full=False))
        self.assertEqual(manager.layers[0].speed, 777)


if __name__ == "__main__":
    unittest.main()
