"""Export du dessin vectoriel en SVG / DXF (vector/export.py), sans Qt, relu par l'importeur DXF de LSP."""
import math
import os
import sys
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from laser_studio.vector import dxf
from laser_studio.vector import export as ex

SVG = "{http://www.w3.org/2000/svg}"
INK = "{http://www.inkscape.org/namespaces/inkscape}"


def rect(x0, y0, x1, y1):
    """Rectangle fermé (le dernier point revient au premier), comme un QPainterPath.closeSubpath."""
    return [("M", x0, y0), ("L", x1, y0), ("L", x1, y1), ("L", x0, y1), ("L", x0, y0)]


def circle(cx, cy, r):
    """Cercle en 4 Béziers (k = 0,5523), fermé."""
    k = 0.5522847498 * r
    return [("M", cx + r, cy),
            ("C", cx + r, cy + k, cx + k, cy + r, cx, cy + r),
            ("C", cx - k, cy + r, cx - r, cy + k, cx - r, cy),
            ("C", cx - r, cy - k, cx - k, cy - r, cx, cy - r),
            ("C", cx + k, cy - r, cx + r, cy - k, cx + r, cy)]


def sample_layers():
    return [
        ex.ExportLayer("Gravure", "#0a84ff", True, [[rect(10, 20, 30, 40), rect(15, 25, 20, 30)]]),   # avec un trou
        ex.ExportLayer("Découpe", "#ff3b30", False, [[circle(50, 50, 10)], [[("M", 0, 0), ("L", 5, 0)]]]),
    ]


def sample_tree():
    """Le dessin des SvgTests : un groupe nommé qui mêle deux calques, avec un groupe imbriqué sans nom, puis un
    trait ouvert hors groupe."""
    return [
        ex.ExportGroup("Plaque", [
            ex.ExportShape("#0a84ff", True, [rect(10, 20, 30, 40), rect(15, 25, 20, 30)]),       # avec un trou
            ex.ExportGroup("", [ex.ExportShape("#ff3b30", False, [circle(50, 50, 10)])]),
        ]),
        ex.ExportShape("#ff3b30", False, [[("M", 0, 0), ("L", 5, 0)]]),
    ]


class SvgTests(unittest.TestCase):
    def setUp(self):
        self.root = ET.fromstring(ex.svg_text(sample_tree(), 100, 200))
        self.group = self.root.find(f"{SVG}g")
        self.engraved = self.group.find(f"{SVG}path")
        self.circle = self.group.find(f"{SVG}g").find(f"{SVG}path")

    def test_size_in_mm_with_matching_viewbox(self):
        self.assertEqual(self.root.get("width"), "100mm")
        self.assertEqual(self.root.get("height"), "200mm")
        self.assertEqual(self.root.get("viewBox"), "0 0 100 200")

    def test_the_drawing_tree_is_kept_in_order_without_inkscape_layers(self):
        self.assertEqual([child.tag for child in self.root], [f"{SVG}g", f"{SVG}path"])
        self.assertEqual([child.tag for child in self.group], [f"{SVG}path", f"{SVG}g"])
        self.assertEqual(self.group.get(f"{INK}label"), "Plaque")
        self.assertIsNone(self.group.find(f"{SVG}g").get(f"{INK}label"))       # groupe sans nom
        self.assertFalse([g for g in self.root.iter(f"{SVG}g") if g.get(f"{INK}groupmode")])

    def test_y_axis_is_flipped_for_svg(self):
        # Le plateau a l'origine en bas à gauche ; le SVG en haut à gauche : y' = 200 - y.
        self.assertTrue(self.engraved.get("d").startswith("M10 180 L30 180 L30 160 L10 160 Z"))

    def test_holes_stay_in_the_same_path_with_evenodd(self):
        self.assertEqual(self.engraved.get("d").count("M"), 2)
        self.assertEqual(self.engraved.get("fill-rule"), "evenodd")
        self.assertEqual(self.engraved.get("fill"), "#0a84ff")

    def test_cut_paths_are_hairlines_without_fill(self):
        self.assertEqual(self.circle.get("fill"), "none")
        self.assertEqual(self.circle.get("stroke"), "#ff3b30")
        self.assertEqual(self.circle.get("stroke-width"), "0.1")

    def test_curves_are_kept_as_beziers(self):
        d = self.circle.get("d")
        self.assertEqual(d.count("C"), 4)
        self.assertTrue(d.endswith("Z"))

    def test_open_path_is_not_closed(self):
        self.assertEqual(self.root.find(f"{SVG}path").get("d"), "M0 200 L5 200")

    def test_svg_1_1_without_title_when_none_is_given(self):
        self.assertEqual(self.root.get("version"), "1.1")
        self.assertIsNone(self.root.find(f"{SVG}title"))

    def test_title_comes_first_and_is_escaped(self):
        root = ET.fromstring(ex.svg_text(sample_tree(), 100, 200, title="Plaque <1> & co"))
        self.assertEqual(root[0].tag, f"{SVG}title")
        self.assertEqual(root[0].text, "Plaque <1> & co")

    def test_group_name_is_escaped(self):
        group = ex.ExportGroup('A "b" <c> & d', [ex.ExportShape("#000000", False, [rect(0, 0, 1, 1)])])
        root = ET.fromstring(ex.svg_text([group], 10, 10))
        self.assertEqual(root.find(f"{SVG}g").get(f"{INK}label"), 'A "b" <c> & d')

    def test_invalid_color_falls_back_to_black(self):
        shape = ex.ExportShape("rouge", False, [rect(0, 0, 1, 1)])
        self.assertEqual(ET.fromstring(ex.svg_text([shape], 10, 10)).find(f"{SVG}path").get("stroke"), "#000000")


class DxfTests(unittest.TestCase):
    def read(self, layers=None, **kw):
        text = ex.dxf_text(layers or sample_layers(), 100, 200)
        return text, dxf.parse_dxf_text(text, **kw)

    def test_read_back_by_the_lsp_importer(self):
        _text, drawing = self.read(join=False)
        self.assertEqual(drawing.scale_to_mm, 1.0)   # unités en mm
        self.assertEqual(len(drawing.paths), 4)      # contour + trou, cercle, trait
        outer = next(p for p in drawing.paths
                     if len(p.points) == 4 and p.layer == "Gravure" and p.points[0] == (10, 20))
        self.assertTrue(outer.closed)
        self.assertEqual(sorted(outer.points), [(10, 20), (10, 40), (30, 20), (30, 40)])

    def test_no_y_flip(self):
        # Même repère que le plateau de LSP : Y vers le haut, comme le DXF.
        _text, drawing = self.read(join=False)
        xmin, ymin, xmax, ymax = drawing.bounds()
        self.assertAlmostEqual(ymin, 0)
        self.assertAlmostEqual(ymax, 60, places=2)   # haut du cercle : 50 + 10

    def test_circle_is_flattened_within_tolerance(self):
        _text, drawing = self.read(join=False)
        circle_path = next(p for p in drawing.paths if p.closed and len(p.points) > 8)
        for x, y in circle_path.points:
            self.assertAlmostEqual(math.hypot(x - 50, y - 50), 10, delta=0.011)

    def test_open_path_stays_open(self):
        _text, drawing = self.read(join=False)
        trait = next(p for p in drawing.paths if len(p.points) == 2)
        self.assertFalse(trait.closed)
        self.assertEqual(trait.points, [(0, 0), (5, 0)])

    def test_layers_are_named_in_ascii(self):
        text, drawing = self.read()
        self.assertEqual(set(drawing.layers), {"Gravure", "Decoupe"})
        text.encode("ascii")   # R12 : rien de non ASCII dans le fichier

    def test_header_is_r12_in_millimetres(self):
        text, _drawing = self.read()
        self.assertIn("AC1009", text)
        self.assertTrue(text.rstrip().endswith("EOF"))
        self.assertIn("$INSUNITS\n 70\n4\n".replace(" 70", "70"), text)

    def test_layer_names_are_unique_and_valid(self):
        layers = [ex.ExportLayer(n) for n in ("Découpe", "Decoupe", "0", "", "a/b:c", "x" * 50, "x" * 50)]
        names = ex.dxf_layer_names(layers)
        self.assertEqual(len({n.upper() for n in names}), len(names))
        for name in names:
            self.assertTrue(0 < len(name) <= ex.DXF_NAME_MAX)
            self.assertNotIn(name, ("0",))
            self.assertFalse(set('<>/\\":;?*|=`,') & set(name))

    def test_aci_color_is_nearest(self):
        self.assertEqual(ex.aci_color("#ff3b30"), 1)    # rouge
        self.assertEqual(ex.aci_color("#34c759"), 3)    # vert
        self.assertEqual(ex.aci_color("#0a84ff"), 5)    # bleu
        self.assertEqual(ex.aci_color("#101010"), 7)    # sombre

    def test_degenerate_subpaths_are_skipped(self):
        layer = ex.ExportLayer("x", shapes=[[[("M", 1, 1)], [("M", 2, 2), ("L", 2, 2)], rect(0, 0, 4, 4)]])
        _text, drawing = self.read([layer])
        self.assertEqual(len([p for p in drawing.paths if len(p.points) >= 3]), 1)

    def test_empty_drawing_is_still_a_valid_file(self):
        drawing = dxf.parse_dxf_text(ex.dxf_text([], 100, 200))
        self.assertEqual(drawing.paths, [])


class GeometryTests(unittest.TestCase):
    def test_flatness_controls_the_step_count(self):
        coarse = ex.flatten(circle(0, 0, 10), flatness=0.5)
        fine = ex.flatten(circle(0, 0, 10), flatness=0.001)
        self.assertLess(len(coarse), len(fine))
        self.assertLessEqual(len(fine), 4 * ex.MAX_CURVE_STEPS + 1)

    def test_bounds(self):
        self.assertIsNone(ex.bounds([]))
        xmin, ymin, xmax, ymax = ex.bounds(sample_layers())
        self.assertEqual((xmin, ymin), (0, 0))
        self.assertAlmostEqual(xmax, 60, places=2)

    def test_number_format(self):
        self.assertEqual(ex._num(-0.00001), "0")
        self.assertEqual(ex._num(12.5), "12.5")
        self.assertEqual(ex._num(3.0), "3")


if __name__ == "__main__":
    unittest.main()
