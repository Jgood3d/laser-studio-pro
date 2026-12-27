"""Contrôle de la géométrie objet par objet (vector/geometry_check.py) et tracé suivi par le laser pour la vue
laser (gcode/vector.contour_preview)."""
import unittest

import support  # noqa: F401

from laser_studio.gcode.vector import contour_preview  # noqa: E402
from laser_studio.models.layer_modes import MODE_CUT, MODE_FILL  # noqa: E402
from laser_studio.vector.geometry_check import object_issues  # noqa: E402


def square(x, y, size, mode=MODE_CUT):
    points = [(x, y), (x + size, y), (x + size, y + size), (x, y + size), (x, y)]
    return {"mode": mode, "polylines": [points], "box": (x, y, x + size, y + size)}


class ObjectIssuesTests(unittest.TestCase):
    def test_each_problem_names_its_object(self):
        entries = [square(10, 10, 20), square(20, 20, 20),             # cross each other
                   square(100, 100, 10), square(100, 100, 10),         # the second is a duplicate
                   square(290, 10, 20),                                # goes beyond the plate
                   {"mode": MODE_FILL, "polylines": [[(0, 0), (5, 5)]], "box": (0, 0, 5, 5)},   # line to fill
                   square(40, 10, 10), square(50, 10, 10)]             # touching: not a crossing
        self.assertEqual(object_issues(entries, 300, 200),
                         [(0, "crossing"), (1, "crossing"), (3, "duplicate"), (4, "outside"), (5, "open_fill")])

    def test_nothing_to_say(self):
        self.assertEqual(object_issues([square(10, 10, 20)], 300, 200), [])


class ContourPreviewTests(unittest.TestCase):
    def test_inner_first_kerf_and_tabs_like_the_gcode(self):
        outer = [(0, 0), (40, 0), (40, 40), (0, 40), (0, 0)]
        inner = [(10, 10), (20, 10), (20, 20), (10, 20), (10, 10)]
        layer = {"name": "Découpe", "mode": MODE_CUT, "tabs": True, "tab_count": 2, "tab_width": 2.0,
                 "kerf": True, "kerf_width": 1.0}
        data = {"cut": {"layer": layer, "polygons": [outer, inner]}}
        (got_layer, paths), = contour_preview(data, safe_cut_order=True)
        self.assertIs(got_layer, layer)
        xs = [x for x, _y in paths[0]]
        self.assertAlmostEqual(min(xs), 10.5, places=3)               # the hole first, kerf inwards
        self.assertEqual(len(paths), 3)                               # the outer outline: 2 runs (tabs)
        self.assertAlmostEqual(min(x for path in paths[1:] for x, _y in path), -0.5, places=3)
        fill = {"fill": {"layer": {"name": "G", "mode": MODE_FILL}, "polygons": [outer]}}
        self.assertEqual(contour_preview(fill), [])                   # a fill has no followed outline


if __name__ == "__main__":
    unittest.main()
