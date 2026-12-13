"""Accroche (lot 5) : grille isométrique et polaire, espacements égaux, guides inclinés (vector/snap_targets.py,
vector/guide_lines.py), sans Qt."""
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from laser_studio.vector import guide_lines  # noqa: E402
from laser_studio.vector.snap_targets import equal_gap, grid_point  # noqa: E402


class GridTests(unittest.TestCase):
    def test_square_iso_and_polar_nodes(self):
        self.assertEqual(grid_point((7.4, 12.6), 5.0), (5.0, 15.0))
        row = 10 * math.sqrt(3) / 2
        x, y = grid_point((4.0, row + 0.5), 10.0, "iso")          # rangée impaire : décalée d'un demi-pas
        self.assertAlmostEqual(x, 5.0)
        self.assertAlmostEqual(y, row)
        x, y = grid_point((109.0, 52.0), 10.0, "polar", center=(100.0, 50.0))   # près de 10 mm à 15°
        self.assertAlmostEqual(math.hypot(x - 100, y - 50), 10.0)
        self.assertAlmostEqual(math.degrees(math.atan2(y - 50, x - 100)), 15.0)


class EqualGapTests(unittest.TestCase):
    def test_third_box_snaps_to_the_same_gap(self):
        a, b = (0.0, 0.0, 10.0, 10.0), (15.0, 0.0, 10.0, 10.0)       # écart de 5 mm entre a et b
        moving = (30.6, 2.0, 10.0, 10.0)                              # presque 5 mm après b
        x_gap, y_gap = equal_gap(moving, [a, b], 1.0)
        self.assertAlmostEqual(x_gap[0], -0.6)
        self.assertEqual(len(x_gap[1]), 2)                            # les deux écarts égaux, montrés
        self.assertIsNone(y_gap)
        self.assertEqual(equal_gap((33.0, 2.0, 10.0, 10.0), [a, b], 1.0)[0], None)


class GuideLinesTests(unittest.TestCase):
    def test_old_and_angled_guides_are_read(self):
        self.assertEqual(guide_lines.normalized(["v", "12"]), ("v", 12.0))
        self.assertEqual(guide_lines.normalized(["a", 0, 0, 90]), ("v", 0.0))    # 90° : vertical
        self.assertEqual(guide_lines.normalized(["a", 1, 2, 225]), ("a", 1.0, 2.0, 45.0))
        self.assertIsNone(guide_lines.normalized(["x", 1]))
        self.assertIsNone(guide_lines.normalized(["a", "?", 0, 0]))

    def test_projection_and_parallel_move(self):
        guide = ("a", 0.0, 0.0, 45.0)
        foot, distance = guide_lines.project(guide, (10.0, 0.0))
        self.assertAlmostEqual(foot[0], 5.0)
        self.assertAlmostEqual(distance, math.sqrt(50))
        self.assertEqual(guide_lines.moved_to(guide, (3.0, 4.0)), ("a", 3.0, 4.0, 45.0))
        self.assertEqual(guide_lines.as_angle(("h", 7.0)), (0.0, 7.0, 0.0))


if __name__ == "__main__":
    unittest.main()
