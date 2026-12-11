"""Réseau circulaire (vector/circular_array.py) et décalage des contours (vector/kerf.offset_contours), sans Qt."""
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from laser_studio.vector import circular_array as ca
from laser_studio.vector.kerf import offset_contours, signed_area


class AnglesTests(unittest.TestCase):
    def test_full_turn_shares_the_circle(self):
        self.assertEqual(ca.copy_angles(4), [90.0, 180.0, 270.0])
        self.assertEqual(ca.copy_angles(8)[-1], 315.0)

    def test_arc_ends_on_the_last_copy(self):
        self.assertEqual(ca.copy_angles(3, 90), [45.0, 90.0])
        self.assertEqual(ca.copy_angles(3, -90), [-45.0, -90.0])

    def test_count_is_clamped(self):
        self.assertEqual(len(ca.copy_angles(1)), 1)
        self.assertEqual(len(ca.copy_angles(100000)), ca.MAX_COPIES - 1)


class GeometryTests(unittest.TestCase):
    def test_center_is_below_the_selection(self):
        self.assertEqual(ca.array_center((10, 10, 30, 20), 25), (20.0, -10.0))
        self.assertEqual(ca.array_center((10, 10, 30, 20), -5), (20.0, 15.0))

    def test_rotation_is_counterclockwise_with_y_up(self):
        x, y = ca.rotate_about((1, 0), (0, 0), 90)
        self.assertAlmostEqual(x, 0.0)
        self.assertAlmostEqual(y, 1.0)

    def test_anchor_rotates_with_the_circle(self):
        x, y = ca.moved_anchor((20, 15), (20, 15), (20, -10), 180)
        self.assertAlmostEqual(x, 20.0)
        self.assertAlmostEqual(y, -35.0)

    def test_anchor_without_rotating_the_copy_is_a_translation(self):
        # Le centre de l'objet va de (20, 15) à (20, -35) : l'ancre suit du même déplacement.
        x, y = ca.moved_anchor((18, 14), (20, 15), (20, -10), 180, rotate_copy=False)
        self.assertAlmostEqual(x, 18.0)
        self.assertAlmostEqual(y, -36.0)


def _square(x, y, size):
    return [(x, y), (x + size, y), (x + size, y + size), (x, y + size), (x, y)]


class OffsetContoursTests(unittest.TestCase):
    def test_outward_and_inward(self):
        out, done, failed = offset_contours([_square(0, 0, 10)], 1.0)
        self.assertEqual((done, failed), (1, 0))
        self.assertAlmostEqual(abs(signed_area(out[0][:-1])), 144.0, places=3)
        inward, done, _failed = offset_contours([_square(0, 0, 10)], -1.0)
        self.assertAlmostEqual(abs(signed_area(inward[0][:-1])), 64.0, places=3)

    def test_holes_move_the_other_way(self):
        plate, hole = _square(0, 0, 40), _square(10, 10, 10)
        out, done, failed = offset_contours([plate, hole], 2.0)
        self.assertEqual((done, failed), (2, 0))
        self.assertAlmostEqual(abs(signed_area(out[0][:-1])), 44.0 ** 2, places=2)    # la plaque grandit
        self.assertAlmostEqual(abs(signed_area(out[1][:-1])), 6.0 ** 2, places=2)     # le trou rétrécit

    def test_open_paths_and_impossible_offsets_are_none(self):
        line = [(0, 0), (5, 5), (9, 2)]
        out, done, failed = offset_contours([line, _square(0, 0, 4)], -3.0)
        self.assertEqual(out[0], None)
        self.assertEqual((done, failed), (0, 1))
        self.assertIsNone(out[1])

    def test_zero_distance_returns_copies(self):
        out, done, failed = offset_contours([_square(0, 0, 10)], 0)
        self.assertEqual((done, failed), (1, 0))
        self.assertEqual(out[0], _square(0, 0, 10))


if __name__ == "__main__":
    unittest.main()
