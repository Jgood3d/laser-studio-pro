"""Modèle de la bibliothèque : arbre de vie à prénoms (maison/arbre-de-vie-prenoms). Bibliothèque standard uniquement."""
import math
import os
import re
import sys
import unittest
import xml.etree.ElementTree as ET

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))

from laser_studio_plugins.tools.library import arbre_de_vie as tree   # noqa: E402

SVG = "{http://www.w3.org/2000/svg}"


def build(count, mode, shape):
    return tree.arbre_de_vie_personnalisable({"count": count, "mode": mode, "shape": shape})


def _polygon(d):
    nums = [float(v) for v in re.findall(r"-?\d+\.?\d*", d)]
    return list(zip(nums[0::2], nums[1::2]))


def _area(points):
    return 0.5 * sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]))


def _inside(point, polygon):
    x, y = point
    hit = False
    for (x0, y0), (x1, y1) in zip(polygon, polygon[1:] + polygon[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            hit = not hit
    return hit


def _paths(svg):
    return {el.get("id"): _polygon(el.get("d")) for el in ET.fromstring(svg).iter(SVG + "path")}


def _names(svg):
    return [(el.get("id"), el.get("{http://www.inkscape.org/namespaces/inkscape}label"),
             float(el.get("x")), float(el.get("y"))) for el in ET.fromstring(svg).iter(SVG + "text")]


class TreeOfLifeTests(unittest.TestCase):
    def test_every_setting_gives_one_editable_text_per_name(self):
        for shape in (0, 1):
            for mode in (0, 1):
                for count in range(1, tree.MAX_NAMES + 1):
                    with self.subTest(shape=shape, mode=mode, count=count):
                        names = _names(build(count, mode, shape))
                        self.assertEqual([n[1] for n in names], [f"Prénom {k}" for k in range(1, count + 1)])

    def test_the_count_is_bounded(self):
        self.assertEqual(len(_names(build(0, 0, 0))), 1)
        self.assertEqual(len(_names(build(99, 0, 1))), tree.MAX_NAMES)

    def test_default_values_give_the_shipped_drawing(self):
        self.assertEqual(tree.arbre_de_vie_personnalisable(tree.ARBRE_DEFAULTS), build(5, 0, 0))

    def test_built_in_tags_leave_no_opening_under_a_name_and_keep_the_cut_closed(self):
        """Mode intégré : aucun ajour ne passe sous le centre d'un prénom ; tout ajour reste un contour fermé non nul."""
        for shape in (0, 1):
            svg = build(tree.MAX_NAMES, 0, shape)
            paths = _paths(svg)
            for _id, _label, x, y in _names(svg):
                centre = (x, y - 0.3 * tree.NAME_SIZE_MM[shape])
                for name, pts in paths.items():
                    self.assertFalse(_inside(centre, pts), (shape, name, centre))
            for name, pts in paths.items():
                self.assertGreaterEqual(len(pts), 3, name)
                self.assertGreater(abs(_area(pts)), 1.0, name)

    def test_built_in_tags_stay_inside_the_ring_and_apart(self):
        for shape in (0, 1):
            centres = [tuple(v / 100.0 for v in slot["c"]) for slot in tree.SLOTS[shape]]
            for cx, cy in centres:
                for x, y in tree.tag_points(shape, cx, cy):
                    self.assertLess(math.hypot(x - 95, y - 95), 89.0)
            for i, a in enumerate(centres):
                for b in centres[i + 1:]:
                    self.assertGreater(math.hypot(a[0] - b[0], a[1] - b[1]), 12.0)

    def test_built_in_tags_touch_different_openings(self):
        for shape in (0, 1):
            seen = set()
            for slot in tree.SLOTS[shape]:
                touched = set(slot["voids"])
                self.assertFalse(seen & touched)
                seen |= touched

    def test_loose_tags_leave_the_tree_untouched_and_sit_below_it(self):
        svg = build(7, 1, 0)
        paths = _paths(svg)
        self.assertEqual(len([k for k in paths if k.startswith("ajour")]), len(tree.VOIDS))
        tags = {k: v for k, v in paths.items() if k.startswith("cartouche")}
        self.assertEqual(len(tags), 7)
        for pts in tags.values():
            self.assertGreaterEqual(min(y for _x, y in pts), tree.TREE_SIZE_MM)
            self.assertGreaterEqual(min(x for x, _y in pts), 0.0)
            self.assertLessEqual(max(x for x, _y in pts), tree.TREE_SIZE_MM)
        for _id, _label, x, y in _names(svg):
            self.assertTrue(any(_inside((x, y - 0.3 * tree.NAME_SIZE_MM[0]), pts) for pts in tags.values()))

    def test_sheet_size_matches_the_viewbox(self):
        for mode in (0, 1):
            root = ET.fromstring(build(10, mode, 1))
            w, h = [float(v) for v in root.get("viewBox").split()[2:]]
            self.assertAlmostEqual(float(root.get("width").removesuffix("mm")), w, places=2)
            self.assertAlmostEqual(float(root.get("height").removesuffix("mm")), h, places=2)


if __name__ == "__main__":
    unittest.main()
