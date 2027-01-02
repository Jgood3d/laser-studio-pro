"""Library, simple drawings (`"kind": "drawing"`): each one is an engraving alone by default, and its option adds one
closed cutting outline around the whole drawing. The "Drawings" box of the grid hides them."""
import json
import os
import re
import tempfile
import unittest
from unittest import mock

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import support

try:
    from PyQt6.QtCore import QRectF
    from PyQt6.QtGui import QColor, QImage

    from laser_studio.plugin_api import tr
    from laser_studio.vector.svg_import import find_variant_groups
    from laser_studio.vector.svg_tree_import import import_library_svg
    from laser_studio_plugins.tools.library.catalog import category_counts, filter_items, load_catalog
    from laser_studio_plugins.tools.library.dialog import ALL_CATEGORIES, LibraryDialog
    from laser_studio_plugins.tools.library.thumbnails import (
        BURN_COLOR, LIGHT_INK_COLOR, MATERIAL_COLOR, item_image, on_background,
    )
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
class LibraryDrawingsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()
        cls.items = [i for c in load_catalog([LIBRARY]) for i in c.items if i.is_drawing]

    def test_the_drawings_are_found(self):
        self.assertGreater(len(self.items), 200)

    def test_the_largest_side_is_100_mm_and_the_sheet_gives_the_real_size(self):
        for item in self.items:
            with self.subTest(model=item.key):
                box = QRectF()
                for path in _paths(item.svg_path)["engrave"]:
                    box = box.united(path.boundingRect())
                self.assertAlmostEqual(max(box.width(), box.height()), 100.0, delta=0.3)
                for text in filter(None, (item.description, item.readme)):
                    width, height = map(int, re.search(r"(\d+) x (\d+) mm", text).groups())
                    self.assertAlmostEqual(width, box.width(), delta=0.6)
                    self.assertAlmostEqual(height, box.height(), delta=0.6)

    def test_the_preview_has_no_material_and_stays_readable_on_a_dark_theme(self):
        item = self.items[0]
        image = item_image(item, 200)
        self.assertEqual(image.pixelColor(0, 0).alpha(), 0)
        colours = {image.pixelColor(x, y).name()
                   for x in range(0, image.width(), 3) for y in range(0, image.height(), 3)
                   if image.pixelColor(x, y).alpha() == 255}
        self.assertEqual(colours, {BURN_COLOR.name()})
        with tempfile.TemporaryDirectory() as folder:          # the thumbnails are read again from their PNG
            path = os.path.join(folder, "v.png")
            image.save(path)
            image = QImage(path)
        self.assertIs(on_background(image, QColor("white")), image)
        light = on_background(image, QColor("#232831"))
        x, y = next((x, y) for x in range(image.width()) for y in range(image.height())
                    if image.pixelColor(x, y).alpha() == 255)
        self.assertEqual(light.pixelColor(x, y).name(), LIGHT_INK_COLOR.name())
        self.assertEqual(light.pixelColor(0, 0).alpha(), 0)

    def test_with_its_outline_the_preview_shows_the_material(self):
        image = item_image(self.items[0], 200, {OUTLINE: WITH_OUTLINE})
        self.assertIs(on_background(image, QColor("black")), image)
        self.assertIn(MATERIAL_COLOR.name(), {image.pixelColor(x, image.height() // 2).name()
                                              for x in range(image.width())})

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


@unittest.skipIf(import_library_svg is None, "PyQt6 non importable ici")
class DrawingsFilterTests(unittest.TestCase):
    """Three categories: drawings only, objects only, both."""

    def setUp(self):
        self.app = support.qapp()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for key, kind in (("animaux/chat", "drawing"), ("bureau/boite", None), ("noel/boule", None),
                          ("noel/sapin", "drawing")):
            folder = os.path.join(tmp.name, key)
            os.makedirs(folder)
            name = os.path.basename(key)
            with open(os.path.join(folder, name + ".svg"), "w", encoding="utf-8") as f:
                f.write('<svg xmlns="http://www.w3.org/2000/svg" width="5mm" height="5mm" viewBox="0 0 5 5"/>')
            with open(os.path.join(folder, "info.json"), "w", encoding="utf-8") as f:
                json.dump({"title": name, **({"kind": kind} if kind else {})}, f)
        self.categories = load_catalog([tmp.name])
        cache = tempfile.TemporaryDirectory()
        self.addCleanup(cache.cleanup)
        patcher = mock.patch("laser_studio_plugins.tools.library.thumbnails._cache_dir", return_value=cache.name)
        patcher.start()
        self.addCleanup(patcher.stop)

    def dialog(self, categories=None, saved=None):
        dialog = LibraryDialog(None, self.categories if categories is None else categories, saved=saved)
        self.addCleanup(dialog.deleteLater)
        self.addCleanup(dialog.finish_thumbnails)
        return dialog

    @staticmethod
    def shown(dialog):
        return [item.key for item in dialog.visible_items()]

    @staticmethod
    def rows(dialog):
        entries = [dialog.category_list.item(row) for row in range(dialog.category_list.count())]
        return [entry.text() for entry in entries if not entry.isHidden()]

    def test_items_and_counts_without_the_drawings(self):
        self.assertEqual([i.key for i in filter_items(self.categories, drawings=False)], ["bureau/boite", "noel/boule"])
        self.assertEqual(category_counts(self.categories, drawings=False),
                         {"animaux": 0, "bureau": 1, "noel": 1, None: 2})
        self.assertEqual(category_counts(self.categories)[None], 4)

    def test_unticked_the_drawings_and_their_categories_disappear(self):
        dialog = self.dialog()
        self.assertTrue(dialog.drawings_box.isChecked())
        self.assertEqual((len(self.shown(dialog)), len(self.rows(dialog))), (4, 4))
        dialog.drawings_box.setChecked(False)
        self.assertEqual(sorted(self.shown(dialog)), ["bureau/boite", "noel/boule"])
        self.assertEqual([text[-3:] for text in self.rows(dialog)], ["(2)", "(1)", "(1)"])
        dialog.drawings_box.setChecked(True)
        self.assertEqual((len(self.shown(dialog)), len(self.rows(dialog))), (4, 4))

    def test_the_grid_leaves_a_category_which_disappears(self):
        dialog = self.dialog(saved={"category": "animaux"})
        self.assertEqual(dialog.current_category(), "animaux")
        dialog.drawings_box.setChecked(False)
        self.assertEqual((dialog.current_category(), dialog.grid.count()), (ALL_CATEGORIES, 2))

    def test_the_choice_is_kept_and_reset(self):
        dialog = self.dialog()
        dialog.drawings_box.setChecked(False)
        again = self.dialog(saved=dialog.settings())
        self.assertFalse(again.drawings_box.isChecked())
        again.reset_settings()
        self.assertEqual((again.drawings_box.isChecked(), again.grid.count()), (True, 4))

    def test_a_search_which_finds_only_hidden_drawings_says_so(self):
        dialog = self.dialog()
        dialog.search_edit.setText("sapin")
        dialog.drawings_box.setChecked(False)
        self.assertEqual(dialog.empty_hint.text(), tr("library.empty_hint_drawings"))
        dialog.search_edit.setText("introuvable")
        self.assertEqual(dialog.empty_hint.text(), tr("library.empty_hint"))

    def test_no_box_in_a_library_without_drawings(self):
        self.assertTrue(self.dialog([c for c in self.categories if c.key == "bureau"]).drawings_box.isHidden())
        self.assertFalse(self.dialog().drawings_box.isHidden())


if __name__ == "__main__":
    unittest.main()
