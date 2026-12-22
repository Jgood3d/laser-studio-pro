"""Export du dessin vectoriel : l'adaptateur Qt (controllers/vector_export.py), avec de faux objets et de fausses
boîtes de dialogue. Ignoré sans PyQt6 ; la mise en forme des fichiers est testée sans Qt dans test_vector_export.py."""
import os
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from types import SimpleNamespace

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

try:
    from PyQt6.QtGui import QPainterPath
    from laser_studio.controllers import vector_export as ve
    from laser_studio.i18n import tr
    from laser_studio.models.layers import MODE_CUT, MODE_FILL, MODE_MARK
    HAS_QT = True
except ImportError:  # pragma: no cover
    HAS_QT = False

SVG = "{http://www.w3.org/2000/svg}"


class FakeObject:
    def __init__(self, parts, ignored=False, rasters=0):
        self._parts, self._ignored, self._rasters = parts, ignored, rasters

    def is_ignored(self):
        return self._ignored

    def raster_parts(self):
        return [object()] * self._rasters

    def engraving_parts(self):
        return self._parts


class FakeDialogs:
    def __init__(self, path=""):
        self.path, self.calls = path, []

    def save_file(self, title, default_name, file_filter):
        self.calls.append(("save_file", title, default_name, file_filter))
        return self.path

    def info(self, title, text):
        self.calls.append(("info", title, text))

    def notify(self, text):
        self.calls.append(("notify", text))

    def error(self, title, text):
        self.calls.append(("error", title, text))


def rect_path(x, y, w, h):
    path = QPainterPath()
    path.addRect(x, y, w, h)
    return path


def ellipse_path(x, y, w, h):
    path = QPainterPath()
    path.addEllipse(x, y, w, h)
    return path


@unittest.skipUnless(HAS_QT, "PyQt6 absent")
class ExportAdapterTests(unittest.TestCase):
    def setUp(self):
        self.layers = SimpleNamespace(layers=[
            SimpleNamespace(id="g", name="Gravure", color="#0a84ff", mode=MODE_FILL, enabled=True),
            SimpleNamespace(id="c", name="Découpe", color="#ff3b30", mode=MODE_CUT, enabled=True),
            SimpleNamespace(id="off", name="Éteint", color="#00ff00", mode=MODE_CUT, enabled=False),
        ])

    def test_rect_becomes_one_closed_subpath(self):
        subpaths = ve.path_to_subpaths(rect_path(10, 20, 30, 40))
        self.assertEqual(len(subpaths), 1)
        sub = subpaths[0]
        self.assertEqual(sub[0], ("M", 10.0, 20.0))
        self.assertTrue(all(seg[0] in ("M", "L") for seg in sub))
        self.assertEqual(sub[-1][1:], sub[0][1:])    # revient au point de départ : fermé

    def test_ellipse_keeps_its_curves_with_six_numbers_each(self):
        sub = ve.path_to_subpaths(ellipse_path(0, 0, 20, 10))[0]
        curves = [seg for seg in sub if seg[0] == "C"]
        self.assertGreaterEqual(len(curves), 4)
        self.assertTrue(all(len(seg) == 7 for seg in curves))

    def test_collect_follows_layer_order_and_skips_ignored_disabled_and_unknown(self):
        objects = [
            FakeObject([("c", rect_path(0, 0, 5, 5))]),
            FakeObject([("g", rect_path(1, 1, 5, 5)), ("g", ellipse_path(10, 10, 4, 4))]),
            FakeObject([("c", rect_path(2, 2, 5, 5))], ignored=True),
            FakeObject([("off", rect_path(3, 3, 5, 5))]),
            FakeObject([("inconnu", rect_path(4, 4, 5, 5))]),
        ]
        layers, skipped = ve.collect_layers(objects, self.layers)
        self.assertEqual([layer.name for layer in layers], ["Gravure", "Découpe"])
        self.assertEqual([len(layer.shapes) for layer in layers], [2, 1])
        self.assertTrue(layers[0].filled)
        self.assertFalse(layers[1].filled)
        # Le bleu du calque Gravure serait relu en découpe : il sort en noir ; le rouge de la découpe est gardé.
        self.assertEqual([layer.color for layer in layers], ["#000000", "#ff3b30"])
        self.assertEqual(skipped, 0)

    def test_export_color_survives_a_reimport(self):
        from laser_studio.vector.svg_import import ROLE_CUT, ROLE_ENGRAVE, ROLE_MARK
        from laser_studio.vector.svg_tree_import import color_role
        expected = {MODE_FILL: ROLE_ENGRAVE, MODE_CUT: ROLE_CUT, MODE_MARK: ROLE_MARK}
        for mode, role in expected.items():
            for color in ("#0a84ff", "#ff3b30", "#34c759", "#ff9f0a", "#bf5af2", "#ffffff", "#202020"):
                layer = SimpleNamespace(mode=mode, color=color)
                self.assertEqual(color_role(ve.export_color(layer)), role, (mode, color))

    def test_rasters_are_counted_not_exported(self):
        _layers, skipped = ve.collect_layers([FakeObject([("c", rect_path(0, 0, 5, 5))], rasters=2),
                                              FakeObject([], rasters=1, ignored=True)], self.layers)
        self.assertEqual(skipped, 2)

    def test_export_writes_a_readable_svg(self):
        folder = tempfile.mkdtemp()
        target = os.path.join(folder, "essai")      # sans extension : ajoutée par l'export
        editor = SimpleNamespace(
            document=SimpleNamespace(
                closed_objects=lambda: [FakeObject([("c", rect_path(10, 20, 30, 40))], rasters=1)]),
            layers=self.layers, machine=SimpleNamespace(bed_w=300.0, bed_h=200.0), dialogs=FakeDialogs(target))
        path = ve.VectorExporter(editor).export("svg")
        self.assertEqual(path, target + ".svg")
        root = ET.parse(path).getroot()
        self.assertEqual(root.get("width"), "300mm")
        self.assertEqual(root.find(f"{SVG}title").text, "essai")      # le nom du fichier
        self.assertEqual(len(root.findall(f"{SVG}g")), 0)          # un objet seul : pas de groupe ni de calque
        self.assertEqual(len(root.findall(f"{SVG}path")), 1)
        kinds = [call[0] for call in editor.dialogs.calls]
        self.assertEqual(kinds, ["save_file", "notify"])
        # L'image raster laissée de côté est signalée.
        self.assertIn(tr("vector.export_rasters_skipped").format(n=1), editor.dialogs.calls[-1][1])

    def test_empty_drawing_says_so_and_asks_nothing(self):
        editor = SimpleNamespace(document=SimpleNamespace(closed_objects=list), layers=self.layers,
                                 machine=SimpleNamespace(bed_w=300.0, bed_h=200.0), dialogs=FakeDialogs("x"))
        self.assertEqual(ve.VectorExporter(editor).export("dxf"), "")
        self.assertEqual([call[0] for call in editor.dialogs.calls], ["info"])

    def test_cancelled_dialog_writes_nothing(self):
        editor = SimpleNamespace(
            document=SimpleNamespace(closed_objects=lambda: [FakeObject([("c", rect_path(0, 0, 5, 5))])]),
            layers=self.layers, machine=SimpleNamespace(bed_w=300.0, bed_h=200.0), dialogs=FakeDialogs(""))
        self.assertEqual(ve.VectorExporter(editor).export("dxf"), "")
        self.assertEqual([call[0] for call in editor.dialogs.calls], ["save_file"])


@unittest.skipUnless(HAS_QT, "PyQt6 absent")
class SvgRoundTripTests(unittest.TestCase):
    """Exporter en SVG puis réimporter rend les mêmes groupes, noms, ordre, calques et places."""

    @classmethod
    def setUpClass(cls):
        from PyQt6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def test_export_then_import_gives_back_the_drawing_tree(self):
        from laser_studio.models.vector_objects import GroupObject, RasterObject, ShapeObject, TextObject
        from laser_studio.vector import export
        from laser_studio.vector.svg_tree_import import import_svg_tree
        layers = SimpleNamespace(layers=[
            SimpleNamespace(id="g", name="Gravure", color="#000000", mode=MODE_FILL, enabled=True),
            SimpleNamespace(id="c", name="Découpe", color="#ff0000", mode=MODE_CUT, enabled=True),
        ])
        inner = GroupObject([ShapeObject("Ellipse", 8, 8, layer_id="c", x_mm=70, y_mm=40)], name="Dedans")
        plate = GroupObject([ShapeObject("Rectangle", 10, 10, layer_id="g", x_mm=10, y_mm=10),
                             ShapeObject("Rectangle", 10, 10, layer_id="c", x_mm=30, y_mm=10), inner,
                             RasterObject(width_mm=10, height_mm=10, layer_id="g", x_mm=50, y_mm=30)],
                            name="Plaque & co")
        plate.x_mm += 5                                     # groupe déplacé après le groupement
        alone = ShapeObject("Rectangle", 10, 10, layer_id="g", x_mm=50, y_mm=10)
        text = TextObject(text="Ab", size_mm=6.0, layer_id="g", x_mm=5, y_mm=60)
        objects = [plate, alone, text]

        tree, skipped = ve.collect_tree(objects, layers)
        self.assertEqual(skipped, 1)                        # l'image n'est pas exportée, elle est comptée
        path = os.path.join(tempfile.mkdtemp(), "aller-retour.svg")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(export.svg_text(tree, 300.0, 200.0))
        back = import_svg_tree(path, {"engrave": "g", "cut": "c"}.get, 200.0)

        def outline(obj):
            if isinstance(obj, GroupObject):
                return ("groupe", obj.name, [outline(child) for child in obj.children
                                             if not isinstance(child, RasterObject)])
            return ("tracé", obj.layer_id)

        self.assertEqual([outline(obj) for obj in back], [
            ("groupe", "Plaque & co", [("tracé", "g"), ("tracé", "c"), ("groupe", "Dedans", [("tracé", "c")])]),
            ("tracé", "g"),
            ("tracé", "g"),                                 # le texte revient en courbes
        ])
        for before, after in zip(objects, back):
            for a, b in zip(before.world_path().boundingRect().getRect(),
                            after.world_path().boundingRect().getRect()):
                self.assertAlmostEqual(a, b, delta=0.05)


if __name__ == "__main__":
    unittest.main()
