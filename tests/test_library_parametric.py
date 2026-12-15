"""Modèles paramétriques de la bibliothèque (dimensions réglables) : le support bloc-note et stylo."""
import os
import sys
import unittest
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_library import LIBRARY, import_svg, read_model, roles   # noqa: E402

from laser_studio_plugins.tools.library import builders, parametric   # noqa: E402
from laser_studio_plugins.tools.library.catalog import load_catalog   # noqa: E402

try:
    from PyQt6.QtWidgets import QApplication
    from laser_studio.vector.svg_import import find_texts
except ImportError:  # PyQt6 manquant
    find_texts = None

MODEL = "support-bloc-note-stylo"


def holder():
    """Le modèle du support dans le catalogue fourni."""
    for category in load_catalog([LIBRARY]):
        for item in category.items:
            if item.key.endswith("/" + MODEL):
                return item
    raise AssertionError("modèle absent de la bibliothèque")


class NotepadHolderGeometryTests(unittest.TestCase):
    """Sans Qt : le dessin calculé.

    Les valeurs par défaut sont celles des deux fichiers DXF d'origine (Dessus.dxf, Dessous.dxf), dont l'origine
    est au centre du bloc-note : plaque 130 × 170 de x = -53,875 à 76,125, ouverture du bloc-note de 78 × 78 de
    -39 à 39, fente du stylo de 12,5 × 140 de x = 48,75 à 61,25 (y de -70 à 70)."""

    @staticmethod
    def rectangles(svg):
        import re
        found = {}
        for ident, d in re.findall(r'<path id="(\w+)"[^>]*d="([^"]+)"', svg):
            numbers = [float(n) for n in re.findall(r"-?\d+\.?\d*", d)]
            xs, ys = numbers[0::2], numbers[1::2]
            found[ident] = (min(xs), min(ys), max(xs), max(ys))
        return found

    def test_defaults_are_the_original_dxf_drawing(self):
        dx, dy = 53.875, 85.0       # origine des DXF (centre du bloc-note) -> coin haut gauche de la plaque
        rects = self.rectangles(builders.notepad_holder_svg(builders.NOTEPAD_DEFAULTS))
        self.assertEqual(rects["dessus_contour"], (0.0, 0.0, 130.0, 170.0))
        self.assertEqual(rects["fond_contour"][2] - rects["fond_contour"][0], 130.0)
        left, top, right, bottom = rects["dessus_bloc_note"]
        self.assertAlmostEqual(left, -39 + dx, 4)
        self.assertAlmostEqual(right, 39 + dx, 4)
        self.assertAlmostEqual(top, -39 + dy, 4)
        self.assertAlmostEqual(bottom, 39 + dy, 4)
        left, top, right, bottom = rects["dessus_stylo"]
        self.assertAlmostEqual(left, 48.75 + dx, 4)
        self.assertAlmostEqual(right, 61.25 + dx, 4)
        self.assertAlmostEqual(top, -70 + dy, 4)
        self.assertAlmostEqual(bottom, 70 + dy, 4)

    def test_the_plate_follows_the_dimensions(self):
        values = dict(builders.NOTEPAD_DEFAULTS, bloc_w=100.0, bloc_h=60.0, pen_w=16.0, pen_l=170.0)
        width, height = builders.notepad_holder_plate(values)
        self.assertAlmostEqual(width, 2 * 14.875 + 100 + 9.75 + 16)
        self.assertAlmostEqual(height, 170 + 2 * 15)         # la fente du stylo décide de la hauteur
        rects = self.rectangles(builders.notepad_holder_svg(values))
        self.assertEqual(rects["dessus_contour"], (0.0, 0.0, round(width, 4), round(height, 4)))
        left, top, right, bottom = rects["dessus_bloc_note"]
        self.assertEqual((right - left, bottom - top), (100.0, 60.0))
        self.assertAlmostEqual(top + bottom, height, 4)      # bloc-note centré en hauteur
        left, top, right, bottom = rects["dessus_stylo"]
        self.assertEqual((right - left, bottom - top), (16.0, 170.0))
        self.assertAlmostEqual(top + bottom, height, 4)

    def test_a_tall_notepad_keeps_room_for_the_name_and_the_date(self):
        values = dict(builders.NOTEPAD_DEFAULTS, bloc_h=120.0)
        _width, height = builders.notepad_holder_plate(values)
        self.assertAlmostEqual(height, 120 + 2 * builders.NOTEPAD_TEXT_ZONE_MM)


class ParametricCatalogTests(unittest.TestCase):
    def test_the_model_declares_its_dimensions(self):
        item = holder()
        self.assertEqual(item.builder, MODEL)
        self.assertEqual([p.key for p in item.parameters], ["bloc_w", "bloc_h", "pen_w", "pen_l"])
        self.assertEqual(parametric.default_values(item), builders.NOTEPAD_DEFAULTS)
        self.assertTrue(all(p.label for p in item.parameters))

    def test_the_provided_svg_is_the_default_drawing(self):
        """Le SVG du dossier (vignette, aperçu) est ce que le générateur rend aux dimensions par défaut :
        après un changement de builders.py, le régénérer (voir son docstring)."""
        item = holder()
        with open(item.svg_path, encoding="utf-8") as f:
            self.assertEqual(f.read(), builders.notepad_holder_svg(builders.NOTEPAD_DEFAULTS))

    def test_values_are_bounded_and_completed(self):
        item = holder()
        values = parametric.resolve_values(item, {"bloc_w": 5, "pen_w": 1000, "pen_l": "abc", "inconnue": 3})
        self.assertEqual(values, {"bloc_w": 30.0, "bloc_h": 78.0, "pen_w": 40.0, "pen_l": 140.0})

    def test_default_dimensions_use_the_provided_file(self):
        item = holder()
        self.assertEqual(parametric.svg_path(item, None), item.svg_path)
        self.assertEqual(parametric.svg_path(item, {}), item.svg_path)
        self.assertEqual(parametric.svg_path(item, parametric.default_values(item)), item.svg_path)

    def test_other_dimensions_give_a_generated_file_written_once(self):
        item = holder()
        path = parametric.svg_path(item, {"bloc_w": 90})
        self.assertNotEqual(path, item.svg_path)
        self.assertTrue(os.path.isfile(path))
        with open(path, encoding="utf-8") as f:
            self.assertIn("M 14.8750 46.0000 L 104.8750", f.read())
        self.assertEqual(parametric.svg_path(item, {"bloc_w": 90}), path)
        self.assertNotEqual(parametric.svg_path(item, {"bloc_w": 91}), path)

    def test_an_unknown_generator_leaves_an_ordinary_model(self):
        import json
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            folder = os.path.join(tmp, "cat", "mod")
            os.makedirs(folder)
            with open(os.path.join(folder, "m.svg"), "w", encoding="utf-8") as f:
                f.write('<svg xmlns="http://www.w3.org/2000/svg" width="10mm" height="10mm" viewBox="0 0 10 10"/>')
            with open(os.path.join(folder, "info.json"), "w", encoding="utf-8") as f:
                json.dump({"parametric": {"builder": "n-importe-quoi", "parameters": [
                    {"key": "a", "default": 1, "min": 0, "max": 2}]}}, f)
            (item,) = load_catalog([tmp])[0].items
        self.assertEqual((item.builder, item.parameters), ("", []))
        self.assertEqual(parametric.svg_path(item, {"a": 2}), item.svg_path)

    def test_invalid_dimensions_are_dropped(self):
        import json
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            folder = os.path.join(tmp, "cat", "mod")
            os.makedirs(folder)
            with open(os.path.join(folder, "m.svg"), "w", encoding="utf-8") as f:
                f.write('<svg xmlns="http://www.w3.org/2000/svg" width="10mm" height="10mm" viewBox="0 0 10 10"/>')
            with open(os.path.join(folder, "info.json"), "w", encoding="utf-8") as f:
                json.dump({"parametric": {"builder": MODEL, "parameters": [
                    {"key": "ok", "default": 1, "min": 0, "max": 2},
                    {"key": "hors_bornes", "default": 5, "min": 0, "max": 2},
                    {"key": "sans_borne", "default": 1}]}}, f)
            (item,) = load_catalog([tmp])[0].items
        self.assertEqual([p.key for p in item.parameters], ["ok"])


@unittest.skipIf(import_svg is None, "PyQt6 manquant")
class NotepadHolderImportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        from laser_studio.ui.fonts import load_bundled_fonts
        load_bundled_fonts()

    def test_name_and_date_are_fields_of_the_card(self):
        self.assertEqual([f.key for f in find_texts(holder().svg_path)], ["Prénom", "Date"])

    def test_layers_and_texts(self):
        objects = read_model(holder().svg_path, texts={"Prénom": "Joséphine", "Date": "24/12/2026"})
        self.assertEqual(roles(objects), ["cut", "engrave"])
        self.assertEqual(len([o for o in objects if o.layer_id == "cut"]), 4)
        self.assertEqual(sorted(o.text for o in objects if o.kind == "text"), ["24/12/2026", "Joséphine"])

    def test_texts_stay_on_the_top_plate_between_the_notepad_and_the_edge(self):
        for values in (None, {"bloc_w": 100, "bloc_h": 60, "pen_w": 16, "pen_l": 170},
                       {"bloc_w": 50, "bloc_h": 120, "pen_w": 8, "pen_l": 60}):
            path = parametric.svg_path(holder(), values)
            objects = read_model(path)
            cut = sorted((o for o in objects if o.layer_id == "cut"), key=lambda o: o.world_path().boundingRect().x())
            plate, hole = cut[0].world_path().boundingRect(), cut[1].world_path().boundingRect()
            for text in (o for o in objects if o.kind == "text"):
                rect = text.world_path().boundingRect()
                self.assertTrue(plate.contains(rect), (values, text.text))
                self.assertFalse(rect.intersects(hole), (values, text.text))

    def test_build_imports_the_chosen_dimensions(self):
        from laser_studio_plugins.tools.library import build
        item = holder()
        added = []
        from laser_studio.models.layers import LayersModel
        layers = LayersModel()
        layers.load_list([])
        ctx = SimpleNamespace(layer_for_role=lambda role: layers.layer_for_role(role).id, bed_h=300.0,
                              import_objects=added.extend, dialogs=SimpleNamespace(error=lambda *a: None,
                                                                                    info=lambda *a: None))

        def width(params):
            del added[:]
            build.build(ctx, SimpleNamespace(item=item, variants={}, texts={}, params=params))
            cut = [o for o in added if o.layer_id == layers.layer_for_role("cut").id]
            return max(o.world_path().boundingRect().right() for o in cut)

        default_width = width(None)
        self.assertAlmostEqual(width({"bloc_w": 100.0}), default_width + 44.0, 3)    # 2 plaques : + 22 mm chacune


@unittest.skipIf(import_svg is None, "PyQt6 manquant")
class NotepadHolderDialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        from laser_studio.ui.fonts import load_bundled_fonts
        load_bundled_fonts()

    def details(self):
        from laser_studio_plugins.tools.library.dialog import LibraryItemDialog
        details = LibraryItemDialog(None, holder())
        self.addCleanup(details.deleteLater)
        return details

    def test_the_card_offers_the_dimensions_and_the_texts(self):
        details = self.details()
        self.assertEqual(details.params(), builders.NOTEPAD_DEFAULTS)
        self.assertEqual(list(details._text_edits), ["Prénom", "Date"])
        self.assertIsNotNone(details.size_label)
        self.assertEqual(details._size(), (270.0, 170.0))

    def test_changing_a_dimension_updates_the_drawing_and_the_size(self):
        details = self.details()
        details._param_spins["bloc_w"].setValue(100.0)
        details.refresh_drawing()
        self.assertEqual(details.params()["bloc_w"], 100.0)
        self.assertEqual(details._size(), (314.0, 170.0))
        self.assertNotEqual(details._svg_path(), holder().svg_path)
        details.reset_params()
        self.assertEqual(details.params(), builders.NOTEPAD_DEFAULTS)
        self.assertEqual(details._svg_path(), holder().svg_path)

    def test_typed_texts_survive_a_change_of_dimensions(self):
        details = self.details()
        details._text_edits["Prénom"][0].setText("Léa")
        details._param_spins["pen_l"].setValue(160.0)
        details.refresh_drawing()
        self.assertEqual(details.texts()["Prénom"].text, "Léa")

    def test_the_chosen_dimensions_reach_the_import(self):
        from laser_studio_plugins.tools.library.dialog import LibraryDialog
        from unittest import mock
        dialog = LibraryDialog(None, load_catalog([LIBRARY]))
        self.addCleanup(dialog.deleteLater)
        dialog.search_edit.setText("bloc-note")
        dialog.grid.setCurrentRow(0)
        details = self.details()
        details._param_spins["pen_w"].setValue(15.0)

        def fake_exec(_details):
            return 1

        with mock.patch("laser_studio_plugins.tools.library.dialog.LibraryItemDialog", return_value=details), \
                mock.patch.object(type(details), "exec", fake_exec):
            dialog.show_details()
        item, _variants, _texts = dialog.chosen()
        self.assertTrue(item.key.endswith(MODEL))
        self.assertEqual(dialog.chosen_params()["pen_w"], 15.0)

    def test_importing_from_the_grid_keeps_the_default_dimensions(self):
        from laser_studio_plugins.tools.library.dialog import LibraryDialog
        dialog = LibraryDialog(None, load_catalog([LIBRARY]))
        self.addCleanup(dialog.deleteLater)
        dialog.search_edit.setText("bloc-note")
        dialog.grid.setCurrentRow(0)
        dialog.import_button.click()
        self.assertEqual(dialog.chosen_params(), {})


if __name__ == "__main__":
    unittest.main()
