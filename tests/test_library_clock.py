"""Modèle de la bibliothèque : horloge personnalisable (maison/horloge-personnalisable)."""
import math
import os
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
CLOCK = os.path.join(REPO, "src", "laser_studio", "resources", "library", "maison",
                     "horloge-personnalisable", "horloge-personnalisable.svg")
FEET = "Pieds (épaisseur du contreplaqué)"
MARKS = "Repères des heures"

try:
    from PyQt6.QtWidgets import QApplication
    from laser_studio.ui.fonts import load_bundled_fonts
    from laser_studio.vector.svg_import import find_texts, find_variant_groups
    from laser_studio.vector.svg_tree_import import import_library_svg
except ImportError:  # PyQt6 manquant
    import_library_svg = None


def leaves(objects):
    for obj in objects:
        children = getattr(obj, "children", None)
        if children:
            yield from leaves(children)
        else:
            yield obj


def points(objects):
    return [p for obj in objects for polygon in obj.world_path().toSubpathPolygons() for p in polygon]


@unittest.skipIf(import_library_svg is None, "PyQt6 manquant")
class BundledClock(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        load_bundled_fonts()
        cls.keys = {group.label: group.key for group in find_variant_groups(CLOCK)}

    def load(self, role, **choices):
        variants = {self.keys[name]: value for name, value in choices.items()}
        objects = leaves(import_library_svg(CLOCK, lambda r: r, 250.0, variants=variants))
        return [obj for obj in objects if str(obj.layer_id) == role]

    @staticmethod
    def size(objects):
        pts = points(objects)
        return (max(p.x() for p in pts) - min(p.x() for p in pts),
                max(p.y() for p in pts) - min(p.y() for p in pts))

    def test_choices_and_texts(self):
        groups = {g.label: g for g in find_variant_groups(CLOCK)}
        self.assertEqual(set(groups), {"Forme", "Accroche murale", FEET, MARKS, "Décor"})
        self.assertEqual(groups["Forme"].default, "Rond")
        self.assertEqual(groups[FEET].default, "Sans pieds")
        self.assertEqual(len(groups[FEET].options), 1 + 33)          # 2,8 à 6 mm par pas de 0,1 mm
        self.assertEqual({t.label for t in find_texts(CLOCK)}, {"Prénom", "Date ou message"})

    def test_default_is_a_250_mm_disc_with_its_hole_and_twelve_marks(self):
        cut = self.load("cut")
        width, height = self.size(cut)
        self.assertAlmostEqual(width, 250.0, delta=0.3)
        self.assertAlmostEqual(height, 250.0, delta=0.3)
        self.assertEqual(len(cut), 2)                                 # contour + trou du mécanisme
        self.assertGreaterEqual(len(self.load("engrave")), 12)

    def test_shapes_keep_the_250_mm_size(self):
        for shape in ("Carré arrondi", "Octogone"):
            width, height = self.size(self.load("cut", Forme=shape))
            self.assertAlmostEqual(width, 250.0, delta=0.3, msg=shape)
            self.assertAlmostEqual(height, 250.0, delta=0.3, msg=shape)

    def test_numerals_stay_inside_the_decor_ring(self):
        for style in ("Chiffres arabes", "Chiffres romains"):
            engrave = self.load("engrave", **{MARKS: style})
            # le centre du cadran est en (125, 125) dans le dessin ; les textes sont dans la moitié basse
            corners = []
            for obj in engrave:
                if hasattr(obj, "text"):                              # les textes gravés ne sont pas des repères
                    continue
                rect = obj.world_path().boundingRect()
                corners += [(rect.left(), rect.top()), (rect.right(), rect.top()),
                            (rect.left(), rect.bottom()), (rect.right(), rect.bottom())]
            radius = max(math.hypot(x - 125.0, y - 125.0) for x, y in corners)
            self.assertLess(radius, 112.0, style)

    def test_hole_diameter_is_a_parameter_of_the_sheet(self):
        from laser_studio_plugins.tools.library import builders, parametric
        from laser_studio_plugins.tools.library.catalog import library_roots, load_catalog
        item = next(i for category in load_catalog(library_roots(), "fr") for i in category.items
                    if i.key.endswith("horloge-personnalisable"))
        self.assertEqual(item.builder, "horloge-personnalisable")
        self.assertEqual([(p.key, p.default, p.minimum, p.maximum) for p in item.parameters],
                         [("hole", 8.0, 4.0, 20.0)])
        self.assertEqual(parametric.svg_path(item, {"hole": 8.0}), item.svg_path)   # par défaut : le fichier du modèle
        for diameter in (4.0, 8.2, 12.0, 20.0):
            path = parametric.svg_path(item, {"hole": diameter})
            cuts = (o for o in leaves(import_library_svg(path, lambda role: role, 250.0)) if str(o.layer_id) == "cut")
            hole = min(cuts, key=lambda o: o.world_path().boundingRect().width())
            self.assertAlmostEqual(hole.world_path().boundingRect().width(), diameter, delta=0.01)
        # les options et la zone image sont celles du dessin par défaut
        self.assertEqual({g.label for g in find_variant_groups(parametric.svg_path(item, {"hole": 10.0}))},
                         {g.label for g in find_variant_groups(item.svg_path)})
        with open(item.svg_path, encoding="utf-8") as handle:
            shipped = handle.read()
        self.assertEqual(builders.BUILDERS[item.builder](builders.DEFAULTS[item.builder]), shipped)

    def test_feet_slots_follow_the_thickness(self):
        self.assertEqual(len(self.load("cut", **{FEET: "Sans pieds"})), 2)
        for thickness, expected in (("2,8 mm", 2.7), ("3,6 mm", 3.5), ("6 mm", 5.9)):
            cut = self.load("cut", **{FEET: thickness})
            self.assertEqual(len(cut), 4, thickness)                 # contour, trou, 2 pieds
            feet = [o for o in cut if o.world_path().boundingRect().width() < 120]
            feet = [o for o in feet if o.world_path().boundingRect().width() > 100]
            self.assertEqual(len(feet), 2, thickness)
            for foot in feet:
                xs = sorted({round(p.x(), 3) for p in points([foot])})
                self.assertEqual(len(xs), 4, thickness)               # deux bords, deux côtés de la fente
                self.assertAlmostEqual(xs[2] - xs[1], expected, places=3, msg=thickness)


if __name__ == "__main__":
    unittest.main()
