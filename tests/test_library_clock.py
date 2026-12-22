"""Modèle de la bibliothèque : horloge personnalisable (maison/horloge-personnalisable)."""
import math
import os
import re
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
CLOCK = os.path.join(REPO, "src", "laser_studio", "resources", "library", "maison",
                     "horloge-personnalisable", "horloge-personnalisable.svg")
FEET = "Pieds (épaisseur du contreplaqué)"
MARKS = "Repères des heures"
INNER = "Décor intérieur"

try:
    from PyQt6.QtWidgets import QApplication
    from laser_studio.ui.fonts import load_bundled_fonts
    from laser_studio.vector.svg_import import find_image_slots, find_texts, find_variant_groups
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


def clock_item():
    from laser_studio_plugins.tools.library.catalog import library_roots, load_catalog
    return next(i for category in load_catalog(library_roots(), "fr") for i in category.items
                if i.key.endswith("horloge-personnalisable"))


def extent(objects):
    """(largeur, hauteur) de l'ensemble des objets, d'après leurs rectangles englobants."""
    rects = [obj.world_path().boundingRect() for obj in objects]
    return (max(r.right() for r in rects) - min(r.left() for r in rects),
            max(r.bottom() for r in rects) - min(r.top() for r in rects))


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
        self.assertEqual(set(groups), {"Forme", "Accroche murale", FEET, MARKS, "Décor", INNER})
        self.assertEqual(groups[INNER].default, "Aucun")
        self.assertEqual([label for label, _ in groups[INNER].options], ["Aucun", "Filet simple", "Double filet"])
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

    def test_diameter_and_hole_are_parameters_of_the_sheet(self):
        from laser_studio_plugins.tools.library import parametric
        item = clock_item()
        self.assertEqual(item.builder, "horloge-personnalisable")
        self.assertEqual([(p.key, p.default, p.minimum, p.maximum, p.step) for p in item.parameters],
                         [("diameter", 250.0, 200.0, 250.0, 10.0), ("hole", 8.0, 4.0, 20.0, 0.1)])
        self.assertEqual(item.parameters[0].choices, self.sizes())
        self.assertEqual(parametric.svg_path(item, {"hole": 8.0}), item.svg_path)   # par défaut : le fichier du modèle
        self.assertEqual(parametric.svg_path(item, {"hole": 8.0, "diameter": 250.0}), item.svg_path)

    @staticmethod
    def sizes():
        from laser_studio_plugins.tools.library import horloge
        return horloge.DIAMETERS_MM

    def test_inner_decor_adds_one_or_two_circles_between_the_image_and_the_marks(self):
        none = len(self.load("engrave"))
        self.assertEqual(len(self.load("engrave", **{INNER: "Filet simple"})) - none, 1)
        self.assertEqual(len(self.load("engrave", **{INNER: "Double filet"})) - none, 2)
        # il s'ajoute au décor extérieur, il ne le remplace pas
        both = len(self.load("engrave", Décor="Double filet", **{INNER: "Double filet"}))
        self.assertEqual(both - none, 4)

    def test_each_dial_size_has_its_own_disc_image_zone_sheet_and_hanging_hole(self):
        from laser_studio_plugins.tools.library import parametric
        item = clock_item()
        zone = {}
        for diameter in (250.0, 220.0, 200.0):
            path = parametric.svg_path(item, {"hole": 8.0, "diameter": diameter})
            keys = {g.label: g.key for g in find_variant_groups(path)}

            def load(role, path=path, keys=keys, **choices):
                variants = {keys[name]: value for name, value in choices.items()}
                found = leaves(import_library_svg(path, lambda r: r, 250.0, variants=variants))
                return [obj for obj in found if str(obj.layer_id) == role]

            width, height = extent(load("cut"))
            self.assertAlmostEqual(width, diameter, delta=0.3)
            self.assertAlmostEqual(height, diameter, delta=0.3)
            zone[diameter] = find_image_slots(path)[0].path.boundingRect().width()
            plain = load("cut")
            hung = load("cut", **{"Accroche murale": "Oui (trou Ø5 mm)"})
            self.assertEqual(len(hung) - len(plain), 1)                              # le trou d'accroche
            hole = min(hung, key=lambda o: o.world_path().boundingRect().width())
            self.assertAlmostEqual(hole.world_path().boundingRect().width(), 5.0, delta=0.01)
            feet = load("cut", **{FEET: "3 mm"})
            self.assertAlmostEqual(extent(feet)[0], diameter + 12.0 + 110.0, delta=0.3)      # pieds à droite du cadran
        self.assertEqual(zone, {250.0: 150.0, 220.0: 140.0, 200.0: 130.0})
        # l'image rapetisse moins que le cadran : 130/150 = 87 % pour 200/250 = 80 %
        self.assertGreater(zone[200.0] / zone[250.0], 200.0 / 250.0)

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


class ClockGeometry(unittest.TestCase):
    """Rayons du cadran : image, décor intérieur, chiffres et décor extérieur restent à distance (sans Qt)."""

    def setUp(self):
        from laser_studio_plugins.tools.library import horloge
        self.horloge = horloge

    def radii(self, diameter):
        h = self.horloge
        center = diameter / 2
        out = {}
        for style, paths in zip(("arabes", "romains"), h._numerals_for(diameter)):
            numbers = [float(t) for d in paths for t in h._TOKEN.findall(d) if t not in "MLCZ"]
            r = [math.hypot(x - center, y - center) for x, y in zip(numbers[0::2], numbers[1::2])]
            out[style] = (min(r), max(r))
        return out

    def test_numerals_sit_between_the_inner_decor_and_the_outer_decor_for_both_sizes(self):
        h = self.horloge
        for diameter in (250.0, 220.0, 200.0):
            photo = h._LAYOUTS[diameter][0]
            middle = photo + h.INNER_GAP_MM / 2
            inner_double = (middle - h._DOUBLE_GAP_MM / 2, middle + h._DOUBLE_GAP_MM / 2)
            outer_inner_line = diameter / 2 - 11.5 - 0.9                  # trait intérieur du double filet extérieur
            for style, (low, high) in self.radii(diameter).items():
                msg = f"{style} {diameter:g} mm"
                self.assertGreaterEqual(inner_double[0] - photo, 1.2, msg)         # filets intérieurs / image
                self.assertGreaterEqual(low - inner_double[1], 1.2, msg)           # filets intérieurs / chiffres
                self.assertGreaterEqual(outer_inner_line - high, 2.0, msg)         # chiffres / décor extérieur

    def test_numerals_are_kept_as_drawn_apart_from_the_250_mm_shift(self):
        h = self.horloge
        before = [h._box(d) for d in h._ARABIC]
        after = [h._box(d) for d in h._numerals_for(250.0)[0]]
        for hour, (old, new) in enumerate(zip(before, after), 1):
            self.assertAlmostEqual(old[2] - old[0], new[2] - new[0], delta=0.01)   # même taille
            self.assertAlmostEqual(old[3] - old[1], new[3] - new[1], delta=0.01)
            angle = math.radians(30 * hour)
            move = (((new[0] + new[2]) - (old[0] + old[2])) * math.sin(angle)
                    - ((new[1] + new[3]) - (old[1] + old[3])) * math.cos(angle)) / 2
            self.assertAlmostEqual(move, 3.0, delta=0.01)                           # repoussés de 3 mm vers l'extérieur

    def test_default_values_and_odd_sizes(self):
        from laser_studio_plugins.tools.library import horloge as h
        self.assertEqual(h.horloge_personnalisable({"hole": 8.0}),
                         h.horloge_personnalisable({"hole": 8.0, "diameter": 250.0}))
        self.assertEqual(h.horloge_personnalisable({"hole": 8.0, "diameter": 210.0}),
                         h.horloge_personnalisable({"hole": 8.0, "diameter": 200.0}))     # la taille la plus proche
        svg = h.horloge_personnalisable({"hole": 8.0, "diameter": 200.0})
        self.assertIn('viewBox="0 0 322 200"', svg)
        self.assertIsNotNone(re.search(r'id="zone_image"[^>]*cx="100" cy="100" r="65"', svg))


if __name__ == "__main__":
    unittest.main()
