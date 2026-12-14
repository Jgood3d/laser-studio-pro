"""Retouches de tracés (vector/path_edit.py) : ajuster, prolonger, congé, chanfrein ; et « Diviser »
(vector/boolean_ops.divide)."""
import math
import os
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))

from laser_studio.vector import path_edit  # noqa: E402
from laser_studio.vector.bezier_nodes import Node, Subpath, point_at  # noqa: E402


def square(size=10.0):
    return Subpath([Node(0, 0), Node(size, 0), Node(size, size), Node(0, size)], closed=True)


def points(sub):
    return [(round(n.x, 6), round(n.y, 6)) for n in sub.nodes]


class TrimTests(unittest.TestCase):
    def test_a_closed_outline_loses_the_piece_between_two_crossings(self):
        sub = square()
        cuts = path_edit.crossings(sub, [[(5, -5), (5, 15)]])        # une droite verticale le traverse
        self.assertEqual(len(cuts), 2)
        rest = path_edit.trim(sub, 0.2, cuts)                      # clic sur le bas, à gauche
        self.assertEqual(points(rest[0]), [(5, 0), (10, 0), (10, 10), (5, 10)])
        self.assertFalse(rest[0].closed)

    def test_an_open_line_keeps_both_ends_and_a_lonely_line_goes(self):
        line = Subpath([Node(0, 0), Node(10, 0)])
        cuts = path_edit.crossings(line, [[(3, -1), (3, 1)], [(7, -1), (7, 1)]])
        rest = path_edit.trim(line, 0.5, cuts)                     # milieu : entre 3 et 7
        self.assertEqual([points(p) for p in rest], [[(0, 0), (3, 0)], [(7, 0), (10, 0)]])
        self.assertEqual(path_edit.trim(line, 0.5, []), [])        # aucun croisement : tout part

    def test_a_curve_stays_a_curve(self):
        arc = Subpath([Node(0, 0, handle_out=(0, 5)), Node(10, 0, handle_in=(10, 5))])
        cuts = path_edit.crossings(arc, [[(5, -1), (5, 10)]])
        rest = path_edit.trim(arc, 0.9, cuts)
        self.assertEqual(len(rest), 1)
        self.assertIsNotNone(rest[0].nodes[0].handle_out)          # la moitié gauche, encore courbe
        self.assertAlmostEqual(rest[0].nodes[-1].x, 5.0, places=3)


class ExtendTests(unittest.TestCase):
    def test_a_line_reaches_the_next_outline(self):
        line = Subpath([Node(2, 5), Node(4, 5)])
        longer = path_edit.extend(line, True, [path_edit.polyline(square())])
        self.assertEqual(points(longer), [(2, 5), (10, 5)])
        self.assertIsNone(path_edit.extend(line, True, []))        # rien dans cette direction


class CornerTests(unittest.TestCase):
    def test_fillet_is_tangent_and_at_the_radius(self):
        rounded = path_edit.fillet(square(), 1, 2.0)
        self.assertEqual(len(rounded.nodes), 5)
        segment = rounded.segment(1)
        mid = point_at(segment, 0.5)
        self.assertAlmostEqual(math.hypot(mid[0] - 8, mid[1] - 2), 2.0, places=2)   # centre (8, 2)
        self.assertIsNone(path_edit.fillet(square(), 1, 20.0))     # rayon plus long qu'un côté

    def test_chamfer_and_every_corner(self):
        cut = path_edit.chamfer(square(), 0, 1.0)
        self.assertIn((1, 0), points(cut))
        self.assertIn((0, 1), points(cut))
        self.assertEqual(len(path_edit.corners_applied(square(), path_edit.chamfer, 1.0).nodes), 8)
        line = Subpath([Node(0, 0), Node(10, 0)])
        self.assertIsNone(path_edit.corners_applied(line, path_edit.fillet, 1.0))


try:
    from PyQt6.QtGui import QPainterPath
    from laser_studio.vector import boolean_ops
except ImportError:  # PyQt6 manquant
    boolean_ops = None


@unittest.skipIf(boolean_ops is None, "PyQt6 non importable ici")
class DivideTests(unittest.TestCase):
    def test_two_overlapping_squares_make_three_regions(self):
        a, b = QPainterPath(), QPainterPath()
        a.addRect(0, 0, 10, 10)
        b.addRect(5, 5, 10, 10)
        regions = boolean_ops.divide([a, b])
        areas = sorted(round(r.boundingRect().width() * r.boundingRect().height()) for r in regions)
        self.assertEqual(len(regions), 3)
        self.assertEqual(areas, [25, 100, 100])                    # le carré commun, et deux « L » (boîtes)


if __name__ == "__main__":
    unittest.main()


class ManualTabsTests(unittest.TestCase):
    def test_tabs_placed_by_hand_split_the_outline(self):
        from laser_studio.vector import tabs
        ring = [(0, 0), (10, 0), (10, 10), (0, 10), (0, 0)]
        centres = tabs.manual_centres(ring, [(5, 0.3), (10.2, 5), (50, 50)])   # le dernier est loin : ignoré
        self.assertEqual([round(c, 3) for c in centres], [5.0, 15.0])
        runs = tabs.cut_runs_at(ring, centres, 2.0)
        self.assertEqual(len(runs), 2)
        self.assertEqual(runs[0][0], (6.0, 0.0))                   # après le premier pont
        self.assertAlmostEqual(sum(math.dist(a, b) for run in runs for a, b in zip(run, run[1:])), 36.0)
        self.assertEqual(tabs.cut_runs_at(ring, [], 2.0), [ring])
