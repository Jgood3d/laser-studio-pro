"""Prénom soudé d'un modèle de la bibliothèque (vector/library_weld.py) : un texte bleu reste de la matière dans
les ouvertures qu'il recouvre. Boule « prénom découpé » du dossier noel."""
import os
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
BALL = os.path.join(REPO, "src", "laser_studio", "resources", "library", "noel", "boule-de-noel-prenom-decoupe",
                    "boule-de-noel-prenom-decoupe.svg")

try:
    from PyQt6.QtWidgets import QApplication
    from laser_studio.ui.fonts import load_bundled_fonts
    from laser_studio.vector.order import nesting_depths, polygon_area
    from laser_studio.vector.svg_import import find_texts
    from laser_studio.vector.svg_tree_import import import_library_svg, is_weld_color
except ImportError:  # PyQt6 manquant
    import_library_svg = None

HEAD = ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" '
        'width="100mm" height="50mm" viewBox="0 0 100 50">')
RED = "fill:none;stroke:#ff0000;stroke-width:0.2"
FRAME = (f'<path style="{RED}" d="M0 0 L100 0 L100 50 L0 50 Z"/>'
         f'<path style="{RED}" d="M10 5 L90 5 L90 30 L10 30 Z"/>')


def leaves(objects):
    for obj in objects:
        children = getattr(obj, "children", None)
        if children:
            yield from leaves(children)
        else:
            yield obj


def material_area(objects):
    """Surface de matière des tracés de découpe : contours de profondeur paire moins ceux de profondeur impaire."""
    polygons = [[(p.x(), p.y()) for p in poly] for obj in objects if obj.layer_id == "cut"
                for poly in obj.world_path().toSubpathPolygons()]
    polygons = [p[:-1] if p[0] == p[-1] else p for p in polygons]
    depths = nesting_depths(polygons)
    return sum((-1) ** d * polygon_area(p) for p, d in zip(polygons, depths))


@unittest.skipIf(import_library_svg is None, "PyQt6 non importable ici")
class WeldTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        load_bundled_fonts()

    def model(self, text_y, text="HI"):
        body = (f'<g inkscape:groupmode="layer" inkscape:label="Cut">{FRAME}'
                f'<text x="50" y="{text_y}" style="font-family:Rubik;font-weight:700;font-size:20px;'
                f'text-anchor:middle;fill:#0000ff;stroke:none">{text}</text></g>')
        with tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False, encoding="utf-8") as handle:
            handle.write(HEAD + body + "</svg>")
        self.addCleanup(os.unlink, handle.name)
        return handle.name

    def test_blue_is_the_weld_colour(self):
        self.assertTrue(is_weld_color("#0000ff"))
        self.assertTrue(is_weld_color("blue"))
        for other in ("#ff0000", "#000000", "#00ff00", "#ffffff", "none"):
            self.assertFalse(is_weld_color(other), other)

    def test_name_on_the_edge_of_an_opening_becomes_material(self):
        plain = list(leaves(import_library_svg(self.model(30.6, ""), lambda role: role, 50.0)))
        welded = list(leaves(import_library_svg(self.model(30.6), lambda role: role, 50.0)))
        self.assertEqual({o.layer_id for o in welded}, {"cut"})                # le texte n'est pas importé tel quel
        self.assertTrue(all(o.kind == "svg_path" for o in welded))
        self.assertLess(material_area(plain), material_area(welded))      # l'ouverture a perdu les lettres
        self.assertGreater(material_area(welded) - material_area(plain), 60)

    def test_name_inside_the_material_changes_nothing(self):
        plain = list(leaves(import_library_svg(self.model(48, ""), lambda role: role, 50.0)))
        welded = list(leaves(import_library_svg(self.model(48), lambda role: role, 50.0)))
        self.assertAlmostEqual(material_area(plain), material_area(welded), places=3)

    def test_bundled_ball_has_a_replaceable_name(self):
        (field,) = find_texts(BALL)
        self.assertEqual((field.key, field.text, field.family, field.size_mm),
                         ("Prénom", "Emma", "Dancing Script", 16.0))

    def test_bundled_ball_only_cuts_and_follows_the_name(self):
        areas = {}
        for name in ("Emma", "Joséphine", "i"):
            objects = list(leaves(import_library_svg(BALL, lambda role: role, 95.0, texts={"Prénom": name})))
            self.assertEqual({o.layer_id for o in objects}, {"cut"}, name)
            self.assertEqual(len(objects), 1, name)
            rect = objects[0].world_path().boundingRect()
            self.assertAlmostEqual(rect.width(), 80.1, delta=0.3)
            self.assertAlmostEqual(rect.height(), 94.6, delta=0.3)
            areas[name] = material_area(objects)
        self.assertGreater(areas["Joséphine"], areas["Emma"])                  # plus de lettres, plus de matière
        self.assertGreater(areas["Emma"], areas["i"])

    def bar_model(self, size, text_y=27, attr='data-weld-bar="0.2" data-weld-bar-min="2"'):
        """Cadre percé d'une grande ouverture, prénom bleu posé en bas de l'ouverture (la barre est calculée)."""
        body = (f'<g inkscape:groupmode="layer" inkscape:label="Cut">{FRAME}'
                f'<text x="50" y="{text_y}" {attr} style="font-family:Rubik;font-weight:700;font-size:{size}px;'
                f'text-anchor:middle;fill:#0000ff;stroke:none">HI</text></g>')
        with tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False, encoding="utf-8") as handle:
            handle.write(HEAD + body + "</svg>")
        self.addCleanup(os.unlink, handle.name)
        return handle.name

    def test_calculated_bar_follows_the_text_size(self):
        small = list(leaves(import_library_svg(self.bar_model(8), lambda role: role, 50.0)))
        large = list(leaves(import_library_svg(self.bar_model(16), lambda role: role, 50.0)))
        # Fenêtre 80 x 25 mm : la barre (80 mm de long) est de la matière en plus, proportionnelle à la taille.
        bar_small = material_area(small) - material_area(list(leaves(import_library_svg(
            self.bar_model(8, attr=""), lambda role: role, 50.0))))
        bar_large = material_area(large) - material_area(list(leaves(import_library_svg(
            self.bar_model(16, attr=""), lambda role: role, 50.0))))
        self.assertGreater(bar_small, 80 * 1.9)                     # minimum 2 mm (0,2 x 8 = 1,6 mm)
        self.assertGreater(bar_large, 80 * 3.0)                     # 0,2 x 16 = 3,2 mm
        self.assertGreater(bar_large, bar_small * 1.4)

    def test_calculated_bar_splits_the_opening_and_joins_the_frame(self):
        objects = list(leaves(import_library_svg(self.bar_model(10), lambda role: role, 50.0)))
        polygons = [[(p.x(), p.y()) for p in poly] for obj in objects for poly in obj.world_path().toSubpathPolygons()]
        polygons = [p[:-1] if p[0] == p[-1] else p for p in polygons]
        depths = nesting_depths(polygons)
        openings = [p for p, d in zip(polygons, depths) if d % 2 and polygon_area(p) > 20]
        self.assertGreaterEqual(len(openings), 2)                   # le haut (autour du prénom) et le bas

    def test_bundled_ball_bar_follows_the_name_size(self):
        areas = {}
        for size in (10.0, 16.0, 22.0):
            objects = list(leaves(import_library_svg(BALL, lambda role: role, 95.6, texts={
                "Prénom": {"text": "Emma", "size_mm": size}})))
            self.assertEqual(len(objects), 1, size)
            areas[size] = material_area(objects)
        self.assertLess(areas[10.0], areas[16.0])
        self.assertLess(areas[16.0], areas[22.0])


if __name__ == "__main__":
    unittest.main()
