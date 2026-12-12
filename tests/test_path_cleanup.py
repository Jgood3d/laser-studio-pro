"""Nettoyage d'un tracé (vector/path_cleanup.py), sans Qt : simplifier, lisser, inverser, point de départ,
fermer les trous."""
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from laser_studio.vector import path_cleanup  # noqa: E402
from laser_studio.vector.bezier_nodes import Node, Subpath  # noqa: E402


def circle(n=60, r=10.0):
    return Subpath([Node(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n)) for k in range(n)], True)


def points(sub):
    return [(round(n.x, 6), round(n.y, 6)) for n in sub.nodes]


class SimplifyTests(unittest.TestCase):
    def test_a_dense_circle_keeps_few_nodes_within_tolerance(self):
        result = path_cleanup.simplify(circle(), 0.5)
        self.assertTrue(result.closed)
        self.assertLess(len(result.nodes), 20)
        self.assertTrue(all(abs(math.hypot(n.x, n.y) - 10.0) < 1e-6 for n in result.nodes))

    def test_straight_drawing_stays_straight_and_keeps_its_corners(self):
        zigzag = Subpath([Node(0, 0), Node(5, 0.01), Node(10, 0), Node(10, 10)])
        result = path_cleanup.simplify(zigzag, 0.1)
        self.assertEqual(points(result), [(0, 0), (10, 0), (10, 10)])
        self.assertTrue(all(n.handle_in is None and n.handle_out is None for n in result.nodes))

    def test_the_original_is_not_changed(self):
        original = circle()
        path_cleanup.simplify(original, 0.5)
        self.assertEqual(len(original.nodes), 60)


class SmoothReverseStartTests(unittest.TestCase):
    def test_smoothing_puts_handles_on_every_node(self):
        result = path_cleanup.smooth(Subpath([Node(0, 0), Node(10, 10), Node(20, 0)]))
        self.assertIsNotNone(result.nodes[1].handle_in)
        self.assertIsNotNone(result.nodes[1].handle_out)

    def test_reverse_keeps_the_start_of_a_closed_outline(self):
        square = Subpath([Node(0, 0), Node(10, 0), Node(10, 10), Node(0, 10)], True)
        self.assertEqual(points(path_cleanup.reverse(square)), [(0, 0), (0, 10), (10, 10), (10, 0)])
        line = Subpath([Node(0, 0, None, (3, 0)), Node(10, 0, (7, 0), None)])
        back = path_cleanup.reverse(line)
        self.assertEqual(points(back), [(10, 0), (0, 0)])
        self.assertEqual((back.nodes[0].handle_out, back.nodes[1].handle_in), ((7, 0), (3, 0)))

    def test_start_point_rotates_a_closed_outline_only(self):
        square = Subpath([Node(0, 0), Node(10, 0), Node(10, 10), Node(0, 10)], True)
        self.assertEqual(points(path_cleanup.set_start(square, 2))[0], (10, 10))
        line = Subpath([Node(0, 0), Node(10, 0)])
        self.assertEqual(points(path_cleanup.set_start(line, 1)), [(0, 0), (10, 0)])


class CloseGapsTests(unittest.TestCase):
    def test_three_loose_lines_become_a_closed_triangle(self):
        lines = [Subpath([Node(0, 0), Node(10, 0)]), Subpath([Node(10.2, 0), Node(10, 10)]),
                 Subpath([Node(0, 0.1), Node(10, 10)])]               # dernier trait dans l'autre sens
        result, fixed = path_cleanup.close_gaps(lines, 0.5)
        self.assertEqual(fixed, 3)
        self.assertEqual(len(result), 1)
        self.assertTrue(result[0].closed)
        self.assertEqual(len(result[0].nodes), 3)

    def test_far_ends_stay_open(self):
        lines = [Subpath([Node(0, 0), Node(10, 0)]), Subpath([Node(12, 0), Node(20, 0)])]
        result, fixed = path_cleanup.close_gaps(lines, 0.5)
        self.assertEqual((fixed, len(result)), (0, 2))


if __name__ == "__main__":
    unittest.main()
