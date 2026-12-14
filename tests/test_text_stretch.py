"""Étirement horizontal d'un texte droit (largeur changée sans garder le ratio) : la hauteur des lettres ne bouge
pas, l'espacement reste en mm réels ; un texte sur un cercle ne s'étire pas ; un ancien projet se relit."""
import os
import sys
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

try:
    from PyQt6.QtWidgets import QApplication
    from laser_studio.models.vector_objects import TextObject, VectorObject
    from laser_studio.vector.group_transform import scale_group
except ImportError:  # PyQt6 absent
    TextObject = None


def size(obj):
    box = obj.local_path().boundingRect()
    return box.width(), box.height()


@unittest.skipIf(TextObject is None, "PyQt6 non importable ici")
class TextStretchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_stretch_widens_only(self):
        width, height = size(TextObject("ABC", "DejaVu Sans", 10.0))
        wide_width, wide_height = size(TextObject("ABC", "DejaVu Sans", 10.0, stretch_x=2.0))
        self.assertAlmostEqual(wide_width, 2 * width, places=3)
        self.assertAlmostEqual(wide_height, height, places=3)

    def test_spacing_stays_in_mm(self):
        plain = size(TextObject("AB", "DejaVu Sans", 10.0, stretch_x=2.0))[0]
        spaced = size(TextObject("AB", "DejaVu Sans", 10.0, stretch_x=2.0, letter_spacing_mm=3.0))[0]
        self.assertAlmostEqual(spaced - plain, 3.0, places=3)

    def test_scale_group(self):
        text = TextObject("ABC", "DejaVu Sans", 10.0)
        scale_group([text], 3.0, 1.5, (0.0, 0.0))
        self.assertEqual((text.size_mm, text.stretch_x), (15.0, 2.0))
        arc = TextObject("ABC", "DejaVu Sans", 10.0, arc_radius_mm=20.0)
        scale_group([arc], 3.0, 1.5, (0.0, 0.0))
        self.assertEqual(arc.stretch_x, 1.0)                      # sur un cercle : l'espacement suit seul

    def test_old_project_without_stretch(self):
        data = TextObject("ABC", "DejaVu Sans", 10.0).to_dict()
        del data["stretch_x"]
        old = VectorObject.from_dict(data)
        self.assertAlmostEqual(size(old)[0], size(TextObject("ABC", "DejaVu Sans", 10.0))[0], places=3)


if __name__ == "__main__":
    unittest.main()
