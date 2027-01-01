"""Modèles paramétriques de la bibliothèque (dimensions réglables) : le support bloc-note et stylo."""
import os
import unittest
import xml.etree.ElementTree as ET
from unittest import mock
from types import SimpleNamespace

import support  # noqa: F401
from test_library import LIBRARY, import_svg, read_model, roles   # noqa: E402

from laser_studio_plugins.tools.library import bloc_note, parametric   # noqa: E402
from laser_studio_plugins.tools.library.catalog import load_catalog   # noqa: E402

try:
    from laser_studio.vector.svg_import import find_texts
except ImportError:  # PyQt6 missing
    find_texts = None

MODEL = "support-bloc-note-stylo"


def holder():
    """Le modèle du support dans le catalogue fourni."""
    for category in load_catalog([LIBRARY]):
        for item in category.items:
            if item.key.endswith("/" + MODEL):
                return item
    raise AssertionError("modèle absent de la bibliothèque")


def _document_size(path):
    root = ET.parse(path).getroot()
    return tuple(float(root.get(k).removesuffix("mm")) for k in ("width", "height"))


class NotepadHolderGeometryTests(unittest.TestCase):
    """Sans Qt : le dessin calculé.

    Plaque 130 × 170 par défaut (marges d'origine DXF). Ouverture bloc-note et fente stylo
    centrées ; coins arrondis / courbes concaves / motifs optionnels n'écartent pas ces
    emprises hors rayons et courbes de bord."""

    @staticmethod
    def path_d(svg, ident):
        import re
        m = re.search(rf'<path id="{ident}"[^>]*d="([^"]+)"', svg)
        return m.group(1) if m else ""

    @staticmethod
    def has_path(svg, ident):
        return f'id="{ident}"' in svg

    def test_defaults_are_the_original_dxf_drawing(self):
        """Emprises d'origine : plaque 130×170, bloc 78×78, stylo 12,5×140."""
        svg = bloc_note.notepad_holder_svg(bloc_note.NOTEPAD_DEFAULTS)
        width, height = bloc_note.notepad_holder_plate(bloc_note.NOTEPAD_DEFAULTS)
        self.assertEqual((width, height), (130.0, 170.0))
        self.assertTrue(self.has_path(svg, "dessus_contour"))
        self.assertTrue(self.has_path(svg, "fond_contour"))
        self.assertTrue(self.has_path(svg, "dessus_bloc_note"))
        self.assertTrue(self.has_path(svg, "dessus_stylo"))
        # Notebook opening: logical top-left corner (margin) and bottom-right corner
        d_bloc = self.path_d(svg, "dessus_bloc_note")
        self.assertIn("14.8750", d_bloc)  # left edge
        self.assertIn("92.8750", d_bloc)  # right edge (78 + 14.875)
        self.assertIn("46.0000", d_bloc)  # top
        self.assertIn("124.0000", d_bloc)  # bottom
        # Pen slot
        d_pen = self.path_d(svg, "dessus_stylo")
        self.assertIn("102.6250", d_pen)  # left of pen slot
        self.assertIn("115.1250", d_pen)  # right
        # Outline: reaches 0 and 130 / 170
        d_out = self.path_d(svg, "dessus_contour")
        self.assertIn("0.0000", d_out)
        self.assertIn("130.0000", d_out)
        self.assertIn("170.0000", d_out)

    def test_the_plate_follows_the_dimensions(self):
        values = {"bloc_w": 100.0, "bloc_h": 90.0, "pen_w": 20.0, "pen_l": 160.0,
                  "motif": 0.0, "curve_side": 0.0, "curve_tb": 0.0}
        width, height = bloc_note.notepad_holder_plate(values)
        svg = bloc_note.notepad_holder_svg(values)
        self.assertEqual((width, height), (
            2 * bloc_note.NOTEPAD_EDGE_MARGIN_MM + 100.0 + bloc_note.NOTEPAD_PEN_GAP_MM + 20.0,
            max(160.0 + 2 * bloc_note.NOTEPAD_PEN_END_MARGIN_MM, 90.0 + 2 * bloc_note.NOTEPAD_TEXT_ZONE_MM),
        ))
        d_out = self.path_d(svg, "dessus_contour")
        # Without a curve, the outline touches width (rounded rectangle)
        self.assertIn(f"{width:.4f}", d_out)
        self.assertIn(f"{height:.4f}", d_out)
        d_bloc = self.path_d(svg, "dessus_bloc_note")
        self.assertIn(f"{bloc_note.NOTEPAD_EDGE_MARGIN_MM:.4f}", d_bloc)
        right = bloc_note.NOTEPAD_EDGE_MARGIN_MM + 100.0
        self.assertIn(f"{right:.4f}", d_bloc)

    def test_engrave_has_name_and_date_placeholders(self):
        svg = bloc_note.notepad_holder_svg(bloc_note.NOTEPAD_DEFAULTS)
        self.assertIn('inkscape:label="Prénom"', svg)
        self.assertIn('inkscape:label="Date"', svg)
        self.assertIn(">Prénom<", svg)
        self.assertIn(">2026<", svg)

    def test_motif_adds_cut_paths(self):
        base = bloc_note.notepad_holder_svg({**bloc_note.NOTEPAD_DEFAULTS, "motif": 0.0})
        with_motif = bloc_note.notepad_holder_svg({**bloc_note.NOTEPAD_DEFAULTS, "motif": 1.0})
        self.assertGreater(with_motif.count("<path "), base.count("<path "))
        self.assertIn('id="motif_1"', with_motif)

    def test_curve_parameters_change_the_outer_path(self):
        flat = bloc_note.notepad_holder_svg({
            **bloc_note.NOTEPAD_DEFAULTS, "curve_side": 0.0, "curve_tb": 0.0})
        curved = bloc_note.notepad_holder_svg({
            **bloc_note.NOTEPAD_DEFAULTS, "curve_side": 4.0, "curve_tb": 2.0})
        self.assertNotEqual(
            self.path_d(flat, "dessus_contour"),
            self.path_d(curved, "dessus_contour"),
        )
        # Curves → cubic commands
        self.assertIn(" C ", self.path_d(curved, "dessus_contour"))


class ParametricCatalogTests(unittest.TestCase):
    def test_the_model_declares_its_dimensions(self):
        item = holder()
        self.assertEqual(item.builder, MODEL)
        self.assertEqual(
            [p.key for p in item.parameters],
            ["bloc_w", "bloc_h", "pen_w", "pen_l", "motif", "curve_side", "curve_tb"],
        )
        self.assertEqual(parametric.default_values(item), bloc_note.NOTEPAD_DEFAULTS)
        self.assertTrue(all(p.label for p in item.parameters))

    def test_the_provided_svg_is_the_default_drawing(self):
        """Le SVG du dossier (vignette, aperçu) est ce que le générateur rend aux dimensions par défaut :
        après un changement de bloc_note.py, le régénérer (builders.py) (voir son docstring)."""
        item = holder()
        with open(item.svg_path, encoding="utf-8") as f:
            self.assertEqual(f.read(), bloc_note.notepad_holder_svg(bloc_note.NOTEPAD_DEFAULTS))

    def test_values_are_bounded_and_completed(self):
        item = holder()
        values = parametric.resolve_values(item, {"bloc_w": 5, "pen_w": 1000, "pen_l": "abc", "inconnue": 3})
        self.assertEqual(values, {
            "bloc_w": 30.0, "bloc_h": 78.0, "pen_w": 40.0, "pen_l": 140.0,
            "motif": 0.0, "curve_side": 3.0, "curve_tb": 0.0,
        })

    def test_values_are_rounded_to_the_step_and_choices(self):
        item = holder()
        values = parametric.resolve_values(item, {"bloc_w": 78.3, "motif": 2.6})
        self.assertEqual((values["bloc_w"], values["motif"]), (78.5, 3.0))
        tree = next(i for c in load_catalog([LIBRARY]) for i in c.items if i.key.endswith("arbre-de-vie-prenoms"))
        values = parametric.resolve_values(tree, {"count": 3.4, "mode": 0.6, "shape": 0.2})
        self.assertEqual((values["count"], values["mode"], values["shape"]), (3.0, 1.0, 0.0))

    def test_the_generator_runs_once_per_set_of_dimensions(self):
        item = holder()
        with mock.patch.dict(parametric.BUILDERS, {item.builder: mock.Mock(wraps=parametric.BUILDERS[item.builder])}):
            build = parametric.BUILDERS[item.builder]
            parametric.svg_path(item, {"bloc_w": 92})
            parametric.svg_path(item, {"bloc_w": 92})
            self.assertEqual(build.call_count, 1)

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
            self.assertIn("M 20.8750 46.0000 L 98.8750", f.read())  # rounded corners, bloc_w=90
        self.assertEqual(parametric.svg_path(item, {"bloc_w": 90}), path)
        self.assertNotEqual(parametric.svg_path(item, {"bloc_w": 91}), path)

    def test_an_unknown_generator_asks_for_a_newer_application(self):
        """Importé comme un simple SVG, le modèle perdrait ses réglages sans prévenir."""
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
        self.assertTrue(item.needs_update)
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
        self.assertFalse(item.needs_update)


@unittest.skipIf(import_svg is None, "PyQt6 manquant")
class NotepadHolderImportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()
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
        self.assertAlmostEqual(width({"bloc_w": 100.0}), default_width + 44.0, 3)    # 2 plates: + 22 mm each


@unittest.skipIf(import_svg is None, "PyQt6 manquant")
class NotepadHolderDialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()
        from laser_studio.ui.fonts import load_bundled_fonts
        load_bundled_fonts()

    def details(self):
        from laser_studio_plugins.tools.library.dialog import LibraryDetails
        details = LibraryDetails(None, holder())
        self.addCleanup(details.deleteLater)
        return details

    def test_the_card_offers_the_dimensions_and_the_texts(self):
        details = self.details()
        self.assertEqual(details.params(), bloc_note.NOTEPAD_DEFAULTS)
        self.assertEqual(list(details._text_edits), ["Prénom", "Date"])
        for got, want in zip(_document_size(details._svg_path()), (270.0, 170.0)):
            self.assertAlmostEqual(got, want, places=2)

    def test_changing_a_dimension_updates_the_drawing_and_the_size(self):
        details = self.details()
        details._param_spins["bloc_w"].setValue(100.0)
        details.refresh_drawing()
        self.assertEqual(details.params()["bloc_w"], 100.0)
        for got, want in zip(_document_size(details._svg_path()), (314.0, 170.0)):
            self.assertAlmostEqual(got, want, places=2)
        self.assertNotEqual(details._svg_path(), holder().svg_path)
        details.reset()
        self.assertEqual(details.params(), bloc_note.NOTEPAD_DEFAULTS)
        self.assertEqual(details._svg_path(), holder().svg_path)

    def test_typed_texts_survive_a_change_of_dimensions(self):
        details = self.details()
        details._text_edits["Prénom"][0].setText("Léa")
        details._param_spins["pen_l"].setValue(160.0)
        details.refresh_drawing()
        self.assertEqual(details.texts()["Prénom"].text, "Léa")

    def test_the_message_offered_by_the_bookmark_follows_the_language(self):
        from PyQt6.QtGui import QFontMetricsF
        from laser_studio_plugins.tools.library.dialog import LibraryDetails, LibraryDialog
        for language, message in (("fr", "Bonne lecture"), ("en", "Happy reading"), ("de", "Viel Lesefreude"),
                                  ("es", "Feliz lectura")):
            with self.subTest(language=language):
                catalog = load_catalog([LIBRARY], language)
                item = next(i for c in catalog for i in c.items if i.key == "bureau/marque-page-personnalisable")
                details = LibraryDetails(None, item)
                self.addCleanup(details.deleteLater)
                edit, font, size = details._text_edits["Message"][:3]
                self.assertEqual(edit.text(), message)
                metrics_font = font.currentFont()
                metrics_font.setPixelSize(1000)
                width = QFontMetricsF(metrics_font).horizontalAdvance(message) * size.value() / 1000
                self.assertLess(width, 41.0, "wider than the image area")
                dialog = LibraryDialog(None, catalog)          # imported from the grid, without the sheet
                self.addCleanup(dialog.deleteLater)
                dialog._import(item, None, None)
                self.assertEqual(dialog.chosen()[2]["Message"].text, message)

    def test_the_chosen_dimensions_reach_the_import(self):
        from laser_studio_plugins.tools.library.dialog import LibraryDialog
        dialog = LibraryDialog(None, load_catalog([LIBRARY]))
        self.addCleanup(dialog.deleteLater)
        dialog.search_edit.setText("bloc-note")
        dialog.grid.setCurrentRow(0)
        dialog.show_details()
        dialog.details._param_spins["pen_w"].setValue(15.0)
        dialog.accept()                                         # "Import" from the card
        item, _variants, _texts = dialog.chosen()
        self.assertTrue(item.key.endswith(MODEL))
        self.assertEqual(dialog.chosen_params()["pen_w"], 15.0)

    def test_importing_from_the_grid_keeps_the_default_dimensions(self):
        from laser_studio_plugins.tools.library.dialog import LibraryDialog
        dialog = LibraryDialog(None, load_catalog([LIBRARY]))
        self.addCleanup(dialog.deleteLater)
        dialog.search_edit.setText("bloc-note")
        dialog.grid.setCurrentRow(0)
        dialog.accept()                                         # "Import" of the generators window footer
        self.assertEqual(dialog.chosen_params(), {})


if __name__ == "__main__":
    unittest.main()
