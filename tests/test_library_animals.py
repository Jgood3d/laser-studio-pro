"""Library, "animaux" category: each animal is an engraving alone by default, and its option adds one closed cutting
outline around the whole drawing."""
import os
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import support

try:
    from PyQt6.QtCore import QRectF

    from laser_studio.vector.svg_import import find_variant_groups
    from laser_studio.vector.svg_tree_import import import_library_svg
    from laser_studio_plugins.tools.library.catalog import load_catalog
except ImportError:  # PyQt6 missing
    import_library_svg = None

LIBRARY = os.path.join(REPO, "src", "laser_studio", "resources", "library")
OUTLINE = "Contour de découpe"
WITH_OUTLINE = "Avec contour de découpe"
MIN_GAP_MM = 2.0


def _paths(svg_path, variants=None):
    """Imported contours by layer: {layer: [QPainterPath, …]}."""
    found = {}

    def walk(objects):
        for obj in objects:
            children = getattr(obj, "children", None)
            if children:
                walk(children)
            else:
                found.setdefault(obj.layer_id, []).append(obj.world_path())

    walk(import_library_svg(svg_path, lambda role: role, 300.0, variants))
    return found


@unittest.skipIf(import_library_svg is None, "PyQt6 non importable ici")
class LibraryAnimalsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()
        cls.items = next(c for c in load_catalog([LIBRARY]) if c.key == "animaux").items

    def test_the_largest_side_is_100_mm_and_the_sheet_gives_the_real_size(self):
        for item in self.items:
            with self.subTest(model=item.key):
                box = QRectF()
                for path in _paths(item.svg_path)["engrave"]:
                    box = box.united(path.boundingRect())
                self.assertAlmostEqual(max(box.width(), box.height()), 100.0, delta=0.3)
                size = f"{box.width():.0f} x {box.height():.0f} mm"
                self.assertIn(size, item.description)
                self.assertIn(size, item.readme)

    def test_the_drawing_alone_is_the_default(self):
        for item in self.items:
            with self.subTest(model=item.key):
                self.assertEqual([g.key for g in find_variant_groups(item.svg_path)], [OUTLINE])
                self.assertEqual(set(_paths(item.svg_path)), {"engrave"})

    def test_the_option_adds_one_closed_outline_around_the_drawing(self):
        for item in self.items:
            with self.subTest(model=item.key):
                paths = _paths(item.svg_path, {OUTLINE: WITH_OUTLINE})
                self.assertEqual(set(paths), {"engrave", "cut"})
                self.assertEqual(len(paths["cut"]), 1)
                polygons = paths["cut"][0].toSubpathPolygons()
                self.assertEqual(len(polygons), 1)
                self.assertTrue(polygons[0].isClosed())
                outline = paths["cut"][0].boundingRect()
                for drawing in paths["engrave"]:
                    self.assertTrue(paths["cut"][0].contains(drawing))
                    box = drawing.boundingRect().adjusted(-MIN_GAP_MM, -MIN_GAP_MM, MIN_GAP_MM, MIN_GAP_MM)
                    self.assertTrue(outline.contains(box))


if __name__ == "__main__":
    unittest.main()
