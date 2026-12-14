"""Contrôles avant lancement (gcode/preflight.py, sans Qt)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from laser_studio.gcode import preflight as pf


def _square(x, y, size):
    return [(x, y), (x + size, y), (x + size, y + size), (x, y + size), (x, y)]


class BedTests(unittest.TestCase):
    def test_extent(self):
        self.assertIsNone(pf.segments_extent([]))
        self.assertEqual(pf.segments_extent([(0, 5, 10, 2), (3, 8, -1, 4)]), (-1, 2, 10, 8))

    def test_inside_the_bed(self):
        self.assertEqual(pf.outside_bed((0, 0, 300, 200), 300, 200), {})
        self.assertEqual(pf.outside_bed((0.0, 0.0, 300.02, 200.0), 300, 200), {})      # arrondis tolérés
        self.assertEqual(pf.outside_bed(None, 300, 200), {})

    def test_sides_that_overshoot(self):
        over = pf.outside_bed((-3.2, 10, 120, 201), 300, 200)
        self.assertEqual(sorted(over), ["left", "top"])
        self.assertAlmostEqual(over["left"], 3.2)
        self.assertAlmostEqual(over["top"], 1.0)


class InnerContourTests(unittest.TestCase):
    def test_small_hole_inside_a_plate(self):
        plate = _square(0, 0, 100)
        hole = _square(40, 40, 5)
        self.assertEqual(pf.small_inner_contours([plate, hole]), [1])

    def test_big_hole_small_outer_and_separate_pieces_are_fine(self):
        plate = _square(0, 0, 100)
        self.assertEqual(pf.small_inner_contours([plate, _square(10, 10, 50)]), [])         # trop grand
        self.assertEqual(pf.small_inner_contours([_square(0, 0, 5), _square(50, 50, 5)]), [])  # pas à l'intérieur
        self.assertEqual(pf.small_inner_contours([plate]), [])
        self.assertEqual(pf.small_inner_contours([plate, [(40, 40), (45, 45), (48, 41)]]), [])  # tracé ouvert

    def test_hole_in_a_hole_of_a_ring(self):
        ring = _square(0, 0, 100)
        gap = _square(10, 10, 80)                                                          # intérieur de l'anneau
        island = _square(48, 48, 4)
        self.assertEqual(pf.small_inner_contours([ring, gap, island]), [2])


if __name__ == "__main__":
    unittest.main()
