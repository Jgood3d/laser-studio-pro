"""Cotes tapées pendant un tracé (ui/vector_editor/tools/dimensions.py)."""
import os
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))

try:
    from laser_studio.ui.vector_editor.tools.dimensions import DimensionInput, parse_value
except ImportError:  # PyQt6 manquant
    parse_value = None


@unittest.skipIf(parse_value is None, "PyQt6 non importable ici")
class DimensionTests(unittest.TestCase):
    def test_units_and_calculations(self):
        cases = {"30": 30.0, "2,5cm": 25.0, "1in": 25.4, "30/2": 15.0, "10+3*2": 16.0, "-(4)": -4.0, "45°": 45.0,
                 "0.1m": 100.0}
        for text, expected in cases.items():
            self.assertAlmostEqual(parse_value(text), expected, msg=text)
        for text in ("", "30/", "abc", "2 cm cm", "1/0", "__import__('os')"):
            self.assertIsNone(parse_value(text), text)

    def test_fields_tab_and_backspace(self):
        field = DimensionInput(["width", "height"])
        for ch in "30x2":
            field.type(ch)
        self.assertEqual(field.values([1.0, 1.0]), [30.0, 2.0])
        field.backspace()
        self.assertEqual(field.values([1.0, 7.0]), [30.0, 7.0])   # hauteur effacée : celle du curseur
        field.tab(back=True)
        self.assertEqual(field.active, 0)
        self.assertFalse(field.type("z"))


if __name__ == "__main__":
    unittest.main()
